#pragma once

#include "tabletfx/audio/wasapi_backend.hpp"

#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace tabletfx::audio {

// Bounded single-producer/single-consumer ring for paired graph-boundary audio.
// Each frame is stored as dry channels followed by processed channels. A full
// ring accepts only the available prefix; the producer must seal the take and
// must never discard older frames.
class PairedAudioSpscRing final {
public:
    PairedAudioSpscRing(std::size_t capacity_frames,
                        std::uint16_t dry_channels,
                        std::uint16_t processed_channels);

    PairedAudioSpscRing(const PairedAudioSpscRing&) = delete;
    PairedAudioSpscRing& operator=(const PairedAudioSpscRing&) = delete;

    [[nodiscard]] std::size_t write(const float* dry_interleaved,
                                    const float* processed_interleaved,
                                    std::uint32_t frames) noexcept;
    [[nodiscard]] std::size_t write_planar(
        const float* const* dry_planes, const float* const* processed_planes,
        std::uint32_t frames) noexcept;
    [[nodiscard]] std::size_t read(float* paired_interleaved,
                                   std::size_t max_frames) noexcept;
    void reset() noexcept;

    [[nodiscard]] std::size_t capacity_frames() const noexcept {
        return capacity_frames_;
    }
    [[nodiscard]] std::size_t channels_per_frame() const noexcept {
        return static_cast<std::size_t>(dry_channels_) + processed_channels_;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return samples_.capacity() * sizeof(float);
    }
    [[nodiscard]] std::uint32_t queued_frames() const noexcept;

private:
    std::vector<float> samples_;
    std::size_t capacity_frames_ = 0U;
    std::size_t capacity_mask_ = 0U;
    std::uint16_t dry_channels_ = 0U;
    std::uint16_t processed_channels_ = 0U;
    std::atomic<std::uint32_t> write_sequence_{0U};
    std::atomic<std::uint32_t> read_sequence_{0U};
};

enum class WasapiSessionRecorderState : std::uint8_t {
    unconfigured,
    ready,
    starting,
    recording,
    sealed,
    finalizing,
    complete,
    failed,
};

struct WasapiSessionRecorderStats {
    WasapiSessionRecorderState state =
        WasapiSessionRecorderState::unconfigured;
    std::uint32_t frames = 0U;
    std::uint32_t dropped_frames = 0U;
    std::size_t ring_memory_bytes = 0U;
    // Ring, conversion scratch, and the two supplied stdio buffers; excludes
    // worker thread stack and filesystem/runtime metadata.
    std::size_t fixed_memory_bytes = 0U;
    double worker_write_ms = 0.0;
};

// Records pre-effect graph input and final processed graph output at a shared
// float32 boundary. A callback only copies into a fixed SPSC ring; a separate
// worker writes two PCM16 WAV files. WASAPI supplies interleaved blocks and
// JACK supplies native planar device-rate buffers.
class WasapiSessionRecorder final {
public:
    static constexpr std::size_t kDefaultRingCapacityFrames = 65536U;
    static constexpr std::uint32_t kMaximumCallbackFrames = 128U;
    static constexpr std::uint32_t kMaximumPlanarCallbackFrames = 32768U;
    static constexpr std::uint32_t kDefaultMaximumSeconds = 300U;

    explicit WasapiSessionRecorder(
        std::size_t ring_capacity_frames = kDefaultRingCapacityFrames);
    ~WasapiSessionRecorder();

    WasapiSessionRecorder(const WasapiSessionRecorder&) = delete;
    WasapiSessionRecorder& operator=(const WasapiSessionRecorder&) = delete;

    // Allocates route-sized buffers before recording becomes available.
    [[nodiscard]] bool configure_route(
        std::uint32_t sample_rate_hz, std::uint16_t dry_channels,
        std::uint16_t processed_channels,
        std::uint32_t maximum_frames = 0U) noexcept;

    // Creates unique temporary files with exclusive-create semantics. Final
    // .wav names are published without replacing any existing file.
    [[nodiscard]] bool start_recording(const std::filesystem::path& directory,
                                       std::string& error);
    [[nodiscard]] bool request_stop() noexcept;

    // Call only after the audio backend has stopped and the callback is quiescent.
    void audio_stopped() noexcept;
    [[nodiscard]] bool wait_for_completion(
        std::chrono::milliseconds timeout) noexcept;

    // Callback-side operation: fixed work, no allocations, locks, waits, file
    // access, or logging. Seals the take at the first missing frame on overflow.
    void append_block(const float* dry_interleaved,
                      std::uint16_t dry_channels,
                      const float* processed_interleaved,
                      std::uint16_t processed_channels,
                      std::uint32_t frames) noexcept;
    void append_planar_block(const float* const* dry_planes,
                             std::uint16_t dry_channels,
                             const float* const* processed_planes,
                             std::uint16_t processed_channels,
                             std::uint32_t frames) noexcept;

    [[nodiscard]] WasapiSessionRecorderStats stats() const noexcept;
    [[nodiscard]] WasapiSessionRecorderState state() const noexcept {
        return state_.load(std::memory_order_acquire);
    }
    [[nodiscard]] std::string error_message() const;
    [[nodiscard]] std::array<std::filesystem::path, 2U> output_paths() const;
    [[nodiscard]] std::filesystem::path manifest_path() const;
    [[nodiscard]] std::filesystem::path project_path() const;

private:
    class Writer;

    void worker_main() noexcept;
    void set_failure(std::string message) noexcept;

    const std::size_t ring_capacity_frames_;
    std::unique_ptr<PairedAudioSpscRing> ring_;
    std::vector<float> worker_scratch_;
    std::vector<std::int16_t> dry_pcm_scratch_;
    std::vector<std::int16_t> processed_pcm_scratch_;
    std::unique_ptr<Writer> writer_;
    std::thread worker_;
    mutable std::mutex control_mutex_;
    std::atomic<WasapiSessionRecorderState> state_{
        WasapiSessionRecorderState::unconfigured};
    std::atomic<bool> stop_requested_{false};
    std::atomic<std::uint32_t> frames_written_{0U};
    std::atomic<std::uint32_t> dropped_frames_{0U};
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint32_t maximum_frames_ = 0U;
    std::uint16_t dry_channels_ = 0U;
    std::uint16_t processed_channels_ = 0U;
    std::atomic<std::uint64_t> worker_write_nanoseconds_{0U};
    std::string error_message_;
    std::array<std::filesystem::path, 2U> output_paths_{};
    std::filesystem::path manifest_path_;
    std::filesystem::path project_path_;
};

using PairedSessionRecorder = WasapiSessionRecorder;

struct WasapiSessionRecordingCallbackContext {
    WasapiProcessCallback processor_callback = nullptr;
    void* processor_context = nullptr;
    WasapiSessionRecorder* recorder = nullptr;

    static void process_callback(void* context,
                                 const float* input_interleaved,
                                 std::uint16_t input_channels,
                                 float* output_interleaved,
                                 std::uint16_t output_channels,
                                 std::uint32_t frames) noexcept;
};

static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
              "WASAPI paired recording counters must be lock-free");
static_assert(std::atomic<bool>::is_always_lock_free,
              "WASAPI paired recording stop flags must be lock-free");
static_assert(std::atomic<WasapiSessionRecorderState>::is_always_lock_free,
              "WASAPI paired recording state must be lock-free");

} // namespace tabletfx::audio
