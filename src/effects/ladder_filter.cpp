#include "tabletfx/effects/ladder_filter.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kTwoPi = 2.0F * kPi;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 192000.0F;
constexpr float kStateLimit = 1.0F;
constexpr float kAudioInputLimit = 8.0F;

[[nodiscard]] float one_pole_coefficient(float frequency_hz,
                                         float sample_rate) noexcept {
    const float safe_frequency = std::clamp(frequency_hz, 0.0F,
                                            sample_rate * 0.2F);
    const float x = kTwoPi * safe_frequency / sample_rate;
    const float x2 = x * x;
    // A [2/2] Padé approximation of exp(-x) keeps the one-pole corner close
    // to the requested frequency without a transcendental call per sample.
    const float exp_negative_x = (1.0F - 0.5F * x + x2 / 12.0F) /
        (1.0F + 0.5F * x + x2 / 12.0F);
    return std::clamp(1.0F - exp_negative_x, 0.0F, 1.0F);
}

[[nodiscard]] float fast_saturate(float value) noexcept {
    if (!std::isfinite(value)) {
        return 0.0F;
    }
    const float x = std::clamp(value, -3.0F, 3.0F);
    const float x2 = x * x;
    // A bounded, low-cost tanh approximation. It is used in the feedback path
    // as well as at the driven input, so resonant states cannot run away.
    return x * (27.0F + x2) / (27.0F + 9.0F * x2);
}

[[nodiscard]] float time_coefficient(float milliseconds,
                                     float sample_rate) noexcept {
    if (milliseconds <= 0.0F) {
        return 0.0F;
    }
    const float seconds = milliseconds * 0.001F;
    return std::exp(-1.0F / (seconds * sample_rate));
}

[[nodiscard]] bool valid_mode(LadderFilterMode value) noexcept {
    return value == LadderFilterMode::LowPass ||
           value == LadderFilterMode::BandPass;
}

[[nodiscard]] bool valid_order(LadderFilterOrder value) noexcept {
    return value == LadderFilterOrder::TwoPole ||
           value == LadderFilterOrder::FourPole;
}

[[nodiscard]] bool valid_control(LadderCutoffControl value) noexcept {
    return value == LadderCutoffControl::Static ||
           value == LadderCutoffControl::Lfo ||
           value == LadderCutoffControl::Touch;
}

[[nodiscard]] bool valid_waveform(LadderLfoWaveform value) noexcept {
    return value == LadderLfoWaveform::Sine ||
           value == LadderLfoWaveform::Triangle ||
           value == LadderLfoWaveform::Square;
}

[[nodiscard]] float sweep_curve(float input, float shape) noexcept {
    const float x = std::clamp(input, 0.0F, 1.0F);
    const float bend = (std::clamp(shape, 0.0F, 10.0F) - 5.0F) * 0.18F;
    return std::clamp(x + bend * x * (1.0F - x) * (2.0F * x - 1.0F),
                      0.0F, 1.0F);
}

} // namespace

LadderFilter::LadderFilter(float sample_rate,
                           LadderFilterParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

float LadderFilter::bounded(float value, float low, float high,
                            float fallback) noexcept {
    if (!std::isfinite(value)) {
        return fallback;
    }
    return std::clamp(value, low, high);
}

void LadderFilter::configure(float sample_rate,
                             LadderFilterParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate)
        ? std::clamp(sample_rate, kMinimumSampleRate, kMaximumSampleRate)
        : 48000.0F;

    if (!valid_mode(parameters.mode)) {
        parameters.mode = LadderFilterMode::LowPass;
    }
    if (!valid_order(parameters.order)) {
        parameters.order = LadderFilterOrder::FourPole;
    }
    if (!valid_control(parameters.cutoff_control)) {
        parameters.cutoff_control = LadderCutoffControl::Static;
    }
    if (!valid_waveform(parameters.lfo_waveform)) {
        parameters.lfo_waveform = LadderLfoWaveform::Sine;
    }

    const float maximum_cutoff = std::min(18000.0F, sample_rate_ * 0.2F);
    parameters.cutoff_hz = bounded(parameters.cutoff_hz, 20.0F,
                                   maximum_cutoff, 1000.0F);
    const float minimum_sweep = std::min(100.0F, maximum_cutoff);
    const float maximum_sweep = std::max(minimum_sweep,
        std::min(10000.0F, maximum_cutoff));
    parameters.start_frequency_hz = bounded(parameters.start_frequency_hz,
        minimum_sweep, maximum_sweep, 220.0F);
    parameters.stop_frequency_hz = bounded(parameters.stop_frequency_hz,
        minimum_sweep, maximum_sweep, 2400.0F);
    parameters.resonance = bounded(parameters.resonance, 0.0F, 0.96F, 0.20F);
    parameters.drive_db = bounded(parameters.drive_db, -12.0F, 24.0F, 0.0F);
    parameters.bass_compensation = bounded(parameters.bass_compensation,
        0.0F, 1.0F, 0.0F);
    parameters.mix = bounded(parameters.mix, 0.0F, 1.0F, 1.0F);
    parameters.lfo_rate_hz = bounded(parameters.lfo_rate_hz, 0.01F, 20.0F,
                                     0.5F);
    parameters.lfo_phase = bounded(parameters.lfo_phase, 0.0F, 1.0F, 0.0F);
    parameters.lfo_duty_percent = bounded(parameters.lfo_duty_percent,
                                           1.0F, 99.0F, 50.0F);
    parameters.touch_sensitivity = bounded(parameters.touch_sensitivity,
                                            0.0F, 1.0F, 0.50F);
    parameters.touch_attack_ms = bounded(parameters.touch_attack_ms,
                                          0.1F, 200.0F, 5.0F);
    parameters.touch_release_ms = bounded(parameters.touch_release_ms,
                                           1.0F, 1000.0F, 80.0F);
    parameters.touch_emphasis = bounded(parameters.touch_emphasis,
                                         0.0F, 1.0F, 0.20F);
    parameters.sweep_shape = bounded(parameters.sweep_shape, 0.0F, 10.0F,
                                     5.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms, 0.0F, 100.0F,
                                      10.0F);
    parameters_ = parameters;

    target_cutoff_hz_ = parameters_.cutoff_hz;
    target_resonance_ = parameters_.resonance;
    target_drive_linear_ = std::pow(10.0F, parameters_.drive_db / 20.0F);
    target_bass_compensation_ = parameters_.bass_compensation;
    target_mix_ = parameters_.mix;

    const float smoothing_ms = parameters_.smoothing_ms;
    smoothing_alpha_ = smoothing_ms <= 0.0F
        ? 1.0F
        : 1.0F - time_coefficient(smoothing_ms, sample_rate_);
    touch_attack_coefficient_ = time_coefficient(parameters_.touch_attack_ms,
                                                  sample_rate_);
    touch_release_coefficient_ = time_coefficient(parameters_.touch_release_ms,
                                                   sample_rate_);
    lfo_phase_increment_ = parameters_.lfo_rate_hz / sample_rate_;
    bass_filter_coefficient_ = one_pole_coefficient(
        std::min(160.0F, sample_rate_ * 0.2F), sample_rate_);

    if (!initialized_) {
        current_cutoff_hz_ = target_cutoff_hz_;
        current_resonance_ = target_resonance_;
        current_drive_linear_ = target_drive_linear_;
        current_bass_compensation_ = target_bass_compensation_;
        current_mix_ = target_mix_;
        lfo_phase_ = parameters_.lfo_phase;
        initialized_ = true;
    }
}

void LadderFilter::reset() noexcept {
    for (auto& channel_state : pole_state_) {
        channel_state.fill(0.0F);
    }
    bass_state_.fill(0.0F);
    previous_input_.fill(0.0F);
    touch_envelope_ = 0.0F;
    current_cutoff_hz_ = target_cutoff_hz_;
    current_resonance_ = target_resonance_;
    current_drive_linear_ = target_drive_linear_;
    current_bass_compensation_ = target_bass_compensation_;
    current_mix_ = target_mix_;
    reset_modulation_phase();
}

void LadderFilter::reset_modulation_phase() noexcept {
    lfo_phase_ = parameters_.lfo_phase;
}

float LadderFilter::next_lfo_value() noexcept {
    float value = 0.0F;
    switch (parameters_.lfo_waveform) {
    case LadderLfoWaveform::Sine:
        value = 0.5F + 0.5F * std::sin(kTwoPi * lfo_phase_);
        break;
    case LadderLfoWaveform::Triangle:
        value = lfo_phase_ < 0.5F
            ? lfo_phase_ * 2.0F
            : 2.0F - lfo_phase_ * 2.0F;
        break;
    case LadderLfoWaveform::Square:
        value = lfo_phase_ < parameters_.lfo_duty_percent * 0.01F
            ? 0.0F
            : 1.0F;
        break;
    }
    lfo_phase_ += lfo_phase_increment_;
    if (lfo_phase_ >= 1.0F) {
        lfo_phase_ -= 1.0F;
    }
    return value;
}

float LadderFilter::cutoff_target(float touch_envelope) noexcept {
    if (parameters_.cutoff_control == LadderCutoffControl::Static) {
        return parameters_.cutoff_hz;
    }

    float position = 0.0F;
    if (parameters_.cutoff_control == LadderCutoffControl::Lfo) {
        position = next_lfo_value();
    } else {
        // The project sensitivity is a normalized gain into a bounded follower.
        position = std::clamp(touch_envelope *
            (1.0F + 9.0F * parameters_.touch_sensitivity), 0.0F, 1.0F);
    }
    position = sweep_curve(position, parameters_.sweep_shape);
    return parameters_.start_frequency_hz + position *
        (parameters_.stop_frequency_hz - parameters_.start_frequency_hz);
}

float LadderFilter::filter_coefficient(float cutoff_hz) const noexcept {
    return one_pole_coefficient(cutoff_hz, sample_rate_);
}

void LadderFilter::process(std::span<float> interleaved,
                           std::uint16_t channels) noexcept {
    if (channels == 0 || channels > 2) {
        return;
    }

    const std::size_t frames = frame_count(interleaved, channels);
    const std::size_t poles = parameters_.order == LadderFilterOrder::FourPole
        ? 4U
        : 2U;
    const float resonance_scale = poles == 4U ? 3.80F : 1.85F;

    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (parameters_.cutoff_control == LadderCutoffControl::Touch) {
            float detector_level = 0.0F;
            for (std::uint16_t channel = 0; channel < channels; ++channel) {
                const std::size_t index = frame * channels + channel;
                const float input = interleaved[index];
                if (!std::isfinite(input)) {
                    continue;
                }
                const float bounded_input = std::clamp(input, -kAudioInputLimit,
                                                       kAudioInputLimit);
                const float low_frequency = std::abs(bounded_input);
                const float transient = 0.5F * std::abs(
                    bounded_input - previous_input_[channel]);
                const float emphasized = low_frequency + parameters_.touch_emphasis *
                    (transient - low_frequency);
                detector_level = std::max(detector_level, emphasized);
                previous_input_[channel] = bounded_input;
            }

            const float detector_coefficient = detector_level > touch_envelope_
                ? touch_attack_coefficient_
                : touch_release_coefficient_;
            touch_envelope_ = detector_coefficient * touch_envelope_ +
                (1.0F - detector_coefficient) * detector_level;
        }

        const float cutoff = cutoff_target(touch_envelope_);
        current_cutoff_hz_ += smoothing_alpha_ *
            (cutoff - current_cutoff_hz_);
        current_resonance_ += smoothing_alpha_ *
            (target_resonance_ - current_resonance_);
        current_drive_linear_ += smoothing_alpha_ *
            (target_drive_linear_ - current_drive_linear_);
        current_bass_compensation_ += smoothing_alpha_ *
            (target_bass_compensation_ - current_bass_compensation_);
        current_mix_ += smoothing_alpha_ * (target_mix_ - current_mix_);

        const float coefficient = filter_coefficient(current_cutoff_hz_);
        const float feedback = current_resonance_ * resonance_scale;

        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const std::size_t index = frame * channels + channel;
            const float original_input = interleaved[index];
            if (!std::isfinite(original_input)) {
                pole_state_[channel].fill(0.0F);
                bass_state_[channel] = 0.0F;
                previous_input_[channel] = 0.0F;
                interleaved[index] = 0.0F;
                continue;
            }

            const float input = std::clamp(original_input, -kAudioInputLimit,
                                           kAudioInputLimit);
            if (parameters_.cutoff_control != LadderCutoffControl::Touch) {
                previous_input_[channel] = input;
            }
            float driven = fast_saturate(input * current_drive_linear_ -
                feedback * pole_state_[channel][poles - 1U]);
            for (std::size_t pole = 0; pole < poles; ++pole) {
                const float state = pole_state_[channel][pole];
                const float output = state + coefficient * (driven - state);
                const float bounded_output = std::clamp(output,
                    -kStateLimit, kStateLimit);
                pole_state_[channel][pole] = bounded_output;
                driven = bounded_output;
            }

            float wet = pole_state_[channel][poles - 1U];
            if (parameters_.mode == LadderFilterMode::BandPass) {
                wet = 2.0F * (pole_state_[channel][poles - 2U] - wet);
            } else if (current_bass_compensation_ > 0.0F) {
                bass_state_[channel] += bass_filter_coefficient_ *
                    (input - bass_state_[channel]);
                wet += 0.5F * current_bass_compensation_ *
                    current_resonance_ * bass_state_[channel];
            }
            wet = std::clamp(wet, -kAudioInputLimit, kAudioInputLimit);
            const float output = input + current_mix_ * (wet - input);
            interleaved[index] = std::isfinite(output)
                ? std::clamp(output, -kAudioInputLimit, kAudioInputLimit)
                : 0.0F;
        }
    }
}

} // namespace tabletfx
