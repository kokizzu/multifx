#include "tabletfx/effects/grunt_boost.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kTwoPi = 6.2831853071795864769F;

} // namespace

GruntBoost::GruntBoost(float sample_rate,
                       GruntBoostParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void GruntBoost::configure(float sample_rate,
                           GruntBoostParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    parameters_ = sanitize(parameters);
    update_targets();
    snap_to_targets();
    previous_input_.fill(0.0F);
    previous_output_.fill(0.0F);
}

void GruntBoost::set_parameters(GruntBoostParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
    retarget();
}

void GruntBoost::process(std::span<float> interleaved,
                         std::uint16_t channels) noexcept {
    if (channels == 0U || channels > previous_input_.size()) return;

    const std::size_t channel_count = channels;
    for (std::size_t offset = 0U; offset < interleaved.size();
         offset += channel_count) {
        if (controls_[2U] > 0.0F) {
            controls_[0U] += gain_step_;
            controls_[1U] += hpf_alpha_step_;
            controls_[2U] -= 1.0F;
            if (controls_[2U] <= 0.0F) {
                controls_[0U] = target_gain_;
                controls_[1U] = target_hpf_alpha_;
                controls_[2U] = 0.0F;
            }
        }

        const std::size_t frame_channels =
            std::min(channel_count, interleaved.size() - offset);
        for (std::size_t channel = 0U; channel < frame_channels; ++channel) {
            float& sample = interleaved[offset + channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                previous_input_[channel] = 0.0F;
                previous_output_[channel] = 0.0F;
            } else if (controls_[1U] >= 1.0F) {
                // The safe default filter is exactly bypassed.
                previous_input_[channel] = sample;
                previous_output_[channel] = sample;
                sample *= controls_[0U];
                if (!std::isfinite(sample)) sample = 0.0F;
            } else {
                float filtered = controls_[1U] *
                    (previous_output_[channel] + sample -
                     previous_input_[channel]);
                if (!std::isfinite(filtered)) {
                    filtered = 0.0F;
                    previous_input_[channel] = 0.0F;
                    previous_output_[channel] = 0.0F;
                } else {
                    previous_input_[channel] = sample;
                    previous_output_[channel] = filtered;
                }
                sample = filtered * controls_[0U];
                if (!std::isfinite(sample)) sample = 0.0F;
            }
        }
    }
}

void GruntBoost::reset() noexcept {
    previous_input_.fill(0.0F);
    previous_output_.fill(0.0F);
    snap_to_targets();
}

GruntBoostParameters GruntBoost::sanitize(
    GruntBoostParameters parameters) noexcept {
    if (!std::isfinite(parameters.gain_db)) parameters.gain_db = 0.0F;
    parameters.gain_db = std::clamp(parameters.gain_db, 0.0F, 20.0F);
    return parameters;
}

void GruntBoost::update_targets() noexcept {
    target_gain_ = std::pow(10.0F, parameters_.gain_db / 20.0F);
    if (parameters_.gain_db == 0.0F) {
        target_hpf_alpha_ = 1.0F;
        return;
    }
    const float cutoff_hz = kMaximumCutoffHz *
                            (parameters_.gain_db / 20.0F);
    target_hpf_alpha_ = std::exp(-kTwoPi * cutoff_hz / sample_rate_);
}

void GruntBoost::retarget() noexcept {
    if (controls_[2U] == 0.0F && controls_[0U] == target_gain_ &&
        controls_[1U] == target_hpf_alpha_) {
        snap_to_targets();
        return;
    }
    const double frame_count = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(kControlSmoothingMs) / 1000.0);
    if (!(frame_count > 0.0)) {
        snap_to_targets();
        return;
    }
    const float ramp_frames = static_cast<float>(frame_count);
    gain_step_ = (target_gain_ - controls_[0U]) / ramp_frames;
    hpf_alpha_step_ = (target_hpf_alpha_ - controls_[1U]) / ramp_frames;
    controls_[2U] = ramp_frames;
}

void GruntBoost::snap_to_targets() noexcept {
    controls_[0U] = target_gain_;
    controls_[1U] = target_hpf_alpha_;
    controls_[2U] = 0.0F;
    gain_step_ = 0.0F;
    hpf_alpha_step_ = 0.0F;
}

} // namespace tabletfx
