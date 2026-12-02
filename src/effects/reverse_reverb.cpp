#include "tabletfx/effects/reverse_reverb.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx::effects {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kTwoPi = 2.0F * kPi;
constexpr float kMinimumSizeSeconds = 0.12F;
constexpr float kMaximumSizeSeconds = 1.5F;
constexpr float kMaximumModulationDepthSeconds = 0.018F;
constexpr float kPitchBaseDelaySeconds = 0.036F;
constexpr float kPitchSpanSeconds = 0.024F;
constexpr float kPitchBufferSeconds = 0.060F;
constexpr float kInternalLimit = 16.0F;
constexpr float kOutputLimit = 32.0F;

std::size_t samples_for_seconds(float sample_rate, float seconds) noexcept {
    const double samples = static_cast<double>(sample_rate) *
                           static_cast<double>(seconds);
    return std::max<std::size_t>(1U,
        static_cast<std::size_t>(std::llround(samples)));
}

} // namespace

ReverseReverb::ReverseReverb(float sample_rate, std::uint16_t channels,
                             ReverseReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate) {
        throw std::invalid_argument(
            "Reverse Reverb sample rate must be between 8 kHz and 192 kHz");
    }
    if (channels_ == 0U || channels_ > kMaximumChannels) {
        throw std::invalid_argument("Reverse Reverb supports mono or stereo");
    }

    const std::size_t maximum_grain =
        samples_for_seconds(sample_rate_, kMaximumSizeSeconds);
    const std::size_t maximum_modulation =
        samples_for_seconds(sample_rate_, kMaximumModulationDepthSeconds);
    history_capacity_ = maximum_grain * 3U + maximum_modulation + 4U;
    reverse_history_.assign(history_capacity_ * channels_, 0.0F);

    feedback_capacity_ =
        samples_for_seconds(sample_rate_, kPitchBufferSeconds) + 4U;
    feedback_history_.assign(feedback_capacity_ * channels_, 0.0F);

    configure(parameters);
    reset();
}

std::size_t ReverseReverb::memory_bytes() const noexcept {
    return sizeof(*this) + reverse_history_.capacity() * sizeof(float) +
           feedback_history_.capacity() * sizeof(float);
}

float ReverseReverb::bounded(float value, float fallback,
                             float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) {
        return fallback;
    }
    return std::clamp(value, minimum, maximum);
}

float ReverseReverb::finite_internal_sample(float sample) noexcept {
    if (!std::isfinite(sample)) {
        return 0.0F;
    }
    return std::clamp(sample, -8.0F, 8.0F);
}

void ReverseReverb::configure(ReverseReverbParameters parameters) noexcept {
    const ReverseReverbParameters defaults{};
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.size_seconds = bounded(parameters.size_seconds,
        defaults.size_seconds, kMinimumSizeSeconds, kMaximumSizeSeconds);
    parameters.diffuse = bounded(parameters.diffuse, defaults.diffuse,
                                 0.0F, 1.0F);
    parameters.pitch_cents = bounded(parameters.pitch_cents,
        defaults.pitch_cents, -1200.0F, 1200.0F);
    parameters.pitch_decay = bounded(parameters.pitch_decay,
        defaults.pitch_decay, 0.0F, 0.95F);
    parameters.response = static_cast<std::uint8_t>(std::clamp<int>(
        static_cast<int>(parameters.response), 2,
        static_cast<int>(kMaximumResponses)));
    parameters.mod_rate_hz = bounded(parameters.mod_rate_hz,
        defaults.mod_rate_hz, 0.05F, 8.0F);
    parameters.mod_depth = bounded(parameters.mod_depth,
        defaults.mod_depth, 0.0F, 1.0F);

    const float nyquist_ceiling = sample_rate_ * 0.45F;
    const float maximum_high_cut = std::min(18000.0F, nyquist_ceiling);
    parameters.high_cut_hz = bounded(parameters.high_cut_hz,
        std::min(defaults.high_cut_hz, maximum_high_cut),
        500.0F, maximum_high_cut);
    const float maximum_low_cut = std::min(
        2000.0F, parameters.high_cut_hz * 0.8F);
    parameters.low_cut_hz = bounded(parameters.low_cut_hz,
        defaults.low_cut_hz, 20.0F, maximum_low_cut);

    parameters_ = parameters;
    grain_length_samples_ = std::clamp<std::size_t>(
        samples_for_seconds(sample_rate_, parameters_.size_seconds),
        2U, (history_capacity_ - 4U) / 3U);

    feedback_base_delay_samples_ = static_cast<float>(samples_for_seconds(
        sample_rate_, kPitchBaseDelaySeconds));
    feedback_span_samples_ = static_cast<float>(samples_for_seconds(
        sample_rate_, kPitchSpanSeconds));
    const float pitch_ratio = std::pow(
        2.0F, parameters_.pitch_cents / 1200.0F);
    const float pitch_slope = 1.0F - pitch_ratio;
    feedback_pitch_direction_ = pitch_slope < 0.0F ? -1.0F
                                  : pitch_slope > 0.0F ? 1.0F : 0.0F;
    pitch_phase_increment_ = feedback_span_samples_ > 0.0F
        ? static_cast<double>(std::abs(pitch_slope) /
                              feedback_span_samples_)
        : 0.0;
    modulation_phase_increment_ = static_cast<double>(kTwoPi) *
        static_cast<double>(parameters_.mod_rate_hz) /
        static_cast<double>(sample_rate_);
    modulation_depth_samples_ = parameters_.mod_depth * std::min(
        sample_rate_ * kMaximumModulationDepthSeconds,
        static_cast<float>(grain_length_samples_) * 0.12F);

    lowpass_alpha_ = 1.0F - std::exp(
        -kTwoPi * parameters_.high_cut_hz / sample_rate_);
    highpass_pole_ = std::exp(
        -kTwoPi * parameters_.low_cut_hz / sample_rate_);
}

float ReverseReverb::read_history(std::size_t channel,
                                 float lag_samples) const noexcept {
    const float maximum_lag = static_cast<float>(history_capacity_ - 2U);
    const float safe_lag = std::clamp(lag_samples, 1.0F, maximum_lag);
    const double position = static_cast<double>(history_write_index_[channel]) +
                            static_cast<double>(history_capacity_) -
                            static_cast<double>(safe_lag);
    double wrapped_position = position;
    if (wrapped_position >= static_cast<double>(history_capacity_)) {
        wrapped_position -= static_cast<double>(history_capacity_);
    }
    const std::size_t first = static_cast<std::size_t>(wrapped_position);
    const std::size_t second = first + 1U == history_capacity_ ? 0U : first + 1U;
    const float fraction = static_cast<float>(wrapped_position -
                                               static_cast<double>(first));
    const std::size_t base = channel * history_capacity_;
    const float a = reverse_history_[base + first];
    const float b = reverse_history_[base + second];
    return a + (b - a) * fraction;
}

float ReverseReverb::read_feedback_delay(std::size_t channel,
                                         float delay_samples) const noexcept {
    const float safe_delay = std::clamp(
        delay_samples, 1.0F, static_cast<float>(feedback_capacity_ - 2U));
    const double position = static_cast<double>(feedback_write_index_[channel]) +
                            static_cast<double>(feedback_capacity_) -
                            static_cast<double>(safe_delay);
    double wrapped_position = position;
    if (wrapped_position >= static_cast<double>(feedback_capacity_)) {
        wrapped_position -= static_cast<double>(feedback_capacity_);
    }
    const std::size_t first = static_cast<std::size_t>(wrapped_position);
    const std::size_t second = first + 1U == feedback_capacity_ ? 0U : first + 1U;
    const float fraction = static_cast<float>(wrapped_position -
                                               static_cast<double>(first));
    const std::size_t base = channel * feedback_capacity_;
    const float a = feedback_history_[base + first];
    const float b = feedback_history_[base + second];
    return a + (b - a) * fraction;
}

float ReverseReverb::read_pitch_feedback(std::size_t channel) noexcept {
    if (parameters_.pitch_cents == 0.0F) {
        return read_feedback_delay(channel, feedback_base_delay_samples_);
    }

    const double phase = pitch_phase_[channel];
    double second_phase = phase + 0.5;
    if (second_phase >= 1.0) {
        second_phase -= 1.0;
    }
    const float first_phase = static_cast<float>(phase);
    const float other_phase = static_cast<float>(second_phase);
    const float first_weight = 0.5F -
        0.5F * std::cos(kTwoPi * first_phase);
    const float second_weight = 0.5F -
        0.5F * std::cos(kTwoPi * other_phase);
    const float first_delay = feedback_base_delay_samples_ +
        feedback_pitch_direction_ * feedback_span_samples_ *
        (first_phase - 0.5F);
    const float second_delay = feedback_base_delay_samples_ +
        feedback_pitch_direction_ * feedback_span_samples_ *
        (other_phase - 0.5F);
    const float sample = first_weight *
            read_feedback_delay(channel, first_delay) +
        second_weight * read_feedback_delay(channel, second_delay);

    pitch_phase_[channel] += pitch_phase_increment_;
    if (pitch_phase_[channel] >= 1.0) {
        pitch_phase_[channel] -= std::floor(pitch_phase_[channel]);
    }
    return std::isfinite(sample) ? sample : 0.0F;
}

float ReverseReverb::process_reverse_grains(
    std::size_t channel, float modulation_samples) const noexcept {
    const std::size_t grain_length = grain_length_samples_;
    const std::size_t base_phase = static_cast<std::size_t>(
        frame_counter_ % static_cast<std::uint64_t>(grain_length));
    const float spread = 0.25F + 0.75F * parameters_.diffuse;
    float weighted_sum = 0.0F;
    float weight_sum = 0.0F;

    for (std::size_t voice = 0U; voice < parameters_.response; ++voice) {
        const auto offset = static_cast<std::size_t>(
            static_cast<double>(voice) * static_cast<double>(grain_length) *
            static_cast<double>(spread) /
            static_cast<double>(parameters_.response));
        std::size_t phase = base_phase + offset;
        if (phase >= grain_length) {
            phase -= grain_length;
        }

        const float normalized = static_cast<float>(phase) /
                                 static_cast<float>(grain_length - 1U);
        // A triangular taper gives each reversed grain a clear swell and keeps
        // the per-sample work bounded without a trigonometric window lookup.
        const float window = 1.0F - std::abs(2.0F * normalized - 1.0F);
        const float lag = 1.0F + static_cast<float>(grain_length) +
                          2.0F * static_cast<float>(phase) +
                          modulation_samples;
        weighted_sum += read_history(channel, lag) * window;
        weight_sum += window;
    }

    if (weight_sum <= 1.0e-6F) {
        return 0.0F;
    }
    const float wet = weighted_sum / weight_sum;
    return std::isfinite(wet) ? wet : 0.0F;
}

float ReverseReverb::filter_feedback(std::size_t channel,
                                     float sample) noexcept {
    const float safe_input = std::isfinite(sample) ? sample : 0.0F;
    const float highpassed = highpass_pole_ *
        (highpass_state_[channel] + safe_input -
         highpass_previous_input_[channel]);
    highpass_previous_input_[channel] = safe_input;
    highpass_state_[channel] = std::isfinite(highpassed) ? highpassed : 0.0F;

    const float lowpassed = lowpass_state_[channel] + lowpass_alpha_ *
        (highpass_state_[channel] - lowpass_state_[channel]);
    lowpass_state_[channel] = std::isfinite(lowpassed) ? lowpassed : 0.0F;
    return std::clamp(lowpass_state_[channel], -kInternalLimit, kInternalLimit);
}

void ReverseReverb::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels != channels_) {
        return;
    }
    bypass_cleared_ = false;
    process_internal(interleaved, false);
}

void ReverseReverb::process_bypassed(std::span<float> interleaved,
                                     std::uint16_t channels) noexcept {
    if (channels != channels_) {
        return;
    }
    if (!parameters_.spillover) {
        if (!bypass_cleared_) {
            reset();
        }
        bypass_cleared_ = true;
        for (float& sample : interleaved) {
            if (!std::isfinite(sample)) {
                sample = 0.0F;
            }
        }
        return;
    }
    bypass_cleared_ = false;
    process_internal(interleaved, true);
}

void ReverseReverb::process_internal(std::span<float> interleaved,
                                     bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t frame_offset = frame * channels_;
        std::array<float, kMaximumChannels> original{};
        std::array<float, kMaximumChannels> dry{};
        std::array<float, kMaximumChannels> wet{};
        std::array<float, kMaximumChannels> filtered{};

        for (std::size_t channel = 0U; channel < channels_; ++channel) {
            original[channel] = interleaved[frame_offset + channel];
            dry[channel] = finite_internal_sample(original[channel]);
            const float feedback = read_pitch_feedback(channel);
            const float excitation = bypassed ? 0.0F : dry[channel];
            const float source = std::clamp(
                excitation + feedback * parameters_.pitch_decay,
                -kInternalLimit, kInternalLimit);
            const std::size_t write = channel * history_capacity_ +
                                      history_write_index_[channel];
            reverse_history_[write] = std::isfinite(source) ? source : 0.0F;
            ++history_write_index_[channel];
            if (history_write_index_[channel] == history_capacity_) {
                history_write_index_[channel] = 0U;
            }
        }

        for (std::size_t channel = 0U; channel < channels_; ++channel) {
            float modulation = 0.0F;
            if (modulation_depth_samples_ > 0.0F) {
                const float stereo_offset = channel == 1U ? 0.5F * kPi : 0.0F;
                modulation = std::sin(static_cast<float>(modulation_phase_) +
                                       stereo_offset) *
                    modulation_depth_samples_;
            }
            wet[channel] = process_reverse_grains(channel, modulation);
            filtered[channel] = filter_feedback(channel, wet[channel]);
        }

        if (channels_ == 2U) {
            const float crossfeed = parameters_.diffuse * 0.18F;
            const float left = filtered[0U] * (1.0F - crossfeed) +
                               filtered[1U] * crossfeed;
            const float right = filtered[1U] * (1.0F - crossfeed) +
                                filtered[0U] * crossfeed;
            filtered[0U] = left;
            filtered[1U] = right;
        }

        for (std::size_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t write = channel * feedback_capacity_ +
                                      feedback_write_index_[channel];
            feedback_history_[write] = std::clamp(
                filtered[channel], -kInternalLimit, kInternalLimit);
            ++feedback_write_index_[channel];
            if (feedback_write_index_[channel] == feedback_capacity_) {
                feedback_write_index_[channel] = 0U;
            }

            if (parameters_.mix == 0.0F) {
                interleaved[frame_offset + channel] = std::isfinite(original[channel])
                    ? original[channel]
                    : 0.0F;
                continue;
            }
            const float output = bypassed
                ? dry[channel] + wet[channel] * parameters_.mix
                : dry[channel] * (1.0F - parameters_.mix) +
                      wet[channel] * parameters_.mix;
            interleaved[frame_offset + channel] = std::isfinite(output)
                ? std::clamp(output, -kOutputLimit, kOutputLimit)
                : 0.0F;
        }

        modulation_phase_ += modulation_phase_increment_;
        if (modulation_phase_ >= static_cast<double>(kTwoPi)) {
            modulation_phase_ -= static_cast<double>(kTwoPi);
        }
        ++frame_counter_;
    }
}

void ReverseReverb::reset() noexcept {
    std::fill(reverse_history_.begin(), reverse_history_.end(), 0.0F);
    std::fill(feedback_history_.begin(), feedback_history_.end(), 0.0F);
    history_write_index_.fill(0U);
    feedback_write_index_.fill(0U);
    pitch_phase_.fill(0.0);
    modulation_phase_ = 0.0;
    highpass_state_.fill(0.0F);
    highpass_previous_input_.fill(0.0F);
    lowpass_state_.fill(0.0F);
    frame_counter_ = 0U;
    bypass_cleared_ = true;
}

} // namespace tabletfx::effects
