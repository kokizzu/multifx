#include "tabletfx/audio/android_oboe_full_duplex.hpp"
#include "tabletfx/audio/android_session_recording_processor.hpp"
#include "tabletfx/audio/android_oboe_stream_factory.hpp"
#include "tabletfx/audio/android_pcm_float_bridge.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <limits>
#include <memory>
#include <new>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>

namespace {

std::atomic<bool> track_allocations{false};
std::atomic<std::uint32_t> allocation_count{0U};
std::array<std::int16_t, 1U> start_hook_input{4096};
std::array<float, 2U> start_hook_output{};
bool start_hook_continued = false;

void invoke_audio_callback_during_stream_start(
    oboe::FullDuplexStream* const stream) noexcept {
    start_hook_output.fill(0.0F);
    start_hook_continued = stream->onBothStreamsReady(
        start_hook_input.data(), 1, start_hook_output.data(), 1) ==
        oboe::DataCallbackResult::Continue;
}

struct ProcessorHarness {
    float gain = 1.0F;
    float offset = 0.0F;
    std::uint32_t calls = 0U;
    std::uint64_t frames = 0U;
    std::uint16_t last_input_channels = 0U;
    std::uint16_t last_output_channels = 0U;
    const float* last_input = nullptr;
    float* last_output = nullptr;
};

void test_processor(void* const context, const float* const input,
                    const std::uint16_t input_channels,
                    float* const output,
                    const std::uint16_t output_channels,
                    const std::uint32_t frames) noexcept {
    auto& state = *static_cast<ProcessorHarness*>(context);
    ++state.calls;
    state.frames += frames;
    state.last_input_channels = input_channels;
    state.last_output_channels = output_channels;
    state.last_input = input;
    state.last_output = output;
    for (std::uint32_t frame = 0U; frame < frames; ++frame) {
        const auto input_offset = static_cast<std::size_t>(frame) * input_channels;
        const auto output_offset =
            static_cast<std::size_t>(frame) * output_channels;
        for (std::uint16_t channel = 0U; channel < output_channels; ++channel) {
            const auto source_channel = std::min<std::uint16_t>(
                channel, static_cast<std::uint16_t>(input_channels - 1U));
            const float stage_one =
                input[input_offset + source_channel] * state.gain;
            const float stage_two = stage_one + state.offset;
            output[output_offset + channel] = stage_two;
        }
    }
}

bool expect(const bool condition, const char* const label) {
    if (!condition) std::fprintf(stderr, "ANDROID_AUDIO_TEST_FAIL %s\n", label);
    return condition;
}

bool near(const float actual, const float expected,
          const float tolerance = 1.0e-6F) noexcept {
    return std::abs(actual - expected) <= tolerance;
}

bool test_float32_path_and_chunking() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{1.5F, -0.125F};
    if (!expect(bridge.prepare(AndroidPcmFormat::Float32,
                               AndroidPcmFormat::Float32, 2U, 2U, 512U,
                               test_processor, &processor),
                "prepare float32 no-conversion route")) return false;
    if (!expect(bridge.workspace_bytes() == 0U,
                "float32 route needs no conversion workspace")) return false;

    std::array<float, 514U> input{};
    std::array<float, 514U> output{};
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        input[sample] = static_cast<float>(sample) * 0.001F - 0.2F;
    }
    bridge.process(input.data(), 257U, output.data(), 257U);
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        if (!expect(near(output[sample], input[sample] * 1.5F - 0.125F),
                    "float32 samples stay float through processor")) return false;
    }
    return expect(processor.calls == 3U && processor.frames == 257U &&
                      processor.last_input == input.data() + 512U &&
                      processor.last_output == output.data() + 512U,
                  "float32 buffers pass directly and callbacks split at 128 frames");
}

bool test_pcm16_decode_once() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{};
    if (!expect(bridge.prepare(AndroidPcmFormat::Int16,
                               AndroidPcmFormat::Float32, 1U, 1U, 128U,
                               test_processor, &processor),
                "prepare PCM16 capture and float render")) return false;
    std::array<std::int16_t, 4U> input{
        std::numeric_limits<std::int16_t>::min(), -16384, 0,
        std::numeric_limits<std::int16_t>::max()};
    std::array<float, 4U> output{};
    bridge.process(input.data(), 4U, output.data(), 4U);
    if (!expect(near(output[0], -1.0F) && near(output[1], -0.5F) &&
                    near(output[2], 0.0F) && near(output[3], 32767.0F / 32768.0F),
                "PCM16 input is decoded once to normalized float32")) return false;
    return expect(bridge.workspace_bytes() == 128U * sizeof(float),
                  "only one bounded float32 input workspace is owned");
}

bool test_pcm16_encode_saturation_and_nonfinite() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{};
    if (!expect(bridge.prepare(AndroidPcmFormat::Float32,
                               AndroidPcmFormat::Int16, 1U, 1U, 128U,
                               test_processor, &processor),
                "prepare float render and PCM16 endpoint encoding")) return false;
    std::array<float, 7U> input{
        -2.0F, -0.5F, 0.0F, 0.5F, 2.0F,
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity()};
    std::array<std::int16_t, 7U> output{};
    bridge.process(input.data(), 7U, output.data(), 7U);
    const std::array<std::int16_t, 7U> expected{
        -32768, -16384, 0, 16384, 32767, 0, 0};
    if (!expect(output == expected,
                "PCM16 output clips, rounds, and silences non-finite values")) {
        return false;
    }
    return expect(bridge.workspace_bytes() == 128U * sizeof(float),
                  "only one bounded float32 output workspace is owned");
}

bool test_partial_duplex_frames_are_zero_padded() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{2.0F, 0.0F};
    if (!expect(bridge.prepare(AndroidPcmFormat::Float32,
                               AndroidPcmFormat::Float32, 1U, 1U, 128U,
                               test_processor, &processor),
                "prepare partial-read route")) return false;
    const std::array<float, 2U> input{0.25F, -0.5F};
    std::array<float, 4U> output{};
    bridge.process(input.data(), 2U, output.data(), 4U);
    if (!expect(near(output[0], 0.5F) && near(output[1], -1.0F) &&
                    near(output[2], 0.0F) && near(output[3], 0.0F),
                "partial input is processed once and missing frames get float zero")) {
        return false;
    }
    const auto stats = bridge.stats();
    return expect(stats.callbacks == 1U && stats.input_frames == 2U &&
                      stats.output_frames == 4U &&
                      stats.missing_input_frames == 2U &&
                      processor.calls == 2U && processor.frames == 4U,
                  "partial duplex accounting and state advancement are exact");
}

bool test_channel_layout_and_excess_input() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{};
    if (!expect(bridge.prepare(AndroidPcmFormat::Float32,
                               AndroidPcmFormat::Float32, 1U, 2U, 128U,
                               test_processor, &processor),
                "prepare mono input to stereo graph edge")) return false;
    const std::array<float, 4U> input{0.1F, 0.2F, 0.3F, 0.4F};
    std::array<float, 4U> output{};
    bridge.process(input.data(), 4U, output.data(), 2U);
    if (!expect(near(output[0], 0.1F) && near(output[1], 0.1F) &&
                    near(output[2], 0.2F) && near(output[3], 0.2F),
                "channel mapping remains inside the shared processor edge")) {
        return false;
    }
    const auto stats = bridge.stats();
    return expect(processor.last_input_channels == 1U &&
                      processor.last_output_channels == 2U &&
                      stats.discarded_input_frames == 2U,
                  "excess capture frames are counted rather than overread");
}

bool test_invalid_alias_and_oversize_silence() {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{};
    if (!expect(bridge.prepare(AndroidPcmFormat::Float32,
                               AndroidPcmFormat::Float32, 1U, 1U, 4U,
                               test_processor, &processor),
                "prepare invalid/oversized callback checks")) return false;
    std::array<float, 8U> buffer{};
    buffer[0] = 0.9F;
    bridge.process(buffer.data(), 1U, buffer.data(), 1U);
    if (!expect(buffer[0] == 0.0F && processor.calls == 0U,
                "overlapping endpoint buffers are rejected safely")) return false;

    std::array<float, 6U> input{0.5F, 0.5F, 0.5F, 0.5F, 0.5F, 0.5F};
    std::array<float, 6U> output{};
    output.fill(0.75F);
    bridge.process(input.data(), 6U, output.data(), 6U);
    if (!expect(std::all_of(output.begin(), output.end(),
                            [](float value) { return value == 0.0F; }) &&
                    processor.calls == 0U,
                "oversized callback is fully silenced without graph overrun")) {
        return false;
    }
    const auto stats = bridge.stats();
    return expect(stats.invalid_callbacks == 1U &&
                      stats.oversized_callbacks == 1U,
                  "invalid and oversized callback counters are visible");
}

bool test_oboe_full_duplex_adapter_and_reconnect_signal() {
    using namespace tabletfx::audio;
    AndroidOboeFullDuplex host;
    auto input_stream = std::make_shared<oboe::AudioStream>(
        48000, 1, 128, oboe::AudioFormat::I16);
    auto output_stream = std::make_shared<oboe::AudioStream>(
        48000, 2, 128, oboe::AudioFormat::Float);
    ProcessorHarness processor{1.0F, 0.0F};
    if (!expect(host.prepare(input_stream, output_stream, test_processor,
                             &processor),
                "prepare Oboe adapter from negotiated stream formats")) return false;
    if (!expect(host.sample_rate_hz() == 48000U && host.input_channels() == 1U &&
                    host.output_channels() == 2U &&
                    host.input_format() == AndroidPcmFormat::Int16 &&
                    host.output_format() == AndroidPcmFormat::Float32,
                "host records negotiated rate/layout/format")) return false;
    input_stream->setReadResult(oboe::Result::ErrorDisconnected);
    const auto startup_read = host.readInput(1);
    if (!expect(!startup_read && !host.reconnect_requested(),
                "expected pre-start duplex read failure does not request reconnect")) {
        return false;
    }
    input_stream->setReadResult(oboe::Result::OK);
    oboe::FullDuplexStream::start_hook = invoke_audio_callback_during_stream_start;
    if (!expect(host.start_pair() == oboe::Result::OK && host.running(),
                "duplex streams start through the Oboe synchronization base")) {
        oboe::FullDuplexStream::start_hook = nullptr;
        return false;
    }
    oboe::FullDuplexStream::start_hook = nullptr;
    if (!expect(start_hook_continued && near(start_hook_output[0], 0.125F) &&
                    near(start_hook_output[1], 0.125F),
                "callback remains active if Oboe starts it before start returns")) {
        return false;
    }

    const std::array<std::int16_t, 2U> input{8192, -8192};
    std::array<float, 6U> output{};
    track_allocations.store(true, std::memory_order_release);
    const auto callback_result = host.onBothStreamsReady(
        input.data(), 2, output.data(), 3);
    track_allocations.store(false, std::memory_order_release);
    if (!expect(callback_result == oboe::DataCallbackResult::Continue &&
                    near(output[0], 0.25F) && near(output[1], 0.25F) &&
                    near(output[2], -0.25F) && near(output[3], -0.25F) &&
                    output[4] == 0.0F && output[5] == 0.0F,
                "Oboe callback bridges PCM16 input, float DSP, and partial frames")) {
        return false;
    }
    if (!expect(allocation_count.load(std::memory_order_relaxed) == 0U,
                "duplex callback performs no C++ allocations")) return false;

    input_stream->setReadResult(oboe::Result::ErrorDisconnected);
    const auto read_result = host.readInput(1);
    if (!expect(!read_result && host.reconnect_requested() && !host.running(),
                "duplex read failure requests paired stream recovery")) {
        return false;
    }
    static_cast<void>(host.take_reconnect_request());
    host.onErrorAfterClose(input_stream.get(), oboe::Result::ErrorDisconnected);
    if (!expect(host.reconnect_requested() && !host.running(),
                "stream error requests control-thread paired reconnection")) {
        return false;
    }
    if (!expect(host.take_reconnect_request() && !host.reconnect_requested(),
                "reconnect request is consumed atomically off callback")) {
        return false;
    }
    return expect(host.stop_pair() == oboe::Result::OK,
                  "duplex pair stops cleanly on the control thread");
}

bool test_android_paired_session_recording() {
    using namespace tabletfx::audio;
    AndroidSessionRecordingProcessor session(512U);
    ProcessorHarness processor{0.5F, 0.0F};
    if (!expect(session.prepare(48000U, 2U, 2U, test_processor, &processor),
                "prepare Android session capture around the shared processor")) {
        return false;
    }
    if (!expect(session.stats().fixed_memory_bytes == 0U,
                "idle Android session capture does not allocate a recorder ring")) {
        return false;
    }

    const auto directory = std::filesystem::temp_directory_path() /
        (std::string("multifx-android-session-") +
         std::to_string(std::chrono::steady_clock::now()
                            .time_since_epoch().count()));
    std::string error;
    if (!expect(session.start_recording(directory, error),
                "start Android paired session recording on the control thread")) {
        std::error_code ignored;
        std::filesystem::remove_all(directory, ignored);
        return false;
    }

    AndroidPcmFloatBridge bridge;
    if (!expect(bridge.prepare(
                    AndroidPcmFormat::Int16, AndroidPcmFormat::Int16,
                    2U, 2U, 256U,
                    AndroidSessionRecordingProcessor::process_callback, &session),
                "connect paired capture to the Oboe float boundary")) {
        session.audio_stopped();
        static_cast<void>(session.wait_for_completion(std::chrono::seconds(5)));
        std::error_code ignored;
        std::filesystem::remove_all(directory, ignored);
        return false;
    }

    constexpr std::size_t frames = 256U;
    std::array<std::int16_t, frames * 2U> input{};
    std::array<std::int16_t, frames * 2U> output{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 16384;
        input[frame * 2U + 1U] = -8192;
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_release);
    bridge.process(input.data(), frames, output.data(), frames);
    track_allocations.store(false, std::memory_order_release);
    const bool processed = output[0] == 8192 && output[1] == -4096;
    const bool callback_allocations =
        allocation_count.load(std::memory_order_relaxed) != 0U;

    if (!expect(session.request_stop(),
                "request Android take stop without blocking the callback")) {
        session.audio_stopped();
        static_cast<void>(session.wait_for_completion(std::chrono::seconds(5)));
        std::error_code ignored;
        std::filesystem::remove_all(directory, ignored);
        return false;
    }
    const std::array<std::int16_t, 2U> tail_input{8192, -4096};
    std::array<std::int16_t, 2U> tail_output{};
    bridge.process(tail_input.data(), 1U, tail_output.data(), 1U);
    session.audio_stopped();
    const bool completed = session.wait_for_completion(std::chrono::seconds(5));
    const auto paths = session.output_paths();
    const auto recording_stats = session.stats();

    const auto valid_wave = [](const std::filesystem::path& path,
                               const std::uint32_t rate,
                               const std::uint16_t channels,
                               const std::uint32_t expected_frames,
                               const std::int16_t first_left,
                               const std::int16_t first_right) {
        std::ifstream input_file(path, std::ios::binary);
        std::array<unsigned char, 52U> bytes{};
        input_file.read(reinterpret_cast<char*>(bytes.data()),
                        static_cast<std::streamsize>(bytes.size()));
        const auto u16 = [&bytes](const std::size_t offset) {
            return static_cast<std::uint16_t>(bytes[offset] |
                (static_cast<std::uint16_t>(bytes[offset + 1U]) << 8U));
        };
        const auto u32 = [&bytes](const std::size_t offset) {
            return static_cast<std::uint32_t>(bytes[offset]) |
                (static_cast<std::uint32_t>(bytes[offset + 1U]) << 8U) |
                (static_cast<std::uint32_t>(bytes[offset + 2U]) << 16U) |
                (static_cast<std::uint32_t>(bytes[offset + 3U]) << 24U);
        };
        return input_file.gcount() == static_cast<std::streamsize>(bytes.size()) &&
               std::string(reinterpret_cast<const char*>(bytes.data()), 4U) == "RIFF" &&
               std::string(reinterpret_cast<const char*>(bytes.data() + 8U), 4U) == "WAVE" &&
               u16(20U) == 1U && u16(22U) == channels && u32(24U) == rate &&
               u16(34U) == 16U && u32(40U) == expected_frames * channels * 2U &&
               static_cast<std::int16_t>(u16(44U)) == first_left &&
               static_cast<std::int16_t>(u16(46U)) == first_right;
    };
    const bool aligned_files = completed &&
        valid_wave(paths[0], 48000U, 2U, static_cast<std::uint32_t>(frames),
                   16384, -8192) &&
        valid_wave(paths[1], 48000U, 2U, static_cast<std::uint32_t>(frames),
                   8192, -4096) &&
        std::filesystem::exists(session.manifest_path()) &&
        std::filesystem::exists(session.project_path());
    const bool stats_ok = recording_stats.frames == frames &&
                          recording_stats.dropped_frames == 0U &&
                          recording_stats.fixed_memory_bytes > 0U;
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return expect(processed && !callback_allocations && aligned_files &&
                      stats_ok && !cleanup_error,
                  "Android session writes aligned dry/wet WAV and metadata off callback");
}

bool test_oboe_factory_opens_output_then_matched_input() {
    using namespace tabletfx::audio;
    oboe::AudioStreamBuilder::open_directions.clear();
    oboe::AudioStreamBuilder::error_callbacks.clear();
    oboe::AudioStreamBuilder::routing_callbacks.clear();
    oboe::AudioStreamBuilder::input_device_id_override =
        std::numeric_limits<std::int32_t>::min();
    oboe::AudioStreamBuilder::failed_open_format = oboe::AudioFormat::Unspecified;
    AndroidOboeStreamOptions options{};
    options.input_device_id = 21;
    options.output_device_id = 34;
    AndroidOboeFullDuplex host;
    std::shared_ptr<oboe::AudioStream> input_stream;
    std::shared_ptr<oboe::AudioStream> output_stream;
    AndroidOboeStreamInfo info{};
    oboe::Result failure = oboe::Result::ErrorInvalidState;
    input_stream = std::make_shared<oboe::AudioStream>(
        48000, 1, 128, oboe::AudioFormat::Float);
    const auto* const preserved_input = input_stream.get();
    if (!expect(!open_android_oboe_stream_pair(
                    options, host, input_stream, output_stream, info, failure) &&
                    input_stream.get() == preserved_input,
                "factory refuses occupied outputs without closing caller streams")) {
        return false;
    }
    input_stream.reset();
    if (!expect(open_android_oboe_stream_pair(
                    options, host, input_stream, output_stream, info, failure),
                "open exact-format Oboe duplex pair")) return false;
    if (!expect(oboe::AudioStreamBuilder::open_directions.size() == 2U &&
                    oboe::AudioStreamBuilder::open_directions[0] ==
                        oboe::Direction::Output &&
                    oboe::AudioStreamBuilder::open_directions[1] ==
                        oboe::Direction::Input,
                "output stream is opened before capture")) return false;
    if (!expect(oboe::AudioStreamBuilder::error_callbacks.size() == 2U &&
                    oboe::AudioStreamBuilder::error_callbacks[0] == &host &&
                    oboe::AudioStreamBuilder::error_callbacks[1] == &host,
                "both stream endpoints publish asynchronous errors")) return false;
    if (!expect(oboe::AudioStreamBuilder::routing_callbacks.size() == 2U &&
                    oboe::AudioStreamBuilder::routing_callbacks[0] != nullptr &&
                    oboe::AudioStreamBuilder::routing_callbacks[1] != nullptr,
                "both endpoints install a retained routing-change callback")) {
        return false;
    }
    if (!expect(failure == oboe::Result::OK && info.sample_rate_hz == 48000U &&
                    info.input_channels == 1U && info.output_channels == 2U &&
                    info.input_device_id == 21 && info.output_device_id == 34 &&
                    info.input_format == AndroidPcmFormat::Float32 &&
                    info.output_format == AndroidPcmFormat::Float32,
                "matched rate and actual route details are reported")) return false;

    ProcessorHarness processor{};
    if (!expect(host.prepare(input_stream, output_stream, test_processor,
                             &processor) &&
                    host.start_pair() == oboe::Result::OK && host.running(),
                "prepared route pair starts before route-change regression")) {
        return false;
    }
    const std::array<std::int32_t, 1U> changed_device_ids{99};
    allocation_count.store(0U, std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_release);
    oboe::AudioStreamBuilder::routing_callbacks[1]->onRoutingChanged(
        input_stream.get(), changed_device_ids.data(),
        static_cast<std::int32_t>(changed_device_ids.size()));
    track_allocations.store(false, std::memory_order_release);
    if (!expect(host.reconnect_requested() && !host.running() &&
                    allocation_count.load(std::memory_order_relaxed) == 0U,
                "route change invalidates active selection without allocation")) {
        return false;
    }
    if (!expect(host.take_reconnect_request() && host.reconnect_requested() &&
                    host.start_pair() == oboe::Result::ErrorInvalidState &&
                    !host.prepare(input_stream, output_stream,
                                  test_processor, &processor),
                "route invalidation stays latched after request consumption")) {
        return false;
    }
    std::array<float, 2U> route_change_output{};
    if (!expect(host.onBothStreamsReady(nullptr, 0, route_change_output.data(), 1) ==
                    oboe::DataCallbackResult::Stop,
                "audio callback stops the stale routed stream pair")) {
        return false;
    }
    static_cast<void>(host.stop_pair());
    close_android_oboe_stream_pair(input_stream, output_stream);
    oboe::AudioStreamBuilder::routing_callbacks.clear();

    oboe::AudioStream::close_calls = 0U;
    oboe::AudioStreamBuilder::input_device_id_override = 22;
    info.sample_rate_hz = 123U;
    if (!expect(!open_android_oboe_stream_pair(
                    options, host, input_stream, output_stream, info, failure) &&
                    !input_stream && !output_stream &&
                    failure == oboe::Result::ErrorInvalidState &&
                    info.sample_rate_hz == 0U &&
                    oboe::AudioStream::close_calls == 2U,
                "mismatched actual input route closes both streams and clears info")) {
        oboe::AudioStreamBuilder::input_device_id_override =
            std::numeric_limits<std::int32_t>::min();
        return false;
    }
    oboe::AudioStreamBuilder::input_device_id_override =
        std::numeric_limits<std::int32_t>::min();

    oboe::AudioStreamBuilder::open_directions.clear();
    oboe::AudioStreamBuilder::failed_open_format = oboe::AudioFormat::Float;
    options.preferred_format = AndroidPcmFormat::Float32;
    if (!expect(open_android_oboe_stream_pair(
                    options, host, input_stream, output_stream, info, failure),
                "fall back to exact PCM16 streams when Float is unavailable")) {
        oboe::AudioStreamBuilder::failed_open_format =
            oboe::AudioFormat::Unspecified;
        return false;
    }
    const bool fallback_ok =
        info.input_format == AndroidPcmFormat::Int16 &&
        info.output_format == AndroidPcmFormat::Int16 &&
        oboe::AudioStreamBuilder::open_directions.size() == 4U;
    oboe::AudioStreamBuilder::failed_open_format = oboe::AudioFormat::Unspecified;
    close_android_oboe_stream_pair(input_stream, output_stream);
    oboe::AudioStreamBuilder::routing_callbacks.clear();
    return expect(fallback_ok,
                  "fallback retains output-first ordering and exact-format PCM");
}

std::size_t percentile_index(const std::size_t count,
                             const unsigned percentile) noexcept {
    return count == 0U ? 0U
                       : std::min(count - 1U, (count * percentile) / 100U);
}

template <typename InputSample, typename OutputSample>
bool run_benchmark_profile(const char* const label,
                          const tabletfx::audio::AndroidPcmFormat input_format,
                          const tabletfx::audio::AndroidPcmFormat output_format) {
    using namespace tabletfx::audio;
    AndroidPcmFloatBridge bridge;
    ProcessorHarness processor{0.99F, 0.001F};
    if (!bridge.prepare(input_format, output_format, 2U, 2U, 128U,
                        test_processor, &processor)) {
        return expect(false, "benchmark bridge prepares");
    }
    std::array<InputSample, 256U> input{};
    std::array<OutputSample, 256U> output{};
    if constexpr (std::is_same_v<InputSample, float>) {
        input.fill(0.1F);
    } else {
        input.fill(3277);
    }
    std::vector<std::uint64_t> durations_ns;
    constexpr std::size_t kWarmup = 2000U;
    constexpr std::size_t kCallbacks = 20000U;
    durations_ns.reserve(kCallbacks);
    for (std::size_t i = 0U; i < kWarmup; ++i) {
        bridge.process(input.data(), 128U, output.data(), 128U);
    }

    allocation_count.store(0U, std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_release);
    for (std::size_t i = 0U; i < kCallbacks; ++i) {
        const auto start = std::chrono::steady_clock::now();
        bridge.process(input.data(), 128U, output.data(), 128U);
        const auto stop = std::chrono::steady_clock::now();
        durations_ns.push_back(static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                .count()));
    }
    track_allocations.store(false, std::memory_order_release);
    std::sort(durations_ns.begin(), durations_ns.end());
    constexpr double kDeadlineNs = 128.0 / 48000.0 * 1.0e9;
    std::size_t misses = 0U;
    for (const auto duration : durations_ns) {
        if (static_cast<double>(duration) > kDeadlineNs) ++misses;
    }
    const auto budget_share = [&](const unsigned percentile) {
        return static_cast<double>(durations_ns[percentile_index(
            durations_ns.size(), percentile)]) / kDeadlineNs * 100.0;
    };
    const auto p999_index = std::min(
        durations_ns.size() - 1U, (durations_ns.size() * 999U) / 1000U);
    std::printf("ANDROID_AUDIO_BRIDGE_BENCH profile=%s callbacks=%zu "
                "rate=48000 channels=2 frames=128 deadline_ns=%.1f "
                "object_bytes=%zu workspace_bytes=%zu "
                "p50_pct=%.6f p95_pct=%.6f p99_pct=%.6f "
                "p999_pct=%.6f max_pct=%.6f misses=%zu allocations=%u\n",
                label, kCallbacks, kDeadlineNs, sizeof(bridge),
                bridge.workspace_bytes(),
                budget_share(50U), budget_share(95U), budget_share(99U),
                static_cast<double>(durations_ns[p999_index]) / kDeadlineNs * 100.0,
                static_cast<double>(durations_ns.back()) / kDeadlineNs * 100.0,
                misses, allocation_count.load(std::memory_order_relaxed));
    return expect(allocation_count.load(std::memory_order_relaxed) == 0U &&
                      misses == 0U,
                  "benchmark callback remains allocation-free and below deadline");
}

bool run_benchmark() {
    using namespace tabletfx::audio;
    const bool float32_ok = run_benchmark_profile<float, float>(
        "float32", tabletfx::audio::AndroidPcmFormat::Float32,
        tabletfx::audio::AndroidPcmFormat::Float32);
    const bool pcm16_ok = run_benchmark_profile<std::int16_t, std::int16_t>(
        "pcm16-boundaries", tabletfx::audio::AndroidPcmFormat::Int16,
        tabletfx::audio::AndroidPcmFormat::Int16);
    constexpr std::size_t kMeasuredBlocks = 480U;
    constexpr std::size_t kWarmupBlocks = 16U;
    constexpr std::uint32_t kFrames = 128U;
    constexpr double kDeadlineNs = 128.0 / 48000.0 * 1.0e9;
    const auto directory = std::filesystem::temp_directory_path() /
        (std::string("multifx-android-session-bench-") +
         std::to_string(std::chrono::steady_clock::now()
                            .time_since_epoch().count()));
    AndroidSessionRecordingProcessor session;
    ProcessorHarness baseline_processor{0.99F, 0.001F};
    ProcessorHarness capture_processor{0.99F, 0.001F};
    AndroidPcmFloatBridge baseline_bridge;
    AndroidPcmFloatBridge capture_bridge;
    std::array<float, kFrames * 2U> input{};
    std::array<float, kFrames * 2U> output{};
    input.fill(0.1F);
    bool session_ok = session.prepare(48000U, 2U, 2U, test_processor,
                                      &capture_processor) &&
        baseline_bridge.prepare(AndroidPcmFormat::Float32,
                                AndroidPcmFormat::Float32, 2U, 2U, kFrames,
                                test_processor, &baseline_processor) &&
        capture_bridge.prepare(
            AndroidPcmFormat::Float32, AndroidPcmFormat::Float32,
            2U, 2U, kFrames,
            AndroidSessionRecordingProcessor::process_callback, &session);
    std::string error;
    session_ok = session_ok && session.start_recording(directory, error);
    std::vector<double> baseline_samples;
    std::vector<double> capture_samples;
    baseline_samples.reserve(kMeasuredBlocks);
    capture_samples.reserve(kMeasuredBlocks);
    if (session_ok) {
        for (std::size_t block = 0U; block < kWarmupBlocks; ++block) {
            baseline_bridge.process(input.data(), kFrames, output.data(), kFrames);
            capture_bridge.process(input.data(), kFrames, output.data(), kFrames);
        }
        allocation_count.store(0U, std::memory_order_relaxed);
        track_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < kMeasuredBlocks; ++block) {
            auto begin = std::chrono::steady_clock::now();
            baseline_bridge.process(input.data(), kFrames, output.data(), kFrames);
            auto end = std::chrono::steady_clock::now();
            baseline_samples.push_back(static_cast<double>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(end - begin)
                    .count()));
            begin = std::chrono::steady_clock::now();
            capture_bridge.process(input.data(), kFrames, output.data(), kFrames);
            end = std::chrono::steady_clock::now();
            capture_samples.push_back(static_cast<double>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(end - begin)
                    .count()));
        }
        track_allocations.store(false, std::memory_order_release);
    }
    const bool allocation_free =
        allocation_count.load(std::memory_order_relaxed) == 0U;
    if (session.state() == WasapiSessionRecorderState::recording) {
        static_cast<void>(session.request_stop());
        capture_bridge.process(input.data(), 1U, output.data(), 1U);
        session.audio_stopped();
    }
    const bool finalized = session_ok &&
        session.wait_for_completion(std::chrono::seconds(10));
    const auto session_stats = session.stats();
    double baseline_p95_ns = 0.0;
    double capture_p95_ns = 0.0;
    std::size_t capture_deadline_misses = 0U;
    if (!baseline_samples.empty() && !capture_samples.empty()) {
        std::sort(baseline_samples.begin(), baseline_samples.end());
        std::sort(capture_samples.begin(), capture_samples.end());
        baseline_p95_ns = baseline_samples[percentile_index(
            baseline_samples.size(), 95U)];
        capture_p95_ns = capture_samples[percentile_index(
            capture_samples.size(), 95U)];
        capture_deadline_misses = static_cast<std::size_t>(std::count_if(
            capture_samples.begin(), capture_samples.end(),
            [](const double sample) { return sample > kDeadlineNs; }));
        std::printf("ANDROID_SESSION_CAPTURE_BENCH blocks=%zu baseline_p95_ns=%.0f "
                    "capture_p95_ns=%.0f added_ns=%.0f capture_pct=%.5f%% "
                    "added_pct=%.5f%% fixed_bytes=%zu frames=%u dropped=%u "
                    "misses=%zu allocations=%s\n",
                    kMeasuredBlocks, baseline_p95_ns, capture_p95_ns,
                    capture_p95_ns - baseline_p95_ns,
                    capture_p95_ns / kDeadlineNs * 100.0,
                    (capture_p95_ns - baseline_p95_ns) / kDeadlineNs * 100.0,
                    session_stats.fixed_memory_bytes, session_stats.frames,
                    session_stats.dropped_frames, capture_deadline_misses,
                    allocation_free ? "0" : "nonzero");
    }
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return float32_ok && pcm16_ok && session_ok && finalized && allocation_free &&
        capture_deadline_misses == 0U &&
        session_stats.frames == (kWarmupBlocks + kMeasuredBlocks) * kFrames &&
        session_stats.dropped_frames == 0U && !cleanup_error;
}

} // namespace

void* operator new(const std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* const result = std::malloc(size == 0U ? 1U : size)) return result;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    return ::operator new(size);
}

void operator delete(void* const pointer) noexcept { std::free(pointer); }
void operator delete[](void* const pointer) noexcept { std::free(pointer); }
void operator delete(void* const pointer, std::size_t) noexcept { std::free(pointer); }
void operator delete[](void* const pointer, std::size_t) noexcept { std::free(pointer); }

int main(const int argc, char** argv) {
    if (argc > 1 && std::string_view(argv[1]) == "--bench") {
        return run_benchmark() ? 0 : 1;
    }
    bool ok = true;
    ok = test_float32_path_and_chunking() && ok;
    ok = test_pcm16_decode_once() && ok;
    ok = test_pcm16_encode_saturation_and_nonfinite() && ok;
    ok = test_partial_duplex_frames_are_zero_padded() && ok;
    ok = test_channel_layout_and_excess_input() && ok;
    ok = test_invalid_alias_and_oversize_silence() && ok;
    ok = test_oboe_full_duplex_adapter_and_reconnect_signal() && ok;
    ok = test_android_paired_session_recording() && ok;
    ok = test_oboe_factory_opens_output_then_matched_input() && ok;
    if (ok) std::puts("ANDROID_AUDIO_BOUNDARY_TESTS_PASS cases=9");
    return ok ? 0 : 1;
}
