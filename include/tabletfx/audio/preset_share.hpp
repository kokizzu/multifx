#pragma once

#include "tabletfx/audio/preset_document.hpp"

#include <filesystem>
#include <string>
#include <string_view>

namespace tabletfx::audio::preset_share {

inline constexpr std::string_view kFormatId = "multifx.preset-share";
inline constexpr std::uint32_t kCurrentSchemaVersion = 1U;

// Uses the same bounded, privacy-filtered format as the browser share UI.
// Only its reviewed browser effect subset is accepted; assets and controllers
// are never copied into a share.
bool serialize(const preset::PresetDocument& document, std::string& json_text,
               std::string& error);
bool parse(std::string_view json_text, preset::PresetDocument& document,
           std::string& error);
bool load_file(const std::filesystem::path& path,
               preset::PresetDocument& document, std::string& error);
bool export_file(const std::filesystem::path& preset_source,
                 const std::filesystem::path& share_destination,
                 std::string& error);
bool import_file(const std::filesystem::path& share_source,
                 const std::filesystem::path& preset_destination,
                 std::string& error);

} // namespace tabletfx::audio::preset_share
