#include "tabletfx/effects/shimmer_verb.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kTwoPi = 6.2831853071795864769F;
constexpr float kControlRampSeconds = 0.020F;
constexpr float kMixRampSeconds = 0.010F;
constexpr float kShifterMinimumDelayFrames = 32.0F;
constexpr float kForwardShifterSpanFrames = 1024.0F;
constexpr float kReverseShifterSpanFrames = 3072.0F;
constexpr float kMaximumFeedbackMagnitude = 4.0F;
constexpr std::array<float, 4> kBaseLineMilliseconds{11.0F, 13.0F, 17.0F,
                                                      19.0F};

ShimmerVerbDirection sanitize_direction(ShimmerVerbDirection direction) noexcept {
    switch (direction) {
    case ShimmerVerbDirection::Forward:
    case ShimmerVerbDirection::Reverse:
        return direction;
    }
    return ShimmerVerbDirection::Forward;
}

ShimmerVerbPitchShift sanitize_pitch_shift(
    ShimmerVerbPitchShift pitch_shift) noexcept {
    switch (pitch_shift) {
    case ShimmerVerbPitchShift::OctaveUp:
    case ShimmerVerbPitchShift::OctaveDown:
        return pitch_shift;
    }
    return ShimmerVerbPitchShift::OctaveUp;
}

} // namespace

ShimmerVerb::ShimmerVerb(float sample_rate,
                         ShimmerVerbParameters parameters) noexcept {
    if (std::isfinite(sample_rate) && sample_rate >= kMinimumSampleRate &&
        sample_rate <= kMaximumSampleRate) {
        sample_rate_ = sample_rate;
    }
    configure(parameters);
    reset();
}

float ShimmerVerb::bounded(float value, float fallback, float minimum,
                           float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                : fallback;
}

void ShimmerVerb::configure(ShimmerVerbParameters parameters) noexcept {
    const ShimmerVerbParameters previous = parameters_;
    parameters.size = bounded(parameters.size, previous.size, 0.5F, 2.0F);
    parameters.decay_time_seconds = bounded(
        parameters.decay_time_seconds, previous.decay_time_seconds, 0.2F,
        12.0F);
    parameters.shimmer_intensity = bounded(parameters.shimmer_intensity,
                                           previous.shimmer_intensity, 0.0F,
                                           10.0F);
    parameters.direction = sanitize_direction(parameters.direction);
    parameters.mix = bounded(parameters.mix, previous.mix, 0.0F, 1.0F);
    parameters.pitch_shift = sanitize_pitch_shift(parameters.pitch_shift);
    parameters_ = parameters;

    const float maximum_delay =
        static_cast<float>(kLineBufferFrames - 2U);
    float average_delay_frames = 0.0F;
    for (std::size_t line = 0; line < kLineCount; ++line) {
        const float requested_delay = sample_rate_ *
            (kBaseLineMilliseconds[line] / 1000.0F) * parameters_.size;
        target_line_delay_frames_[line] =
            std::clamp(requested_delay, 16.0F, maximum_delay);
        average_delay_frames += target_line_delay_frames_[line];
    }
    average_delay_frames /= static_cast<float>(kLineCount);

    const float average_delay_seconds = average_delay_frames / sample_rate_;
    target_feedback_gain_ = std::clamp(
        std::pow(0.001F, average_delay_seconds /
                              parameters_.decay_time_seconds),
        0.0F, 0.9995F);
    const float lowpass_coefficient = 1.0F - std::exp(
        -kTwoPi * 7200.0F / sample_rate_);
    damping_alpha_ = std::clamp(lowpass_coefficient, 0.0F, 1.0F);

    target_mix_ = parameters_.mix;
    target_intensity_ = parameters_.shimmer_intensity;
    target_direction_mix_ =
        parameters_.direction == ShimmerVerbDirection::Reverse ? 1.0F : 0.0F;
    target_pitch_shift_mix_ =
        parameters_.pitch_shift == ShimmerVerbPitchShift::OctaveDown ? 1.0F
                                                                      : 0.0F;

    if (!configured_) {
        line_delay_frames_ = target_line_delay_frames_;
        feedback_gain_ = target_feedback_gain_;
        mix_ = target_mix_;
        intensity_ = target_intensity_;
        direction_mix_ = target_direction_mix_;
        pitch_shift_mix_ = target_pitch_shift_mix_;
        line_delay_step_.fill(0.0F);
        feedback_gain_step_ = 0.0F;
        mix_step_ = 0.0F;
        intensity_step_ = 0.0F;
        direction_mix_step_ = 0.0F;
        pitch_shift_mix_step_ = 0.0F;
        ramp_remaining_ = 0U;
        mix_ramp_remaining_ = 0U;
        configured_ = true;
        return;
    }

    ramp_remaining_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::lround(
                sample_rate_ * kControlRampSeconds)));
    for (std::size_t line = 0; line < kLineCount; ++line) {
        line_delay_step_[line] =
            (target_line_delay_frames_[line] - line_delay_frames_[line]) /
            static_cast<float>(ramp_remaining_);
    }
    feedback_gain_step_ =
        (target_feedback_gain_ - feedback_gain_) /
        static_cast<float>(ramp_remaining_);
    intensity_step_ =
        (target_intensity_ - intensity_) /
        static_cast<float>(ramp_remaining_);
    direction_mix_step_ =
        (target_direction_mix_ - direction_mix_) /
        static_cast<float>(ramp_remaining_);
    pitch_shift_mix_step_ =
        (target_pitch_shift_mix_ - pitch_shift_mix_) /
        static_cast<float>(ramp_remaining_);

    mix_ramp_remaining_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::lround(sample_rate_ * kMixRampSeconds)));
    mix_step_ = (target_mix_ - mix_) /
                static_cast<float>(mix_ramp_remaining_);
}

void ShimmerVerb::advance_controls() noexcept {
    if (ramp_remaining_ > 0U) {
        for (std::size_t line = 0; line < kLineCount; ++line) {
            line_delay_frames_[line] += line_delay_step_[line];
        }
        feedback_gain_ += feedback_gain_step_;
        intensity_ += intensity_step_;
        direction_mix_ += direction_mix_step_;
        pitch_shift_mix_ += pitch_shift_mix_step_;
        --ramp_remaining_;
        if (ramp_remaining_ == 0U) {
            line_delay_frames_ = target_line_delay_frames_;
            feedback_gain_ = target_feedback_gain_;
            intensity_ = target_intensity_;
            direction_mix_ = target_direction_mix_;
            pitch_shift_mix_ = target_pitch_shift_mix_;
        }
    }
    if (mix_ramp_remaining_ > 0U) {
        mix_ += mix_step_;
        --mix_ramp_remaining_;
        if (mix_ramp_remaining_ == 0U) {
            mix_ = target_mix_;
        }
    }
}

float ShimmerVerb::read_line(std::size_t channel,
                             std::size_t line) const noexcept {
    const float delay = std::clamp(
        line_delay_frames_[line], 1.0F,
        static_cast<float>(kLineBufferFrames - 2U));
    const auto whole_delay = static_cast<std::size_t>(delay);
    const float fraction = delay - static_cast<float>(whole_delay);
    const std::size_t nearer_frame =
        (line_write_frame_ + kLineBufferFrames - whole_delay) %
        kLineBufferFrames;
    const std::size_t farther_frame =
        (nearer_frame + kLineBufferFrames - 1U) % kLineBufferFrames;
    const float nearer = line_buffer_[channel][line][nearer_frame];
    const float farther = line_buffer_[channel][line][farther_frame];
    return nearer + fraction * (farther - nearer);
}

float ShimmerVerb::read_shifter(std::size_t channel,
                                float delay_frames) const noexcept {
    const float delay = std::clamp(
        delay_frames, kShifterMinimumDelayFrames,
        static_cast<float>(kShifterBufferFrames - 2U));
    const auto whole_delay = static_cast<std::size_t>(delay);
    const float fraction = delay - static_cast<float>(whole_delay);
    const std::size_t nearer_frame =
        (shifter_write_frame_ + kShifterBufferFrames - whole_delay) %
        kShifterBufferFrames;
    const std::size_t farther_frame =
        (nearer_frame + kShifterBufferFrames - 1U) % kShifterBufferFrames;
    const float nearer = shifter_buffer_[channel][nearer_frame];
    const float farther = shifter_buffer_[channel][farther_frame];
    return nearer + fraction * (farther - nearer);
}

float ShimmerVerb::read_pitch_shift(std::size_t channel, bool reverse,
                                    bool octave_down,
                                    float phase) const noexcept {
    const float other_phase = phase < 0.5F ? phase + 0.5F : phase - 0.5F;
    const float delay_span = octave_down
        ? (reverse ? 0.5F * kReverseShifterSpanFrames
                   : 0.5F * kForwardShifterSpanFrames)
        : (reverse ? kReverseShifterSpanFrames
                   : kForwardShifterSpanFrames);
    const auto read_at_phase = [&](float read_phase) noexcept {
        const bool increasing_delay = reverse || octave_down;
        const float delay = increasing_delay
            ? kShifterMinimumDelayFrames + read_phase * delay_span
            : kShifterMinimumDelayFrames + (1.0F - read_phase) * delay_span;
        return read_shifter(channel, delay);
    };
    const float first_weight = 4.0F * phase * (1.0F - phase);
    const float first = read_at_phase(phase);
    const float second = read_at_phase(other_phase);
    return first * first_weight + second * (1.0F - first_weight);
}

float ShimmerVerb::safe_sample(float sample) const noexcept {
    if (!std::isfinite(sample)) {
        return 0.0F;
    }
    return std::clamp(sample, -kMaximumFeedbackMagnitude,
                      kMaximumFeedbackMagnitude);
}

void ShimmerVerb::process(std::span<float> interleaved,
                          std::uint16_t channels) noexcept {
    cleared_while_bypassed_ = false;
    process_impl(interleaved, channels, false);
}

void ShimmerVerb::process_bypassed(std::span<float> interleaved,
                                   std::uint16_t channels) noexcept {
    if (!parameters_.spillover) {
        if (!cleared_while_bypassed_) reset();
        return;
    }
    cleared_while_bypassed_ = false;
    process_impl(interleaved, channels, true);
}

void ShimmerVerb::process_impl(std::span<float> interleaved,
                               std::uint16_t channels,
                               bool bypassed) noexcept {
    if (channels == 0U || channels > 2U) {
        return;
    }
    const std::size_t frames = frame_count(interleaved, channels);
    if (frames == 0U) {
        return;
    }

    constexpr float kInputInjection = 0.25F;
    constexpr float kShimmerFeedbackMaximum = 0.20F;
    constexpr float kShimmerOutputMaximum = 0.35F;
    const float phase_increment = 1.0F / kForwardShifterSpanFrames;

    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_controls();
        const std::size_t offset = frame * channels;
        const float raw_dry_left = std::isfinite(interleaved[offset])
            ? interleaved[offset]
            : 0.0F;
        const float dry_left = safe_sample(raw_dry_left);
        const float raw_dry_right = channels == 2U
            ? (std::isfinite(interleaved[offset + 1U])
                   ? interleaved[offset + 1U]
                   : 0.0F)
            : raw_dry_left;
        const float dry_right = channels == 2U
            ? safe_sample(raw_dry_right)
            : dry_left;
        const float effect_left = bypassed ? 0.0F : dry_left;
        const float effect_right = bypassed ? 0.0F : dry_right;
        const std::array<float, 2> effect_input{
            channels == 2U ? effect_left * 0.75F + effect_right * 0.25F
                           : effect_left,
            channels == 2U ? effect_right * 0.75F + effect_left * 0.25F
                           : 0.0F};

        std::array<float, 2> wet_output{};
        for (std::size_t channel = 0; channel < channels; ++channel) {
            std::array<float, kLineCount> taps{};
            for (std::size_t line = 0; line < kLineCount; ++line) {
                const float raw = read_line(channel, line);
                damping_state_[channel][line] +=
                    damping_alpha_ * (raw - damping_state_[channel][line]);
                taps[line] = safe_sample(damping_state_[channel][line]);
            }

            std::array<float, kLineCount> matrix{
                (taps[0] + taps[1] + taps[2] + taps[3]) * 0.5F,
                (taps[0] - taps[1] + taps[2] - taps[3]) * 0.5F,
                (taps[0] + taps[1] - taps[2] - taps[3]) * 0.5F,
                (taps[0] - taps[1] - taps[2] + taps[3]) * 0.5F};

            float wet = (taps[0] + taps[1] + taps[2] + taps[3]) * 0.5F;
            if (channel == 1U) {
                wet = (taps[0] - taps[1] + taps[2] - taps[3]) * 0.5F;
            }
            wet = safe_sample(wet);
            shifter_buffer_[channel][shifter_write_frame_] = wet;

            const auto read_direction = [&](bool reverse) noexcept {
                const float phase = reverse ? reverse_phase_ : forward_phase_;
                if (pitch_shift_mix_ <= 0.0F) {
                    return read_pitch_shift(channel, reverse, false, phase);
                }
                if (pitch_shift_mix_ >= 1.0F) {
                    return read_pitch_shift(channel, reverse, true, phase);
                }
                const float octave_up =
                    read_pitch_shift(channel, reverse, false, phase);
                const float octave_down =
                    read_pitch_shift(channel, reverse, true, phase);
                return octave_up * (1.0F - pitch_shift_mix_) +
                       octave_down * pitch_shift_mix_;
            };
            const float shifted_forward = read_direction(false);
            const float shifted_reverse = read_direction(true);
            const float shifted = safe_sample(
                shifted_forward * (1.0F - direction_mix_) +
                shifted_reverse * direction_mix_);
            const float shimmer_amount = std::clamp(
                intensity_ / 10.0F, 0.0F, 1.0F);
            const float shimmer_feedback =
                kShimmerFeedbackMaximum * shimmer_amount;
            const float base_feedback = 1.0F - shimmer_feedback;
            for (std::size_t line = 0; line < kLineCount; ++line) {
                const float pitch_return = 0.5F * shifted;
                const float feedback = feedback_gain_ *
                    (base_feedback * matrix[line] +
                     shimmer_feedback * pitch_return);
                const float input = effect_input[channel] * kInputInjection;
                line_buffer_[channel][line][line_write_frame_] =
                    safe_sample(input + feedback);
            }
            wet_output[channel] = safe_sample(
                wet + shifted * (kShimmerOutputMaximum * shimmer_amount));
        }

        const float incremented_forward = forward_phase_ + phase_increment;
        const float incremented_reverse = reverse_phase_ + phase_increment;
        forward_phase_ = incremented_forward >= 1.0F
            ? incremented_forward - 1.0F
            : incremented_forward;
        reverse_phase_ = incremented_reverse >= 1.0F
            ? incremented_reverse - 1.0F
            : incremented_reverse;
        line_write_frame_ = (line_write_frame_ + 1U) % kLineBufferFrames;
        shifter_write_frame_ =
            (shifter_write_frame_ + 1U) % kShifterBufferFrames;

        if (bypassed) {
            interleaved[offset] = safe_sample(
                dry_left + wet_output[0] * mix_);
            if (channels == 2U) {
                interleaved[offset + 1U] = safe_sample(
                    dry_right + wet_output[1] * mix_);
            }
        } else if (mix_ <= 0.0F) {
            // Preserve the dry signal exactly while the internal tail continues.
            interleaved[offset] = raw_dry_left;
            if (channels == 2U) {
                interleaved[offset + 1U] = raw_dry_right;
            }
        } else {
            interleaved[offset] = safe_sample(
                dry_left * (1.0F - mix_) + wet_output[0] * mix_);
            if (channels == 2U) {
                interleaved[offset + 1U] = safe_sample(
                    dry_right * (1.0F - mix_) + wet_output[1] * mix_);
            }
        }
    }
}

void ShimmerVerb::reset() noexcept {
    for (auto& channel : line_buffer_) {
        for (auto& line : channel) {
            line.fill(0.0F);
        }
    }
    for (auto& channel : damping_state_) {
        channel.fill(0.0F);
    }
    for (auto& channel : shifter_buffer_) {
        channel.fill(0.0F);
    }
    line_write_frame_ = 0U;
    shifter_write_frame_ = 0U;
    forward_phase_ = 0.0F;
    reverse_phase_ = 0.0F;
    line_delay_frames_ = target_line_delay_frames_;
    feedback_gain_ = target_feedback_gain_;
    mix_ = target_mix_;
    intensity_ = target_intensity_;
    direction_mix_ = target_direction_mix_;
    pitch_shift_mix_ = target_pitch_shift_mix_;
    line_delay_step_.fill(0.0F);
    feedback_gain_step_ = 0.0F;
    mix_step_ = 0.0F;
    intensity_step_ = 0.0F;
    direction_mix_step_ = 0.0F;
    pitch_shift_mix_step_ = 0.0F;
    ramp_remaining_ = 0U;
    mix_ramp_remaining_ = 0U;
    cleared_while_bypassed_ = true;
}

} // namespace tabletfx
