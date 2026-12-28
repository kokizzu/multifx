#pragma once

#include "tabletfx/audio/output_dsp.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <optional>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

namespace tabletfx::audio::preset {

inline constexpr std::uint32_t kCurrentSchemaVersion = 13U;
inline constexpr std::size_t kMaxDocumentBytes = 1024U * 1024U;
inline constexpr std::size_t kMaxJsonDepth = 32U;
inline constexpr std::size_t kMaxStages = 18U;
inline constexpr std::size_t kMaxParametersPerStage = 64U;
inline constexpr std::size_t kMaxAssets = 32U;
inline constexpr std::size_t kMaxControllers = 64U;
inline constexpr std::size_t kMaxScenes = 16U;
inline constexpr std::size_t kMaxOverridesPerScene = kMaxStages;
inline constexpr std::size_t kMaxParametersPerOverride = 64U;
// Four fully editable lines, time LFOs and topology-specific controls.
inline constexpr std::size_t kMultiDelayParameters = 128U;
// Plex Matrix Delay preserves every global and all eight line controls.
inline constexpr std::size_t kPlexDelayParameters = 104U;
constexpr std::size_t parameter_limit(std::string_view effect_id,
                                      std::size_t ordinary_limit = kMaxParametersPerStage) {
    return effect_id == "multi-delay" ? kMultiDelayParameters :
           effect_id == "plex-delay" ? kPlexDelayParameters : ordinary_limit;
}
inline constexpr std::size_t kMaxTotalParameterValues = 4096U;

enum class ChannelLayout : std::uint8_t {
    mono,
    stereo,
};

enum class QualityProfile : std::uint8_t {
    low_latency,
    balanced,
    high_quality,
};

enum class ParameterType : std::uint8_t {
    number,
    integer,
    boolean,
    choice,
    string,
    asset,
};

using ParameterValue = std::variant<double, std::int64_t, bool, std::string>;

struct Parameter {
    std::string id;
    ParameterType type = ParameterType::number;
    ParameterValue value = 0.0;

    bool operator==(const Parameter&) const = default;
};

struct Stage {
    std::string id;
    std::string effect_id;
    std::uint32_t effect_version = 1U;
    bool enabled = false;
    std::vector<Parameter> parameters;
    // ThreeBandDrive v2 stores its optional bounded mono FIR inline. At most
    // 512 taps are accepted and scene overrides can change enable state only.
    // A nonempty FIR must record the exact sample rate for which it was made.
    std::vector<float> cabinet_fir_coefficients;
    std::uint32_t cabinet_fir_sample_rate_hz = 0U;

    bool operator==(const Stage&) const = default;
};

struct Routing {
    ChannelLayout input_layout = ChannelLayout::stereo;
    ChannelLayout output_layout = ChannelLayout::stereo;

    bool operator==(const Routing&) const = default;
};

struct Tempo {
    double bpm = 120.0;
    bool sync = false;

    bool operator==(const Tempo&) const = default;
};

struct Quality {
    QualityProfile profile = QualityProfile::balanced;
    std::uint8_t oversampling = 1U;

    bool operator==(const Quality&) const = default;
};

enum class AssetKind : std::uint8_t {
    nam_model,
    impulse_response,
    loop_audio,
    other,
};

struct AssetProvenance {
    std::string origin;
    std::string license;
    std::string attribution;

    bool operator==(const AssetProvenance&) const = default;
};

struct AssetRef {
    std::string id;
    AssetKind kind = AssetKind::other;
    std::string relative_path;
    std::string sha256;
    AssetProvenance provenance;

    bool operator==(const AssetRef&) const = default;
};

enum class ControllerCurve : std::uint8_t {
    linear,
};

struct ControllerAssignment {
    std::string id;
    std::string source_id;
    std::string target_stage_id;
    std::string target_parameter_id;
    double minimum = 0.0;
    double maximum = 1.0;
    ControllerCurve curve = ControllerCurve::linear;
    bool inverted = false;

    bool operator==(const ControllerAssignment&) const = default;
};

struct SceneOverride {
    std::string stage_id;
    std::optional<bool> enabled;
    std::vector<Parameter> parameters;

    bool operator==(const SceneOverride&) const = default;
};

struct Scene {
    std::string id;
    std::string name;
    std::vector<SceneOverride> overrides;
    std::optional<OutputDspSettings> output_dsp;

    bool operator==(const Scene&) const = default;
};

struct PresetDocument {
    std::uint32_t schema_version = kCurrentSchemaVersion;
    std::string id;
    std::string name;
    std::uint64_t revision = 1U;
    Routing routing;
    Tempo tempo;
    Quality quality;
    OutputDspSettings output_dsp;
    std::vector<Stage> stages;
    std::vector<AssetRef> assets;
    std::vector<ControllerAssignment> controllers;
    std::vector<Scene> scenes;

    bool operator==(const PresetDocument&) const = default;
};

// v1–v10 documents are accepted for import and migrated in memory to v11.
// Effect-specific additions use effect_version unless the document shape changes.
bool validate(const PresetDocument& document, std::string& error);
// Changes a base-stage bypass value or writes a scene-specific enabled
// override. The document is left unchanged when the scene/stage is missing or
// the resulting document fails validation.
bool set_stage_enabled(PresetDocument& document, std::string_view scene_id,
                       std::string_view stage_id, bool enabled,
                       std::string& error);
// Updates an existing typed parameter on a base stage or records a
// scene-specific override. The document is left unchanged when references or
// parameter types are invalid, or when the resulting document fails validation.
bool set_stage_parameter(PresetDocument& document, std::string_view scene_id,
                         std::string_view stage_id,
                         const Parameter& parameter, std::string& error);
// Updates the root output-DSP settings or one scene's complete output-DSP
// override. The document remains unchanged if the target or settings are invalid.
bool set_output_dsp(PresetDocument& document, std::string_view scene_id,
                    const OutputDspSettings& settings, std::string& error);
// Creates an empty scene without changing existing stages, assets, controllers,
// or scene overrides. Invalid IDs/names and capacity failures leave the
// document unchanged.
bool create_scene(PresetDocument& document, std::string_view scene_id,
                  std::string_view name, std::string& error);
// Moves a stage to a final zero-based position while preserving its stable ID
// and all scene references. Invalid requests leave the document unchanged.
bool move_stage(PresetDocument& document, std::string_view stage_id,
                std::size_t target_index, std::string& error);
// Inserts a new stage at a zero-based position from 0 through stages.size().
// The candidate document is validated before commit; invalid requests leave
// all stage, asset, controller, and scene data unchanged.
bool insert_stage(PresetDocument& document, Stage stage,
                  std::size_t target_index, std::string& error);
// Removes a stage and its scene overrides and controller assignments. Asset
// references are document-scoped and remain unchanged. Invalid requests leave
// the document unchanged.
bool remove_stage(PresetDocument& document, std::string_view stage_id,
                  std::string& error);
bool parse(std::string_view json_text, PresetDocument& document,
           std::string& error);
bool serialize(const PresetDocument& document, std::string& json_text,
               std::string& error);
bool load_file(const std::filesystem::path& path, PresetDocument& document,
               std::string& error);

// Writes a same-directory temporary and atomically replaces the destination
// where the platform supports it. When replacing an existing file, it first
// retains a unique .bak sibling; the backup path is returned when requested.
bool save_atomic(const std::filesystem::path& path,
                 const PresetDocument& document,
                 std::filesystem::path* backup_path,
                 std::string& error);
// Atomically writes a bounded JSON text file and optionally returns the backup
// path used when replacing an existing file.
bool save_text_atomic(const std::filesystem::path& path,
                      std::string_view json_text,
                      std::filesystem::path* backup_path,
                      std::string& error);
// Writes bounded JSON to a separate path, refusing to replace a protected
// source and retaining the same prior-file backup policy as preset saves.
bool save_text_as_file(
    const std::filesystem::path& destination, std::string_view json_text,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error);

// Safe Save As rejects destinations that resolve to any currently loaded
// source file. Existing separate destinations retain save_atomic's backup.
bool validate_save_as_destination(
    const std::filesystem::path& destination,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error);
bool save_as_file(
    const std::filesystem::path& destination,
    const PresetDocument& document,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error);

} // namespace tabletfx::audio::preset
