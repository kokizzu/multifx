#include "tabletfx/audio/global_audio_settings.hpp"

#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>

#if !defined(_WIN32)
#include <sys/stat.h>
#endif

namespace {

using namespace tabletfx::audio::global_audio;

int failures = 0;

void expect(const bool condition, const std::string_view message) {
    if (condition) return;
    std::cerr << "FAIL: " << message << '\n';
    ++failures;
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto tick = std::chrono::steady_clock::now()
                             .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-global-audio-" + std::to_string(tick));
        std::filesystem::create_directories(path_);
    }

    ~TemporaryDirectory() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }

    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }

private:
    std::filesystem::path path_;
};

void test_paths(const std::filesystem::path& root) {
    const auto default_path = default_file_path(root / "config");
    expect(default_path && *default_path ==
               root / "config" / "multifx" / "global-audio.json",
           "generic config path uses the Linux multifx directory");
    expect(!default_file_path({}), "empty config path is rejected");

    const auto xdg = linux_default_file_path(root / "xdg", root / "home");
    expect(xdg && *xdg == root / "xdg" / "multifx" / "global-audio.json",
           "Linux prefers XDG_CONFIG_HOME");
    const auto fallback = linux_default_file_path("relative-xdg", root / "home");
    expect(fallback && *fallback ==
               root / "home" / ".config" / "multifx" / "global-audio.json",
           "Linux ignores relative XDG_CONFIG_HOME and falls back to HOME");
    expect(!linux_default_file_path("relative-xdg", {}),
           "Linux rejects paths without an absolute config directory");

    const auto windows = windows_default_file_path(root / "local-app-data");
    expect(windows && *windows ==
               root / "local-app-data" / "Multifx" / "global-audio.json",
           "Windows uses LOCALAPPDATA/Multifx/global-audio.json");
    expect(!windows_default_file_path("relative-local-app-data"),
           "Windows rejects relative LOCALAPPDATA");
}

void test_schema() {
    std::string error;
    std::string json;
    const Settings defaults;
    expect(validate(defaults, error), "sane neutral defaults validate");
    expect(serialize(defaults, json, error), "default settings serialize");
    expect(json.find("multifx.global-audio-settings") != std::string::npos,
           "serialized settings carry an independent format identifier");
    expect(json.find("peak") == std::string::npos,
           "transient peak readings are not persisted");

    const Settings configured{-8.5, 3.25, true, -47.0};
    expect(serialize(configured, json, error), "configured settings serialize");
    Settings parsed;
    expect(parse(json, parsed, error) && parsed == configured,
           "settings round-trip without entering preset or calibration fields");

    const std::string_view valid =
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62})json";
    const std::string_view malformed[] = {
        R"json({"format":"multifx.global-audio-settings","format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62,"extra":true})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":2,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1.0,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":-24.01,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":12.01,"input_gate_enabled":false,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":0,"input_gate_threshold_db":-62})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-80.01})json",
        R"json({"format":"multifx.global-audio-settings","schema_version":1,"input_gain_db":0,"output_gain_db":0,"input_gate_enabled":false,"input_gate_threshold_db":-62,"nested":{"x":1}})json",
    };
    for (const auto text : malformed) {
        Settings sentinel{2.0, -3.0, true, -50.0};
        const auto original = sentinel;
        expect(!parse(text, sentinel, error), "strict schema rejects malformed setting document");
        expect(sentinel == original, "failed parse leaves the destination unchanged");
    }
    expect(parse(valid, parsed, error), "valid exact-schema document parses");

    Settings invalid{-24.1, 0.0, false, -62.0};
    expect(!validate(invalid, error), "out-of-range input gain is rejected");
    invalid = {0.0, 0.0, false, -19.99};
    expect(!validate(invalid, error), "out-of-range gate threshold is rejected");
    invalid = {std::numeric_limits<double>::infinity(), 0.0, false, -62.0};
    expect(!validate(invalid, error), "non-finite gains are rejected");
}

void test_files(const std::filesystem::path& root) {
    std::string error;
    const auto path = root / "settings" / "multifx" / "global-audio.json";
    Settings loaded{9.0, 9.0, true, -21.0};
    expect(load_file_if_present(path, loaded, error) == FileLoadStatus::missing,
           "missing settings are reported without error");
    expect(loaded == Settings{}, "missing settings restore sane defaults");

    const Settings saved{-5.0, 1.75, true, -55.0};
    expect(save_file(path, saved, error), "settings save creates parent and atomically writes");
    expect(std::filesystem::is_regular_file(path), "saved path is a regular file");
    expect(load_file(path, loaded, error) && loaded == saved,
           "saved settings load back exactly");
    expect(load_file_if_present(path, loaded, error) == FileLoadStatus::loaded,
           "existing valid settings report loaded");

#if !defined(_WIN32)
    struct stat status {};
    expect(::stat(path.c_str(), &status) == 0 && (status.st_mode & 0777) == 0600,
           "settings file has owner-only POSIX permissions");
#endif

    const Settings replacement{12.0, -24.0, false, -20.0};
    expect(save_file(path, replacement, error), "existing settings replace atomically");
    expect(load_file(path, loaded, error) && loaded == replacement,
           "replacement leaves a complete valid settings document");

    const auto invalid_path = root / "invalid-global-audio.json";
    {
        std::ofstream output(invalid_path, std::ios::binary);
        output << R"json({"format":"wrong","schema_version":1})json";
    }
    loaded = saved;
    expect(load_file_if_present(invalid_path, loaded, error) == FileLoadStatus::invalid,
           "invalid existing settings are reported as invalid");
    expect(loaded == Settings{}, "invalid settings fall back to defaults");
    const auto nested_path = root / "created" / "nested" / "settings.json";
    expect(save_file(nested_path, saved, error),
           "save can create nested parent directories");
    expect(load_file(nested_path, loaded, error) && loaded == saved,
           "nested save creates a usable settings file");

    const auto oversized = root / "oversized-global-audio.json";
    {
        std::ofstream output(oversized, std::ios::binary);
        output << std::string(kMaxDocumentBytes + 1U, ' ');
    }
    expect(load_file_if_present(oversized, loaded, error) == FileLoadStatus::invalid,
           "oversized files are rejected before JSON parsing");

#if !defined(_WIN32)
    const auto link_path = root / "global-audio-link.json";
    std::error_code link_error;
    std::filesystem::create_symlink(path, link_path, link_error);
    if (!link_error) {
        expect(load_file_if_present(link_path, loaded, error) == FileLoadStatus::invalid,
               "symbolic link loads are rejected");
        expect(!save_file(link_path, saved, error),
               "symbolic link destinations are rejected for save");
    }
#endif
}

} // namespace

int main() {
    TemporaryDirectory temporary;
    test_paths(temporary.path());
    test_schema();
    test_files(temporary.path());
    if (failures != 0) {
        std::cerr << failures << " global audio settings check(s) failed\n";
        return 1;
    }
    std::cout << "Global audio settings checks passed (strict versioned schema, "
                 "defaults, path policy, atomic file round-trip, bounds, and links).\n";
    return 0;
}
