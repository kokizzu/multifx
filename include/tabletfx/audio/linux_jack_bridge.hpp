#pragma once

#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <vector>

namespace tabletfx::audio {

// Adapts JACK's planar float32 audio ports to the shared processor's
// interleaved float32 interface. Channel count and sample rate stay unchanged;
// no PCM conversion, channel remapping, or rate conversion occurs here.
// prepare() allocates and configures everything before start. process() is
// bounded, allocation-free, and safe for the JACK process callback.
class LinuxJackAudioBridge final {
public:
    static constexpr std::size_t kMaximumCallbackFrames = 32768U;

    LinuxJackAudioBridge() noexcept = default;

    [[nodiscard]] bool prepare(WasapiLiveEffectId effect,
                               std::uint32_t sample_rate_hz,
                               std::uint16_t channels,
                               std::size_t capacity_frames) noexcept;

    void process(const std::array<const float*, 2U>& input_planes,
                 const std::array<float*, 2U>& output_planes,
                 std::uint32_t frames) noexcept;

    [[nodiscard]] bool ready() const noexcept {
        return processor_ != nullptr && processor_->ready();
    }
    [[nodiscard]] bool callback_failed() const noexcept {
        return processor_ != nullptr && processor_->callback_failed();
    }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] std::uint32_t sample_rate_hz() const noexcept {
        return sample_rate_hz_;
    }
    [[nodiscard]] std::size_t capacity_frames() const noexcept {
        return capacity_frames_;
    }
    [[nodiscard]] std::size_t workspace_bytes() const noexcept;
    [[nodiscard]] std::size_t processor_object_bytes() const noexcept;
    [[nodiscard]] bool selected_effect_state_bytes(
        std::size_t& bytes) const noexcept;
    [[nodiscard]] std::uint32_t oversized_callback_count() const noexcept {
        return oversized_callback_count_.load(std::memory_order_relaxed);
    }
    [[nodiscard]] std::uint32_t requested_capacity_frames() const noexcept {
        return requested_capacity_frames_.load(std::memory_order_relaxed);
    }

private:
    std::unique_ptr<WasapiLiveEffectProcessor> processor_;
    std::vector<float> input_interleaved_;
    std::vector<float> output_interleaved_;
    WasapiLiveEffectId effect_ = WasapiLiveEffectId::clean_boost;
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint16_t channels_ = 0U;
    std::size_t capacity_frames_ = 0U;
    std::atomic<std::uint32_t> oversized_callback_count_{0U};
    std::atomic<std::uint32_t> requested_capacity_frames_{0U};
};

} // namespace tabletfx::audio
