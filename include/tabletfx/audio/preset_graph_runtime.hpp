#pragma once

#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <string_view>

namespace tabletfx::audio {

// Control-thread preset construction and callback-safe graph handoff for the
// currently supported native preset subset. All documents are validated and
// every processor is built before request() publishes a graph to audio.
class PresetGraphRuntime final {
public:
    // Configure/load/request/reclaim and the diagnostic string/memory accessors
    // belong to one control thread. Audio-thread methods are process() and
    // phrase_transport() and shuffle_transport().
    // request() and reclaim_retired() may run alongside it after setup. Stop
    // callbacks before destroying or reconfiguring the runtime.
    enum class PhraseCommand { Record, Stop, Play, Overdub };
    // Audio thread only, between process calls on a stable graph. New graphs
    // start empty. Commands and captured audio never travel with the preset.
    [[nodiscard]] bool phrase_transport(PhraseCommand command) noexcept;
    enum class ShuffleCommand { Record, Finish, Play, Stop, Randomize, Clear };
    [[nodiscard]] bool shuffle_transport(ShuffleCommand command) noexcept;

    PresetGraphRuntime();
    ~PresetGraphRuntime();
    PresetGraphRuntime(const PresetGraphRuntime&) = delete;
    PresetGraphRuntime& operator=(const PresetGraphRuntime&) = delete;
    PresetGraphRuntime(PresetGraphRuntime&&) = delete;
    PresetGraphRuntime& operator=(PresetGraphRuntime&&) = delete;

    // Configure workspaces before playback. This first runtime supports mono
    // or stereo, matching input/output layouts, and bounded host blocks.
    [[nodiscard]] bool configure(float sample_rate_hz, std::uint16_t channels,
                                 std::size_t max_block_frames,
                                 std::string& error,
                                 std::optional<double>
                                     input_calibration_reference_db_u = std::nullopt);

    // Build and install the initial graph before the callback starts. An empty
    // scene ID selects the preset's base stage values.
    [[nodiscard]] bool load_initial(const preset::PresetDocument& document,
                                    std::string_view scene_id,
                                    std::string& error);

    // NAM stages resolve their AssetRef path beneath asset_root. The root is
    // normally the preset file's parent directory. Canonical resolution keeps
    // symlinks from escaping that directory, and the asset SHA-256 is verified
    // against the exact bytes loaded by the NAM runtime. Other presets may use
    // the overload above and need no filesystem path.
    [[nodiscard]] bool load_initial(
        const preset::PresetDocument& document, std::string_view scene_id,
        const std::filesystem::path& asset_root, std::string& error);

    // Validate and build off callback, then submit a prepared graph. The
    // active graph remains intact if parsing, mapping, allocation, or handoff
    // validation fails. Call reclaim_retired() from a control thread after the
    // fade/tail completes before submitting another graph. A drain policy must
    // allow outgoing serial Delay repeat leads, configured Dattorro decay and
    // pre-delay, the quiet window, and the final tail ramp, or request() fails
    // without a swap. Reverb decay expands the maximum bound, not the quiet
    // window, so a genuinely quiet tank can retire early.
    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy, std::string& error);

    [[nodiscard]] bool request(
        const preset::PresetDocument& document, std::string_view scene_id,
        GraphTailPolicy tail_policy,
        const std::filesystem::path& asset_root, std::string& error);

    // Operates on the host's canonical float32 stream. Endpoint PCM is decoded
    // once before this graph and encoded once after it; effects never add
    // device-format conversions between stages. No allocation, locks, file
    // I/O, or graph lifetime changes occur here. Input/output must have the
    // configured channel count and no larger than the preallocated maximum.
    [[nodiscard]] bool process(std::span<const float> input,
                               std::span<float> output) noexcept;

    // Global route levels are independent of saved preset/scene state. These
    // setters may run on a control thread while process() runs; the target is
    // published as a lock-free scalar and reaches the signal over a 10 ms ramp.
    // Values are clamped to the browser host range of -24…+12 dB. Unity is the
    // default, and no extra sample workspace or algorithmic latency is added.
    [[nodiscard]] bool set_input_gain_db(float gain_db) noexcept;
    [[nodiscard]] bool set_output_gain_db(float gain_db) noexcept;
    [[nodiscard]] float input_gain_db() const noexcept;
    [[nodiscard]] float output_gain_db() const noexcept;

    // Control-thread setter: publish a normalized 0..1 position for every
    // saved controller assignment with this exact source ID. Supported target
    // controls are applied on the next audio block through their own smoothing;
    // this call performs no allocation or graph rebuild. Returns false for an
    // invalid position or a source absent from the active and pending presets.
    // The initial runtime subset supports Clean Boost and Grunt Boost gain.
    [[nodiscard]] bool set_controller_value(
        std::string_view source_id, float normalized_position) noexcept;

    // The independent global gate runs after input trim and before the
    // replaceable preset graph. It defaults off at -62 dB and clamps finite
    // thresholds to -80…-20 dB. Peak reads consume the held maximum since the
    // prior read: input is measured after trim/before gating, and output after
    // graph processing and global output gain. Hosts with later route stages
    // must measure again at their actual final output boundary.
    [[nodiscard]] bool set_input_gate_enabled(bool enabled) noexcept;
    [[nodiscard]] bool set_input_gate_threshold_db(float threshold_db) noexcept;
    [[nodiscard]] bool input_gate_enabled() const noexcept;
    [[nodiscard]] float input_gate_threshold_db() const noexcept;
    [[nodiscard]] float take_input_peak() noexcept;
    [[nodiscard]] float take_output_peak() noexcept;
    // 300 ms smoothed correlation at the final preset-graph Float32 output.
    [[nodiscard]] float output_correlation() const noexcept;

    // Control-thread reclamation. Returns true only when a fully retired old
    // graph was removed from the handoff and destroyed off callback.
    [[nodiscard]] bool reclaim_retired() noexcept;

    [[nodiscard]] RealtimeEffectGraphSwitcher::State state() const noexcept;
    [[nodiscard]] std::string_view active_preset_id() const noexcept;
    [[nodiscard]] std::string_view active_scene_id() const noexcept;
    [[nodiscard]] std::size_t active_graph_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t pending_graph_memory_bytes() const noexcept;
    // Known object, processor, and workspace bytes. Allocator metadata and
    // external library/runtime overhead are excluded.
    [[nodiscard]] std::size_t memory_bytes() const noexcept;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace tabletfx::audio
