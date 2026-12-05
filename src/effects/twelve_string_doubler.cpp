#include "tabletfx/effects/twelve_string_doubler.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {

TwelveStringDoubler::TwelveStringDoubler(
    float sample_rate, std::uint16_t channels,
    TwelveStringDoublerParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0U || channels_ > 2U) {
        throw std::invalid_argument(
            "TwelveStringDoubler requires 8–384 kHz and mono or stereo channels");
    }

    // The maximum read position is delay + depth = 22 ms. Two extra frames
    // provide safe interpolation and wraparound at every supported rate.
    const double frames = std::ceil(static_cast<double>(sample_rate_) * 0.022);
    if (frames > static_cast<double>(std::numeric_limits<std::size_t>::max() - 2U)) {
        throw std::length_error("TwelveStringDoubler delay buffer is too large");
    }
    capacity_frames_ = static_cast<std::size_t>(frames) + 2U;
    storage_.assign(capacity_frames_ * channels_, 0.0F);

    parameters.wet_level = bounded(parameters.wet_level, 0.0F, 0.0F,
                                   kMaximumWetLevel);
    parameters.delay_ms = bounded(parameters.delay_ms, 12.0F,
                                  kMinimumDelayMs, kMaximumDelayMs);
    parameters.detune_depth_ms = bounded(parameters.detune_depth_ms, 0.5F,
                                         0.0F, kMaximumDepthMs);
    parameters.rate_hz = bounded(parameters.rate_hz, 0.4F,
                                 kMinimumRateHz, kMaximumRateHz);
    parameters_ = parameters;
    current_wet_level_ = target_wet_level_ = parameters_.wet_level;
    current_delay_ms_ = target_delay_ms_ = parameters_.delay_ms;
    current_depth_ms_ = target_depth_ms_ = parameters_.detune_depth_ms;
    update_lfo_increment();
}

float TwelveStringDoubler::bounded(float value, float fallback,
                                   float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) return fallback;
    return std::clamp(value, minimum, maximum);
}

void TwelveStringDoubler::update_lfo_increment() noexcept {
    const float phase_step = kTwoPi * parameters_.rate_hz / sample_rate_;
    sine_increment_ = std::sin(phase_step);
    cosine_increment_ = std::cos(phase_step);
}

void TwelveStringDoubler::retarget_parameters() noexcept {
    ramp_remaining_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::lround(
                sample_rate_ * kParameterRampMs * 0.001F)));
    const float ramp = static_cast<float>(ramp_remaining_);
    wet_level_step_ = (target_wet_level_ - current_wet_level_) / ramp;
    delay_step_ms_ = (target_delay_ms_ - current_delay_ms_) / ramp;
    depth_step_ms_ = (target_depth_ms_ - current_depth_ms_) / ramp;
}

void TwelveStringDoubler::set_parameters(
    TwelveStringDoublerParameters parameters) noexcept {
    parameters.wet_level = bounded(parameters.wet_level, parameters_.wet_level,
                                   0.0F, kMaximumWetLevel);
    parameters.delay_ms = bounded(parameters.delay_ms, parameters_.delay_ms,
                                  kMinimumDelayMs, kMaximumDelayMs);
    parameters.detune_depth_ms = bounded(
        parameters.detune_depth_ms, parameters_.detune_depth_ms,
        0.0F, kMaximumDepthMs);
    parameters.rate_hz = bounded(parameters.rate_hz, parameters_.rate_hz,
                                 kMinimumRateHz, kMaximumRateHz);
    const bool rate_changed = parameters.rate_hz != parameters_.rate_hz;
    parameters_ = parameters;
    target_wet_level_ = parameters_.wet_level;
    target_delay_ms_ = parameters_.delay_ms;
    target_depth_ms_ = parameters_.detune_depth_ms;
    if (rate_changed) update_lfo_increment();
    retarget_parameters();
}

void TwelveStringDoubler::process(std::span<float> interleaved,
                                  std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U) return;

    const std::size_t frames = interleaved.size() / channels_;
    const float samples_per_ms = sample_rate_ * 0.001F;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (ramp_remaining_ > 0U) {
            current_wet_level_ += wet_level_step_;
            current_delay_ms_ += delay_step_ms_;
            current_depth_ms_ += depth_step_ms_;
            --ramp_remaining_;
            if (ramp_remaining_ == 0U) {
                current_wet_level_ = target_wet_level_;
                current_delay_ms_ = target_delay_ms_;
                current_depth_ms_ = target_depth_ms_;
                wet_level_step_ = 0.0F;
                delay_step_ms_ = 0.0F;
                depth_step_ms_ = 0.0F;
            }
        }

        const float modulation = current_depth_ms_ * phase_sine_;
        const std::size_t write_offset = write_frame_ * channels_;
        const std::size_t input_offset = frame * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t index = input_offset + channel;
            const float input = std::isfinite(interleaved[index])
                ? interleaved[index]
                : 0.0F;
            storage_[write_offset + channel] = input;

            const float channel_polarity = channel == 0U ? 1.0F : -1.0F;
            const float delay_samples = std::max(
                2.0F, (current_delay_ms_ + channel_polarity * modulation) *
                          samples_per_ms);
            const float read_position = static_cast<float>(write_frame_) -
                                        delay_samples;
            float bounded_position = read_position;
            if (bounded_position < 0.0F) {
                bounded_position += static_cast<float>(capacity_frames_);
            }
            // Adding the ring length can round a value infinitesimally below
            // zero up to exactly capacity at large ring sizes. Wrap that case
            // explicitly so interpolation never indexes one past the buffer.
            if (bounded_position >= static_cast<float>(capacity_frames_)) {
                bounded_position = 0.0F;
            }
            const auto first_frame = static_cast<std::size_t>(bounded_position);
            const auto second_frame = (first_frame + 1U) % capacity_frames_;
            const float fraction = bounded_position -
                                   static_cast<float>(first_frame);
            const float first = storage_[first_frame * channels_ + channel];
            const float second = storage_[second_frame * channels_ + channel];
            const float delayed = first + (second - first) * fraction;

            // Add the delayed partner without attenuating the direct pickup
            // signal. With the default wet level of zero, this is bit-exact dry.
            interleaved[index] = current_wet_level_ == 0.0F
                ? input
                : input + delayed * current_wet_level_;
        }

        const float next_sine = phase_sine_ * cosine_increment_ +
                                phase_cosine_ * sine_increment_;
        phase_cosine_ = phase_cosine_ * cosine_increment_ -
                        phase_sine_ * sine_increment_;
        phase_sine_ = next_sine;
        write_frame_ = (write_frame_ + 1U) % capacity_frames_;

        ++normalization_counter_;
        if (normalization_counter_ == 1024U) {
            const float magnitude = std::sqrt(phase_sine_ * phase_sine_ +
                                              phase_cosine_ * phase_cosine_);
            if (magnitude > 0.0F) {
                phase_sine_ /= magnitude;
                phase_cosine_ /= magnitude;
            }
            normalization_counter_ = 0U;
        }
    }
}

void TwelveStringDoubler::reset_modulation_phase() noexcept {
    phase_sine_ = 0.0F;
    phase_cosine_ = 1.0F;
    normalization_counter_ = 0U;
}

void TwelveStringDoubler::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    write_frame_ = 0U;
    reset_modulation_phase();
    current_wet_level_ = target_wet_level_;
    current_delay_ms_ = target_delay_ms_;
    current_depth_ms_ = target_depth_ms_;
    ramp_remaining_ = 0U;
    wet_level_step_ = 0.0F;
    delay_step_ms_ = 0.0F;
    depth_step_ms_ = 0.0F;
}

} // namespace tabletfx
