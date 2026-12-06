#include "tabletfx/effects/audio_driven_synth.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

namespace tabletfx {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMaximumCutoffRatio = 0.45F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float coefficient_for_ms(float milliseconds, float sample_rate) noexcept {
    if (milliseconds <= 0.0F) return 0.0F;
    const float samples = 0.001F * milliseconds * sample_rate;
    return std::exp(-1.0F / std::max(samples, 1.0F));
}

} // namespace

AudioDrivenSynth::AudioDrivenSynth(float sample_rate,
                                   AudioDrivenSynthParameters parameters) noexcept
{
    configure(sample_rate, parameters);
}

void AudioDrivenSynth::configure(float sample_rate,
                                 AudioDrivenSynthParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) && sample_rate >= 8000.0F &&
                           sample_rate <= 192000.0F
                       ? sample_rate
                       : kDefaultSampleRate;
    const float maximum_cutoff = kMaximumCutoffRatio * sample_rate_;
    for (std::size_t index = 0; index < cutoff_g_.size(); ++index) {
        const float position = static_cast<float>(index) /
                              static_cast<float>(cutoff_g_.size() - 1U);
        const float cutoff_hz = position * maximum_cutoff;
        cutoff_g_[index] = std::tan(std::numbers::pi_v<float> * cutoff_hz /
                                    sample_rate_);
    }

    set_parameters(parameters);
    reset();
}

void AudioDrivenSynth::set_parameters(
    AudioDrivenSynthParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    envelope_attack_coefficient_ = coefficient_for_ms(parameters_.attack_ms,
                                                       sample_rate_);
    envelope_release_coefficient_ = coefficient_for_ms(parameters_.release_ms,
                                                        sample_rate_);
    control_smoothing_coefficient_ = coefficient_for_ms(parameters_.smoothing_ms,
                                                         sample_rate_);
    drive_gain_target_ = std::pow(10.0F, parameters_.drive_db / 20.0F);
    mix_target_ = parameters_.mix;
}

void AudioDrivenSynth::process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || interleaved.empty()) return;
    const std::size_t frames = interleaved.size() / channels;
    if (frames == 0U) return;

    const float one_minus_smoother = 1.0F - control_smoothing_coefficient_;
    const float q = parameters_.resonance_q;
    const float k = 1.0F / q;
    const float cutoff_span = parameters_.cutoff_max_hz -
                              parameters_.cutoff_min_hz;
    const float sensitivity = parameters_.sensitivity;

    for (std::size_t frame = 0; frame < frames; ++frame) {
        drive_gain_ += (drive_gain_target_ - drive_gain_) * one_minus_smoother;
        mix_ += (mix_target_ - mix_) * one_minus_smoother;
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const std::size_t sample_index = frame * channels + channel;
            const float raw = interleaved[sample_index];
            const float dry = std::isfinite(raw) ? raw : 0.0F;
            auto& state = channels_[channel];

            const float detector = std::abs(dry);
            const float envelope_coefficient = detector > state.envelope
                                                   ? envelope_attack_coefficient_
                                                   : envelope_release_coefficient_;
            state.envelope = detector + envelope_coefficient *
                                             (state.envelope - detector);

            const float sweep = std::clamp(state.envelope * sensitivity,
                                           0.0F, 1.0F);
            const float cutoff_hz = parameters_.cutoff_min_hz +
                                    cutoff_span * sweep;
            const float g = lookup_g(cutoff_hz);
            const float a1 = 1.0F / (1.0F + g * (g + k));
            const float a2 = g * a1;
            const float a3 = g * a2;

            const float driven = dry * drive_gain_;
            const float shaped = driven / (1.0F + std::abs(driven));
            const float v3 = shaped - state.integrator_2;
            const float v1 = a1 * state.integrator_1 + a2 * v3;
            const float v2 = state.integrator_2 + a2 * state.integrator_1 +
                             a3 * v3;
            state.integrator_1 = 2.0F * v1 - state.integrator_1;
            state.integrator_2 = 2.0F * v2 - state.integrator_2;

            const float output = dry + mix_ * (v2 - dry);
            interleaved[sample_index] = std::isfinite(output) ? output : dry;
        }
    }
}

void AudioDrivenSynth::reset() noexcept {
    channels_ = {};
    drive_gain_ = drive_gain_target_;
    mix_ = mix_target_;
}

AudioDrivenSynthParameters AudioDrivenSynth::sanitize(
    AudioDrivenSynthParameters parameters) const noexcept {
    const float sample_rate_limit = kMaximumCutoffRatio * sample_rate_;
    const float maximum_cutoff = std::max(40.0F, std::min(18000.0F,
                                                        sample_rate_limit));
    const auto bounded = [](float value, float fallback, float minimum,
                            float maximum) noexcept {
        return std::clamp(finite_or(value, fallback), minimum, maximum);
    };

    parameters.sensitivity = bounded(parameters.sensitivity, 5.0F, 0.25F, 20.0F);
    parameters.attack_ms = bounded(parameters.attack_ms, 1.5F, 0.1F, 50.0F);
    parameters.release_ms = bounded(parameters.release_ms, 180.0F, 5.0F, 2000.0F);
    parameters.cutoff_min_hz = bounded(parameters.cutoff_min_hz, 180.0F,
                                       40.0F, maximum_cutoff);
    parameters.cutoff_max_hz = bounded(parameters.cutoff_max_hz, 8000.0F,
                                       200.0F, maximum_cutoff);
    if (parameters.cutoff_max_hz < parameters.cutoff_min_hz) {
        parameters.cutoff_max_hz = parameters.cutoff_min_hz;
    }
    parameters.resonance_q = bounded(parameters.resonance_q, 1.5F, 0.5F, 8.0F);
    parameters.drive_db = bounded(parameters.drive_db, 9.0F, 0.0F, 18.0F);
    parameters.mix = bounded(parameters.mix, 0.25F, 0.0F, 1.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms, 10.0F,
                                      0.0F, 100.0F);
    return parameters;
}

float AudioDrivenSynth::lookup_g(float cutoff_hz) const noexcept {
    const float maximum_cutoff = kMaximumCutoffRatio * sample_rate_;
    const float position = std::clamp(cutoff_hz / maximum_cutoff, 0.0F, 1.0F) *
                           static_cast<float>(cutoff_g_.size() - 1U);
    const auto lower = static_cast<std::size_t>(position);
    const auto upper = std::min(lower + 1U, cutoff_g_.size() - 1U);
    const float fraction = position - static_cast<float>(lower);
    return cutoff_g_[lower] + fraction * (cutoff_g_[upper] - cutoff_g_[lower]);
}

} // namespace tabletfx
