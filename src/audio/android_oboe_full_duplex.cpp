#include "tabletfx/audio/android_oboe_full_duplex.hpp"

#include <cstdint>

namespace tabletfx::audio {

static_assert(std::atomic<bool>::is_always_lock_free,
              "Android stream-state flags must be lock-free");

bool AndroidOboeFullDuplex::prepare(
    std::shared_ptr<oboe::AudioStream>& input_stream,
    std::shared_ptr<oboe::AudioStream>& output_stream,
    const AndroidFloatProcessorCallback processor,
    void* const processor_context) noexcept {
    if (running_.load(std::memory_order_acquire) ||
        reconnect_requested_.load(std::memory_order_acquire) ||
        route_invalidated_.load(std::memory_order_acquire)) {
        return false;
    }
    running_.store(false, std::memory_order_release);
    sample_rate_hz_ = 0U;
    input_channels_ = 0U;
    output_channels_ = 0U;
    if (!input_stream || !output_stream || processor == nullptr) return false;

    const auto rate = output_stream->getSampleRate();
    const auto input_rate = input_stream->getSampleRate();
    const auto input_channel_count = input_stream->getChannelCount();
    const auto output_channel_count = output_stream->getChannelCount();
    const auto capacity = output_stream->getBufferCapacityInFrames();
    AndroidPcmFormat input_format{};
    AndroidPcmFormat output_format{};
    if (rate < 8000 || rate > 192000 || input_rate != rate ||
        input_channel_count < 1 || input_channel_count > 2 ||
        output_channel_count < 1 || output_channel_count > 2 ||
        input_channel_count > output_channel_count || capacity < 1 ||
        capacity > static_cast<int>(AndroidPcmFloatBridge::
                                        kMaximumCallbackFrames) ||
        !convert_format(input_stream->getFormat(), input_format) ||
        !convert_format(output_stream->getFormat(), output_format)) {
        return false;
    }

    const auto input_channels = static_cast<std::uint16_t>(input_channel_count);
    const auto output_channels =
        static_cast<std::uint16_t>(output_channel_count);
    if (!bridge_.prepare(input_format, output_format, input_channels,
                         output_channels, static_cast<std::uint32_t>(capacity),
                         processor, processor_context)) {
        return false;
    }

    input_stream_ = input_stream;
    output_stream_ = output_stream;
    setSharedInputStream(input_stream_);
    setSharedOutputStream(output_stream_);
    expected_input_stream_.store(input_stream_.get(),
                                 std::memory_order_release);
    expected_output_stream_.store(output_stream_.get(),
                                  std::memory_order_release);
    sample_rate_hz_ = static_cast<std::uint32_t>(rate);
    input_channels_ = input_channels;
    output_channels_ = output_channels;
    input_format_ = input_format;
    output_format_ = output_format;
    return true;
}

bool AndroidOboeFullDuplex::begin_stream_open_attempt() noexcept {
    if (running_.load(std::memory_order_acquire)) return false;
    reconnect_requested_.store(false, std::memory_order_release);
    route_invalidated_.store(false, std::memory_order_release);
    return true;
}

oboe::Result AndroidOboeFullDuplex::start_pair() noexcept {
    if (!bridge_.ready() || !input_stream_ || !output_stream_ ||
        reconnect_requested_.load(std::memory_order_acquire) ||
        route_invalidated_.load(std::memory_order_acquire)) {
        return oboe::Result::ErrorInvalidState;
    }
    // The output callback may start before FullDuplexStream::start() returns,
    // because the base starts capture first and then playback asynchronously.
    running_.store(true, std::memory_order_release);
    const auto result = oboe::FullDuplexStream::start();
    if (result != oboe::Result::OK) {
        running_.store(false, std::memory_order_release);
    }
    return result;
}

oboe::Result AndroidOboeFullDuplex::stop_pair() noexcept {
    running_.store(false, std::memory_order_release);
    return oboe::FullDuplexStream::stop();
}

oboe::DataCallbackResult AndroidOboeFullDuplex::onBothStreamsReady(
    const void* const input_data, const int input_frames,
    void* const output_data, const int output_frames) {
    if (output_frames <= 0) return oboe::DataCallbackResult::Continue;
    if (!running_.load(std::memory_order_acquire)) {
        return oboe::DataCallbackResult::Stop;
    }
    if (input_frames < 0 || output_data == nullptr) {
        return oboe::DataCallbackResult::Stop;
    }
    bridge_.process(input_data, static_cast<std::uint32_t>(input_frames),
                    output_data, static_cast<std::uint32_t>(output_frames));
    return oboe::DataCallbackResult::Continue;
}

oboe::ResultWithValue<std::int32_t> AndroidOboeFullDuplex::readInput(
    const std::int32_t frames) {
    auto result = oboe::FullDuplexStream::readInput(frames);
    if (!result && running_.load(std::memory_order_acquire)) {
        running_.store(false, std::memory_order_release);
        reconnect_requested_.store(true, std::memory_order_release);
    }
    return result;
}

void AndroidOboeFullDuplex::onErrorAfterClose(
    oboe::AudioStream* const stream, const oboe::Result error) {
    if ((stream == expected_input_stream_.load(std::memory_order_acquire) ||
         stream == expected_output_stream_.load(std::memory_order_acquire)) &&
        error != oboe::Result::OK) {
        running_.store(false, std::memory_order_release);
        reconnect_requested_.store(true, std::memory_order_release);
    }
}

void AndroidOboeFullDuplex::onRoutingChanged(
    oboe::AudioStream*, const std::int32_t*, std::int32_t) {
    // Route IDs are ephemeral selectors; never retain or log them. Any route
    // change invalidates the confirmed pair, so the control thread must reopen
    // both endpoints and resolve its profile selection again.
    running_.store(false, std::memory_order_release);
    route_invalidated_.store(true, std::memory_order_release);
    reconnect_requested_.store(true, std::memory_order_release);
}

bool AndroidOboeFullDuplex::convert_format(
    const oboe::AudioFormat format,
    AndroidPcmFormat& converted) noexcept {
    if (format == oboe::AudioFormat::Float) {
        converted = AndroidPcmFormat::Float32;
        return true;
    }
    if (format == oboe::AudioFormat::I16) {
        converted = AndroidPcmFormat::Int16;
        return true;
    }
    return false;
}

} // namespace tabletfx::audio
