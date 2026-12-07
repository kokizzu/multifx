#pragma once

#include <cstdint>
#include <memory>
#include <string>

namespace tabletfx::audio {

namespace detail {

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
    std::uint32_t sample_rate_hz = 0;
    std::uint32_t max_block_frames = 0;
    std::uint16_t input_channels = 0;
    std::uint16_t output_channels = 0;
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
// It accepts the endpoint mix formats when both use the same sample rate and
// converts supported PCM/float samples to/from float32. Device selection,
// sample-rate conversion, exclusive mode, and real-device latency measurement
// are intentionally left to later platform work.
class WasapiBackend final {
public:
    WasapiBackend();
    ~WasapiBackend();

    WasapiBackend(const WasapiBackend&) = delete;
    WasapiBackend& operator=(const WasapiBackend&) = delete;
    WasapiBackend(WasapiBackend&&) = delete;
    WasapiBackend& operator=(WasapiBackend&&) = delete;

    // Opens the default microphone/input and render/output endpoints and starts
    // event-driven streams. Returns false with error_message() populated if
    // the route cannot be opened or the endpoints use different sample rates.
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
