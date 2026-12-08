#include "tabletfx/effects/plex_verb.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx {
namespace {

// Project-authored four-line-per-channel feedback delay network. The line
// times, stereo offset, feedback matrix, damping, input/output gains, and
// size-to-delay mapping are original project choices; the Fractal guide does
// not publish Plex Verb topology or corresponding values.
constexpr std::array<float, 4U> kBaseDelayMs{19.3F, 23.9F, 29.7F, 37.1F};
constexpr float kSizeMinimumScale = 0.65F;
constexpr float kSizeMaximumScale = 1.65F;
constexpr float kStereoOffsetMs = 0.73F;
constexpr float kMaximumDelayMs =
    kBaseDelayMs.back() * kSizeMaximumScale + kStereoOffsetMs + 1.0F;
constexpr float kDampingFrequencyHz = 7000.0F;
constexpr float kParameterSmoothingMs = 20.0F;
constexpr float kMaximumInternalSample = 64.0F;
constexpr float kMaximumFeedback = 0.9995F;

std::size_t wrap_subtract(std::size_t index, std::size_t amount,
                          std::size_t capacity) noexcept {
    amount %= capacity;
    return index >= amount ? index - amount : capacity - (amount - index);
}

} // namespace

PlexVerb::PlexVerb(float sample_rate, std::uint16_t channels,
                   PlexVerbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 384000.0F) {
        throw std::invalid_argument(
            "Plex Verb sample rate must be between 8 kHz and 384 kHz");
    }
    if (channels_ != 1U && channels_ != 2U) {
        throw std::invalid_argument("Plex Verb supports mono or stereo only");
    }

    const double maximum_frames =
        std::ceil(static_cast<double>(sample_rate_) *
                  static_cast<double>(kMaximumDelayMs) / 1000.0);
    ring_capacity_ = static_cast<std::size_t>(maximum_frames) + 2U;
    storage_.assign(kLineCount * static_cast<std::size_t>(channels_) *
                        ring_capacity_,
                    0.0F);

    const float damping_hz =
        std::min(kDampingFrequencyHz, sample_rate_ * 0.4F);
    damping_alpha_ =
        1.0F - std::exp(-6.28318530718F * damping_hz / sample_rate_);

    configure(parameters);
    mix_ = parameters_.mix;
    for (std::size_t index = 0U; index < kMaximumSlots; ++index) {
        delay_samples_[index] = delay_target_samples_[index];
        feedback_gain_[index] = feedback_target_[index];
    }
    parameter_ramp_remaining_ = 0U;
}

float PlexVerb::finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

std::size_t PlexVerb::slot(std::uint16_t channel,
                           std::size_t line) const noexcept {
    return static_cast<std::size_t>(channel) * kLineCount + line;
}

void PlexVerb::configure(PlexVerbParameters parameters) noexcept {
    parameters.reverb_size = std::clamp(
        finite_or(parameters.reverb_size, parameters_.reverb_size), 0.0F, 1.0F);
    parameters.decay_seconds = std::clamp(
        finite_or(parameters.decay_seconds, parameters_.decay_seconds),
        0.2F, 12.0F);
    parameters.mix =
        std::clamp(finite_or(parameters.mix, parameters_.mix), 0.0F, 1.0F);

    parameters_ = parameters;
    update_targets();

    const double requested_ramp =
        static_cast<double>(sample_rate_) *
        static_cast<double>(kParameterSmoothingMs) / 1000.0;
    parameter_ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::llround(requested_ramp)));
    parameter_ramp_remaining_ = parameter_ramp_total_;
    const float ramp = static_cast<float>(parameter_ramp_total_);
    mix_step_ = (parameters_.mix - mix_) / ramp;
    for (std::size_t index = 0U; index < kMaximumSlots; ++index) {
        delay_step_[index] =
            (delay_target_samples_[index] - delay_samples_[index]) / ramp;
        feedback_step_[index] =
            (feedback_target_[index] - feedback_gain_[index]) / ramp;
    }
}

void PlexVerb::update_targets() noexcept {
    const float size_scale =
        kSizeMinimumScale +
        (kSizeMaximumScale - kSizeMinimumScale) * parameters_.reverb_size;

    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        const float stereo_offset =
            channel == 0U ? 0.0F : kStereoOffsetMs;
        for (std::size_t line = 0U; line < kLineCount; ++line) {
            const std::size_t index = slot(channel, line);
            const float delay_ms = kBaseDelayMs[line] * size_scale +
                                   stereo_offset;
            const float requested_delay =
                sample_rate_ * delay_ms / 1000.0F;
            delay_target_samples_[index] = std::clamp(
                requested_delay, 1.0F,
                static_cast<float>(ring_capacity_ - 2U));

            const float delay_seconds =
                delay_target_samples_[index] / sample_rate_;
            const float feedback = std::pow(
                10.0F, -3.0F * delay_seconds / parameters_.decay_seconds);
            feedback_target_[index] =
                std::clamp(feedback, 0.0F, kMaximumFeedback);
        }
    }
}

void PlexVerb::advance_parameters() noexcept {
    if (parameter_ramp_remaining_ == 0U) return;

    mix_ += mix_step_;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        for (std::size_t line = 0U; line < kLineCount; ++line) {
            const std::size_t index = slot(channel, line);
            delay_samples_[index] += delay_step_[index];
            feedback_gain_[index] += feedback_step_[index];
        }
    }

    --parameter_ramp_remaining_;
    if (parameter_ramp_remaining_ == 0U) {
        mix_ = parameters_.mix;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            for (std::size_t line = 0U; line < kLineCount; ++line) {
                const std::size_t index = slot(channel, line);
                delay_samples_[index] = delay_target_samples_[index];
                feedback_gain_[index] = feedback_target_[index];
            }
        }
    }
}

float PlexVerb::read_delay(std::size_t slot_index,
                           float delay_samples) const noexcept {
    const float bounded_delay =
        std::clamp(delay_samples, 1.0F,
                   static_cast<float>(ring_capacity_ - 2U));
    const auto whole_delay =
        static_cast<std::size_t>(std::floor(bounded_delay));
    const float fraction =
        bounded_delay - static_cast<float>(whole_delay);
    const std::size_t newer =
        wrap_subtract(write_frame_, whole_delay, ring_capacity_);
    const std::size_t older =
        wrap_subtract(write_frame_, whole_delay + 1U, ring_capacity_);
    const std::size_t offset = slot_index * ring_capacity_;
    return storage_[offset + newer] * (1.0F - fraction) +
           storage_[offset + older] * fraction;
}

void PlexVerb::process(std::span<float> interleaved,
                       std::uint16_t channels) noexcept {
    cleared_while_bypassed_ = false;
    process_impl(interleaved, channels, false);
}

void PlexVerb::process_bypassed(std::span<float> interleaved,
                                std::uint16_t channels) noexcept {
    if (!parameters_.spillover) {
        if (!cleared_while_bypassed_) reset();
        return;
    }
    cleared_while_bypassed_ = false;
    process_impl(interleaved, channels, true);
}

void PlexVerb::process_impl(std::span<float> interleaved,
                            std::uint16_t channels,
                            bool bypassed) noexcept {
    if (channels != channels_ || channels == 0U) return;

    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_parameters();
        const std::size_t frame_offset = frame * channels_;

        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t sample_index = frame_offset + channel;
            const float original = interleaved[sample_index];
            const float finite_input =
                std::isfinite(original) ? original : 0.0F;
            // Bound only the feedback-network excitation. The dry branch must
            // remain transparent, including when the settled Mix is zero.
            const float wet_input = bypassed
                ? 0.0F
                : std::clamp(finite_input, -8.0F, 8.0F);

            std::array<float, kLineCount> taps{};
            for (std::size_t line = 0U; line < kLineCount; ++line) {
                const std::size_t index = slot(channel, line);
                const float delayed =
                    read_delay(index, delay_samples_[index]);
                float& damped = damping_state_[index];
                damped += damping_alpha_ * (delayed - damped);
                taps[line] = std::isfinite(damped) ? damped : 0.0F;
            }

            // Orthonormal four-point Hadamard feedback matrix. Its use and
            // scaling are project-authored choices for a compact diffuse tail.
            const std::array<float, kLineCount> feedback{
                0.5F * (taps[0] + taps[1] + taps[2] + taps[3]),
                0.5F * (taps[0] - taps[1] + taps[2] - taps[3]),
                0.5F * (taps[0] + taps[1] - taps[2] - taps[3]),
                0.5F * (taps[0] - taps[1] - taps[2] + taps[3])};

            float wet = 0.0F;
            for (std::size_t line = 0U; line < kLineCount; ++line) {
                wet += taps[line] * 0.25F;
                const std::size_t index = slot(channel, line);
                const float write_value =
                    wet_input * 0.25F +
                    feedback[line] * feedback_gain_[index];
                const float safe_write = std::isfinite(write_value)
                    ? std::clamp(write_value, -kMaximumInternalSample,
                                 kMaximumInternalSample)
                    : 0.0F;
                storage_[index * ring_capacity_ + write_frame_] = safe_write;
            }

            if (mix_ == 0.0F) {
                interleaved[sample_index] = finite_input;
            } else {
                const float output = bypassed
                    ? finite_input + wet * mix_
                    : finite_input * (1.0F - mix_) + wet * mix_;
                interleaved[sample_index] =
                    std::isfinite(output)
                        ? std::clamp(output, -kMaximumInternalSample,
                                     kMaximumInternalSample)
                        : 0.0F;
            }
        }

        ++write_frame_;
        if (write_frame_ == ring_capacity_) write_frame_ = 0U;
    }
}

void PlexVerb::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    damping_state_.fill(0.0F);
    write_frame_ = 0U;
    cleared_while_bypassed_ = true;
}

std::size_t PlexVerb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float);
}

} // namespace tabletfx
