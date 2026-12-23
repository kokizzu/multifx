#pragma once

#include "tabletfx/audio/android_pcm_float_bridge.hpp"
#include "tabletfx/audio/wasapi_session_recorder.hpp"

#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <string>

namespace tabletfx::audio {

// Decorates the existing Android float processor with opt-in paired session
// capture. Pass process_callback and this object as the Oboe adapter's callback
// and context. prepare/start/stop/wait are control-thread operations; only
// process_callback runs in the audio callback.
class AndroidSessionRecordingProcessor final {
public:
    explicit AndroidSessionRecordingProcessor(
        std::size_t ring_capacity_frames =
            PairedSessionRecorder::kDefaultRingCapacityFrames) noexcept;
    AndroidSessionRecordingProcessor(
        const AndroidSessionRecordingProcessor&) = delete;
    AndroidSessionRecordingProcessor& operator=(
        const AndroidSessionRecordingProcessor&) = delete;

    [[nodiscard]] bool prepare(
        std::uint32_t sample_rate_hz, std::uint16_t input_channels,
        std::uint16_t output_channels, AndroidFloatProcessorCallback processor,
        void* processor_context) noexcept;

    // Storage is allocated and the writer thread starts here, off callback.
    // The idle path owns no paired-recorder ring or writer buffers.
    [[nodiscard]] bool start_recording(const std::filesystem::path& directory,
                                       std::string& error);
    [[nodiscard]] bool request_stop() noexcept;

    // Call after the Oboe pair has stopped so a pending take can be finalized
    // even when no further callbacks will arrive. Waiting is control-thread
    // work and must never run from an Oboe callback.
    void audio_stopped() noexcept;
    [[nodiscard]] bool wait_for_completion(
        std::chrono::milliseconds timeout) noexcept;

    [[nodiscard]] WasapiSessionRecorderState state() const noexcept;
    [[nodiscard]] WasapiSessionRecorderStats stats() const noexcept;
    [[nodiscard]] std::array<std::filesystem::path, 2U> output_paths() const;
    [[nodiscard]] std::filesystem::path manifest_path() const;
    [[nodiscard]] std::filesystem::path project_path() const;
    [[nodiscard]] std::string error_message() const;

    static void process_callback(
        void* context, const float* input_interleaved,
        std::uint16_t input_channels, float* output_interleaved,
        std::uint16_t output_channels, std::uint32_t frames) noexcept;

private:
    std::size_t ring_capacity_frames_ = 0U;
    AndroidFloatProcessorCallback processor_ = nullptr;
    void* processor_context_ = nullptr;
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint16_t input_channels_ = 0U;
    std::uint16_t output_channels_ = 0U;
    bool prepared_ = false;
    std::unique_ptr<PairedSessionRecorder> recorder_;
    std::atomic<PairedSessionRecorder*> callback_recorder_{nullptr};
};

} // namespace tabletfx::audio
