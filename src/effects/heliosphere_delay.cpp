#include "tabletfx/effects/heliosphere_delay.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx::effects {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 192000.0F;
constexpr float kMaximumDelaySeconds = 2.0F;
constexpr float kMinimumDelayMs = 1.0F;
constexpr float kMaximumFeedback = 0.95F;

float bounded_sample_rate(float sample_rate) noexcept {
    if (!std::isfinite(sample_rate)) return 48000.0F;
    return std::clamp(sample_rate, kMinimumSampleRate, kMaximumSampleRate);
}

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float safe_audio(float value) noexcept {
    return std::isfinite(value) ? std::clamp(value, -16.0F, 16.0F) : 0.0F;
}

float soft_clip(float value) noexcept {
    const float magnitude = std::abs(value);
    return magnitude <= 1.0F ? value : value / magnitude;
}

float triangle_lfo(float phase) noexcept {
    return phase < 0.5F ? (4.0F * phase - 1.0F)
                        : (3.0F - 4.0F * phase);
}

} // namespace

HeliosphereDelay::HeliosphereDelay(float sample_rate,
                                   std::uint16_t channels,
                                   HeliosphereDelayParameters parameters)
    : sample_rate_(bounded_sample_rate(sample_rate)),
      channels_(channels == 1U ? 1U : 2U),
      delay_capacity_frames_(static_cast<std::size_t>(
                                 sample_rate_ * kMaximumDelaySeconds) +
                             2U),
      delay_storage_(delay_capacity_frames_ * channels_, 0.0F) {
    constexpr std::array<float, 4> comb_seconds{
        0.0297F, 0.0371F, 0.0411F, 0.0437F};
    constexpr std::array<float, 2> allpass_seconds{0.0051F, 0.0017F};
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        for (std::size_t line = 0U; line < comb_seconds.size(); ++line) {
            const float channel_offset = channel == 0U ? 0.0F : 0.0013F;
            const auto frames = static_cast<std::size_t>(std::round(
                sample_rate_ * (comb_seconds[line] + channel_offset)));
            reverb_[channel].combs[line].samples.resize(
                std::max<std::size_t>(frames, 8U), 0.0F);
        }
        for (std::size_t line = 0U; line < allpass_seconds.size(); ++line) {
            const float channel_offset = channel == 0U ? 0.0F : 0.0007F;
            const auto frames = static_cast<std::size_t>(std::round(
                sample_rate_ * (allpass_seconds[line] + channel_offset)));
            reverb_[channel].allpasses[line].samples.resize(
                std::max<std::size_t>(frames, 8U), 0.0F);
        }
    }
    configure(parameters);
}

std::size_t HeliosphereDelay::memory_bytes() const noexcept {
    std::size_t bytes = sizeof(*this) +
                        delay_storage_.capacity() * sizeof(float);
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        for (const auto& line : reverb_[channel].combs) {
            bytes += line.samples.capacity() * sizeof(float);
        }
        for (const auto& line : reverb_[channel].allpasses) {
            bytes += line.samples.capacity() * sizeof(float);
        }
    }
    return bytes;
}

void HeliosphereDelay::configure(HeliosphereDelayParameters parameters) noexcept {
    parameters.time_ms = std::clamp(
        finite_or(parameters.time_ms, 380.0F), kMinimumDelayMs, 2000.0F);
    parameters.feedback = std::clamp(
        finite_or(parameters.feedback, 0.35F), 0.0F, kMaximumFeedback);
    parameters.rate_hz = std::clamp(
        finite_or(parameters.rate_hz, 0.5F), 0.05F, 8.0F);
    parameters.depth_ms = std::clamp(
        finite_or(parameters.depth_ms, 1.0F), 0.0F, 5.0F);
    parameters.mix = std::clamp(finite_or(parameters.mix, 0.25F), 0.0F, 1.0F);
    parameters.level_db = std::clamp(
        finite_or(parameters.level_db, 0.0F), -24.0F, 12.0F);
    parameters.scale = std::clamp(
        finite_or(parameters.scale, 0.70F), 0.25F, 1.0F);
    parameters.reverb_mix = std::clamp(
        finite_or(parameters.reverb_mix, 0.30F), 0.0F, 1.0F);
    parameters.reverb_decay_seconds = std::clamp(
        finite_or(parameters.reverb_decay_seconds, 2.4F), 0.1F, 8.0F);
    parameters.headroom_db = std::clamp(
        finite_or(parameters.headroom_db, 0.0F), -12.0F, 12.0F);

    parameters_ = parameters;
    const float time_frames = parameters_.time_ms * sample_rate_ / 1000.0F;
    left_delay_frames_ = std::clamp(
        time_frames, 1.0F, static_cast<float>(delay_capacity_frames_ - 2U));
    right_delay_frames_ = std::clamp(
        time_frames * parameters_.scale, 1.0F,
        static_cast<float>(delay_capacity_frames_ - 2U));
    feedback_coefficient_ = parameters_.feedback;
    lfo_increment_ = parameters_.rate_hz / sample_rate_;
    output_gain_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    headroom_drive_ = std::pow(10.0F, -parameters_.headroom_db / 20.0F);
    update_reverb_coefficients();
}

float HeliosphereDelay::read_delay(std::uint16_t channel,
                                  float delay_frames) const noexcept {
    delay_frames = std::clamp(delay_frames, 1.0F,
                              static_cast<float>(delay_capacity_frames_ - 2U));
    const auto whole_delay = static_cast<std::size_t>(delay_frames);
    const float fraction = delay_frames - static_cast<float>(whole_delay);
    const std::size_t base = static_cast<std::size_t>(channel) *
                             delay_capacity_frames_;
    const std::size_t nearer_frame = write_frame_ >= whole_delay
        ? write_frame_ - whole_delay
        : write_frame_ + delay_capacity_frames_ - whole_delay;
    const std::size_t farther_frame = nearer_frame + 1U == delay_capacity_frames_
        ? 0U
        : nearer_frame + 1U;
    const float nearer = delay_storage_[base + nearer_frame];
    const float farther = delay_storage_[base + farther_frame];
    return nearer + fraction * (farther - nearer);
}

float HeliosphereDelay::process_reverb(std::uint16_t channel,
                                       float input) noexcept {
    auto& reverb = reverb_[channel];
    float sum = 0.0F;
    for (std::size_t index = 0U; index < reverb.combs.size(); ++index) {
        auto& line = reverb.combs[index];
        float& delayed = line.samples[line.write_index];
        const float output = delayed;
        float& damping = reverb.comb_damping[index];
        damping += 0.28F * (output - damping);
        // The damping state is a one-pole low-pass inside each feedback comb.
        delayed = safe_audio(input * 0.25F +
                             damping * reverb.comb_feedback[index]);
        line.write_index = line.write_index + 1U == line.samples.size()
            ? 0U
            : line.write_index + 1U;
        sum += output;
    }

    float diffused = sum * 0.25F;
    for (auto& line : reverb.allpasses) {
        float& delayed = line.samples[line.write_index];
        const float output = delayed - 0.65F * diffused;
        delayed = safe_audio(diffused + 0.65F * output);
        line.write_index = line.write_index + 1U == line.samples.size()
            ? 0U
            : line.write_index + 1U;
        diffused = output;
    }
    return safe_audio(diffused);
}

float HeliosphereDelay::advance_sample(std::uint16_t channel,
                                      float input) noexcept {
    float phase = lfo_phase_ + (channel == 1U ? 0.5F : 0.0F);
    if (phase >= 1.0F) phase -= 1.0F;
    const float offset = triangle_lfo(phase) * parameters_.depth_ms *
                         sample_rate_ / 1000.0F;
    const float base_delay = channel == 0U
        ? left_delay_frames_
        : right_delay_frames_;
    const float delayed = read_delay(channel, base_delay + offset);
    const float reverberated = process_reverb(channel, delayed);
    const float feedback_signal = delayed * (1.0F - parameters_.reverb_mix) +
                                  reverberated * parameters_.reverb_mix;
    const float feedback = soft_clip(feedback_signal * headroom_drive_);
    const std::size_t base = static_cast<std::size_t>(channel) *
                             delay_capacity_frames_;
    delay_storage_[base + write_frame_] = safe_audio(
        input + feedback_coefficient_ * feedback);
    return delayed;
}

void HeliosphereDelay::process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept {
    if (channels != channels_ || (channels != 1U && channels != 2U)) return;
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float dry = safe_audio(interleaved[offset + channel]);
            const float wet = advance_sample(channel, dry);
            interleaved[offset + channel] = safe_audio(
                (dry * (1.0F - parameters_.mix) + wet * parameters_.mix) *
                output_gain_);
        }
        write_frame_ = write_frame_ + 1U == delay_capacity_frames_
            ? 0U
            : write_frame_ + 1U;
        lfo_phase_ += lfo_increment_;
        if (lfo_phase_ >= 1.0F) lfo_phase_ -= 1.0F;
    }
}

void HeliosphereDelay::process_bypassed(std::span<float> interleaved,
                                        std::uint16_t channels) noexcept {
    if (channels != channels_ || (channels != 1U && channels != 2U)) return;
    if (!parameters_.trails) reset();
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float dry = safe_audio(interleaved[offset + channel]);
            const float tail = parameters_.trails
                ? advance_sample(channel, 0.0F)
                : 0.0F;
            interleaved[offset + channel] = safe_audio(
                dry + tail * parameters_.mix * output_gain_);
        }
        if (parameters_.trails) {
            write_frame_ = write_frame_ + 1U == delay_capacity_frames_
                ? 0U
                : write_frame_ + 1U;
            lfo_phase_ += lfo_increment_;
            if (lfo_phase_ >= 1.0F) lfo_phase_ -= 1.0F;
        }
    }
}

void HeliosphereDelay::clear_reverb() noexcept {
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        auto& reverb = reverb_[channel];
        reverb.comb_damping.fill(0.0F);
        for (auto& line : reverb.combs) {
            std::fill(line.samples.begin(), line.samples.end(), 0.0F);
            line.write_index = 0U;
        }
        for (auto& line : reverb.allpasses) {
            std::fill(line.samples.begin(), line.samples.end(), 0.0F);
            line.write_index = 0U;
        }
    }
}

void HeliosphereDelay::update_reverb_coefficients() noexcept {
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        auto& reverb = reverb_[channel];
        for (std::size_t index = 0U; index < reverb.combs.size(); ++index) {
            const float delay_seconds =
                static_cast<float>(reverb.combs[index].samples.size()) /
                sample_rate_;
            reverb.comb_feedback[index] = std::clamp(
                std::pow(0.001F, delay_seconds /
                                     parameters_.reverb_decay_seconds),
                0.0F, 0.98F);
        }
    }
}

void HeliosphereDelay::reset() noexcept {
    std::fill(delay_storage_.begin(), delay_storage_.end(), 0.0F);
    clear_reverb();
    write_frame_ = 0U;
    lfo_phase_ = 0.0F;
}

} // namespace tabletfx::effects
