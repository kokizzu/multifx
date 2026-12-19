#pragma once

#include "tabletfx/audio/preset_document.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <future>
#include <string>
#include <vector>

namespace tabletfx::audio {

enum class CabinetIrLibraryCollection : std::uint8_t {
    user,
    factory,
};

enum class CabinetIrProvenanceStatus : std::uint8_t {
    unknown,
    partial,
    complete,
};

struct CabinetIrLibraryScanLimits {
    std::size_t maximum_directory_entries = 16384U;
    std::size_t maximum_wav_files = 4096U;
    std::size_t maximum_assets = 128U;
    std::uint64_t maximum_total_bytes = 512ULL * 1024ULL * 1024ULL;
    std::size_t maximum_depth = 8U;
};

struct CabinetIrLibraryEntry {
    CabinetIrLibraryCollection collection = CabinetIrLibraryCollection::user;
    // This is an absolute library path, not a preset AssetRef path. A preset
    // must copy/package the bytes below its own asset root before referencing it.
    std::filesystem::path absolute_path;
    std::filesystem::path relative_path;
    std::string file_name;
    std::string sha256;
    std::uint64_t byte_length = 0U;
    std::uint32_t sample_rate = 0U;
    std::uint16_t channels = 0U;
    std::uint64_t frames = 0U;
    preset::AssetProvenance provenance;
    CabinetIrProvenanceStatus provenance_status =
        CabinetIrProvenanceStatus::unknown;
};

struct CabinetIrLibraryIssue {
    std::filesystem::path path;
    std::string message;
};

struct CabinetIrLibraryScan {
    // Only a complete scan may replace the caller's last good snapshot.
    // Malformed individual WAVs are reported in issues and omitted; a
    // traversal, permission, I/O, or resource-limit failure is incomplete.
    bool complete = false;
    // Cached records are metadata only. Re-scan before loading any asset bytes.
    bool from_persistent_cache = false;
    std::filesystem::path user_collection_root;
    std::filesystem::path factory_collection_root;
    std::vector<CabinetIrLibraryEntry> entries;
    std::vector<CabinetIrLibraryIssue> issues;
};

struct CabinetIrLibraryRefreshResult {
    bool committed = false;
    CabinetIrLibraryScan snapshot;
    std::string error;
};

struct CabinetIrLibraryPackageResult {
    bool committed = false;
    bool reused_existing = false;
    preset::AssetRef asset;
    std::filesystem::path absolute_path;
    std::string error;
};

// Scan user and factory WAV folders on a control/worker thread. Never call
// this from an audio callback. It performs bounded file I/O, SHA-256, and WAV
// decoding; it does not allocate DSP state or alter the active audio graph.
// A sibling "<file>.provenance" text file may contain origin=, license=, and
// attribution= lines. Missing fields remain explicitly unknown.
[[nodiscard]] CabinetIrLibraryScan scan_cabinet_ir_library(
    const std::filesystem::path& user_root,
    const std::filesystem::path& factory_root,
    const CabinetIrLibraryScanLimits& limits = {});

// Load a bounded, integrity-checked metadata cache. Cache entries are marked
// from_persistent_cache and are not safe for asset loading until refresh passes.
// On failure, output is left unchanged.
[[nodiscard]] bool load_cabinet_ir_library_index(
    const std::filesystem::path& index_path,
    CabinetIrLibraryScan& output,
    std::string& error);

// Scan and atomically save a new index. On scan or write failure, last_good is
// returned unchanged and the on-disk index is preserved. Caller-owned refresh
// work belongs on a worker/control thread, never on the audio callback.
[[nodiscard]] CabinetIrLibraryRefreshResult refresh_cabinet_ir_library_index(
    const std::filesystem::path& index_path,
    const std::filesystem::path& user_root,
    const std::filesystem::path& factory_root,
    const CabinetIrLibraryScan& last_good,
    const CabinetIrLibraryScanLimits& limits = {});

[[nodiscard]] std::future<CabinetIrLibraryRefreshResult>
refresh_cabinet_ir_library_index_async(
    std::filesystem::path index_path,
    std::filesystem::path user_root,
    std::filesystem::path factory_root,
    CabinetIrLibraryScan last_good,
    CabinetIrLibraryScanLimits limits = {});

// Copy one selected entry from a fresh scan into the preset asset directory
// as cabinet-ir/<sha256>.wav. Source bytes and WAV metadata are revalidated
// before reuse; new files are written by same-directory temporary and atomic
// replacement. Returns an impulse_response AssetRef bound to the exact bytes.
// This performs bounded file/hash/decode work and belongs on a control/worker
// thread, never on the audio callback.
[[nodiscard]] CabinetIrLibraryPackageResult
package_cabinet_ir_library_asset(
    const CabinetIrLibraryScan& fresh_snapshot,
    const CabinetIrLibraryEntry& selected_entry,
    const std::filesystem::path& preset_asset_root);

} // namespace tabletfx::audio
