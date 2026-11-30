#include "tabletfx/effects/ratchet.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx::effects {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMinimumSampleRate = 1000.0F;
constexpr float kMaximumSampleRate = 192000.0F;

float sanitize_sample_rate(float sample_rate) noexcept {
    if (!std::isfinite(sample_rate)) return kDefaultSampleRate;
    return std::clamp(sample_rate, kMinimumSampleRate, kMaximumSampleRate);
}

float finite_or_zero(float sample) noexcept {
    return std::isfinite(sample) ? sample : 0.0F;
}

} // namespace

Ratchet::Ratchet(float sample_rate, std::uint16_t channels)
    : sample_rate_(sanitize_sample_rate(sample_rate)),
      channels_(channels == 1U ? 1U : 2U),
      target_frames_(frames_for_time(parameters_.time_seconds)) {
    capture_.resize(target_frames_ * channels_);
}

std::string_view Ratchet::id() const noexcept { return "ratchet"; }

std::size_t Ratchet::memory_bytes() const noexcept {
    return sizeof(*this) + capture_.capacity() * sizeof(float);
}

const RatchetParameters& Ratchet::parameters() const noexcept {
    return parameters_;
}

std::uint16_t Ratchet::channels() const noexcept { return channels_; }

std::size_t Ratchet::target_frames() const noexcept {
    return target_frames_;
}

std::size_t Ratchet::captured_frames() const noexcept {
    return captured_frames_;
}

bool Ratchet::enabled() const noexcept { return enabled_; }

bool Ratchet::capturing() const noexcept { return capturing_; }

std::size_t Ratchet::frames_for_time(float seconds) const noexcept {
    const float bounded = std::clamp(seconds, kMinimumTimeSeconds,
                                     kMaximumTimeSeconds);
    const float frame_count = std::round(bounded * sample_rate_);
    const auto maximum_frames = static_cast<std::size_t>(
        std::round(kMaximumTimeSeconds * sample_rate_));
    return std::clamp(static_cast<std::size_t>(std::max(1.0F, frame_count)),
                      std::size_t{1}, maximum_frames);
}

bool Ratchet::set_time_seconds(float seconds) {
    if (!std::isfinite(seconds)) seconds = parameters_.time_seconds;
    const float bounded = std::clamp(seconds, kMinimumTimeSeconds,
                                     kMaximumTimeSeconds);
    const std::size_t new_target_frames = frames_for_time(bounded);
    const std::size_t required_samples = new_target_frames * channels_;

    try {
        if (capture_.size() < required_samples) capture_.resize(required_samples);
    } catch (...) {
        return false;
    }

    parameters_.time_seconds = bounded;
    target_frames_ = new_target_frames;
    if (enabled_) {
        captured_frames_ = 0;
        playback_frame_ = 0;
        capturing_ = true;
    }
    return true;
}

void Ratchet::set_fx_level(float level) noexcept {
    if (!std::isfinite(level)) level = parameters_.fx_level;
    parameters_.fx_level = std::clamp(level, 0.0F, kMaximumFxLevel);
}

void Ratchet::set_level(float level) noexcept {
    if (!std::isfinite(level)) level = parameters_.level;
    parameters_.level = std::clamp(level, 0.0F, kMaximumLevel);
}

void Ratchet::set_operation(RatchetOperation operation) noexcept {
    switch (operation) {
    case RatchetOperation::Normal:
    case RatchetOperation::DryKill:
    case RatchetOperation::MuteAll:
        parameters_.operation = operation;
        break;
    default:
        parameters_.operation = RatchetOperation::Normal;
        break;
    }
}

void Ratchet::set_enabled(bool enabled) noexcept {
    if (enabled) {
        if (!enabled_) engage();
        return;
    }
    reset();
}

void Ratchet::engage() noexcept {
    enabled_ = true;
    capturing_ = true;
    captured_frames_ = 0;
    playback_frame_ = 0;
}

void Ratchet::reset() noexcept {
    enabled_ = false;
    capturing_ = false;
    captured_frames_ = 0;
    playback_frame_ = 0;
}

void Ratchet::process(std::span<float> interleaved,
                      std::uint16_t channels) noexcept {
    if (!enabled_ || channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U || target_frames_ == 0U) {
        return;
    }

    const std::size_t frame_count = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frame_count; ++frame) {
        float dry[2] = {0.0F, 0.0F};
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            float& sample = interleaved[frame * channels_ + channel];
            dry[channel] = finite_or_zero(sample);
            sample = dry[channel];
        }

        if (capturing_) {
            const std::size_t offset = captured_frames_ * channels_;
            for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                capture_[offset + channel] = dry[channel];
            }
            ++captured_frames_;

            if (parameters_.operation == RatchetOperation::Normal) {
                for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                    interleaved[frame * channels_ + channel] =
                        dry[channel] * parameters_.level;
                }
            } else {
                for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                    interleaved[frame * channels_ + channel] = 0.0F;
                }
            }

            if (captured_frames_ >= target_frames_) {
                capturing_ = false;
                playback_frame_ = 0;
            }
            continue;
        }

        const std::size_t offset = playback_frame_ * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const float wet = capture_[offset + channel] * parameters_.fx_level;
            float output = 0.0F;
            switch (parameters_.operation) {
            case RatchetOperation::Normal:
                output = (dry[channel] + wet) * parameters_.level;
                break;
            case RatchetOperation::DryKill:
                output = wet * parameters_.level;
                break;
            case RatchetOperation::MuteAll:
                output = 0.0F;
                break;
            }
            interleaved[frame * channels_ + channel] = finite_or_zero(output);
        }
        playback_frame_ = (playback_frame_ + 1U) % target_frames_;
    }
}

} // namespace tabletfx::effects
