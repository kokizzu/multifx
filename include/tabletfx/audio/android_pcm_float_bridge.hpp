#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx::audio {

enum class AndroidPcmFormat : std::uint8_t {
    Float32,
    Int16,
};

// The processor callback is the single canonical float32 graph boundary.
// Device formats are decoded before this callback and encoded after it.
using AndroidFloatProcessorCallback = void (*) (
    void* context, const float* input_interleaved,
    std::uint16_t input_channels, float* output_interleaved,
    std::uint16_t output_channels, std::uint32_t frames) noexcept;

struct AndroidPcmFloatBridgeStats {
    std::uint64_t callbacks = 0U;
    std::uint64_t input_frames = 0U;
    std::uint64_t output_frames = 0U;
    std::uint64_t missing_input_frames = 0U;
    std::uint64_t discarded_input_frames = 0U;
    std::uint64_t oversized_callbacks = 0U;
    std::uint64_t invalid_callbacks = 0U;
};

// Converts Android endpoint buffers at the host boundary and leaves the
// processor path float32. prepare() is control-thread-only and allocates the
// bounded scratch needed by PCM16 endpoints. process() is callback-safe:
// it does not allocate, lock, log, or read/write files.
class AndroidPcmFloatBridge final {
public:
    static constexpr std::uint32_t kMaximumCallbackFrames = 32768U;
    static constexpr std::uint32_t kMaximumProcessorBlockFrames = 128U;

    AndroidPcmFloatBridge() noexcept = default;
    AndroidPcmFloatBridge(const AndroidPcmFloatBridge&) = delete;
    AndroidPcmFloatBridge& operator=(const AndroidPcmFloatBridge&) = delete;

    [[nodiscard]] bool prepare(AndroidPcmFormat input_format,
                               AndroidPcmFormat output_format,
                               std::uint16_t input_channels,
                               std::uint16_t output_channels,
                               std::uint32_t capacity_frames,
                               AndroidFloatProcessorCallback processor,
                               void* processor_context) noexcept;

    // input_frames and output_frames may differ during full-duplex startup or
    // a partial read. Missing capture frames are zero-filled into the same
    // float graph call so the output callback remains fully written and
    // time-dependent effect state continues advancing. Excess capture frames
    // are counted and ignored by this adapter; Oboe's duplex synchronizer
    // should normally keep this at zero.
    void process(const void* input, std::uint32_t input_frames,
                 void* output, std::uint32_t output_frames) noexcept;

    [[nodiscard]] bool ready() const noexcept { return ready_; }
    [[nodiscard]] std::size_t workspace_bytes() const noexcept;
    [[nodiscard]] AndroidPcmFloatBridgeStats stats() const noexcept;

private:
    [[nodiscard]] static std::size_t bytes_per_sample(
        AndroidPcmFormat format) noexcept;
    static void silence(void* output, AndroidPcmFormat format,
                        std::uint16_t channels,
                        std::uint32_t frames) noexcept;

    AndroidPcmFormat input_format_ = AndroidPcmFormat::Float32;
    AndroidPcmFormat output_format_ = AndroidPcmFormat::Float32;
    std::uint16_t input_channels_ = 0U;
    std::uint16_t output_channels_ = 0U;
    std::uint32_t capacity_frames_ = 0U;
    AndroidFloatProcessorCallback processor_ = nullptr;
    void* processor_context_ = nullptr;
    std::vector<float> input_float_workspace_;
    std::vector<float> output_float_workspace_;
    bool ready_ = false;

    // Android may still target 32-bit ARM. Callback diagnostics therefore use
    // lock-free 32-bit counters and saturate instead of relying on 64-bit
    // atomics that may call a runtime lock on those ABIs.
    std::atomic<std::uint32_t> callbacks_{0U};
    std::atomic<std::uint32_t> input_frames_{0U};
    std::atomic<std::uint32_t> output_frames_{0U};
    std::atomic<std::uint32_t> missing_input_frames_{0U};
    std::atomic<std::uint32_t> discarded_input_frames_{0U};
    std::atomic<std::uint32_t> oversized_callbacks_{0U};
    std::atomic<std::uint32_t> invalid_callbacks_{0U};
};

} // namespace tabletfx::audio
