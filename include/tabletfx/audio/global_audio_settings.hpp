#pragma once

#include <cstddef>
#include <filesystem>
#include <optional>
#include <string>
#include <string_view>

namespace tabletfx::audio::global_audio {

inline constexpr double kMinGainDb = -24.0;
inline constexpr double kMaxGainDb = 12.0;
inline constexpr double kMinGateThresholdDb = -80.0;
inline constexpr double kMaxGateThresholdDb = -20.0;
inline constexpr std::size_t kMaxDocumentBytes = 4096U;

enum class FileLoadStatus {
    missing,
    loaded,
    invalid,
};

// These are user-global host controls. They are independent of presets,
// scenes, input calibration metadata, and MIDI bindings.
struct Settings final {
    double input_gain_db = 0.0;
    double output_gain_db = 0.0;
    bool input_gate_enabled = false;
    double input_gate_threshold_db = -62.0;

    friend bool operator==(const Settings&, const Settings&) = default;
};

[[nodiscard]] bool validate(const Settings& settings, std::string& error);
[[nodiscard]] bool serialize(const Settings& settings, std::string& json_text,
                             std::string& error);
[[nodiscard]] bool parse(std::string_view json_text, Settings& settings,
                         std::string& error);

[[nodiscard]] std::optional<std::filesystem::path> default_file_path(
    const std::filesystem::path& user_config_directory);
[[nodiscard]] std::optional<std::filesystem::path> linux_default_file_path(
    const std::filesystem::path& xdg_config_home,
    const std::filesystem::path& home_directory);
[[nodiscard]] std::optional<std::filesystem::path> windows_default_file_path(
    const std::filesystem::path& local_app_data_directory);

[[nodiscard]] FileLoadStatus load_file_if_present(
    const std::filesystem::path& path, Settings& settings,
    std::string& error);
[[nodiscard]] bool ensure_parent_directory(
    const std::filesystem::path& file_path, std::string& error);
[[nodiscard]] bool save_file(const std::filesystem::path& path,
                             const Settings& settings, std::string& error);
[[nodiscard]] bool load_file(const std::filesystem::path& path,
                             Settings& settings, std::string& error);

} // namespace tabletfx::audio::global_audio
