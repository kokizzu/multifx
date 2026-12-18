#include "tabletfx/audio/android_oboe_stream_factory.hpp"

#include <array>

namespace tabletfx::audio {

namespace {

[[nodiscard]] oboe::AudioFormat to_oboe_format(
    const AndroidPcmFormat format) noexcept {
    return format == AndroidPcmFormat::Int16 ? oboe::AudioFormat::I16
                                              : oboe::AudioFormat::Float;
}

[[nodiscard]] AndroidPcmFormat alternate_format(
    const AndroidPcmFormat format) noexcept {
    return format == AndroidPcmFormat::Int16 ? AndroidPcmFormat::Float32
                                              : AndroidPcmFormat::Int16;
}

[[nodiscard]] bool open_one_stream(
    const bool output, const std::int32_t sample_rate_hz,
    const std::uint16_t channels, const std::int32_t device_id,
    const AndroidPcmFormat format, AndroidOboeFullDuplex& host,
    const std::shared_ptr<oboe::AudioStreamRoutingCallback>& routing_callback,
    std::shared_ptr<oboe::AudioStream>& stream,
    oboe::Result& failure) noexcept {
    oboe::AudioStreamBuilder builder;
    builder.setDirection(output ? oboe::Direction::Output
                                : oboe::Direction::Input)
        ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
        ->setSharingMode(oboe::SharingMode::Shared)
        ->setSampleRate(sample_rate_hz)
        ->setChannelCount(channels)
        ->setFormat(to_oboe_format(format))
        ->setFormatConversionAllowed(false)
        ->setChannelConversionAllowed(false)
        ->setFramesPerDataCallback(
            AndroidPcmFloatBridge::kMaximumProcessorBlockFrames)
        ->setErrorCallback(&host)
        ->setRoutingCallback(routing_callback);
    if (device_id >= 0) builder.setDeviceId(device_id);
    if (output) {
        builder.setUsage(oboe::Usage::Media)
            ->setContentType(oboe::ContentType::Music)
            ->setDataCallback(&host);
    } else {
        builder.setInputPreset(oboe::InputPreset::Unprocessed);
    }

    failure = builder.openStream(stream);
    if (failure != oboe::Result::OK || !stream) {
        if (stream) {
            static_cast<void>(stream->close());
            stream.reset();
        }
        return false;
    }
    if (stream->getSampleRate() != sample_rate_hz ||
        stream->getChannelCount() != channels ||
        stream->getFormat() != to_oboe_format(format)) {
        failure = oboe::Result::ErrorInvalidState;
        static_cast<void>(stream->close());
        stream.reset();
        return false;
    }
    return true;
}

} // namespace

bool open_android_oboe_stream_pair(
    const AndroidOboeStreamOptions& options,
    AndroidOboeFullDuplex& host,
    std::shared_ptr<oboe::AudioStream>& input_stream,
    std::shared_ptr<oboe::AudioStream>& output_stream,
    AndroidOboeStreamInfo& info,
    oboe::Result& failure) noexcept {
    info = {};
    failure = oboe::Result::ErrorInvalidState;
    if (input_stream || output_stream ||
        options.requested_sample_rate_hz < 8000 ||
        options.requested_sample_rate_hz > 192000 ||
        options.input_channels == 0U || options.input_channels > 2U ||
        options.output_channels == 0U || options.output_channels > 2U ||
        options.input_channels > options.output_channels ||
        (options.preferred_format != AndroidPcmFormat::Float32 &&
         options.preferred_format != AndroidPcmFormat::Int16)) {
        return false;
    }
    if (!host.begin_stream_open_attempt()) return false;

    std::shared_ptr<oboe::AudioStreamRoutingCallback> routing_callback;
    try {
        routing_callback = std::shared_ptr<oboe::AudioStreamRoutingCallback>(
            &host, [](oboe::AudioStreamRoutingCallback*) noexcept {});
    } catch (...) {
        failure = oboe::Result::ErrorInvalidState;
        return false;
    }

    const std::array<AndroidPcmFormat, 2U> attempts{
        options.preferred_format, alternate_format(options.preferred_format)};
    AndroidPcmFormat output_format = options.preferred_format;
    bool output_open = false;
    for (const auto format : attempts) {
        if (open_one_stream(true, options.requested_sample_rate_hz,
                            options.output_channels, options.output_device_id,
                            format, host, routing_callback, output_stream,
                            failure)) {
            output_format = format;
            output_open = true;
            break;
        }
    }
    if (!output_open) return false;

    AndroidPcmFormat input_format = options.preferred_format;
    bool input_open = false;
    for (const auto format : attempts) {
        if (open_one_stream(false, output_stream->getSampleRate(),
                            options.input_channels, options.input_device_id,
                            format, host, routing_callback, input_stream,
                            failure)) {
            input_format = format;
            input_open = true;
            break;
        }
    }
    if (!input_open) {
        close_android_oboe_stream_pair(input_stream, output_stream);
        return false;
    }
    if ((options.input_device_id >= 0 &&
         input_stream->getDeviceId() != options.input_device_id) ||
        (options.output_device_id >= 0 &&
         output_stream->getDeviceId() != options.output_device_id)) {
        failure = oboe::Result::ErrorInvalidState;
        close_android_oboe_stream_pair(input_stream, output_stream);
        return false;
    }

    info.sample_rate_hz = static_cast<std::uint32_t>(output_stream->getSampleRate());
    info.input_channels = static_cast<std::uint16_t>(input_stream->getChannelCount());
    info.output_channels = static_cast<std::uint16_t>(output_stream->getChannelCount());
    info.input_format = input_format;
    info.output_format = output_format;
    info.input_device_id = input_stream->getDeviceId();
    info.output_device_id = output_stream->getDeviceId();
    info.input_frames_per_burst = input_stream->getFramesPerBurst();
    info.output_frames_per_burst = output_stream->getFramesPerBurst();
    info.input_buffer_capacity_frames =
        input_stream->getBufferCapacityInFrames();
    info.output_buffer_capacity_frames =
        output_stream->getBufferCapacityInFrames();
    failure = oboe::Result::OK;
    return true;
}

void close_android_oboe_stream_pair(
    std::shared_ptr<oboe::AudioStream>& input_stream,
    std::shared_ptr<oboe::AudioStream>& output_stream) noexcept {
    if (input_stream) {
        static_cast<void>(input_stream->requestStop());
        static_cast<void>(input_stream->close());
        input_stream.reset();
    }
    if (output_stream) {
        static_cast<void>(output_stream->requestStop());
        static_cast<void>(output_stream->close());
        output_stream.reset();
    }
}

} // namespace tabletfx::audio
