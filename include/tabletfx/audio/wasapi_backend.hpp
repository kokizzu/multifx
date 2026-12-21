#pragma once

#include "tabletfx/audio/float_rate_boundary_adapter.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

namespace tabletfx::audio {

namespace detail {

// Bound the output scratch for one input chunk, including the converter's
// reported lookahead. Device rates are validated by the adapter (8–192 kHz),
// so capture expansion to the 48 kHz engine is at most 6x.
[[nodiscard]] constexpr std::size_t rate_boundary_output_capacity(
    std::size_t input_frames, std::uint32_t input_rate_hz,
    std::uint32_t output_rate_hz,
    std::size_t lookahead_output_frames) noexcept {
    if (input_rate_hz == 0U || output_rate_hz == 0U) return 0U;
    const std::uint64_t scaled_frames =
        static_cast<std::uint64_t>(input_frames) * output_rate_hz;
    const std::uint64_t expanded_frames =
        scaled_frames / input_rate_hz +
        (scaled_frames % input_rate_hz == 0U ? 0U : 1U);
    return static_cast<std::size_t>(expanded_frames) +
           lookahead_output_frames;
}

// Drain every currently available frame. This is shared by the backend and
// tests so large expansion ratios cannot silently truncate a capture packet.
template <typename Consume>
[[nodiscard]] std::size_t drain_rate_boundary(
    FloatRateBoundaryAdapter& adapter, float* scratch,
    std::size_t scratch_frames, Consume&& consume) noexcept {
    if (scratch == nullptr || scratch_frames == 0U) return 0U;
    std::size_t total_frames = 0U;
    while (true) {
        const std::size_t frames = adapter.pull(scratch, scratch_frames);
        if (frames == 0U) break;
        consume(scratch, frames);
        total_frames += frames;
    }
    return total_frames;
}

enum class SharedModePeriodInitStatus : std::uint8_t {
    not_attempted,
    attempted_but_failed,
};

[[nodiscard]] constexpr bool
legacy_fallback_requires_new_audio_client(
    SharedModePeriodInitStatus status) noexcept {
    return status == SharedModePeriodInitStatus::attempted_but_failed;
}

// IAudioClient3 requires a fundamental-period multiple within the engine's
// advertised minimum and maximum. Choose the nearest valid period; ties prefer
// the shorter period to keep latency low. See Microsoft's
// https://learn.microsoft.com/windows/win32/api/audioclient/nf-audioclient-iaudioclient3-initializesharedaudiostream
// and https://learn.microsoft.com/windows/win32/api/audioclient/nf-audioclient-iaudioclient3-getsharedmodeengineperiod
[[nodiscard]] constexpr std::uint32_t choose_shared_mode_period_frames(
    std::uint32_t preferred_frames, std::uint32_t fundamental_frames,
    std::uint32_t minimum_frames, std::uint32_t maximum_frames) noexcept {
    if (fundamental_frames == 0 || minimum_frames == 0 ||
        maximum_frames < minimum_frames) {
        return 0;
    }

    const auto fundamental = static_cast<std::uint64_t>(fundamental_frames);
    const auto minimum = static_cast<std::uint64_t>(minimum_frames);
    const auto maximum = static_cast<std::uint64_t>(maximum_frames);
    const auto first_valid =
        ((minimum + fundamental - 1U) / fundamental) * fundamental;
    const auto last_valid = (maximum / fundamental) * fundamental;
    if (first_valid > last_valid) return 0;

    auto target = static_cast<std::uint64_t>(preferred_frames);
    if (target < first_valid) target = first_valid;
    if (target > last_valid) target = last_valid;

    const auto lower = (target / fundamental) * fundamental;
    const auto upper = lower + fundamental;
    if (lower < first_valid) {
        return static_cast<std::uint32_t>(first_valid);
    }
    if (upper > last_valid) {
        return static_cast<std::uint32_t>(lower);
    }

    const auto distance_to_lower = target - lower;
    const auto distance_to_upper = upper - target;
    return static_cast<std::uint32_t>(
        distance_to_lower <= distance_to_upper ? lower : upper);
}

} // namespace detail

struct WasapiConfig {
    // Maximum frames passed to one processing callback. Device event sizes may
    // differ; larger events are split into bounded calls of at most this size.
    std::uint32_t max_block_frames = 128;
};

struct WasapiRuntimeInfo {
    static constexpr std::size_t kCaptureEndpointIdUtf8Capacity = 512U;

    std::uint32_t sample_rate_hz = 0;
    std::uint32_t max_block_frames = 0;
    std::uint16_t input_channels = 0;
    std::uint16_t output_channels = 0;
    // Opaque UTF-8 MMDevice ID for the capture endpoint actually opened.
    // Empty means identity lookup failed and must keep profile calibration
    // neutral; this identifier is control-thread metadata, not callback data.
    std::array<char, kCaptureEndpointIdUtf8Capacity> capture_endpoint_id_utf8{};
    std::uint16_t capture_endpoint_id_utf8_length = 0U;

    [[nodiscard]] std::string_view capture_endpoint_identity() const noexcept {
        if (capture_endpoint_id_utf8_length > capture_endpoint_id_utf8.size()) return {};
        return {capture_endpoint_id_utf8.data(), capture_endpoint_id_utf8_length};
    }
};

struct WasapiCounters {
    std::uint64_t capture_underrun_blocks = 0;
    std::uint64_t capture_overrun_frames = 0;
};

// The callback runs on the WASAPI event thread. It must be noexcept, bounded,
// and must not allocate, lock, wait, log, access files/network, or call UI code.
// Input and output are interleaved float32 buffers. Missing capture frames are
// zero-filled; output is cleared before every callback invocation.
using WasapiProcessCallback = void (*)(void* context,
                                       const float* input_interleaved,
                                       std::uint16_t input_channels,
                                       float* output_interleaved,
                                       std::uint16_t output_channels,
                                       std::uint32_t frames) noexcept;

// Windows backend: default capture/render endpoints in shared mode. On Windows
// 10+, it requests the valid IAudioClient3 shared-engine period closest to 128
// frames when available, then falls back to the system-selected event period.
// It accepts endpoint mix formats at different rates, decodes supported PCM /
// float once at capture, resamples only at the input boundary to a 48 kHz
// float32 engine rate, and resamples / encodes once at final render. The
// bounded sinc converters are prepared before streaming and allocate nothing
// in their audio-thread push/pull path. Device selection, exclusive mode, and
// real-device latency measurement remain later platform work.
class WasapiBackend final {
public:
    WasapiBackend();
    ~WasapiBackend();

    WasapiBackend(const WasapiBackend&) = delete;
    WasapiBackend& operator=(const WasapiBackend&) = delete;
    WasapiBackend(WasapiBackend&&) = delete;
    WasapiBackend& operator=(WasapiBackend&&) = delete;

    // Opens the default microphone/input and render/output endpoints and starts
    // event-driven streams. The callback always receives 48 kHz float32 blocks;
    // device-rate conversion is confined to the capture/render boundaries.
    // Returns false with error_message() populated if the route cannot open.
    [[nodiscard]] bool start(const WasapiConfig& config,
                             WasapiProcessCallback callback,
                             void* context) noexcept;
    void stop() noexcept;

    [[nodiscard]] bool running() const noexcept;
    [[nodiscard]] WasapiRuntimeInfo runtime_info() const noexcept;
    [[nodiscard]] WasapiCounters counters() const noexcept;
    [[nodiscard]] std::string error_message() const;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace tabletfx::audio
