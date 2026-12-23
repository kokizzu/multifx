#include "tabletfx/effects/brit_viceroy.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kTwoPi = 6.2831853071795864769F;
constexpr float kRampMs = 5.0F;
constexpr float kLowSplitHz = 180.0F;
constexpr float kHighSplitHz = 2200.0F;
constexpr float kVolumeCutoffAtMidHz = 4200.0F;
constexpr float kVolumeCutoffRangeHz = 13800.0F;
constexpr float kMaximumInput = 16.0F;
constexpr float kMaximumOutput = 16.0F;

} // namespace

BritViceroy::BritViceroy(float sample_rate,
                         BritViceroyParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    bass_split_alpha_ = low_pass_alpha(kLowSplitHz, sample_rate_);
    treble_split_alpha_ = low_pass_alpha(kHighSplitHz, sample_rate_);
    parameters_ = sanitize(parameters);
    update_targets();
    reset();
}

BritViceroyParameters BritViceroy::sanitize(
    BritViceroyParameters parameters) noexcept {
    const BritViceroyParameters defaults{};
    parameters.gain = std::isfinite(parameters.gain)
                          ? std::clamp(parameters.gain, 0.0F, 1.0F)
                          : defaults.gain;
    if (parameters.diodes != BritViceroyDiodeMode::symmetric &&
        parameters.diodes != BritViceroyDiodeMode::asymmetric) {
        parameters.diodes = defaults.diodes;
    }
    parameters.bass_db = std::isfinite(parameters.bass_db)
                             ? std::clamp(parameters.bass_db, -12.0F, 12.0F)
                             : defaults.bass_db;
    parameters.mid_db = std::isfinite(parameters.mid_db)
                            ? std::clamp(parameters.mid_db, -12.0F, 12.0F)
                            : defaults.mid_db;
    parameters.treble_db = std::isfinite(parameters.treble_db)
                               ? std::clamp(parameters.treble_db, -12.0F, 12.0F)
                               : defaults.treble_db;
    parameters.volume = std::isfinite(parameters.volume)
                            ? std::clamp(parameters.volume, 0.0F, 1.0F)
                            : defaults.volume;
    parameters.level_db = std::isfinite(parameters.level_db)
                              ? std::clamp(parameters.level_db, -24.0F, 12.0F)
                              : defaults.level_db;
    return parameters;
}

float BritViceroy::db_to_gain(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

float BritViceroy::low_pass_alpha(float cutoff_hz,
                                  float sample_rate) noexcept {
    if (!(cutoff_hz > 0.0F)) return 0.0F;
    const float cutoff = std::clamp(cutoff_hz, 0.0F, sample_rate * 0.45F);
    return 1.0F - std::exp(-kTwoPi * cutoff / sample_rate);
}

float BritViceroy::clip(float sample, float threshold) noexcept {
    const float safe_threshold = std::max(threshold, 0.05F);
    return sample / (1.0F + std::abs(sample) / safe_threshold);
}

void BritViceroy::update_targets() noexcept {
    const float volume = parameters_.volume;
    const float mid_bell = 4.0F * volume * (1.0F - volume);
    const float volume_cutoff = mid_bell > 0.0F
        ? kVolumeCutoffAtMidHz + kVolumeCutoffRangeHz * (1.0F - mid_bell)
        : 0.0F;
    targets_[0U] = parameters_.gain;
    targets_[1U] = parameters_.diodes == BritViceroyDiodeMode::asymmetric
                       ? 1.0F
                       : 0.0F;
    targets_[2U] = db_to_gain(parameters_.bass_db);
    targets_[3U] = db_to_gain(parameters_.mid_db);
    targets_[4U] = db_to_gain(parameters_.treble_db);
    targets_[5U] = volume;
    targets_[6U] = low_pass_alpha(volume_cutoff, sample_rate_);
    targets_[7U] = db_to_gain(parameters_.level_db);
}

void BritViceroy::set_parameters(BritViceroyParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
    retarget();
}

void BritViceroy::retarget() noexcept {
    const auto ramp_frames = static_cast<std::uint32_t>(std::max(
        1L, std::lround(sample_rate_ * kRampMs / 1000.0F)));
    ramp_remaining_ = ramp_frames;
    const float frames = static_cast<float>(ramp_frames);
    for (std::size_t index = 0U; index < controls_.size(); ++index) {
        steps_[index] = (targets_[index] - controls_[index]) / frames;
    }
}

void BritViceroy::advance_ramp() noexcept {
    if (ramp_remaining_ == 0U) return;
    for (std::size_t index = 0U; index < controls_.size(); ++index) {
        controls_[index] += steps_[index];
    }
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) controls_ = targets_;
}

void BritViceroy::snap_to_targets() noexcept {
    controls_ = targets_;
    steps_.fill(0.0F);
    ramp_remaining_ = 0U;
}

void BritViceroy::process(std::span<float> interleaved,
                          std::uint16_t channels) noexcept {
    if (channels == 0U || channels > channel_state_.size()) return;
    const std::size_t channel_count = channels;
    for (std::size_t offset = 0U; offset < interleaved.size();
         offset += channel_count) {
        advance_ramp();
        const std::size_t frame_channels =
            std::min(channel_count, interleaved.size() - offset);
        const float gain = controls_[0U];
        const float diode_mix = controls_[1U];
        const bool symmetric_only = diode_mix <= 0.0F;
        const bool asymmetric_only = diode_mix >= 1.0F;
        const float bass_gain = controls_[2U];
        const float mid_gain = controls_[3U];
        const float treble_gain = controls_[4U];
        const float volume = controls_[5U];
        const float volume_alpha = controls_[6U];
        const float level_gain = controls_[7U];

        for (std::size_t channel = 0U; channel < frame_channels; ++channel) {
            float& sample = interleaved[offset + channel];
            ChannelState& state = channel_state_[channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                state = {};
                state.volume_low = std::numeric_limits<float>::quiet_NaN();
                continue;
            }

            const float input = std::clamp(sample, -kMaximumInput,
                                            kMaximumInput);
            float driven = input;
            if (gain > 0.0F) {
                driven *= 1.0F + 12.0F * gain;
                if (symmetric_only) {
                    driven = clip(driven, 1.0F);
                } else if (asymmetric_only) {
                    driven = clip(driven,
                                  driven >= 0.0F ? 0.78F : 1.16F);
                } else {
                    const float symmetric = clip(driven, 1.0F);
                    const float asymmetric = clip(
                        driven, driven >= 0.0F ? 0.78F : 1.16F);
                    driven = symmetric + diode_mix * (asymmetric - symmetric);
                }
            }

            const bool prime_filter_state = !std::isfinite(state.volume_low);
            if (prime_filter_state) {
                state.tone_low = driven;
                state.tone_high = driven;
            }
            state.tone_low += bass_split_alpha_ *
                              (driven - state.tone_low);
            state.tone_high += treble_split_alpha_ *
                               (driven - state.tone_high);
            const float low_band = state.tone_low;
            const float mid_band = state.tone_high - state.tone_low;
            const float high_band = driven - state.tone_high;
            float processed = low_band * bass_gain + mid_band * mid_gain +
                              high_band * treble_gain;

            if (prime_filter_state) state.volume_low = processed;
            if (volume_alpha > 0.0F) {
                state.volume_low += volume_alpha *
                                   (processed - state.volume_low);
                processed = state.volume_low;
            } else {
                state.volume_low = processed;
            }
            processed *= volume * level_gain;
            sample = std::isfinite(processed)
                         ? std::clamp(processed, -kMaximumOutput,
                                      kMaximumOutput)
                         : 0.0F;
        }
    }
}

void BritViceroy::reset() noexcept {
    channel_state_ = {};
    for (ChannelState& state : channel_state_) {
        state.volume_low = std::numeric_limits<float>::quiet_NaN();
    }
    snap_to_targets();
}

} // namespace tabletfx
