#pragma once

#include "tabletfx/audio/android_pcm_float_bridge.hpp"

#include <oboe/Oboe.h>

#include <atomic>
#include <cstdint>
#include <memory>

namespace tabletfx::audio {

// Callback-side adapter for an Oboe FullDuplexStream. The Android app owns
// stream builders and lifecycle policy: open output first, then open input at
// the output's negotiated rate, attach this object as both stream callbacks,
// call prepare() after both streams are open, and start_pair().
//
// The class intentionally does not select a device or request Android
// permissions. onErrorAfterClose() only publishes a lock-free reconnect
// request; an app foreground-service/control thread must stop and reopen the
// input/output pair together before calling prepare() again.
class AndroidOboeFullDuplex final : public oboe::FullDuplexStream,
                                    public oboe::AudioStreamErrorCallback {
public:
    AndroidOboeFullDuplex() noexcept = default;
    AndroidOboeFullDuplex(const AndroidOboeFullDuplex&) = delete;
    AndroidOboeFullDuplex& operator=(const AndroidOboeFullDuplex&) = delete;

    [[nodiscard]] bool prepare(
        std::shared_ptr<oboe::AudioStream>& input_stream,
        std::shared_ptr<oboe::AudioStream>& output_stream,
        AndroidFloatProcessorCallback processor,
        void* processor_context) noexcept;

    [[nodiscard]] oboe::Result start_pair() noexcept;
    [[nodiscard]] oboe::Result stop_pair() noexcept;

    [[nodiscard]] bool ready() const noexcept { return bridge_.ready(); }
    [[nodiscard]] bool running() const noexcept {
        return running_.load(std::memory_order_acquire);
    }
    [[nodiscard]] bool reconnect_requested() const noexcept {
        return reconnect_requested_.load(std::memory_order_acquire);
    }
    [[nodiscard]] bool take_reconnect_request() noexcept {
        return reconnect_requested_.exchange(false, std::memory_order_acq_rel);
    }
    [[nodiscard]] AndroidPcmFloatBridgeStats stats() const noexcept {
        return bridge_.stats();
    }
    [[nodiscard]] std::size_t workspace_bytes() const noexcept {
        return bridge_.workspace_bytes();
    }
    [[nodiscard]] std::uint32_t sample_rate_hz() const noexcept {
        return sample_rate_hz_;
    }
    [[nodiscard]] std::uint16_t input_channels() const noexcept {
        return input_channels_;
    }
    [[nodiscard]] std::uint16_t output_channels() const noexcept {
        return output_channels_;
    }
    [[nodiscard]] AndroidPcmFormat input_format() const noexcept {
        return input_format_;
    }
    [[nodiscard]] AndroidPcmFormat output_format() const noexcept {
        return output_format_;
    }

    oboe::DataCallbackResult onBothStreamsReady(
        const void* input_data, int input_frames,
        void* output_data, int output_frames) override;

    oboe::ResultWithValue<std::int32_t> readInput(
        std::int32_t frames) override;

    void onErrorAfterClose(oboe::AudioStream* stream,
                           oboe::Result error) override;

private:
    [[nodiscard]] static bool convert_format(
        oboe::AudioFormat format, AndroidPcmFormat& converted) noexcept;

    AndroidPcmFloatBridge bridge_;
    std::shared_ptr<oboe::AudioStream> input_stream_;
    std::shared_ptr<oboe::AudioStream> output_stream_;
    std::atomic<oboe::AudioStream*> expected_input_stream_{nullptr};
    std::atomic<oboe::AudioStream*> expected_output_stream_{nullptr};
    std::atomic<bool> running_{false};
    std::atomic<bool> reconnect_requested_{false};
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint16_t input_channels_ = 0U;
    std::uint16_t output_channels_ = 0U;
    AndroidPcmFormat input_format_ = AndroidPcmFormat::Float32;
    AndroidPcmFormat output_format_ = AndroidPcmFormat::Float32;
};

} // namespace tabletfx::audio
