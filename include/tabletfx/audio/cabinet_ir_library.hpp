#pragma once

#include "tabletfx/audio/preset_document.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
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
    std::vector<CabinetIrLibraryEntry> entries;
    std::vector<CabinetIrLibraryIssue> issues;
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

} // namespace tabletfx::audio
