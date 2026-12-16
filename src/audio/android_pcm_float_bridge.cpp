#include "tabletfx/audio/android_pcm_float_bridge.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <new>
#include <type_traits>

namespace tabletfx::audio {

static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
              "Android audio callback counters must be lock-free");

namespace {

constexpr std::uint16_t kMaximumChannels = 2U;
constexpr std::uint32_t kProcessorBlockFrames =
    AndroidPcmFloatBridge::kMaximumProcessorBlockFrames;
constexpr std::size_t kMaximumBlockSamples =
    static_cast<std::size_t>(kProcessorBlockFrames) * kMaximumChannels;

alignas(64) constexpr float kSilence[kMaximumBlockSamples]{};

[[nodiscard]] bool formats_valid(const AndroidPcmFormat format) noexcept {
    return format == AndroidPcmFormat::Float32 ||
           format == AndroidPcmFormat::Int16;
}

[[nodiscard]] bool ranges_overlap(const void* const first,
                                  const std::size_t first_bytes,
                                  const void* const second,
                                  const std::size_t second_bytes) noexcept {
    if (first == nullptr || second == nullptr || first_bytes == 0U ||
        second_bytes == 0U) {
        return false;
    }
    const auto first_address = reinterpret_cast<std::uintptr_t>(first);
    const auto second_address = reinterpret_cast<std::uintptr_t>(second);
    return first_address <= second_address
        ? second_address - first_address < first_bytes
        : first_address - second_address < second_bytes;
}

void add_saturating(std::atomic<std::uint32_t>& counter,
                    const std::uint32_t amount) noexcept {
    auto current = counter.load(std::memory_order_relaxed);
    while (current != std::numeric_limits<std::uint32_t>::max()) {
        const auto next = amount >
                std::numeric_limits<std::uint32_t>::max() - current
            ? std::numeric_limits<std::uint32_t>::max()
            : current + amount;
        if (counter.compare_exchange_weak(current, next,
                                          std::memory_order_relaxed,
                                          std::memory_order_relaxed)) {
            return;
        }
    }
}

[[nodiscard]] float decode_i16(const std::int16_t sample) noexcept {
    return static_cast<float>(sample) * (1.0F / 32768.0F);
}

[[nodiscard]] std::int16_t encode_i16(float sample) noexcept {
    if (!std::isfinite(sample)) sample = 0.0F;
    sample = std::clamp(sample, -1.0F, 1.0F);
    const float scaled = sample < 0.0F ? sample * 32768.0F
                                       : sample * 32767.0F;
    const long rounded = std::lround(scaled);
    const long bounded = std::clamp(rounded, -32768L, 32767L);
    return static_cast<std::int16_t>(bounded);
}

} // namespace

bool AndroidPcmFloatBridge::prepare(
    const AndroidPcmFormat input_format,
    const AndroidPcmFormat output_format,
    const std::uint16_t input_channels,
    const std::uint16_t output_channels,
    const std::uint32_t capacity_frames,
    const AndroidFloatProcessorCallback processor,
    void* const processor_context) noexcept {
    ready_ = false;
    std::vector<float>().swap(input_float_workspace_);
    std::vector<float>().swap(output_float_workspace_);
    input_format_ = input_format;
    output_format_ = output_format;
    input_channels_ = 0U;
    output_channels_ = 0U;
    capacity_frames_ = 0U;
    processor_ = nullptr;
    processor_context_ = nullptr;

    if (!formats_valid(input_format) || !formats_valid(output_format) ||
        input_channels == 0U || input_channels > kMaximumChannels ||
        output_channels == 0U || output_channels > kMaximumChannels ||
        capacity_frames == 0U ||
        capacity_frames > kMaximumCallbackFrames || processor == nullptr ||
        static_cast<std::size_t>(capacity_frames) >
            std::numeric_limits<std::size_t>::max() / kMaximumChannels) {
        return false;
    }

    try {
        if (input_format == AndroidPcmFormat::Int16) {
            input_float_workspace_.assign(
                static_cast<std::size_t>(capacity_frames) * input_channels,
                0.0F);
        }
        if (output_format == AndroidPcmFormat::Int16) {
            output_float_workspace_.assign(
                static_cast<std::size_t>(capacity_frames) * output_channels,
                0.0F);
        }
    } catch (...) {
        input_float_workspace_.clear();
        output_float_workspace_.clear();
        return false;
    }

    callbacks_.store(0U, std::memory_order_relaxed);
    input_frames_.store(0U, std::memory_order_relaxed);
    output_frames_.store(0U, std::memory_order_relaxed);
    missing_input_frames_.store(0U, std::memory_order_relaxed);
    discarded_input_frames_.store(0U, std::memory_order_relaxed);
    oversized_callbacks_.store(0U, std::memory_order_relaxed);
    invalid_callbacks_.store(0U, std::memory_order_relaxed);
    input_channels_ = input_channels;
    output_channels_ = output_channels;
    capacity_frames_ = capacity_frames;
    processor_ = processor;
    processor_context_ = processor_context;
    ready_ = true;
    return true;
}

void AndroidPcmFloatBridge::process(const void* const input,
                                   const std::uint32_t input_frames,
                                   void* const output,
                                   const std::uint32_t output_frames) noexcept {
    if (output_frames == 0U) return;
    if (!ready_ || output == nullptr) {
        add_saturating(invalid_callbacks_, 1U);
        if (output != nullptr && output_channels_ != 0U) {
            silence(output, output_format_, output_channels_, output_frames);
        }
        return;
    }

    add_saturating(callbacks_, 1U);
    add_saturating(output_frames_, output_frames);
    add_saturating(input_frames_, input_frames);

    if (output_frames > capacity_frames_) {
        add_saturating(oversized_callbacks_, 1U);
        silence(output, output_format_, output_channels_, output_frames);
        return;
    }

    const auto available_frames = std::min(input_frames, output_frames);
    const auto dropped_frames = input_frames - available_frames;
    if (dropped_frames > 0U) {
        add_saturating(discarded_input_frames_, dropped_frames);
    }
    if (available_frames < output_frames) {
        add_saturating(missing_input_frames_,
                       output_frames - available_frames);
    }

    const std::size_t input_sample_count =
        static_cast<std::size_t>(available_frames) * input_channels_;
    const std::size_t output_sample_count =
        static_cast<std::size_t>(output_frames) * output_channels_;
    const std::size_t input_bytes =
        input_sample_count * bytes_per_sample(input_format_);
    const std::size_t output_bytes =
        output_sample_count * bytes_per_sample(output_format_);
    if ((available_frames > 0U && input == nullptr) ||
        ranges_overlap(input, input_bytes, output, output_bytes)) {
        add_saturating(invalid_callbacks_, 1U);
        silence(output, output_format_, output_channels_, output_frames);
        return;
    }

    const float* float_input = nullptr;
    if (available_frames > 0U) {
        if (input_format_ == AndroidPcmFormat::Float32) {
            float_input = static_cast<const float*>(input);
        } else {
            const auto* const pcm = static_cast<const std::int16_t*>(input);
            for (std::size_t sample = 0U; sample < input_sample_count; ++sample) {
                input_float_workspace_[sample] = decode_i16(pcm[sample]);
            }
            float_input = input_float_workspace_.data();
        }
    }

    float* float_output = output_format_ == AndroidPcmFormat::Float32
        ? static_cast<float*>(output)
        : output_float_workspace_.data();

    std::uint32_t frame_offset = 0U;
    while (frame_offset < output_frames) {
        const auto block_frames = std::min<std::uint32_t>(
            kProcessorBlockFrames, output_frames - frame_offset);
        if (frame_offset < available_frames) {
            const auto input_block_frames = std::min<std::uint32_t>(
                block_frames, available_frames - frame_offset);
            const auto input_sample_offset =
                static_cast<std::size_t>(frame_offset) * input_channels_;
            const auto output_sample_offset =
                static_cast<std::size_t>(frame_offset) * output_channels_;
            processor_(processor_context_, float_input + input_sample_offset,
                       input_channels_, float_output + output_sample_offset,
                       output_channels_, input_block_frames);
            frame_offset += input_block_frames;
            if (input_block_frames == block_frames) continue;
        }

        const auto silence_frames = std::min<std::uint32_t>(
            kProcessorBlockFrames, output_frames - frame_offset);
        const auto output_sample_offset =
            static_cast<std::size_t>(frame_offset) * output_channels_;
        processor_(processor_context_, kSilence, input_channels_,
                   float_output + output_sample_offset, output_channels_,
                   silence_frames);
        frame_offset += silence_frames;
    }

    if (output_format_ == AndroidPcmFormat::Int16) {
        auto* const pcm = static_cast<std::int16_t*>(output);
        for (std::size_t sample = 0U; sample < output_sample_count; ++sample) {
            pcm[sample] = encode_i16(output_float_workspace_[sample]);
        }
    }
}

std::size_t AndroidPcmFloatBridge::workspace_bytes() const noexcept {
    return (input_float_workspace_.capacity() +
            output_float_workspace_.capacity()) * sizeof(float);
}

AndroidPcmFloatBridgeStats AndroidPcmFloatBridge::stats() const noexcept {
    return AndroidPcmFloatBridgeStats{
        static_cast<std::uint64_t>(callbacks_.load(std::memory_order_relaxed)),
        static_cast<std::uint64_t>(input_frames_.load(std::memory_order_relaxed)),
        static_cast<std::uint64_t>(output_frames_.load(std::memory_order_relaxed)),
        static_cast<std::uint64_t>(missing_input_frames_.load(
            std::memory_order_relaxed)),
        static_cast<std::uint64_t>(discarded_input_frames_.load(
            std::memory_order_relaxed)),
        static_cast<std::uint64_t>(oversized_callbacks_.load(
            std::memory_order_relaxed)),
        static_cast<std::uint64_t>(invalid_callbacks_.load(
            std::memory_order_relaxed)),
    };
}

std::size_t AndroidPcmFloatBridge::bytes_per_sample(
    const AndroidPcmFormat format) noexcept {
    return format == AndroidPcmFormat::Int16 ? sizeof(std::int16_t)
                                             : sizeof(float);
}

void AndroidPcmFloatBridge::silence(void* const output,
                                    const AndroidPcmFormat format,
                                    const std::uint16_t channels,
                                    const std::uint32_t frames) noexcept {
    const auto samples = static_cast<std::size_t>(frames) * channels;
    if (format == AndroidPcmFormat::Int16) {
        std::fill_n(static_cast<std::int16_t*>(output), samples,
                    static_cast<std::int16_t>(0));
    } else {
        std::fill_n(static_cast<float*>(output), samples, 0.0F);
    }
}

} // namespace tabletfx::audio
