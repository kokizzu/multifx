#include "tabletfx/audio/linux_jack_bridge.hpp"

#include <algorithm>
#include <limits>
#include <new>

namespace tabletfx::audio {

static_assert(std::atomic<std::uint32_t>::is_always_lock_free);

bool LinuxJackAudioBridge::prepare(const WasapiLiveEffectId effect,
                                   const std::uint32_t sample_rate_hz,
                                   const std::uint16_t channels,
                                   const std::size_t capacity_frames) noexcept {
    processor_.reset();
    input_interleaved_.clear();
    output_interleaved_.clear();
    effect_ = effect;
    sample_rate_hz_ = 0U;
    channels_ = 0U;
    capacity_frames_ = 0U;
    oversized_callback_count_.store(0U, std::memory_order_relaxed);
    requested_capacity_frames_.store(0U, std::memory_order_relaxed);

    if (sample_rate_hz < 8000U || sample_rate_hz > 192000U ||
        (channels != 1U && channels != 2U) || capacity_frames == 0U ||
        capacity_frames > kMaximumCallbackFrames ||
        capacity_frames > std::numeric_limits<std::size_t>::max() / channels) {
        return false;
    }

    try {
        processor_ = std::make_unique<WasapiLiveEffectProcessor>(effect);
        if (!processor_->supported() ||
            !processor_->configure_lfo1_rate_hz(0.8F) ||
            !processor_->configure_block_mix_percent(100U)) {
            processor_.reset();
            return false;
        }
        if (effect == WasapiLiveEffectId::mice_distortion &&
            !processor_->configure_mice_distortion(MiceDistortionParameters{})) {
            processor_.reset();
            return false;
        }
        if (!processor_->configure_runtime(
                WasapiRuntimeInfo{sample_rate_hz, 128U, channels, channels})) {
            processor_.reset();
            return false;
        }
        const auto samples = capacity_frames * channels;
        input_interleaved_.assign(samples, 0.0F);
        output_interleaved_.assign(samples, 0.0F);
    } catch (...) {
        processor_.reset();
        input_interleaved_.clear();
        output_interleaved_.clear();
        return false;
    }

    sample_rate_hz_ = sample_rate_hz;
    channels_ = channels;
    capacity_frames_ = capacity_frames;
    return true;
}

void LinuxJackAudioBridge::process(
    const std::array<const float*, 2U>& input_planes,
    const std::array<float*, 2U>& output_planes,
    const std::uint32_t frames) noexcept {
    const auto clear_output = [&]() noexcept {
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            if (output_planes[channel] != nullptr) {
                std::fill_n(output_planes[channel], frames, 0.0F);
            }
        }
    };

    if (processor_ == nullptr || channels_ == 0U || capacity_frames_ == 0U ||
        frames == 0U) {
        clear_output();
        return;
    }

    if (frames > capacity_frames_) {
        clear_output();
        oversized_callback_count_.fetch_add(1U, std::memory_order_relaxed);
        auto requested = requested_capacity_frames_.load(
            std::memory_order_relaxed);
        while (requested < frames &&
               !requested_capacity_frames_.compare_exchange_weak(
                   requested, frames, std::memory_order_relaxed,
                   std::memory_order_relaxed)) {
        }
        return;
    }

    bool buffers_valid = true;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        buffers_valid = buffers_valid && input_planes[channel] != nullptr &&
                        output_planes[channel] != nullptr;
    }
    if (!buffers_valid) {
        clear_output();
        return;
    }

    const auto channel_count = static_cast<std::size_t>(channels_);
    for (std::uint32_t frame = 0U; frame < frames; ++frame) {
        const auto frame_offset = static_cast<std::size_t>(frame) * channel_count;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            input_interleaved_[frame_offset + channel] =
                input_planes[channel][frame];
        }
    }

    constexpr auto kProcessorBlockFrames =
        WasapiLiveEffectProcessor::kMaxCallbackFrames;
    std::uint32_t processed_frames = 0U;
    while (processed_frames < frames) {
        const auto block_frames = std::min<std::uint32_t>(
            kProcessorBlockFrames, frames - processed_frames);
        const auto sample_offset =
            static_cast<std::size_t>(processed_frames) * channel_count;
        WasapiLiveEffectProcessor::process_callback(
            processor_.get(), input_interleaved_.data() + sample_offset,
            channels_, output_interleaved_.data() + sample_offset,
            channels_, block_frames);
        processed_frames += block_frames;
    }

    for (std::uint32_t frame = 0U; frame < frames; ++frame) {
        const auto frame_offset = static_cast<std::size_t>(frame) * channel_count;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            output_planes[channel][frame] =
                output_interleaved_[frame_offset + channel];
        }
    }
}

std::size_t LinuxJackAudioBridge::workspace_bytes() const noexcept {
    return (input_interleaved_.capacity() + output_interleaved_.capacity()) *
           sizeof(float);
}

std::size_t LinuxJackAudioBridge::processor_object_bytes() const noexcept {
    return processor_ == nullptr ? 0U : sizeof(WasapiLiveEffectProcessor);
}

bool LinuxJackAudioBridge::selected_effect_state_bytes(
    std::size_t& bytes) const noexcept {
    bytes = 0U;
    if (processor_ == nullptr) return false;
    if (effect_ == WasapiLiveEffectId::mice_distortion) {
        bytes = processor_->mice_distortion_memory_bytes();
        return true;
    }
    return false;
}

} // namespace tabletfx::audio
