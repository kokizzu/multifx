#pragma once

#include "tabletfx/nam/model_library.hpp"

namespace tabletfx::nam {

struct UserNamModelPresetAttachmentResult {
    bool committed = false;
    bool reused_existing_asset = false;
    audio::preset::AssetRef asset;
    std::string error;
};

// Attach one freshly scanned, exact-hash-verified NAM library entry to the
// explicitly selected existing NAM stage. Model bytes are copied under the
// preset asset root before one validated document update commits base and
// scene model references. This synchronous file/runtime work belongs on a
// control/worker thread, never on the audio callback.
[[nodiscard]] UserNamModelPresetAttachmentResult
attach_user_nam_model_library_entry(
    const UserNamModelLibraryScan& fresh_snapshot,
    const UserNamModelLibraryEntry& selected_entry,
    std::string_view stage_id,
    audio::preset::PresetDocument& document,
    const std::filesystem::path& preset_asset_root,
    const UserNamModelLibraryLimits& limits = {});

} // namespace tabletfx::nam
