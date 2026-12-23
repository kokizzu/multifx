#pragma once

#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/audio/wasapi_backend.hpp"

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <string_view>

namespace tabletfx::audio {

// Portable float32 adapter between the WASAPI callback and the prepared
// versioned preset graph. Configure/load/request/reclaim belong to one control
// thread. The callback only maps channels and processes existing float buffers.
class WasapiPresetGraphProcessor final {
public:
    WasapiPresetGraphProcessor();
    ~WasapiPresetGraphProcessor();
    WasapiPresetGraphProcessor(const WasapiPresetGraphProcessor&) = delete;
    WasapiPresetGraphProcessor& operator=(const WasapiPresetGraphProcessor&) = delete;
    WasapiPresetGraphProcessor(WasapiPresetGraphProcessor&&) = delete;
    WasapiPresetGraphProcessor& operator=(WasapiPresetGraphProcessor&&) = delete;

    // Call after opening WASAPI, while callbacks dry-through, and before the
    // control thread publishes the preset as ready. The document and graph are
    // fully prepared here, outside the callback.
    [[nodiscard]] bool configure_initial(
        const preset::PresetDocument& document, std::string_view scene_id,
        const WasapiRuntimeInfo& runtime, std::string& error,
        std::optional<double> input_calibration_reference_db_u = std::nullopt);
    [[nodiscard]] bool configure_initial(
        const preset::PresetDocument& document, std::string_view scene_id,
        const WasapiRuntimeInfo& runtime,
        const std::filesystem::path& asset_root, std::string& error,
        std::optional<double> input_calibration_reference_db_u = std::nullopt);

    // Build the requested preset/scene on the control thread, then hand it to
    // audio at the next block boundary. The caller chooses tail policy.
    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy, std::string& error);
    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy,
        const std::filesystem::path& asset_root, std::string& error);

    // Reclaim a retired graph on the same control thread that requests changes.
    [[nodiscard]] bool reclaim_retired() noexcept;

    [[nodiscard]] bool process(
        const float* input_interleaved, std::uint16_t input_channels,
        float* output_interleaved, std::uint16_t output_channels,
        std::uint32_t frames) noexcept;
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
    // Peak is measured after graph processing and any final WASAPI channel map.
    [[nodiscard]] float take_output_peak() noexcept;
    // Graph-output correlation, before any host-side output channel mapping.
    [[nodiscard]] float output_correlation() const noexcept;
    static void process_callback(
        void* context, const float* input_interleaved,
        std::uint16_t input_channels, float* output_interleaved,
        std::uint16_t output_channels, std::uint32_t frames) noexcept;

    [[nodiscard]] bool ready() const noexcept;
    [[nodiscard]] bool callback_failed() const noexcept;
    [[nodiscard]] std::string_view active_preset_id() const noexcept;
    [[nodiscard]] std::string_view active_scene_id() const noexcept;
    [[nodiscard]] std::size_t memory_bytes() const noexcept;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace tabletfx::audio
