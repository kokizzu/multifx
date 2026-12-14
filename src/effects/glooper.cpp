#include "tabletfx/effects/glooper.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx::effects {

Glooper::Glooper(const float sample_rate, const std::uint16_t channels)
    : sample_rate_(std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : kDefaultSampleRate),
      channels_(validate_channels(channels)),
      capacity_frames_(static_cast<std::size_t>(
          std::llround(static_cast<double>(sample_rate_) *
                       static_cast<double>(kLaneDurationSeconds)))),
      samples_(std::make_unique<float[]>(
          capacity_frames_ * kLaneCount *
          static_cast<std::size_t>(channels_))),
      pitch_shifter_(std::make_unique<PolyPitchShifter>(
          sample_rate_, channels_, kMaximumPitchShiftSemitones,
          PolyPitchShifterProfile::EcoV1)) {}

std::string_view Glooper::id() const noexcept {
    return "glooper-inspired";
}

std::size_t Glooper::memory_bytes() const noexcept {
    return sizeof(*this) + storage_bytes() +
           (pitch_shifter_ ? pitch_shifter_->memory_bytes() : 0U);
}

GlooperLaneState Glooper::state(const std::size_t lane) const noexcept {
    return valid_lane(lane) ? lanes_[lane].state : GlooperLaneState::Empty;
}

std::size_t Glooper::loop_frames(const std::size_t lane) const noexcept {
    return valid_lane(lane) ? lanes_[lane].loop_frames : 0U;
}

bool Glooper::has_loop(const std::size_t lane) const noexcept {
    return valid_lane(lane) && lanes_[lane].loop_frames > 0U;
}

const GlooperLaneParameters& Glooper::parameters(
    const std::size_t lane) const noexcept {
    static constexpr GlooperLaneParameters kEmptyParameters{};
    return valid_lane(lane) ? lanes_[lane].parameters : kEmptyParameters;
}

bool Glooper::record(const std::size_t lane) noexcept {
    if (!valid_lane(lane)) return false;
    auto& current = lanes_[lane];
    if (current.parameters.frozen ||
        current.state == GlooperLaneState::Recording) {
        return false;
    }
    current.loop_frames = 0U;
    current.recording_limit_frames =
        time_limit_frames(current.parameters.time_seconds);
    current.playhead = 0.0;
    current.state = GlooperLaneState::Recording;
    return true;
}

bool Glooper::stop_recording(const std::size_t lane) noexcept {
    if (!valid_lane(lane) ||
        lanes_[lane].state != GlooperLaneState::Recording) {
        return false;
    }
    finish_recording(lane);
    return lanes_[lane].state == GlooperLaneState::Playing;
}

bool Glooper::play(const std::size_t lane) noexcept {
    if (!valid_lane(lane) || lanes_[lane].loop_frames == 0U) return false;
    auto& current = lanes_[lane];
    current.playhead = current.parameters.reverse
        ? static_cast<double>(current.loop_frames - 1U)
        : 0.0;
    current.state = GlooperLaneState::Playing;
    return true;
}

void Glooper::stop(const std::size_t lane) noexcept {
    if (!valid_lane(lane)) return;
    auto& current = lanes_[lane];
    if (current.state == GlooperLaneState::Recording) {
        finish_recording(lane);
    }
    if (current.loop_frames > 0U) {
        current.state = GlooperLaneState::Stopped;
    }
}

bool Glooper::clear(const std::size_t lane) noexcept {
    if (!valid_lane(lane) ||
        (lanes_[lane].loop_frames == 0U &&
         lanes_[lane].state != GlooperLaneState::Recording)) {
        return false;
    }
    auto& current = lanes_[lane];
    current.loop_frames = 0U;
    current.recording_limit_frames = 0U;
    current.playhead = 0.0;
    current.state = GlooperLaneState::Empty;
    current.parameters.frozen = false;
    current.parameters.overdub = false;
    return true;
}

void Glooper::set_playback_rate(const std::size_t lane,
                                const float rate) noexcept {
    if (!valid_lane(lane) || !std::isfinite(rate)) return;
    lanes_[lane].parameters.playback_rate =
        std::clamp(rate, kMinimumPlaybackRate, kMaximumPlaybackRate);
}

void Glooper::set_pitch_shift_semitones(const float semitones) noexcept {
    if (!std::isfinite(semitones)) return;
    const float bounded = std::clamp(
        semitones, kMinimumPitchShiftSemitones,
        kMaximumPitchShiftSemitones);
    if (bounded == pitch_shift_semitones_) return;
    if ((pitch_shift_semitones_ == 0.0F) != (bounded == 0.0F) &&
        pitch_shifter_) {
        pitch_shifter_->reset();
    }
    pitch_shift_semitones_ = bounded;
    if (pitch_shifter_) pitch_shifter_->set_pitch_semitones(bounded);
}

void Glooper::set_time_seconds(const std::size_t lane,
                              const float seconds) noexcept {
    if (!valid_lane(lane) || !std::isfinite(seconds)) return;
    auto& current = lanes_[lane];
    current.parameters.time_seconds = std::clamp(
        seconds, kMinimumTimeSeconds, kMaximumTimeSeconds);
    if (current.state != GlooperLaneState::Recording) return;

    current.recording_limit_frames =
        time_limit_frames(current.parameters.time_seconds);
    if (current.loop_frames >= current.recording_limit_frames) {
        finish_recording(lane);
    }
}

void Glooper::set_level(const std::size_t lane, const float level) noexcept {
    if (!valid_lane(lane) || !std::isfinite(level)) return;
    lanes_[lane].parameters.level = std::clamp(
        level, kMinimumLevel, kMaximumLevel);
}

void Glooper::set_reverse(const std::size_t lane,
                          const bool reverse) noexcept {
    if (!valid_lane(lane)) return;
    auto& current = lanes_[lane];
    if (current.parameters.reverse == reverse) return;
    current.parameters.reverse = reverse;
    if (current.state == GlooperLaneState::Playing &&
        current.loop_frames > 0U) {
        current.playhead = reverse
            ? static_cast<double>(current.loop_frames - 1U)
            : 0.0;
    }
}

void Glooper::set_frozen(const std::size_t lane,
                         const bool frozen) noexcept {
    if (!valid_lane(lane)) return;
    auto& current = lanes_[lane];
    if (current.parameters.frozen == frozen) return;
    current.parameters.frozen = frozen;
    if (frozen && current.state == GlooperLaneState::Recording) {
        finish_recording(lane);
    }
}

void Glooper::set_overdub(const std::size_t lane,
                          const bool enabled) noexcept {
    if (!valid_lane(lane)) return;
    lanes_[lane].parameters.overdub = enabled;
}

void Glooper::reset() noexcept {
    for (std::size_t lane = 0U; lane < kLaneCount; ++lane) {
        auto& current = lanes_[lane];
        current.state = GlooperLaneState::Empty;
        current.loop_frames = 0U;
        current.recording_limit_frames = 0U;
        current.playhead = 0.0;
        current.parameters.frozen = false;
        current.parameters.overdub = false;
    }
    if (pitch_shifter_) pitch_shifter_->reset();
}

void Glooper::process(std::span<float> interleaved,
                      const std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U ||
        interleaved.size() < static_cast<std::size_t>(channels) ||
        interleaved.size() % channels_ != 0U) {
        return;
    }

    if (pitch_shift_semitones_ != 0.0F && pitch_shifter_) {
        process_pitch_shifted(interleaved);
        return;
    }

    const std::size_t frames = interleaved.size() / channels_;
    std::array<float, kMaximumChannels> dry{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels_;
        for (std::size_t channel = 0U; channel < channels_; ++channel) {
            const float sample = interleaved[offset + channel];
            dry[channel] = std::isfinite(sample)
                ? std::clamp(sample, -kSampleCeiling, kSampleCeiling)
                : 0.0F;
            interleaved[offset + channel] = dry[channel];
        }

        for (std::size_t lane = 0U; lane < kLaneCount; ++lane) {
            auto& current = lanes_[lane];
            if (current.state == GlooperLaneState::Recording) {
                if (current.loop_frames >= current.recording_limit_frames) {
                    finish_recording(lane);
                    continue;
                }
                float* const data = lane_samples(lane);
                const std::size_t sample_offset =
                    current.loop_frames * static_cast<std::size_t>(channels_);
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    data[sample_offset + channel] = dry[channel];
                }
                ++current.loop_frames;
                if (current.loop_frames >= current.recording_limit_frames) {
                    finish_recording(lane);
                }
                continue;
            }
            if (current.state != GlooperLaneState::Playing ||
                current.loop_frames == 0U) {
                continue;
            }

            std::array<float, kMaximumChannels> loop_sample{};
            for (std::size_t channel = 0U; channel < channels_; ++channel) {
                loop_sample[channel] = read_sample(
                    lane, current.playhead, channel);
            }
            if (current.parameters.overdub && !current.parameters.frozen) {
                write_overdub(lane, current.playhead,
                              std::span<const float>(dry.data(), channels_));
            }
            for (std::size_t channel = 0U; channel < channels_; ++channel) {
                const float mixed = interleaved[offset + channel] +
                    loop_sample[channel] * current.parameters.level;
                interleaved[offset + channel] = std::clamp(
                    mixed, -kSampleCeiling, kSampleCeiling);
            }

            const double direction = current.parameters.reverse ? -1.0 : 1.0;
            current.playhead += direction *
                static_cast<double>(current.parameters.playback_rate);
            const double loop_length = static_cast<double>(current.loop_frames);
            if (current.playhead >= loop_length) {
                do {
                    current.playhead -= loop_length;
                } while (current.playhead >= loop_length);
            } else if (current.playhead < 0.0) {
                do {
                    current.playhead += loop_length;
                } while (current.playhead < 0.0);
            }
        }
    }
}

void Glooper::process_pitch_shifted(
    const std::span<float> interleaved) noexcept {
    const std::size_t total_frames = interleaved.size() / channels_;
    for (std::size_t block_start = 0U; block_start < total_frames;
         block_start += kPitchShiftProcessFrames) {
        const std::size_t block_frames = std::min(
            kPitchShiftProcessFrames, total_frames - block_start);
        const std::size_t block_samples = block_frames * channels_;
        std::span<float> loop_return(pitch_shift_scratch_.data(), block_samples);
        std::fill(loop_return.begin(), loop_return.end(), 0.0F);

        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            const std::size_t frame_offset = (block_start + frame) * channels_;
            const std::size_t loop_offset = frame * channels_;
            std::array<float, kMaximumChannels> dry{};
            for (std::size_t channel = 0U; channel < channels_; ++channel) {
                const float sample = interleaved[frame_offset + channel];
                dry[channel] = std::isfinite(sample)
                    ? std::clamp(sample, -kSampleCeiling, kSampleCeiling)
                    : 0.0F;
                interleaved[frame_offset + channel] = dry[channel];
            }

            for (std::size_t lane = 0U; lane < kLaneCount; ++lane) {
                auto& current = lanes_[lane];
                if (current.state == GlooperLaneState::Recording) {
                    if (current.loop_frames >= current.recording_limit_frames) {
                        finish_recording(lane);
                        continue;
                    }
                    float* const data = lane_samples(lane);
                    const std::size_t sample_offset = current.loop_frames *
                        static_cast<std::size_t>(channels_);
                    for (std::size_t channel = 0U; channel < channels_; ++channel) {
                        data[sample_offset + channel] = dry[channel];
                    }
                    ++current.loop_frames;
                    if (current.loop_frames >= current.recording_limit_frames) {
                        finish_recording(lane);
                    }
                    continue;
                }
                if (current.state != GlooperLaneState::Playing ||
                    current.loop_frames == 0U) {
                    continue;
                }

                std::array<float, kMaximumChannels> loop_sample{};
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    loop_sample[channel] = read_sample(
                        lane, current.playhead, channel);
                }
                if (current.parameters.overdub && !current.parameters.frozen) {
                    write_overdub(
                        lane, current.playhead,
                        std::span<const float>(dry.data(), channels_));
                }
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    loop_return[loop_offset + channel] +=
                        loop_sample[channel] * current.parameters.level;
                }

                const double direction = current.parameters.reverse ? -1.0 : 1.0;
                current.playhead += direction *
                    static_cast<double>(current.parameters.playback_rate);
                const double loop_length = static_cast<double>(current.loop_frames);
                if (current.playhead >= loop_length) {
                    do {
                        current.playhead -= loop_length;
                    } while (current.playhead >= loop_length);
                } else if (current.playhead < 0.0) {
                    do {
                        current.playhead += loop_length;
                    } while (current.playhead < 0.0);
                }
            }
        }

        for (float& sample : loop_return) {
            sample = std::clamp(sample, -kSampleCeiling, kSampleCeiling);
        }
        pitch_shifter_->process(loop_return, channels_);
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            const std::size_t frame_offset = block_start * channels_ + sample;
            interleaved[frame_offset] = std::clamp(
                interleaved[frame_offset] + loop_return[sample],
                -kSampleCeiling, kSampleCeiling);
        }
    }
}

std::uint16_t Glooper::validate_channels(const std::uint16_t channels) {
    if (channels < kMinimumChannels || channels > kMaximumChannels) {
        throw std::invalid_argument("Glooper supports one or two channels");
    }
    return channels;
}

bool Glooper::valid_lane(const std::size_t lane) const noexcept {
    return lane < kLaneCount;
}

std::size_t Glooper::time_limit_frames(const float seconds) const noexcept {
    const float bounded_seconds = std::isfinite(seconds)
        ? std::clamp(seconds, kMinimumTimeSeconds, kMaximumTimeSeconds)
        : kMaximumTimeSeconds;
    const auto frames = static_cast<std::size_t>(std::llround(
        static_cast<double>(sample_rate_) *
        static_cast<double>(bounded_seconds)));
    return std::clamp(frames, std::size_t{1U}, capacity_frames_);
}

float* Glooper::lane_samples(const std::size_t lane) noexcept {
    return samples_.get() +
        lane * capacity_frames_ * static_cast<std::size_t>(channels_);
}

const float* Glooper::lane_samples(const std::size_t lane) const noexcept {
    return samples_.get() +
        lane * capacity_frames_ * static_cast<std::size_t>(channels_);
}

void Glooper::finish_recording(const std::size_t lane) noexcept {
    if (!valid_lane(lane)) return;
    auto& current = lanes_[lane];
    if (current.loop_frames == 0U) {
        current.state = GlooperLaneState::Empty;
        current.playhead = 0.0;
        return;
    }
    current.state = GlooperLaneState::Playing;
    current.playhead = current.parameters.reverse
        ? static_cast<double>(current.loop_frames - 1U)
        : 0.0;
}

float Glooper::read_sample(const std::size_t lane, const double position,
                           const std::size_t channel) const noexcept {
    const auto& current = lanes_[lane];
    if (current.loop_frames == 0U || channel >= channels_) return 0.0F;
    const double bounded_position = std::clamp(
        position, 0.0, static_cast<double>(current.loop_frames - 1U));
    const std::size_t first = static_cast<std::size_t>(bounded_position);
    const float fraction = static_cast<float>(
        bounded_position - static_cast<double>(first));
    std::size_t second = first;
    if (current.parameters.reverse) {
        second = first == 0U ? current.loop_frames - 1U : first - 1U;
    } else {
        second = first + 1U == current.loop_frames ? 0U : first + 1U;
    }
    const float* const data = lane_samples(lane);
    const std::size_t first_offset =
        first * static_cast<std::size_t>(channels_) + channel;
    const std::size_t second_offset =
        second * static_cast<std::size_t>(channels_) + channel;
    return data[first_offset] +
        (data[second_offset] - data[first_offset]) * fraction;
}

void Glooper::write_overdub(const std::size_t lane, const double position,
                            const std::span<const float> input) noexcept {
    auto& current = lanes_[lane];
    if (current.loop_frames == 0U || current.parameters.frozen) return;
    const std::size_t frame = static_cast<std::size_t>(
        std::clamp(position, 0.0,
                   static_cast<double>(current.loop_frames - 1U)));
    float* const data = lane_samples(lane);
    const std::size_t offset = frame * static_cast<std::size_t>(channels_);
    for (std::size_t channel = 0U; channel < channels_; ++channel) {
        const float mixed = data[offset + channel] * 0.9F + input[channel] * 0.1F;
        data[offset + channel] = std::clamp(
            mixed, -kSampleCeiling, kSampleCeiling);
    }
}

}  // namespace tabletfx::effects
