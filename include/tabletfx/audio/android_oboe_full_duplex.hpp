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
// permissions. Stream-error and routing callbacks only publish a lock-free
// reconnect request; an app foreground-service/control thread must stop and
// reopen the input/output pair together before resolving route-bound profiles
// and calling prepare() again.
class AndroidOboeFullDuplex final : public oboe::FullDuplexStream,
                                    public oboe::AudioStreamErrorCallback,
                                    public oboe::AudioStreamRoutingCallback {
public:
    AndroidOboeFullDuplex() noexcept = default;
    AndroidOboeFullDuplex(const AndroidOboeFullDuplex&) = delete;
    AndroidOboeFullDuplex& operator=(const AndroidOboeFullDuplex&) = delete;

    [[nodiscard]] bool prepare(
        std::shared_ptr<oboe::AudioStream>& input_stream,
        std::shared_ptr<oboe::AudioStream>& output_stream,
        AndroidFloatProcessorCallback processor,
        void* processor_context) noexcept;

    // Called by the stream factory before opening a fresh pair. A route/error
    // event after this point remains latched until the control thread reopens.
    [[nodiscard]] bool begin_stream_open_attempt() noexcept;

    [[nodiscard]] oboe::Result start_pair() noexcept;
    [[nodiscard]] oboe::Result stop_pair() noexcept;

    [[nodiscard]] bool ready() const noexcept { return bridge_.ready(); }
    [[nodiscard]] bool running() const noexcept {
        return running_.load(std::memory_order_acquire);
    }
    [[nodiscard]] bool reconnect_requested() const noexcept {
        return reconnect_requested_.load(std::memory_order_acquire) ||
               route_invalidated_.load(std::memory_order_acquire);
    }
    [[nodiscard]] bool take_reconnect_request() noexcept {
        const bool requested =
            reconnect_requested_.exchange(false, std::memory_order_acq_rel);
        return requested || route_invalidated_.load(std::memory_order_acquire);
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
    void onRoutingChanged(oboe::AudioStream* stream,
                          const std::int32_t* device_ids,
                          std::int32_t device_count) override;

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
    std::atomic<bool> route_invalidated_{false};
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint16_t input_channels_ = 0U;
    std::uint16_t output_channels_ = 0U;
    AndroidPcmFormat input_format_ = AndroidPcmFormat::Float32;
    AndroidPcmFormat output_format_ = AndroidPcmFormat::Float32;
};

} // namespace tabletfx::audio
