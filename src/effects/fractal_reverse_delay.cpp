#include "tabletfx/effects/fractal_reverse_delay.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <new>

namespace tabletfx {
namespace {

constexpr float kMinimumFeedback = 0.0F;
constexpr float kMinimumMix = 0.0F;
constexpr float kMinimumLevelDb = -24.0F;
constexpr float kMaximumLevelDb = 12.0F;
constexpr float kMinimumCrossfadeMs = 0.0F;
constexpr float kMaximumCrossfadeMs = 500.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float finite_audio_or_zero(float value) noexcept {
    return std::isfinite(value) ? value : 0.0F;
}

} // namespace

FractalReverseDelay::FractalReverseDelay(
    float sample_rate, FractalReverseDelayParameters parameters)
    : sample_rate_(std::clamp(finite_or(sample_rate, 48000.0F),
                              kMinimumSampleRate, kMaximumSampleRate)) {
    if (!configure(parameters)) {
        throw std::bad_alloc();
    }
}

std::size_t FractalReverseDelay::memory_bytes() const noexcept {
    return sizeof(*this) + input_ring_.capacity() * sizeof(float);
}

bool FractalReverseDelay::configure(
    FractalReverseDelayParameters parameters) noexcept {
    parameters.time_ms = std::clamp(
        finite_or(parameters.time_ms, 250.0F), kMinimumTimeMs,
        kMaximumTimeMs);
    parameters.crossfade_ms = std::clamp(
        finite_or(parameters.crossfade_ms, 12.0F), kMinimumCrossfadeMs,
        kMaximumCrossfadeMs);
    parameters.feedback = std::clamp(
        finite_or(parameters.feedback, 0.15F), kMinimumFeedback,
        kMaximumFeedback);
    parameters.crossfade_ms = std::min(
        parameters.crossfade_ms, parameters.time_ms * 0.5F);
    parameters.mix = std::clamp(finite_or(parameters.mix, 0.25F),
                                kMinimumMix, kMaximumMix);
    parameters.level_db = std::clamp(
        finite_or(parameters.level_db, 0.0F), kMinimumLevelDb,
        kMaximumLevelDb);
    const FractalReverseDelayParameters previous_parameters = parameters_;
    const std::size_t previous_segment_frames = segment_frames_;
    const std::size_t previous_overlap_frames = overlap_frames_;
    const std::size_t previous_hop_frames = hop_frames_;
    parameters_ = parameters;
    try {
        update_window();
    } catch (...) {
        parameters_ = previous_parameters;
        segment_frames_ = previous_segment_frames;
        overlap_frames_ = previous_overlap_frames;
        hop_frames_ = previous_hop_frames;
        return false;
    }
    feedback_linear_ = parameters_.feedback;
    mix_ = parameters_.mix;
    level_linear_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    return true;
}

void FractalReverseDelay::update_window() {
    const double requested = std::round(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters_.time_ms) / 1000.0);
    segment_frames_ = std::clamp<std::size_t>(
        static_cast<std::size_t>(std::max(1.0, requested)), 1U,
        kMaximumFramesPerWindow);

    // Keep memory proportional to the longest configured capture rather than
    // reserving the two-second maximum for every new instance. Grow outside
    // process(), geometrically, and preserve the bounded history by absolute
    // frame index if the ring modulus changes. Do not shrink while editing so
    // a moving Time control cannot cause repeated allocation churn.
    const std::size_t required_frames = segment_frames_ * 2U;
    if (ring_capacity_frames_ < required_frames) {
        constexpr std::size_t maximum_ring_frames =
            kMaximumFramesPerWindow * 2U;
        std::size_t grown_frames = ring_capacity_frames_ == 0U
            ? required_frames
            : std::min(maximum_ring_frames, ring_capacity_frames_ * 2U);
        grown_frames = std::max(grown_frames, required_frames);

        std::vector<float> grown(grown_frames * kMaximumChannels, 0.0F);
        const std::uint64_t retained_frames = std::min<std::uint64_t>(
            processed_frames_,
            static_cast<std::uint64_t>(ring_capacity_frames_));
        const std::uint64_t first_frame = processed_frames_ - retained_frames;
        for (std::uint64_t frame = first_frame;
             frame < processed_frames_; ++frame) {
            const std::size_t old_offset = static_cast<std::size_t>(
                frame % static_cast<std::uint64_t>(ring_capacity_frames_)) *
                kMaximumChannels;
            const std::size_t new_offset = static_cast<std::size_t>(
                frame % static_cast<std::uint64_t>(grown_frames)) *
                kMaximumChannels;
            for (std::uint16_t channel = 0U;
                 channel < kMaximumChannels; ++channel) {
                grown[new_offset + channel] = input_ring_[old_offset + channel];
            }
        }
        input_ring_.swap(grown);
        ring_capacity_frames_ = grown_frames;
    }

    const double requested_overlap = std::round(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters_.crossfade_ms) / 1000.0);
    overlap_frames_ = std::min<std::size_t>(
        static_cast<std::size_t>(std::max(0.0, requested_overlap)),
        segment_frames_ / 2U);
    hop_frames_ = std::max<std::size_t>(1U,
                                        segment_frames_ - overlap_frames_);
}

float FractalReverseDelay::sample_at(std::uint64_t frame,
                                     std::uint16_t channel) const noexcept {
    const std::size_t ring_frame = static_cast<std::size_t>(
        frame % static_cast<std::uint64_t>(ring_capacity_frames_));
    return input_ring_[ring_frame * kMaximumChannels + channel];
}

void FractalReverseDelay::process(std::span<float> interleaved,
                                  std::uint16_t channels) noexcept {
    if (channels == 0U || channels > kMaximumChannels ||
        ring_capacity_frames_ == 0U) {
        return;
    }

    if (channels != active_channels_) {
        // A channel-layout change invalidates the captured windows; restart
        // cleanly rather than mixing stale mono/stereo ring contents.
        processed_frames_ = 0U;
        previous_run_ = false;
        active_channels_ = channels;
    }

    if (parameters_.run && !previous_run_ && parameters_.trigger_restart) {
        processed_frames_ = 0U;
    }
    previous_run_ = parameters_.run;

    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::uint64_t now = processed_frames_;
        const bool has_clip = now >= segment_frames_;
        float reversed[kMaximumChannels]{};
        std::uint64_t clip_id = 0U;
        std::size_t clip_position = 0U;

        if (has_clip) {
            clip_id = (now - segment_frames_) / hop_frames_;
            const std::uint64_t output_start =
                clip_id * static_cast<std::uint64_t>(hop_frames_) +
                static_cast<std::uint64_t>(segment_frames_);
            clip_position = static_cast<std::size_t>(now - output_start);
            if (clip_position < segment_frames_) {
                const std::uint64_t clip_start =
                    clip_id * static_cast<std::uint64_t>(hop_frames_);
                const std::uint64_t source_frame =
                    clip_start + static_cast<std::uint64_t>(
                        segment_frames_ - 1U - clip_position);
                for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                    reversed[channel] = sample_at(source_frame, channel);
                }

                if (clip_id > 0U && overlap_frames_ > 0U &&
                    clip_position < overlap_frames_) {
                    const std::uint64_t previous_id = clip_id - 1U;
                    const std::uint64_t previous_start =
                        previous_id * static_cast<std::uint64_t>(hop_frames_);
                    const std::size_t previous_position =
                        hop_frames_ + clip_position;
                    if (previous_position < segment_frames_) {
                        const std::uint64_t previous_source =
                            previous_start + static_cast<std::uint64_t>(
                                segment_frames_ - 1U - previous_position);
                        const float new_gain =
                            static_cast<float>(clip_position + 1U) /
                            static_cast<float>(overlap_frames_ + 1U);
                        const float old_gain = 1.0F - new_gain;
                        for (std::uint16_t channel = 0U; channel < channels;
                             ++channel) {
                            const float previous =
                                sample_at(previous_source, channel);
                            reversed[channel] =
                                previous * old_gain +
                                reversed[channel] * new_gain;
                        }
                    }
                }
            }
        }

        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            const std::size_t sample_index = frame * channels + channel;
            const float dry = finite_audio_or_zero(interleaved[sample_index]);
            const float wet_internal = finite_audio_or_zero(reversed[channel]);
            const float wet_output = parameters_.run
                ? wet_internal * level_linear_
                : 0.0F;
            interleaved[sample_index] = finite_audio_or_zero(
                dry * (1.0F - mix_) + wet_output * mix_);

            const std::size_t ring_frame = static_cast<std::size_t>(
                now % static_cast<std::uint64_t>(ring_capacity_frames_));
            input_ring_[ring_frame * kMaximumChannels + channel] =
                finite_audio_or_zero(dry + wet_internal * feedback_linear_);
        }
        ++processed_frames_;
    }
}

void FractalReverseDelay::reset() noexcept {
    processed_frames_ = 0U;
    previous_run_ = false;
}

} // namespace tabletfx
