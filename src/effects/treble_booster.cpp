#include "tabletfx/effects/treble_booster.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kTwoPi = 6.2831853071795864769F;
constexpr float kDefaultCutoffHz = 500.0F;
constexpr float kDefaultBoostDb = 6.0F;
constexpr float kDefaultLevelDb = 0.0F;
constexpr float kDefaultMix = 1.0F;
constexpr float kDefaultSmoothingMs = 10.0F;
// This is the smallest positive normal float. Flushing subnormal audio and
// filter history avoids denormal slow paths while leaving audible signals
// unchanged.
constexpr float kMinimumNormalFloat = 1.17549435e-38F;

float db_to_gain(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

} // namespace

TrebleBooster::TrebleBooster(float sample_rate,
                             TrebleBoosterParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    configure(parameters);
    reset();
}

void TrebleBooster::configure(TrebleBoosterParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
    retarget();
}

void TrebleBooster::set_cutoff_hz(float cutoff_hz) noexcept {
    parameters_.cutoff_hz = std::isfinite(cutoff_hz)
                                ? std::clamp(cutoff_hz, 200.0F, 1800.0F)
                                : kDefaultCutoffHz;
    update_targets();
    retarget();
}

void TrebleBooster::set_boost_db(float boost_db) noexcept {
    parameters_.boost_db = std::isfinite(boost_db)
                              ? std::clamp(boost_db, 0.0F, 18.0F)
                              : kDefaultBoostDb;
    update_targets();
    retarget();
}

void TrebleBooster::set_level_db(float level_db) noexcept {
    parameters_.level_db = std::isfinite(level_db)
                               ? std::clamp(level_db, -24.0F, 12.0F)
                               : kDefaultLevelDb;
    update_targets();
    retarget();
}

void TrebleBooster::set_mix(float mix) noexcept {
    parameters_.mix = std::isfinite(mix) ? std::clamp(mix, 0.0F, 1.0F)
                                         : kDefaultMix;
    update_targets();
    retarget();
}

void TrebleBooster::set_smoothing_ms(float smoothing_ms) noexcept {
    parameters_.smoothing_ms = std::isfinite(smoothing_ms)
                                   ? std::clamp(smoothing_ms, 0.0F, 100.0F)
                                   : kDefaultSmoothingMs;
    retarget();
}

void TrebleBooster::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels == 0U || channels > channel_states_.size()) return;

    const std::size_t channel_count = channels;
    for (std::size_t offset = 0U; offset < interleaved.size();
         offset += channel_count) {
        advance_ramp();
        const std::size_t frame_channels =
            std::min(channel_count, interleaved.size() - offset);
        const float alpha = controls_[0U];
        const float boost_gain = controls_[1U];
        const float level_gain = controls_[2U];
        const float mix = controls_[3U];

        for (std::size_t channel = 0U; channel < frame_channels; ++channel) {
            float& sample = interleaved[offset + channel];
            ChannelState& state = channel_states_[channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                state = {};
                continue;
            }

            const float input = std::abs(sample) < kMinimumNormalFloat
                                    ? 0.0F
                                    : sample;
            const float filtered = alpha *
                (state.previous_output + input - state.previous_input);
            if (!std::isfinite(filtered)) {
                sample = 0.0F;
                state = {};
                continue;
            }
            const float normal_filtered = std::abs(filtered) < kMinimumNormalFloat
                                              ? 0.0F
                                              : filtered;
            state.previous_input = input;
            state.previous_output = normal_filtered;

            const float wet = normal_filtered * boost_gain;
            const float output = (input + (wet - input) * mix) * level_gain;
            if (std::isfinite(output)) {
                sample = std::abs(output) < kMinimumNormalFloat ? 0.0F : output;
            } else {
                sample = 0.0F;
                state = {};
            }
        }
    }
}

void TrebleBooster::reset() noexcept {
    channel_states_.fill({});
    snap_to_targets();
}

TrebleBoosterParameters TrebleBooster::sanitize(
    TrebleBoosterParameters parameters) noexcept {
    parameters.cutoff_hz = std::isfinite(parameters.cutoff_hz)
                               ? std::clamp(parameters.cutoff_hz, 200.0F, 1800.0F)
                               : kDefaultCutoffHz;
    parameters.boost_db = std::isfinite(parameters.boost_db)
                              ? std::clamp(parameters.boost_db, 0.0F, 18.0F)
                              : kDefaultBoostDb;
    parameters.level_db = std::isfinite(parameters.level_db)
                              ? std::clamp(parameters.level_db, -24.0F, 12.0F)
                              : kDefaultLevelDb;
    parameters.mix = std::isfinite(parameters.mix)
                         ? std::clamp(parameters.mix, 0.0F, 1.0F)
                         : kDefaultMix;
    parameters.smoothing_ms = std::isfinite(parameters.smoothing_ms)
                                  ? std::clamp(parameters.smoothing_ms, 0.0F, 100.0F)
                                  : kDefaultSmoothingMs;
    return parameters;
}

void TrebleBooster::update_targets() noexcept {
    target_alpha_ = std::exp(-kTwoPi * parameters_.cutoff_hz / sample_rate_);
    target_boost_gain_ = db_to_gain(parameters_.boost_db);
    target_level_gain_ = db_to_gain(parameters_.level_db);
    target_mix_ = parameters_.mix;
}

void TrebleBooster::retarget() noexcept {
    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters_.smoothing_ms) / 1000.0);
    if (!(requested_frames >= 1.0)) {
        snap_to_targets();
        return;
    }

    const float frames = static_cast<float>(requested_frames);
    alpha_step_ = (target_alpha_ - controls_[0U]) / frames;
    boost_gain_step_ = (target_boost_gain_ - controls_[1U]) / frames;
    level_gain_step_ = (target_level_gain_ - controls_[2U]) / frames;
    mix_step_ = (target_mix_ - controls_[3U]) / frames;
    controls_[4U] = frames;
}

void TrebleBooster::snap_to_targets() noexcept {
    controls_[0U] = target_alpha_;
    controls_[1U] = target_boost_gain_;
    controls_[2U] = target_level_gain_;
    controls_[3U] = target_mix_;
    controls_[4U] = 0.0F;
    alpha_step_ = 0.0F;
    boost_gain_step_ = 0.0F;
    level_gain_step_ = 0.0F;
    mix_step_ = 0.0F;
}

void TrebleBooster::advance_ramp() noexcept {
    if (controls_[4U] == 0.0F) return;
    controls_[0U] += alpha_step_;
    controls_[1U] += boost_gain_step_;
    controls_[2U] += level_gain_step_;
    controls_[3U] += mix_step_;
    controls_[4U] -= 1.0F;
    if (controls_[4U] <= 0.0F) snap_to_targets();
}

} // namespace tabletfx
