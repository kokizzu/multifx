#pragma once

#include <cstddef>
#include <filesystem>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace tabletfx::audio::input_calibration {

inline constexpr std::size_t kMaxOpaqueKeyBytes = 128U;
inline constexpr std::size_t kMaxProfiles = 64U;
inline constexpr std::size_t kMaxDocumentBytes = 64U * 1024U;
inline constexpr double kMinReferenceLevelDbU = -120.0;
inline constexpr double kMaxReferenceLevelDbU = 40.0;
inline constexpr double kMinMeasuredReferenceDbfs = -160.0;
inline constexpr double kMaxMeasuredReferenceDbfs = 0.0;
inline constexpr double kMinFullScaleReferenceDbU = -20.0;
inline constexpr double kMaxFullScaleReferenceDbU = 40.0;

enum class ReferenceSource {
    manufacturer,
    manual,
};

enum class ProfileFileLoadStatus {
    missing,
    loaded,
    invalid,
};

struct Profile {
    // Platform-generated opaque identifiers, never used as filesystem paths.
    std::string endpoint_key;
    std::string input_key;

    // Known analog reference level and the measured digital level for that input.
    double reference_level_dbu = 0.0;
    double measured_reference_dbfs = 0.0;
    ReferenceSource reference_source = ReferenceSource::manual;

    friend bool operator==(const Profile&, const Profile&) = default;
};

// Profiles are machine-local input metadata. No-profile means a neutral host
// input path. These APIs are control-thread only; parsing, mutation, and file
// operations allocate or perform I/O and are not real-time callback APIs.
bool validate_profile(const Profile& profile, std::string& error);

class ProfileStore {
public:
    [[nodiscard]] std::size_t size() const noexcept;
    [[nodiscard]] const std::vector<Profile>& profiles() const noexcept;
    [[nodiscard]] const Profile* find(std::string_view endpoint_key,
                                      std::string_view input_key) const noexcept;

    bool upsert(const Profile& profile, std::string& error);
    bool erase(std::string_view endpoint_key,
               std::string_view input_key) noexcept;

private:
    std::vector<Profile> profiles_;
};

// The analog reference tone's known dBu minus its measured digital dBFS gives
// the analog dBu represented by 0 dBFS at this input. Only completed profile
// values within ToneGrid's documented -20..+40 dBu full-scale range activate
// NAM calibration; missing, invalid, or out-of-range values stay neutral.
[[nodiscard]] std::optional<double> full_scale_reference_db_u(
    const Profile& profile);
[[nodiscard]] std::optional<double> full_scale_reference_db_u(
    const ProfileStore& store, std::string_view endpoint_key,
    std::string_view input_key);

bool serialize(const ProfileStore& store, std::string& json_text,
               std::string& error);
bool parse(std::string_view json_text, ProfileStore& store,
           std::string& error);

// Build the default per-user settings file beneath an absolute platform
// configuration directory. The host resolves the OS-specific directory.
[[nodiscard]] std::optional<std::filesystem::path> default_profile_file_path(
    const std::filesystem::path& user_config_directory);
[[nodiscard]] std::optional<std::filesystem::path>
linux_default_profile_file_path(
    const std::filesystem::path& xdg_config_home,
    const std::filesystem::path& home_directory);
[[nodiscard]] std::optional<std::filesystem::path>
windows_default_profile_file_path(
    const std::filesystem::path& local_app_data_directory);
[[nodiscard]] std::optional<std::filesystem::path> select_profile_file_path(
    const std::filesystem::path& explicit_override,
    const std::optional<std::filesystem::path>& default_path);
[[nodiscard]] ProfileFileLoadStatus load_file_if_present(
    const std::filesystem::path& path, ProfileStore& store,
    std::string& error);

// Create the destination's parent directory on the control path before save.
bool ensure_parent_directory(const std::filesystem::path& file_path,
                             std::string& error);

// The caller chooses a local application-data path. Save uses a bounded,
// owner-only POSIX temporary file and atomic replacement; load rejects links,
// non-regular files, oversized documents, duplicate keys, and invalid records.
bool save_file(const std::filesystem::path& path, const ProfileStore& store,
               std::string& error);
bool load_file(const std::filesystem::path& path, ProfileStore& store,
               std::string& error);

} // namespace tabletfx::audio::input_calibration
