#include "tabletfx/effects/bass_attack_softener.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kMaximumToneRatio = 0.45F;
constexpr float kEnvelopeFloor = 0.025F;
constexpr float kMaximumInput = 16.0F;
constexpr float kMaximumOutput = 8.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float coefficient_for_ms(float milliseconds, float sample_rate) noexcept {
    if (milliseconds <= 0.0F) return 0.0F;
    const float samples = 0.001F * milliseconds * sample_rate;
    return std::exp(-1.0F / std::max(samples, 1.0F));
}

float db_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

} // namespace

BassAttackSoftener::BassAttackSoftener(
    float sample_rate, BassAttackSoftenerParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void BassAttackSoftener::configure(
    float sample_rate, BassAttackSoftenerParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : kDefaultSampleRate;
    fast_attack_coefficient_ = coefficient_for_ms(1.0F, sample_rate_);
    fast_release_coefficient_ = coefficient_for_ms(24.0F, sample_rate_);
    slow_attack_coefficient_ = coefficient_for_ms(24.0F, sample_rate_);
    slow_release_coefficient_ = coefficient_for_ms(80.0F, sample_rate_);
    initialized_ = false;
    set_parameters(parameters);
    reset();
}

void BassAttackSoftener::set_parameters(
    BassAttackSoftenerParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
    if (!initialized_) {
        snap_to_targets();
        initialized_ = true;
    }
}

void BassAttackSoftener::process(std::span<float> interleaved,
                                 std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || interleaved.empty()) return;
    const std::size_t channel_count = static_cast<std::size_t>(channels);
    const std::size_t frames = interleaved.size() / channel_count;
    if (frames == 0U) return;

    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_controls();
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            const std::size_t index = frame * channel_count + channel;
            const float raw = interleaved[index];
            if (!std::isfinite(raw)) {
                interleaved[index] = 0.0F;
                channels_[channel] = {};
                continue;
            }

            auto& state = channels_[channel];
            const float input = std::clamp(raw, -kMaximumInput, kMaximumInput);
            const float detector = std::abs(input);
            const float fast_coefficient = detector > state.fast_envelope
                                               ? fast_attack_coefficient_
                                               : fast_release_coefficient_;
            const float slow_coefficient = detector > state.slow_envelope
                                               ? slow_attack_coefficient_
                                               : slow_release_coefficient_;
            state.fast_envelope = detector + fast_coefficient *
                                                  (state.fast_envelope - detector);
            state.slow_envelope = detector + slow_coefficient *
                                                  (state.slow_envelope - detector);
            state.tone_lowpass += tone_coefficient_ *
                                  (input - state.tone_lowpass);

            const float relative_rise = std::max(
                0.0F, state.fast_envelope - state.slow_envelope) /
                (state.slow_envelope + kEnvelopeFloor);
            const float transient = std::clamp(
                relative_rise * sensitivity_, 0.0F, 1.0F);
            const float high_band = input - state.tone_lowpass;
            const float softened = state.tone_lowpass + high_band *
                                   (1.0F - softening_ * transient);
            const float wet = std::clamp(softened * wet_gain_,
                                         -kMaximumOutput, kMaximumOutput);
            const float output = input + mix_ * (wet - input);
            interleaved[index] = std::isfinite(output) ? output : input;
        }
    }
}

void BassAttackSoftener::reset() noexcept {
    channels_ = {};
    snap_to_targets();
    initialized_ = true;
}

BassAttackSoftenerParameters BassAttackSoftener::sanitize(
    BassAttackSoftenerParameters parameters) const noexcept {
    const BassAttackSoftenerParameters defaults{};
    const float maximum_tone = std::max(
        800.0F, std::min(18000.0F, kMaximumToneRatio * sample_rate_));
    const auto bounded = [](float value, float fallback, float minimum,
                            float maximum) noexcept {
        return std::clamp(finite_or(value, fallback), minimum, maximum);
    };
    parameters.sensitivity = bounded(parameters.sensitivity,
                                     defaults.sensitivity, 0.25F, 4.0F);
    parameters.softening = bounded(parameters.softening,
                                   defaults.softening, 0.0F, 1.0F);
    parameters.tone_hz = bounded(parameters.tone_hz, defaults.tone_hz,
                                 800.0F, maximum_tone);
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.level_db = bounded(parameters.level_db, defaults.level_db,
                                  -24.0F, 12.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms,
                                      defaults.smoothing_ms, 0.0F, 100.0F);
    return parameters;
}

void BassAttackSoftener::update_targets() noexcept {
    sensitivity_target_ = parameters_.sensitivity;
    softening_target_ = parameters_.softening;
    const float tone_hz = std::clamp(parameters_.tone_hz, 800.0F,
        std::min(18000.0F, kMaximumToneRatio * sample_rate_));
    tone_coefficient_target_ = 1.0F - std::exp(
        -6.2831853071795864769F * tone_hz / sample_rate_);
    mix_target_ = parameters_.mix;
    wet_gain_target_ = db_to_linear(parameters_.level_db);
    control_smoothing_coefficient_ =
        coefficient_for_ms(parameters_.smoothing_ms, sample_rate_);
}

void BassAttackSoftener::snap_to_targets() noexcept {
    sensitivity_ = sensitivity_target_;
    softening_ = softening_target_;
    tone_coefficient_ = tone_coefficient_target_;
    mix_ = mix_target_;
    wet_gain_ = wet_gain_target_;
}

void BassAttackSoftener::advance_controls() noexcept {
    const float alpha = 1.0F - control_smoothing_coefficient_;
    sensitivity_ += (sensitivity_target_ - sensitivity_) * alpha;
    softening_ += (softening_target_ - softening_) * alpha;
    tone_coefficient_ += (tone_coefficient_target_ - tone_coefficient_) * alpha;
    mix_ += (mix_target_ - mix_) * alpha;
    wet_gain_ += (wet_gain_target_ - wet_gain_) * alpha;
}

} // namespace tabletfx
