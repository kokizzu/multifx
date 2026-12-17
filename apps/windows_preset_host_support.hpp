#pragma once

#include "tabletfx/audio/preset_document.hpp"

#include <filesystem>
#include <string>

namespace tabletfx::audio::preset_host {

inline bool asset_root_for_preset(const std::filesystem::path& preset_path,
                                  std::filesystem::path& asset_root,
                                  std::string& error) {
    error.clear();
    if (preset_path.empty() || preset_path.filename().empty()) {
        error = "preset path must name a file";
        return false;
    }
    std::error_code filesystem_error;
    auto parent = preset_path.parent_path();
    if (parent.empty()) {
        parent = std::filesystem::current_path(filesystem_error);
        if (filesystem_error) {
            error = "could not resolve current directory for preset asset root: " +
                    filesystem_error.message();
            return false;
        }
    }
    asset_root = std::filesystem::weakly_canonical(parent, filesystem_error);
    if (filesystem_error) {
        error = "could not resolve preset asset root: " +
                filesystem_error.message();
        asset_root.clear();
        return false;
    }
    return true;
}

inline bool validate_asset_save_as_destination(
    const std::filesystem::path& source,
    const std::filesystem::path& destination,
    const preset::PresetDocument& document, std::string& error) {
    error.clear();
    if (document.assets.empty()) return true;

    std::filesystem::path source_root;
    if (!asset_root_for_preset(source, source_root, error)) return false;
    std::filesystem::path destination_root;
    if (!asset_root_for_preset(destination, destination_root, error)) {
        return false;
    }
    if (source_root == destination_root) return true;
    std::error_code filesystem_error;
    const bool same_root = std::filesystem::equivalent(
        source_root, destination_root, filesystem_error);
    if (!filesystem_error && same_root) return true;
    error = "asset-backed presets can only be saved in their current asset root";
    return false;
}

} // namespace tabletfx::audio::preset_host
