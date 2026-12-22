#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>

namespace tabletfx::nam {

enum class ArchitectureId {
    WaveNet,
    Lstm,
    ConvNet,
    Linear,
    Sequential,
    SlimmableContainer,
    Unknown,
};

enum class InspectionErrorCode {
    IoFailure,
    FileTooLarge,
    MalformedJson,
    MissingField,
    DuplicateKey,
    InvalidFieldType,
    InvalidNumber,
    InvalidWeight,
    InvalidSampleRate,
    InvalidMetadata,
    DepthLimitExceeded,
    TokenLimitExceeded,
    MemberLimitExceeded,
    StringLimitExceeded,
    WeightLimitExceeded,
};

class InspectionError final : public std::runtime_error {
public:
    InspectionError(InspectionErrorCode code, const char* message);

    [[nodiscard]] InspectionErrorCode code() const noexcept;

private:
    InspectionErrorCode code_;
};

struct InspectionLimits {
    std::size_t max_file_bytes = 64U * 1024U * 1024U;
    std::size_t max_weight_count = 8U * 1024U * 1024U;
    std::size_t max_json_values = 8U * 1024U * 1024U + 4096U;
    std::size_t max_depth = 64U;
    std::size_t max_object_members = 1024U;
    std::size_t max_key_bytes = 128U;
    std::size_t max_string_bytes = 8192U;
    double min_sample_rate_hz = 8000.0;
    double max_sample_rate_hz = 384000.0;
};

struct ModelMetadata {
    std::optional<std::string> name;
    std::optional<std::string> modeled_by;
    std::optional<std::string> gear_make;
    std::optional<std::string> gear_model;
    std::optional<std::string> gear_type;
    std::optional<std::string> tone_type;
    std::optional<double> input_level_dbu;
    std::optional<double> output_level_dbu;
    std::optional<double> loudness_db;
    std::optional<double> gain;
    // Read-only version-1 metadata.Tonegrid_Normalization.trim_db, when its
    // numeric value is inside ToneGrid's inclusive -24..+24 dB bounds. This
    // inspection value is not applied to the model or user preset settings.
    std::optional<double> tonegrid_normalization_trim_db;
};

inline constexpr double kToneGridNormalizationTrimMinDb = -24.0;
inline constexpr double kToneGridNormalizationTrimMaxDb = 24.0;

// This is an application acceptance bound for automatic calibration metadata,
// not a range required by the NAM file format. It follows the conservative
// per-field bound used by ToneGrid while leaving the original metadata visible.
inline constexpr double kProjectNamCalibrationMetadataMinDbU = -60.0;
inline constexpr double kProjectNamCalibrationMetadataMaxDbU = 60.0;

enum class CalibrationMetadataStatus : std::uint8_t {
    Missing,
    Partial,
    Complete,
    Invalid,
};

// Reports only the embedded model-level input/output levels. Machine-local
// interface calibration profiles are stored separately and are not represented
// here. The function is allocation-free and safe for UI/status reads.
[[nodiscard]] CalibrationMetadataStatus calibration_metadata_status(
    const ModelMetadata& metadata) noexcept;

struct Inspection {
    // Hash of the exact imported bytes; this is distinct from NAM's optional
    // weight-content hash, which remains valid when descriptive metadata changes.
    std::string file_sha256;
    std::string format_version;
    std::string architecture_name;
    ArchitectureId architecture_id = ArchitectureId::Unknown;
    double sample_rate_hz = 48000.0;
    bool sample_rate_assumed = true;
    std::size_t weight_count = 0U;
    std::optional<std::string> claimed_weights_hash;
    // Confirms only the documented field encoding. The inspector does not
    // recompute NAM's architecture/container-aware content hash.
    bool claimed_weights_hash_well_formed = false;
    ModelMetadata metadata;
};

// This inspects only the bounded JSON envelope and metadata. It does not load,
// execute, prewarm, or claim runtime support for a NAM architecture.
[[nodiscard]] Inspection inspect_nam_document(
    std::string_view document,
    const InspectionLimits& limits = {});

// Disk I/O and parsing are intended for an import/setup thread, never the audio
// callback. File growth after the size check is detected before parsing.
[[nodiscard]] Inspection inspect_nam_file(
    const std::filesystem::path& path,
    const InspectionLimits& limits = {});

[[nodiscard]] std::string sha256_hex(std::string_view bytes);
[[nodiscard]] ArchitectureId architecture_id_from_name(std::string_view name) noexcept;

} // namespace tabletfx::nam
