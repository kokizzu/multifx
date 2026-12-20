#pragma once

#include "tabletfx/audio/cabinet_ir_library.hpp"

#include <filesystem>
#include <string>

namespace tabletfx::audio {

struct CabinetIrPresetAttachmentResult {
    bool committed = false;
    bool reused_existing_asset = false;
    preset::AssetRef asset;
    std::string error;
};

// Attach a selected entry from a complete, freshly scanned native Cabinet IR
// library to the preset's single existing Cabinet IR stage. The exact-hash
// asset is first packaged beneath preset_asset_root. Base and scene references
// are changed as one validated document update. All filesystem and document
// work belongs on a control/worker thread, never on the audio callback.
[[nodiscard]] CabinetIrPresetAttachmentResult attach_cabinet_ir_library_entry(
    const CabinetIrLibraryScan& fresh_snapshot,
    const CabinetIrLibraryEntry& selected_entry,
    preset::PresetDocument& document,
    const std::filesystem::path& preset_asset_root);

// Resolve a host selection by its explicit user/factory collection and
// library-relative path, then perform the same fresh-snapshot attachment.
// Absolute paths and traversal components are rejected before packaging.
[[nodiscard]] CabinetIrPresetAttachmentResult attach_cabinet_ir_library_entry(
    const CabinetIrLibraryScan& fresh_snapshot,
    CabinetIrLibraryCollection collection,
    const std::filesystem::path& relative_path,
    preset::PresetDocument& document,
    const std::filesystem::path& preset_asset_root);

} // namespace tabletfx::audio
