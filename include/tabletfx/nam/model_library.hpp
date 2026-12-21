#pragma once

#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/nam/model_inspector.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <future>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace tabletfx::nam {

inline constexpr std::size_t kUserNamModelLibrarySlotCount = 9U;

struct UserNamModelLibraryLimits {
    std::size_t maximum_entries = 128U;
    std::uint64_t maximum_total_bytes = 512ULL * 1024ULL * 1024ULL;
    InspectionLimits inspection{};
};

struct UserNamModelLibraryEntry {
    std::size_t slot_index = 0U;
    std::filesystem::path absolute_path;
    std::filesystem::path relative_path;
    std::string label;
    std::string sha256;
    std::uint64_t byte_length = 0U;
    // Includes NAM metadata such as input/output dBu levels and loudness.
    // Interface calibration remains machine-local in ProfileStore.
    Inspection inspection;
    audio::preset::AssetProvenance provenance;
};

struct UserNamModelLibraryIssue {
    std::filesystem::path path;
    std::string message;
};

struct UserNamModelLibraryScan {
    // Only a complete scan may replace the caller's previous snapshot.
    bool complete = false;
    std::filesystem::path root;
    std::vector<UserNamModelLibraryEntry> entries;
    std::vector<UserNamModelLibraryIssue> issues;
};

struct UserNamModelLibraryRefreshResult {
    bool committed = false;
    UserNamModelLibraryScan snapshot;
    std::string error;
};

struct UserNamModelLibraryImportResult {
    bool committed = false;
    bool reused_existing = false;
    UserNamModelLibraryEntry entry;
    std::string error;
};

struct UserNamModelLibraryMetadataUpdateResult {
    bool committed = false;
    UserNamModelLibraryEntry entry;
    std::string error;
};

struct UserNamModelPackSource {
    std::filesystem::path source;
    std::string label;
    audio::preset::AssetProvenance provenance;
};

struct UserNamModelPackEntry {
    std::filesystem::path absolute_path;
    std::filesystem::path relative_path;
    std::string label;
    std::string sha256;
    std::uint64_t byte_length = 0U;
    Inspection inspection;
    audio::preset::AssetProvenance provenance;
};

struct UserNamModelPack {
    std::string id;
    std::filesystem::path absolute_path;
    std::vector<UserNamModelPackEntry> entries;
};

struct UserNamModelPackIssue {
    std::filesystem::path path;
    std::string message;
};

struct UserNamModelPackScan {
    bool complete = false;
    std::filesystem::path root;
    std::vector<UserNamModelPack> packs;
    std::vector<UserNamModelPackIssue> issues;
};

struct UserNamModelPackRefreshResult {
    bool committed = false;
    UserNamModelPackScan snapshot;
    std::string error;
};

struct UserNamModelPackImportResult {
    bool committed = false;
    bool reused_existing = false;
    UserNamModelPack pack;
    std::string error;
};

// Import copies a supported, explicitly 48 kHz NAM model into one of the nine
// reusable NAM-library slots. This synchronous operation performs file I/O,
// parsing, and runtime preparation; callers must use it on a control/worker
// thread. The async form below launches it away from the audio callback. The
// model lives in a directory named by its exact whole-file SHA-256; that
// directory also contains bounded metadata and is published with one
// no-replace rename. The sidecar retains a display label and existing preset
// provenance fields. The selected NAM Core A2 runtime also verifies mono
// input/output before publication; the model remains a NAM document and is
// never treated as recorded audio. A same-hash reimport may fill empty
// provenance fields with new user declarations, but cannot replace nonempty
// declarations, the existing label, or the model bytes.
[[nodiscard]] UserNamModelLibraryImportResult import_user_nam_model(
    const std::filesystem::path& library_root, std::size_t slot_index,
    const std::filesystem::path& source, std::string label,
    audio::preset::AssetProvenance provenance = {},
    const UserNamModelLibraryLimits& limits = {});

[[nodiscard]] std::future<UserNamModelLibraryImportResult>
import_user_nam_model_async(
    std::filesystem::path library_root, std::size_t slot_index,
    std::filesystem::path source, std::string label,
    audio::preset::AssetProvenance provenance = {},
    UserNamModelLibraryLimits limits = {});

// Update only the user-owned label and declared provenance for an existing
// slot entry selected by its exact whole-file SHA-256. The model bytes and
// embedded NAM metadata are never rewritten. This bounded filesystem operation
// is control-thread work and must not run on the audio callback.
[[nodiscard]] UserNamModelLibraryMetadataUpdateResult
update_user_nam_model_metadata(
    const std::filesystem::path& library_root, std::size_t slot_index,
    std::string_view model_sha256, std::string label,
    audio::preset::AssetProvenance provenance,
    const UserNamModelLibraryLimits& limits = {});

[[nodiscard]] std::future<UserNamModelLibraryMetadataUpdateResult>
update_user_nam_model_metadata_async(
    std::filesystem::path library_root, std::size_t slot_index,
    std::string model_sha256, std::string label,
    audio::preset::AssetProvenance provenance,
    UserNamModelLibraryLimits limits = {});

// Build a fresh library view away from the audio callback. Exact file hashes,
// explicit 48 kHz model metadata, slot identity, and sidecar records are
// rechecked on each refresh. Runtime mono validation is repeated for entries.
// An incomplete traversal preserves the supplied last-good snapshot.
[[nodiscard]] UserNamModelLibraryRefreshResult scan_user_nam_model_library(
    const std::filesystem::path& library_root,
    const UserNamModelLibraryScan& last_good = {},
    const UserNamModelLibraryLimits& limits = {});

[[nodiscard]] std::future<UserNamModelLibraryRefreshResult>
scan_user_nam_model_library_async(
    std::filesystem::path library_root,
    UserNamModelLibraryScan last_good = {},
    UserNamModelLibraryLimits limits = {});

// Resolve a slot/hash pair only while the exact library file still exists and
// remains a valid 48 kHz mono NAM model. A changed or missing asset never
// falls back to a same-named or same-label file.
[[nodiscard]] std::optional<UserNamModelLibraryEntry>
resolve_user_nam_model(
    const std::filesystem::path& library_root, std::size_t slot_index,
    std::string_view sha256,
    const UserNamModelLibraryLimits& limits, std::string& error);

// A NAM pack is a separate portable store at <library_root>/.packs/<id>.
// Each pack owns one content-addressed copy of every distinct model plus a
// bounded manifest with per-entry labels and provenance. Its only publication
// point is one no-replace directory rename; the regular per-slot library scan
// and resolver do not expose staged or pack-backed models. Parsing, file I/O,
// hashing, and NAM runtime validation are synchronous control-thread work and
// must never run from an audio callback.
[[nodiscard]] UserNamModelPackImportResult import_user_nam_model_pack(
    const std::filesystem::path& library_root,
    const std::vector<UserNamModelPackSource>& sources,
    const UserNamModelLibraryLimits& limits = {});

[[nodiscard]] std::future<UserNamModelPackImportResult>
import_user_nam_model_pack_async(
    std::filesystem::path library_root,
    std::vector<UserNamModelPackSource> sources,
    UserNamModelLibraryLimits limits = {});

// A pack scan exposes only fully validated manifests and model files.
// Traversal failure preserves last_good; an invalid pack is returned as one
// issue and none of its entries become visible in the snapshot.
[[nodiscard]] UserNamModelPackRefreshResult scan_user_nam_model_packs(
    const std::filesystem::path& library_root,
    const UserNamModelPackScan& last_good = {},
    const UserNamModelLibraryLimits& limits = {});

[[nodiscard]] std::optional<UserNamModelPackEntry>
resolve_user_nam_model_pack_entry(
    const std::filesystem::path& library_root, std::string_view pack_id,
    std::string_view model_sha256,
    const UserNamModelLibraryLimits& limits, std::string& error);

} // namespace tabletfx::nam
