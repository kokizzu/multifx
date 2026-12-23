#include "tabletfx/effects/reel_distorted.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kTwoPi = 6.2831853071795864769F;
constexpr float kControlRampMs = 5.0F;
constexpr float kMinimumNormalFloat = 1.17549435e-38F;
constexpr float kMaximumInternalInput = 8.0F;
constexpr float kMaximumOutput = 32.0F;

float low_pass_alpha(float cutoff_hz, float sample_rate) noexcept {
    if (!(cutoff_hz > 0.0F)) return 0.0F;
    const float bounded_cutoff =
        std::clamp(cutoff_hz, 0.0F, sample_rate * 0.45F);
    return 1.0F - std::exp(-kTwoPi * bounded_cutoff / sample_rate);
}

float declick_state(float value) noexcept {
    return std::abs(value) < kMinimumNormalFloat ? 0.0F : value;
}

float db_to_gain(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

} // namespace

ReelDistorted::ReelDistorted(float sample_rate,
                             ReelDistortedParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    texture_alpha_ = low_pass_alpha(
        std::min(2600.0F, sample_rate_ * 0.35F), sample_rate_);
    configure(parameters);
    reset();
}

ReelDistortedParameters ReelDistorted::sanitize(
    ReelDistortedParameters parameters) noexcept {
    const ReelDistortedParameters defaults{};
    if (!std::isfinite(parameters.saturation)) {
        parameters.saturation = defaults.saturation;
    }
    if (!std::isfinite(parameters.tape_speed)) {
        parameters.tape_speed = defaults.tape_speed;
    }
    if (!std::isfinite(parameters.texture)) {
        parameters.texture = defaults.texture;
    }
    if (!std::isfinite(parameters.low_cut_hz)) {
        parameters.low_cut_hz = defaults.low_cut_hz;
    }
    if (!std::isfinite(parameters.high_cut)) {
        parameters.high_cut = defaults.high_cut;
    }
    if (!std::isfinite(parameters.level_db)) {
        parameters.level_db = defaults.level_db;
    }
    parameters.saturation = std::clamp(parameters.saturation, 0.0F, 1.0F);
    parameters.tape_speed = std::clamp(parameters.tape_speed, 0.0F, 1.0F);
    parameters.texture = std::clamp(parameters.texture, 0.0F, 1.0F);
    parameters.low_cut_hz = std::clamp(parameters.low_cut_hz, 0.0F, 300.0F);
    parameters.high_cut = std::clamp(parameters.high_cut, 0.0F, 1.0F);
    parameters.level_db = std::clamp(parameters.level_db, -24.0F, 12.0F);
    return parameters;
}

void ReelDistorted::configure(ReelDistortedParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
    retarget();
}

void ReelDistorted::update_targets() noexcept {
    const float speed_alpha = parameters_.tape_speed >= 1.0F
        ? 0.0F
        : low_pass_alpha(4500.0F + 13500.0F * parameters_.tape_speed,
                         sample_rate_);
    const float high_cut_hz = parameters_.high_cut <= 0.0F
        ? 0.0F
        : 18000.0F - 15000.0F * parameters_.high_cut;
    targets_[0U] = parameters_.saturation;
    targets_[1U] = speed_alpha;
    targets_[2U] = parameters_.texture;
    targets_[3U] = low_pass_alpha(parameters_.low_cut_hz, sample_rate_);
    targets_[4U] = low_pass_alpha(high_cut_hz, sample_rate_);
    targets_[5U] = db_to_gain(parameters_.level_db);
}

void ReelDistorted::retarget() noexcept {
    const auto ramp_frames = static_cast<std::uint32_t>(std::max(
        1L, std::lround(sample_rate_ * kControlRampMs / 1000.0F)));
    ramp_remaining_ = ramp_frames;
    const float frames = static_cast<float>(ramp_frames);
    for (std::size_t index = 0U; index < controls_.size(); ++index) {
        steps_[index] = (targets_[index] - controls_[index]) / frames;
    }
}

void ReelDistorted::snap_to_targets() noexcept {
    controls_ = targets_;
    steps_.fill(0.0F);
    ramp_remaining_ = 0U;
}

void ReelDistorted::advance_ramp() noexcept {
    if (ramp_remaining_ == 0U) return;
    for (std::size_t index = 0U; index < controls_.size(); ++index) {
        controls_[index] += steps_[index];
    }
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) controls_ = targets_;
}

void ReelDistorted::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels == 0U || channels > channel_states_.size()) return;
    const std::size_t channel_count = channels;
    for (std::size_t offset = 0U; offset < interleaved.size();
         offset += channel_count) {
        advance_ramp();
        const std::size_t frame_channels =
            std::min(channel_count, interleaved.size() - offset);
        const float saturation = controls_[0U];
        const float speed_alpha = controls_[1U];
        const float texture = controls_[2U];
        const float low_cut_alpha = controls_[3U];
        const float high_cut_alpha = controls_[4U];
        const float level_gain = controls_[5U];

        for (std::size_t channel = 0U; channel < frame_channels; ++channel) {
            float& sample = interleaved[offset + channel];
            ChannelState& state = channel_states_[channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                state = {};
                continue;
            }

            float input = std::clamp(sample, -kMaximumInternalInput,
                                     kMaximumInternalInput);
            if (std::abs(input) < kMinimumNormalFloat) input = 0.0F;

            state.texture_low = declick_state(
                state.texture_low + texture_alpha_ *
                    (input - state.texture_low));
            const float high_band = input - state.texture_low;

            float processed = input;
            if (low_cut_alpha > 0.0F) {
                state.low_cut_low = declick_state(
                    state.low_cut_low + low_cut_alpha *
                        (input - state.low_cut_low));
                processed = input - state.low_cut_low;
            } else {
                state.low_cut_low = input;
            }

            if (saturation > 0.0F) {
                const float drive = 5.0F * saturation;
                const float textured = processed +
                    (texture * saturation * 1.5F) * high_band;
                const float magnitude = std::abs(textured);
                processed = textured * (1.0F + drive) /
                            (1.0F + drive * magnitude);
            }

            if (speed_alpha > 0.0F) {
                state.speed_low = declick_state(
                    state.speed_low + speed_alpha *
                        (processed - state.speed_low));
                processed = state.speed_low;
            } else {
                state.speed_low = processed;
            }

            if (high_cut_alpha > 0.0F) {
                state.high_cut_low = declick_state(
                    state.high_cut_low + high_cut_alpha *
                        (processed - state.high_cut_low));
                processed = state.high_cut_low;
            } else {
                state.high_cut_low = processed;
            }

            processed *= level_gain;
            sample = std::isfinite(processed)
                         ? std::clamp(processed, -kMaximumOutput,
                                      kMaximumOutput)
                         : 0.0F;
        }
    }
}

void ReelDistorted::reset() noexcept {
    channel_states_ = {};
    snap_to_targets();
}

} // namespace tabletfx
