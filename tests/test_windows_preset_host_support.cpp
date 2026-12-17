#include "windows_preset_host_support.hpp"

#include <filesystem>
#include <iostream>
#include <string>
#include <system_error>

namespace {

bool expect(const bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        return false;
    }
    return true;
}

bool test_preset_root_uses_the_preset_file_parent() {
    const auto source = std::filesystem::temp_directory_path() /
                        "multifx-host-root" / "rig.preset.json";
    std::filesystem::path root;
    std::string error;
    if (!expect(tabletfx::audio::preset_host::asset_root_for_preset(
                    source, root, error),
                "preset asset root can be resolved")) {
        return false;
    }
    std::error_code filesystem_error;
    const auto expected = std::filesystem::weakly_canonical(
        source.parent_path(), filesystem_error);
    bool ok = expect(!filesystem_error && root == expected,
                     "asset root is the canonical parent of the preset file");
    ok = expect(error.empty(), "successful root resolution clears its error") && ok;
    return ok;
}

bool test_asset_bearing_save_as_stays_in_the_same_root() {
    const auto base = std::filesystem::temp_directory_path() /
                      "multifx-host-save-as";
    const auto source = base / "source.preset.json";
    const auto same_root = base / "copy.preset.json";
    const auto other_root = base / "other" / "copy.preset.json";
    tabletfx::audio::preset::PresetDocument document;
    document.assets.push_back({
        "asset.model", tabletfx::audio::preset::AssetKind::nam_model,
        "models/A2.nam", std::string(64U, 'a'),
        {"test-only fixture", "local test data", "A2 model"}});
    std::string error;
    bool ok = expect(
        tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, same_root, document, error),
        "asset-bearing preset may be saved in its original asset root");
    ok = expect(error.empty(), "same-root Save As clears its error") && ok;
    ok = expect(
        !tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, other_root, document, error),
        "asset-bearing preset cannot be moved without copying its assets") && ok;
    ok = expect(!error.empty(), "cross-root Save As explains its rejection") && ok;
    return ok;
}

bool test_asset_free_save_as_can_change_directories() {
    const auto base = std::filesystem::temp_directory_path();
    const auto source = base / "multifx-clean-source.preset.json";
    const auto destination = base / "other" / "multifx-clean-copy.preset.json";
    const tabletfx::audio::preset::PresetDocument document;
    std::string error;
    const bool ok = expect(
        tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, destination, document, error),
        "asset-free preset may be saved under a different directory");
    return expect(error.empty(), "asset-free Save As clears its error") && ok;
}

} // namespace

int main() {
    if (!test_preset_root_uses_the_preset_file_parent() ||
        !test_asset_bearing_save_as_stays_in_the_same_root() ||
        !test_asset_free_save_as_can_change_directories()) {
        return 1;
    }
    std::cout << "Windows preset host support tests passed (3/3)\n";
    return 0;
}
