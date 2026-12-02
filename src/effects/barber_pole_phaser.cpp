#include "tabletfx/effects/barber_pole_phaser.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx {

BarberPolePhaser::BarberPolePhaser(float sample_rate, std::uint16_t channels,
                                   BarberPolePhaserParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0 || channels_ > 2) {
        throw std::invalid_argument(
            "Barber Pole Phaser requires 8–384 kHz and mono or stereo channels");
    }
    set_parameters(parameters);
    reset();
}

void BarberPolePhaser::set_parameters(
    BarberPolePhaserParameters parameters) noexcept {
    parameters.rate_hz = bounded(parameters.rate_hz, 0.25F,
                                 kMinimumRateHz, kMaximumRateHz);
    parameters.tempo_bpm = bounded(parameters.tempo_bpm, 120.0F,
                                   kMinimumTempoBpm, kMaximumTempoBpm);
    if (!valid_tap_division(parameters.tap_division)) {
        parameters.tap_division = DelayDivision::quarter;
    }
    parameters.depth = bounded(parameters.depth, 0.65F, 0.0F, 1.0F);
    parameters.feedback = bounded(parameters.feedback, 0.2F,
                                  0.0F, kMaximumFeedback);
    parameters.manual = bounded(parameters.manual, 0.5F, 0.0F, 1.0F);
    parameters.filter_q = bounded(parameters.filter_q, 0.707F,
                                  kMinimumFilterQ, kMaximumFilterQ);
    switch (parameters.sweep_direction) {
    case BarberPoleSweepDirection::Up:
    case BarberPoleSweepDirection::Down:
        break;
    default:
        parameters.sweep_direction = BarberPoleSweepDirection::Up;
        break;
    }
    parameters_ = parameters;
    update_phase_increment();
    calculate_targets();
    control_frames_remaining_ = 0;
}

float BarberPolePhaser::effective_rate_hz() const noexcept {
    if (!parameters_.tempo_sync) {
        return parameters_.rate_hz;
    }
    const float rate_hz = (parameters_.tempo_bpm / 60.0F) /
                          beats_for_tap_division(parameters_.tap_division);
    return bounded(rate_hz, parameters_.rate_hz,
                   kMinimumRateHz, kMaximumSynchronizedRateHz);
}

void BarberPolePhaser::process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (control_frames_remaining_ == 0) {
            calculate_targets();
            begin_control_interval();
        }
        advance_coefficients();

        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float dry = std::isfinite(interleaved[index])
                                  ? interleaved[index]
                                  : 0.0F;
            const float input = dry + previous_wet_[channel] * parameters_.feedback;
            float wet = 0.0F;

            for (std::size_t branch = 0; branch < kBranchCount; ++branch) {
                AllPassState& state = state_[channel][branch];
                const AllPassCoefficients& coefficients = current_coefficients_[branch];
                float output = coefficients.a2 * input + coefficients.a1 *
                                   state.previous_input_1 +
                               state.previous_input_2 - coefficients.a1 *
                                   state.previous_output_1 - coefficients.a2 *
                                   state.previous_output_2;
                if (!std::isfinite(output)) {
                    state = {};
                    output = 0.0F;
                } else {
                    state.previous_input_2 = state.previous_input_1;
                    state.previous_input_1 = input;
                    state.previous_output_2 = state.previous_output_1;
                    state.previous_output_1 = output;
                }

                // Each branch fades at its frequency-wrap point. The four
                // staggered weights are normalized when targets are prepared.
                const float notch = 0.5F * (input + output);
                wet += current_weights_[branch] * notch;
            }

            previous_wet_[channel] = std::isfinite(wet) ? wet : 0.0F;
            const float output = dry + parameters_.depth * (wet - dry);
            interleaved[index] = std::isfinite(output) ? output : 0.0F;
        }

        advance_phase();
        --control_frames_remaining_;
    }
}

void BarberPolePhaser::reset_modulation_phase() noexcept {
    phase_ = 0.0F;
    calculate_targets();
    set_current_to_targets();
    control_frames_remaining_ = 0;
}

void BarberPolePhaser::reset() noexcept {
    state_ = {};
    previous_wet_ = {};
    phase_ = 0.0F;
    calculate_targets();
    set_current_to_targets();
    control_frames_remaining_ = 0;
}

float BarberPolePhaser::bounded(float value, float fallback,
                                float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

bool BarberPolePhaser::valid_tap_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole:
    case DelayDivision::dotted_half:
    case DelayDivision::half:
    case DelayDivision::dotted_quarter:
    case DelayDivision::quarter:
    case DelayDivision::quarter_triplet:
    case DelayDivision::dotted_eighth:
    case DelayDivision::eighth:
    case DelayDivision::eighth_triplet:
    case DelayDivision::dotted_sixteenth:
    case DelayDivision::sixteenth:
    case DelayDivision::sixteenth_triplet:
    case DelayDivision::thirty_second:
    case DelayDivision::sixty_fourth:
        return true;
    default:
        return false;
    }
}

float BarberPolePhaser::beats_for_tap_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole: return 4.0F;
    case DelayDivision::dotted_half: return 3.0F;
    case DelayDivision::half: return 2.0F;
    case DelayDivision::dotted_quarter: return 1.5F;
    case DelayDivision::quarter: return 1.0F;
    case DelayDivision::quarter_triplet: return 2.0F / 3.0F;
    case DelayDivision::dotted_eighth: return 0.75F;
    case DelayDivision::eighth: return 0.5F;
    case DelayDivision::eighth_triplet: return 1.0F / 3.0F;
    case DelayDivision::dotted_sixteenth: return 0.375F;
    case DelayDivision::sixteenth: return 0.25F;
    case DelayDivision::sixteenth_triplet: return 1.0F / 6.0F;
    case DelayDivision::thirty_second: return 0.125F;
    case DelayDivision::sixty_fourth: return 0.0625F;
    default: return 1.0F;
    }
}

void BarberPolePhaser::update_phase_increment() noexcept {
    const float rate = effective_rate_hz();
    const float direction = parameters_.sweep_direction == BarberPoleSweepDirection::Up
                                ? 1.0F
                                : -1.0F;
    phase_increment_ = direction * rate / sample_rate_;
}

void BarberPolePhaser::calculate_targets() noexcept {
    const float upper_frequency = std::min(kMaximumSweepHz, sample_rate_ * 0.4F);
    const float octave_span = std::log2(upper_frequency / kMinimumSweepHz) *
                              (0.25F + 0.75F * parameters_.depth);
    float weight_sum = 0.0F;

    for (std::size_t branch = 0; branch < kBranchCount; ++branch) {
        float position = parameters_.manual + phase_ +
                         static_cast<float>(branch) / static_cast<float>(kBranchCount);
        position -= std::floor(position);
        const float center_frequency = kMinimumSweepHz *
                                       std::exp2(position * octave_span);
        const float omega = kTwoPi * center_frequency / sample_rate_;
        const float alpha = std::sin(omega) / (2.0F * parameters_.filter_q);
        const float denominator = 1.0F + alpha;
        const float a1 = -2.0F * std::cos(omega) / denominator;
        const float a2 = (1.0F - alpha) / denominator;
        target_coefficients_[branch] = {a1, a2};

        const float window = std::sin(kPi * position);
        target_weights_[branch] = window * window;
        weight_sum += target_weights_[branch];
    }

    const float inverse_weight_sum = weight_sum > 1.0e-8F ? 1.0F / weight_sum : 0.25F;
    for (std::size_t branch = 0; branch < kBranchCount; ++branch) {
        target_weights_[branch] *= inverse_weight_sum;
    }
}

void BarberPolePhaser::begin_control_interval() noexcept {
    constexpr float interval = static_cast<float>(kControlIntervalFrames);
    for (std::size_t branch = 0; branch < kBranchCount; ++branch) {
        coefficient_steps_[branch].a1 =
            (target_coefficients_[branch].a1 - current_coefficients_[branch].a1) /
            interval;
        coefficient_steps_[branch].a2 =
            (target_coefficients_[branch].a2 - current_coefficients_[branch].a2) /
            interval;
        weight_steps_[branch] =
            (target_weights_[branch] - current_weights_[branch]) / interval;
    }
    control_frames_remaining_ = kControlIntervalFrames;
}

void BarberPolePhaser::advance_coefficients() noexcept {
    const bool final_frame = control_frames_remaining_ == 1;
    for (std::size_t branch = 0; branch < kBranchCount; ++branch) {
        if (final_frame) {
            current_coefficients_[branch] = target_coefficients_[branch];
            current_weights_[branch] = target_weights_[branch];
        } else {
            current_coefficients_[branch].a1 += coefficient_steps_[branch].a1;
            current_coefficients_[branch].a2 += coefficient_steps_[branch].a2;
            current_weights_[branch] += weight_steps_[branch];
        }
    }
}

void BarberPolePhaser::advance_phase() noexcept {
    phase_ += phase_increment_;
    if (phase_ >= 1.0F) {
        phase_ -= 1.0F;
    } else if (phase_ < 0.0F) {
        phase_ += 1.0F;
    }
}

void BarberPolePhaser::set_current_to_targets() noexcept {
    current_coefficients_ = target_coefficients_;
    current_weights_ = target_weights_;
    coefficient_steps_ = {};
    weight_steps_ = {};
}

} // namespace tabletfx
