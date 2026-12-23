#pragma once

#include "tabletfx/audio/float_rate_boundary_adapter.hpp"
#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace tabletfx::audio {

// Adapts JACK's planar float32 ports to the prepared preset-graph processor.
// All allocations and graph construction happen in prepare()/request() on the
// control thread. process() only interleaves/deinterleaves float samples and
// calls the shared graph; endpoint ADC/DAC conversion belongs to JACK/device
// boundaries and never occurs between effects.
class LinuxJackPresetGraphBridge final {
public:
    static constexpr std::uint32_t kEngineSampleRateHz = 48000U;
    static constexpr std::size_t kMaximumCallbackFrames = 32768U;
    static constexpr std::uint32_t kMaximumProcessorBlockFrames = 8192U;

    LinuxJackPresetGraphBridge() noexcept = default;
    ~LinuxJackPresetGraphBridge();
    LinuxJackPresetGraphBridge(const LinuxJackPresetGraphBridge&) = delete;
    LinuxJackPresetGraphBridge& operator=(
        const LinuxJackPresetGraphBridge&) = delete;
    LinuxJackPresetGraphBridge(LinuxJackPresetGraphBridge&&) = delete;
    LinuxJackPresetGraphBridge& operator=(LinuxJackPresetGraphBridge&&) = delete;

    // Prepare once before JACK starts invoking process(). Keep this bridge
    // alive while callbacks are active. Rebuild a replacement bridge off the
    // callback and switch ownership at the host boundary if the device format
    // changes.
    [[nodiscard]] bool prepare(
        const preset::PresetDocument& document, std::string_view scene_id,
        std::uint32_t sample_rate_hz, std::uint16_t channels,
        std::size_t capacity_frames, std::string& error);
    [[nodiscard]] bool prepare(
        const preset::PresetDocument& document, std::string_view scene_id,
        std::uint32_t sample_rate_hz, std::uint16_t channels,
        std::size_t capacity_frames,
        const std::filesystem::path& asset_root, std::string& error,
        std::optional<double> input_calibration_reference_db_u = std::nullopt);

    // Build and queue a validated preset or scene on the control thread. A
    // rejected document or tail budget leaves the active graph untouched.
    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy, std::string& error);
    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy,
        const std::filesystem::path& asset_root, std::string& error);
    [[nodiscard]] bool reclaim_retired() noexcept;

    // JACK supplies planar float32; this adapter uses bounded preallocated
    // interleaved float32 buffers to invoke the canonical preset graph. No
    // allocation, lock, logging, I/O, PCM conversion, or graph destruction is
    // performed here.
    void process(const std::array<const float*, 2U>& input_planes,
                 const std::array<float*, 2U>& output_planes,
                 std::uint32_t frames) noexcept;

    [[nodiscard]] bool ready() const noexcept;
    [[nodiscard]] bool callback_failed() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] std::uint32_t sample_rate_hz() const noexcept {
        return sample_rate_hz_;
    }
    [[nodiscard]] bool sample_rate_conversion_active() const noexcept {
        return sample_rate_conversion_active_;
    }
    [[nodiscard]] std::size_t rate_boundary_latency_frames() const noexcept {
        return rate_boundary_latency_frames_;
    }
    [[nodiscard]] std::size_t rate_boundary_memory_bytes() const noexcept {
        return input_rate_adapter_.memory_bytes() +
               output_rate_adapter_.memory_bytes();
    }
    [[nodiscard]] std::uint64_t rate_boundary_underflow_frames() const noexcept {
        return rate_boundary_underflow_frames_.load(std::memory_order_relaxed);
    }
    [[nodiscard]] std::size_t capacity_frames() const noexcept {
        return capacity_frames_;
    }
    [[nodiscard]] std::string_view active_preset_id() const noexcept;
    [[nodiscard]] std::string_view active_scene_id() const noexcept;
    [[nodiscard]] bool set_input_gain_db(float gain_db) noexcept;
    [[nodiscard]] bool set_output_gain_db(float gain_db) noexcept;
    [[nodiscard]] bool set_controller_value(
        std::string_view source_id, float normalized_position) noexcept;
    [[nodiscard]] float input_gain_db() const noexcept;
    [[nodiscard]] float output_gain_db() const noexcept;
    [[nodiscard]] bool set_input_gate_enabled(bool enabled) noexcept;
    [[nodiscard]] bool set_input_gate_threshold_db(float threshold_db) noexcept;
    [[nodiscard]] bool input_gate_enabled() const noexcept;
    [[nodiscard]] float input_gate_threshold_db() const noexcept;
    [[nodiscard]] float take_input_peak() noexcept;
    [[nodiscard]] float take_output_peak() noexcept;
    [[nodiscard]] float output_correlation() const noexcept;
    [[nodiscard]] std::size_t workspace_bytes() const noexcept;
    [[nodiscard]] std::size_t memory_bytes() const noexcept;
    [[nodiscard]] std::uint32_t oversized_callback_count() const noexcept {
        return oversized_callback_count_.load(std::memory_order_relaxed);
    }
    [[nodiscard]] std::uint32_t requested_capacity_frames() const noexcept {
        return requested_capacity_frames_.load(std::memory_order_relaxed);
    }

private:
    void clear_output(const std::array<float*, 2U>& output_planes,
                      std::uint32_t frames) const noexcept;
    void process_rate_converted(
        const std::array<const float*, 2U>& input_planes,
        const std::array<float*, 2U>& output_planes,
        std::uint32_t frames) noexcept;

    std::unique_ptr<WasapiPresetGraphProcessor> processor_;
    std::vector<float> input_interleaved_;
    std::vector<float> output_interleaved_;
    detail::FloatRateBoundaryAdapter input_rate_adapter_;
    detail::FloatRateBoundaryAdapter output_rate_adapter_;
    std::uint32_t sample_rate_hz_ = 0U;
    std::uint16_t channels_ = 0U;
    std::size_t capacity_frames_ = 0U;
    std::size_t rate_input_chunk_frames_ = 0U;
    std::size_t rate_boundary_latency_frames_ = 0U;
    std::size_t startup_silence_remaining_frames_ = 0U;
    bool sample_rate_conversion_active_ = false;
    std::atomic<std::uint32_t> oversized_callback_count_{0U};
    std::atomic<std::uint32_t> requested_capacity_frames_{0U};
    std::atomic<std::uint64_t> rate_boundary_underflow_frames_{0U};
    std::atomic<bool> bridge_callback_failed_{false};
};

} // namespace tabletfx::audio
