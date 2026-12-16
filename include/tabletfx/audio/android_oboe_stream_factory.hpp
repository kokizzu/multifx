#pragma once

#include "tabletfx/audio/android_oboe_full_duplex.hpp"

#include <cstdint>
#include <memory>

namespace tabletfx::audio {

struct AndroidOboeStreamOptions {
    std::int32_t requested_sample_rate_hz = 48000;
    std::int32_t input_device_id = -1;
    std::int32_t output_device_id = -1;
    std::uint16_t input_channels = 1U;
    std::uint16_t output_channels = 2U;
    AndroidPcmFormat preferred_format = AndroidPcmFormat::Float32;
};

struct AndroidOboeStreamInfo {
    std::uint32_t sample_rate_hz = 0U;
    std::uint16_t input_channels = 0U;
    std::uint16_t output_channels = 0U;
    AndroidPcmFormat input_format = AndroidPcmFormat::Float32;
    AndroidPcmFormat output_format = AndroidPcmFormat::Float32;
    std::int32_t input_device_id = -1;
    std::int32_t output_device_id = -1;
    std::int32_t input_frames_per_burst = 0;
    std::int32_t output_frames_per_burst = 0;
    std::int32_t input_buffer_capacity_frames = 0;
    std::int32_t output_buffer_capacity_frames = 0;
};

// Opens playback first, then capture at playback's negotiated sample rate.
// Exact channel/format conversion is requested from Oboe; PCM16/Float32
// conversion is left to AndroidPcmFloatBridge. The caller should check the
// actual result fields before preparing its DSP processor, then call
// host.prepare(input, output, processor, context) and host.start_pair().
// Both returned streams and the callback host must remain alive until the
// streams are stopped and closed.
[[nodiscard]] bool open_android_oboe_stream_pair(
    const AndroidOboeStreamOptions& options,
    AndroidOboeFullDuplex& host,
    std::shared_ptr<oboe::AudioStream>& input_stream,
    std::shared_ptr<oboe::AudioStream>& output_stream,
    AndroidOboeStreamInfo& info,
    oboe::Result& failure) noexcept;

void close_android_oboe_stream_pair(
    std::shared_ptr<oboe::AudioStream>& input_stream,
    std::shared_ptr<oboe::AudioStream>& output_stream) noexcept;

} // namespace tabletfx::audio
