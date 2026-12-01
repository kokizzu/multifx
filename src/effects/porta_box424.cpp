#include "tabletfx/effects/porta_box424.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kMinimumStageCutoffHz = 18000.0F;
constexpr float kBassShelfCutoffHz = 180.0F;
constexpr float kTrebleShelfCutoffHz = 2800.0F;
constexpr float kMaxInput = 8.0F;
constexpr float kMaxOutput = 16.0F;

} // namespace

PortaBox424::PortaBox424(float sample_rate,
                         PortaBox424Parameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void PortaBox424::configure(float sample_rate,
                            PortaBox424Parameters parameters) noexcept {
    sample_rate_ = bounded(sample_rate, 48000.0F,
                           kMinimumSampleRate, kMaximumSampleRate);
    parameters_ = sanitize(parameters);

    stage_alpha_ = one_pole_alpha(
        std::min(kMinimumStageCutoffHz, 0.45F * sample_rate_), sample_rate_);
    bass_alpha_ = one_pole_alpha(
        std::min(kBassShelfCutoffHz, 0.40F * sample_rate_), sample_rate_);
    treble_alpha_ = one_pole_alpha(
        std::min(kTrebleShelfCutoffHz, 0.40F * sample_rate_), sample_rate_);

    gain_ramp_remaining_ = 0;
    set_target_gains(true);
    reset();
}

void PortaBox424::set_parameters(PortaBox424Parameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    set_target_gains(false);
}

void PortaBox424::process(std::span<float> interleaved,
                          std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        for (std::size_t channel = 0; channel < channels; ++channel) {
            float input = interleaved[offset + channel];
            if (!std::isfinite(input)) {
                input = 0.0F;
            }
            input = std::clamp(input, -kMaxInput, kMaxInput);

            const float stage1_raw = saturate(input * gain1_);
            stage1_filter_[channel] +=
                stage_alpha_ * (stage1_raw - stage1_filter_[channel]);

            const float stage2_raw = saturate(stage1_filter_[channel] * gain2_);
            stage2_filter_[channel] +=
                stage_alpha_ * (stage2_raw - stage2_filter_[channel]);

            const float stage2 = stage2_filter_[channel];
            bass_filter_[channel] +=
                bass_alpha_ * (stage2 - bass_filter_[channel]);
            treble_filter_[channel] +=
                treble_alpha_ * (stage2 - treble_filter_[channel]);

            const float low_component = bass_filter_[channel];
            const float high_component = stage2 - treble_filter_[channel];
            const float toned = stage2 +
                (bass_gain_ - 1.0F) * low_component +
                (treble_gain_ - 1.0F) * high_component;
            const float output = toned * level_gain_;
            interleaved[offset + channel] = std::isfinite(output)
                ? std::clamp(output, -kMaxOutput, kMaxOutput)
                : 0.0F;
        }
        advance_gains();
    }
}

void PortaBox424::reset() noexcept {
    stage1_filter_.fill(0.0F);
    stage2_filter_.fill(0.0F);
    bass_filter_.fill(0.0F);
    treble_filter_.fill(0.0F);
    gain_ramp_remaining_ = 0;
    gain1_ = gain1_target_;
    gain2_ = gain2_target_;
    bass_gain_ = bass_gain_target_;
    treble_gain_ = treble_gain_target_;
    level_gain_ = level_gain_target_;
    gain1_step_ = 0.0F;
    gain2_step_ = 0.0F;
    bass_gain_step_ = 0.0F;
    treble_gain_step_ = 0.0F;
    level_gain_step_ = 0.0F;
}

PortaBox424Parameters PortaBox424::sanitize(
    PortaBox424Parameters parameters) noexcept {
    const PortaBox424Parameters defaults{};
    parameters.gain1_db = bounded(parameters.gain1_db, defaults.gain1_db,
                                  kMinimumGainDb, kMaximumGainDb);
    parameters.gain2_db = bounded(parameters.gain2_db, defaults.gain2_db,
                                  kMinimumGainDb, kMaximumGainDb);
    parameters.bass_db = bounded(parameters.bass_db, defaults.bass_db,
                                 kMinimumToneDb, kMaximumToneDb);
    parameters.treble_db = bounded(parameters.treble_db, defaults.treble_db,
                                   kMinimumToneDb, kMaximumToneDb);
    parameters.level_db = bounded(parameters.level_db, defaults.level_db,
                                   kMinimumLevelDb, kMaximumLevelDb);
    return parameters;
}

float PortaBox424::bounded(float value, float fallback,
                           float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) {
        return fallback;
    }
    return std::clamp(value, minimum, maximum);
}

float PortaBox424::db_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

float PortaBox424::one_pole_alpha(float cutoff_hz,
                                  float sample_rate) noexcept {
    const float ratio = std::clamp(cutoff_hz / sample_rate, 0.0F, 0.45F);
    return 1.0F - std::exp(-2.0F * kPi * ratio);
}

float PortaBox424::saturate(float input) noexcept {
    if (!std::isfinite(input)) {
        return 0.0F;
    }
    // A bounded rational approximation to tanh. Clamping its input at +/-3
    // keeps both stages finite and gives a smooth, low-cost saturation curve.
    const float x = std::clamp(input, -3.0F, 3.0F);
    const float square = x * x;
    return x * (27.0F + square) / (27.0F + 9.0F * square);
}

void PortaBox424::set_target_gains(bool immediate) noexcept {
    gain1_target_ = db_to_linear(parameters_.gain1_db);
    gain2_target_ = db_to_linear(parameters_.gain2_db);
    bass_gain_target_ = db_to_linear(parameters_.bass_db);
    treble_gain_target_ = db_to_linear(parameters_.treble_db);
    level_gain_target_ = db_to_linear(parameters_.level_db);

    if (immediate) {
        gain1_ = gain1_target_;
        gain2_ = gain2_target_;
        bass_gain_ = bass_gain_target_;
        treble_gain_ = treble_gain_target_;
        level_gain_ = level_gain_target_;
        gain1_step_ = 0.0F;
        gain2_step_ = 0.0F;
        bass_gain_step_ = 0.0F;
        treble_gain_step_ = 0.0F;
        level_gain_step_ = 0.0F;
        gain_ramp_remaining_ = 0;
        return;
    }

    const float requested_samples =
        sample_rate_ * (kControlSmoothingMs / 1000.0F);
    gain_ramp_remaining_ = static_cast<std::size_t>(
        std::max(1.0F, std::round(requested_samples)));
    const float inverse_samples = 1.0F /
        static_cast<float>(gain_ramp_remaining_);
    gain1_step_ = (gain1_target_ - gain1_) * inverse_samples;
    gain2_step_ = (gain2_target_ - gain2_) * inverse_samples;
    bass_gain_step_ = (bass_gain_target_ - bass_gain_) * inverse_samples;
    treble_gain_step_ = (treble_gain_target_ - treble_gain_) * inverse_samples;
    level_gain_step_ = (level_gain_target_ - level_gain_) * inverse_samples;
}

void PortaBox424::advance_gains() noexcept {
    if (gain_ramp_remaining_ == 0U) {
        return;
    }
    gain1_ += gain1_step_;
    gain2_ += gain2_step_;
    bass_gain_ += bass_gain_step_;
    treble_gain_ += treble_gain_step_;
    level_gain_ += level_gain_step_;
    --gain_ramp_remaining_;
    if (gain_ramp_remaining_ == 0U) {
        gain1_ = gain1_target_;
        gain2_ = gain2_target_;
        bass_gain_ = bass_gain_target_;
        treble_gain_ = treble_gain_target_;
        level_gain_ = level_gain_target_;
        gain1_step_ = 0.0F;
        gain2_step_ = 0.0F;
        bass_gain_step_ = 0.0F;
        treble_gain_step_ = 0.0F;
        level_gain_step_ = 0.0F;
    }
}

} // namespace tabletfx
