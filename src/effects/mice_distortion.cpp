#include "tabletfx/effects/mice_distortion.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {

MiceDistortion::MiceDistortion(float sample_rate,
                               MiceDistortionParameters parameters) noexcept
    : sample_rate_(std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F),
      parameters_(sanitize(parameters)) {
    retarget();
    reset();
}

MiceDistortionParameters MiceDistortion::sanitize(
    MiceDistortionParameters parameters) noexcept {
    const MiceDistortionParameters defaults{};
    const auto bounded = [](float value, float fallback, float minimum,
                            float maximum) noexcept {
        return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                    : fallback;
    };
    parameters.distortion = bounded(parameters.distortion, defaults.distortion,
                                    0.0F, 1.0F);
    parameters.filter = bounded(parameters.filter, defaults.filter, 0.0F, 1.0F);
    parameters.volume_db = bounded(parameters.volume_db, defaults.volume_db,
                                    -24.0F, 12.0F);
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms,
                                      defaults.smoothing_ms, 0.0F,
                                      kMaximumSmoothingMs);
    return parameters;
}

void MiceDistortion::set_parameters(
    MiceDistortionParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    retarget();
}

float MiceDistortion::cutoff_for_filter(float filter,
                                        float sample_rate) noexcept {
    const float maximum = std::min(kMaximumFilterHz, sample_rate * 0.45F);
    const float minimum = std::min(kMinimumFilterHz, maximum * 0.25F);
    // This logarithmic project mapping moves from open/brighter at zero to a
    // progressively lower high-cut as the Filter control increases.
    const float ratio = minimum / maximum;
    return maximum * std::pow(ratio, std::clamp(filter, 0.0F, 1.0F));
}

float MiceDistortion::low_pass_alpha(float cutoff_hz,
                                     float sample_rate) noexcept {
    const float usable_cutoff =
        std::clamp(cutoff_hz, 1.0F, sample_rate * 0.45F);
    return 1.0F - std::exp(-kTwoPi * usable_cutoff / sample_rate);
}

float MiceDistortion::level_gain(float volume_db) noexcept {
    return std::pow(10.0F, volume_db / 20.0F);
}

float MiceDistortion::clip(float sample) noexcept {
    // A bounded cubic transition from linear gain to saturation. This curve
    // is an explicit project DSP choice, not a published RAT/XR1 curve.
    constexpr float start = 0.8F;
    constexpr float end = 1.2F;
    const float magnitude = std::abs(sample);
    if (magnitude <= start) return sample;
    if (magnitude >= end) return std::copysign(1.0F, sample);

    const float t = (magnitude - start) / (end - start);
    const float t2 = t * t;
    const float t3 = t2 * t;
    const float value = (2.0F * t3 - 3.0F * t2 + 1.0F) * start +
                        (t3 - 2.0F * t2 + t) * (end - start) +
                        (-2.0F * t3 + 3.0F * t2) * 1.0F;
    return std::copysign(value, sample);
}

std::size_t MiceDistortion::ramp_length() const noexcept {
    if (parameters_.smoothing_ms <= 0.0F) return 0U;
    const float samples = sample_rate_ * parameters_.smoothing_ms / 1000.0F;
    return static_cast<std::size_t>(std::max(1.0F, std::round(samples)));
}

void MiceDistortion::retarget() noexcept {
    target_drive_gain_ =
        1.0F + (kMaximumDriveGain - 1.0F) *
                   parameters_.distortion * parameters_.distortion;
    target_filter_cutoff_hz_ =
        cutoff_for_filter(parameters_.filter, sample_rate_);
    target_filter_alpha_ = low_pass_alpha(target_filter_cutoff_hz_, sample_rate_);
    target_volume_gain_ = level_gain(parameters_.volume_db);
    target_mix_ = parameters_.mix;

    const std::size_t samples = ramp_length();
    if (samples == 0U) {
        snap_to_targets();
        drive_gain_step_ = 0.0F;
        filter_alpha_step_ = 0.0F;
        volume_gain_step_ = 0.0F;
        mix_step_ = 0.0F;
        ramp_remaining_ = 0U;
        return;
    }

    const float divisor = static_cast<float>(samples);
    drive_gain_step_ = (target_drive_gain_ - drive_gain_) / divisor;
    filter_alpha_step_ = (target_filter_alpha_ - filter_alpha_) / divisor;
    volume_gain_step_ = (target_volume_gain_ - volume_gain_) / divisor;
    mix_step_ = (target_mix_ - mix_) / divisor;
    ramp_remaining_ = samples;
}

void MiceDistortion::advance_ramp() noexcept {
    if (ramp_remaining_ == 0U) return;
    drive_gain_ += drive_gain_step_;
    filter_alpha_ += filter_alpha_step_;
    volume_gain_ += volume_gain_step_;
    mix_ += mix_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) snap_to_targets();
}

void MiceDistortion::snap_to_targets() noexcept {
    drive_gain_ = target_drive_gain_;
    filter_alpha_ = target_filter_alpha_;
    volume_gain_ = target_volume_gain_;
    mix_ = target_mix_;
}

void MiceDistortion::process(std::span<float> interleaved,
                             std::uint16_t channels) noexcept {
    if (channels == 0U || channels > channel_state_.size()) return;

    const std::size_t channel_count = channels;
    const std::size_t frames = interleaved.size() / channel_count;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_ramp();
        for (std::size_t channel = 0; channel < channel_count; ++channel) {
            float& sample = interleaved[frame * channel_count + channel];
            ChannelState& state = channel_state_[channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                state = {};
                continue;
            }

            const float dry = std::clamp(sample, -kMaximumInput, kMaximumInput);
            const float driven = std::clamp(dry * drive_gain_,
                                            -kMaximumInput * kMaximumDriveGain,
                                            kMaximumInput * kMaximumDriveGain);
            const float saturated = clip(driven);
            state.filter_state +=
                filter_alpha_ * (saturated - state.filter_state);
            const float blended = dry + (state.filter_state - dry) * mix_;
            const float output = blended * volume_gain_;
            sample = std::isfinite(output) ? output : 0.0F;
            if (!std::isfinite(output)) state = {};
        }
    }
}

void MiceDistortion::reset() noexcept {
    channel_state_ = {};
    snap_to_targets();
    drive_gain_step_ = 0.0F;
    filter_alpha_step_ = 0.0F;
    volume_gain_step_ = 0.0F;
    mix_step_ = 0.0F;
    ramp_remaining_ = 0U;
}

} // namespace tabletfx
