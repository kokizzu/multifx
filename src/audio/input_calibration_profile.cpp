#include "tabletfx/audio/input_calibration_profile.hpp"

#include "json.hpp"

#include <algorithm>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <fstream>
#include <initializer_list>
#include <limits>
#include <string>
#include <stdexcept>
#include <system_error>
#include <unordered_set>
#include <utility>
#include <vector>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace tabletfx::audio::input_calibration {
namespace {

using Json = nlohmann::json;

constexpr std::string_view kFormatId = "multifx.input-calibration";
constexpr std::uint64_t kSchemaVersion = 1U;
constexpr std::size_t kMaxJsonDepth = 8U;
constexpr std::size_t kMaxTempAttempts = 64U;

bool fail(std::string& error, std::string message) {
    error = std::move(message);
    return false;
}

bool valid_key(std::string_view value) noexcept {
    if (value.empty() || value.size() > kMaxOpaqueKeyBytes) return false;

    std::size_t index = 0U;
    while (index < value.size()) {
        const auto lead = static_cast<unsigned char>(value[index]);
        std::uint32_t codepoint = 0U;
        std::size_t sequence_length = 0U;
        if (lead <= 0x7fU) {
            codepoint = lead;
            sequence_length = 1U;
        } else if (lead >= 0xc2U && lead <= 0xdfU) {
            codepoint = static_cast<std::uint32_t>(lead & 0x1fU);
            sequence_length = 2U;
        } else if (lead >= 0xe0U && lead <= 0xefU) {
            codepoint = static_cast<std::uint32_t>(lead & 0x0fU);
            sequence_length = 3U;
        } else if (lead >= 0xf0U && lead <= 0xf4U) {
            codepoint = static_cast<std::uint32_t>(lead & 0x07U);
            sequence_length = 4U;
        } else {
            return false;
        }
        if (sequence_length > value.size() - index) return false;
        for (std::size_t offset = 1U; offset < sequence_length; ++offset) {
            const auto continuation = static_cast<unsigned char>(value[index + offset]);
            if ((continuation & 0xc0U) != 0x80U) return false;
            codepoint = (codepoint << 6U) |
                static_cast<std::uint32_t>(continuation & 0x3fU);
        }
        if ((sequence_length == 2U && codepoint < 0x80U) ||
            (sequence_length == 3U && codepoint < 0x800U) ||
            (sequence_length == 4U && codepoint < 0x10000U) ||
            codepoint > 0x10ffffU ||
            (codepoint >= 0xd800U && codepoint <= 0xdfffU) ||
            codepoint <= 0x1fU ||
            (codepoint >= 0x7fU && codepoint <= 0x9fU)) {
            return false;
        }
        index += sequence_length;
    }
    return true;
}

bool scan_json_depth(std::string_view text, std::string& error) {
    std::size_t depth = 0U;
    bool in_string = false;
    bool escaped = false;
    for (const char raw_byte : text) {
        const auto byte = static_cast<unsigned char>(raw_byte);
        if (in_string) {
            if (escaped) {
                escaped = false;
            } else if (byte == '\\') {
                escaped = true;
            } else if (byte == '"') {
                in_string = false;
            }
            continue;
        }
        if (byte == '"') {
            in_string = true;
        } else if (byte == '{' || byte == '[') {
            ++depth;
            if (depth > kMaxJsonDepth) {
                return fail(error, "input calibration JSON exceeds its nesting limit");
            }
        } else if (byte == '}' || byte == ']') {
            if (depth == 0U) {
                return fail(error, "input calibration JSON closes an unopened container");
            }
            --depth;
        }
    }
    return true;
}

bool parse_unique_json(std::string_view text, Json& output, std::string& error) {
    if (text.size() > kMaxDocumentBytes) {
        return fail(error, "input calibration document exceeds the 64 KiB limit");
    }
    if (!scan_json_depth(text, error)) return false;

    std::vector<std::unordered_set<std::string>> keys_by_depth;
    const auto callback = [&keys_by_depth](int depth, Json::parse_event_t event,
                                           Json& parsed) {
        if (depth < 0 || static_cast<std::size_t>(depth) > kMaxJsonDepth) {
            throw std::invalid_argument("JSON nesting exceeds its depth limit");
        }
        const auto depth_index = static_cast<std::size_t>(depth);
        if (event == Json::parse_event_t::object_start) {
            if (keys_by_depth.size() <= depth_index) {
                keys_by_depth.resize(depth_index + 1U);
            }
            keys_by_depth[depth_index].clear();
        } else if (event == Json::parse_event_t::key) {
            if (depth_index == 0U || !parsed.is_string()) {
                throw std::invalid_argument("invalid JSON object key");
            }
            const auto object_depth = depth_index - 1U;
            if (keys_by_depth.size() <= object_depth) {
                throw std::invalid_argument("JSON key has no active object");
            }
            if (!keys_by_depth[object_depth].insert(
                    parsed.get<std::string>()).second) {
                throw std::invalid_argument("duplicate JSON object key");
            }
        } else if (event == Json::parse_event_t::object_end &&
                   keys_by_depth.size() > depth_index) {
            keys_by_depth[depth_index].clear();
        }
        return true;
    };

    try {
        output = Json::parse(text.begin(), text.end(), callback);
        (void)output.dump(-1, ' ', false, Json::error_handler_t::strict);
    } catch (const std::exception& exception) {
        return fail(error, std::string("input calibration JSON is invalid: ") +
                           exception.what());
    }
    return true;
}

bool only_keys(const Json& object,
               std::initializer_list<std::string_view> keys) noexcept {
    if (!object.is_object() || object.size() != keys.size()) return false;
    for (const auto& item : object.items()) {
        if (std::find(keys.begin(), keys.end(), item.key()) == keys.end()) {
            return false;
        }
    }
    return true;
}

bool read_number(const Json& object, std::string_view key, double& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_number()) return false;
    value = iterator->get<double>();
    return std::isfinite(value);
}

bool read_text(const Json& object, std::string_view key, std::string& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_string()) return false;
    value = iterator->get<std::string>();
    return true;
}

bool read_source(std::string_view value, ReferenceSource& source) noexcept {
    if (value == "manufacturer") {
        source = ReferenceSource::manufacturer;
        return true;
    }
    if (value == "manual") {
        source = ReferenceSource::manual;
        return true;
    }
    return false;
}

const char* source_name(ReferenceSource source) noexcept {
    switch (source) {
        case ReferenceSource::manufacturer: return "manufacturer";
        case ReferenceSource::manual: return "manual";
    }
    return nullptr;
}

bool validate_destination(const std::filesystem::path& path,
                          std::string& error) {
    if (path.empty() || path.filename().empty()) {
        return fail(error, "input calibration destination must name a file");
    }
    const auto parent = path.has_parent_path() ? path.parent_path()
                                                : std::filesystem::path{"."};
    std::error_code filesystem_error;
    if (!std::filesystem::is_directory(parent, filesystem_error) ||
        filesystem_error) {
        return fail(error, "input calibration destination directory is unavailable" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }

    filesystem_error.clear();
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error &&
        filesystem_error != std::errc::no_such_file_or_directory) {
        return fail(error, "could not inspect input calibration destination: " +
                           filesystem_error.message());
    }
    if (!filesystem_error && status.type() != std::filesystem::file_type::not_found &&
        (std::filesystem::is_symlink(status) ||
         !std::filesystem::is_regular_file(status))) {
        return fail(error, "input calibration destination must be a regular file");
    }
    return true;
}

std::filesystem::path temporary_sibling_path(
    const std::filesystem::path& destination, std::uint64_t sequence) {
    static std::atomic<std::uint64_t> counter{0U};
    const auto tick = std::chrono::steady_clock::now().time_since_epoch().count();
    auto temporary = destination;
    temporary += ".tmp." + std::to_string(tick) + "." +
                 std::to_string(sequence) + "." +
                 std::to_string(counter.fetch_add(1U, std::memory_order_relaxed));
    return temporary;
}

bool write_exclusive_file(const std::filesystem::path& path,
                          std::string_view contents, bool& already_exists,
                          std::string& error) {
    already_exists = false;
#if defined(_WIN32)
    HANDLE handle = CreateFileW(path.c_str(), GENERIC_WRITE, 0, nullptr,
                                CREATE_NEW, FILE_ATTRIBUTE_TEMPORARY, nullptr);
    if (handle == INVALID_HANDLE_VALUE) {
        const DWORD code = GetLastError();
        if (code == ERROR_FILE_EXISTS || code == ERROR_ALREADY_EXISTS) {
            already_exists = true;
            return false;
        }
        return fail(error, "could not create private input calibration temporary file: " +
                           std::error_code(static_cast<int>(code),
                                           std::system_category()).message());
    }
    std::size_t offset = 0U;
    bool ok = true;
    while (offset < contents.size()) {
        const auto remaining = contents.size() - offset;
        const DWORD chunk = static_cast<DWORD>(std::min<std::size_t>(
            remaining, static_cast<std::size_t>(std::numeric_limits<DWORD>::max())));
        DWORD written = 0U;
        if (WriteFile(handle, contents.data() + offset, chunk, &written, nullptr) == 0 ||
            written == 0U) {
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(written);
    }
    if (ok && FlushFileBuffers(handle) == 0) ok = false;
    const BOOL closed = CloseHandle(handle);
    if (closed == 0) ok = false;
    if (!ok) {
        const DWORD code = GetLastError();
        (void)DeleteFileW(path.c_str());
        return fail(error, "could not write complete input calibration temporary file: " +
                           std::error_code(static_cast<int>(code),
                                           std::system_category()).message());
    }
#else
    const int descriptor = ::open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC,
                                  S_IRUSR | S_IWUSR);
    if (descriptor < 0) {
        if (errno == EEXIST) {
            already_exists = true;
            return false;
        }
        return fail(error, "could not create private input calibration temporary file: " +
                           std::error_code(errno, std::generic_category()).message());
    }
    std::size_t offset = 0U;
    bool ok = true;
    while (offset < contents.size()) {
        const ssize_t written = ::write(descriptor, contents.data() + offset,
                                        contents.size() - offset);
        if (written < 0) {
            if (errno == EINTR) continue;
            ok = false;
            break;
        }
        if (written == 0) {
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(written);
    }
    if (ok && ::fsync(descriptor) != 0) ok = false;
    const int close_result = ::close(descriptor);
    if (close_result != 0) ok = false;
    if (!ok) {
        const int code = errno;
        std::error_code ignored;
        std::filesystem::remove(path, ignored);
        return fail(error, "could not write complete input calibration temporary file: " +
                           std::error_code(code, std::generic_category()).message());
    }
#endif
    return true;
}

bool write_temporary_sibling(const std::filesystem::path& destination,
                             std::string_view contents,
                             std::filesystem::path& temporary,
                             std::string& error) {
    for (std::size_t attempt = 0U; attempt < kMaxTempAttempts; ++attempt) {
        const auto candidate = temporary_sibling_path(
            destination, static_cast<std::uint64_t>(attempt));
        bool already_exists = false;
        if (write_exclusive_file(candidate, contents, already_exists, error)) {
            temporary = candidate;
            return true;
        }
        if (!already_exists) return false;
    }
    return fail(error, "could not reserve a unique input calibration temporary file");
}

bool replace_file(const std::filesystem::path& temporary,
                  const std::filesystem::path& destination,
                  std::string& error) {
#if defined(_WIN32)
    if (MoveFileExW(temporary.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
        const auto code = static_cast<int>(GetLastError());
        return fail(error, "atomic input calibration replacement failed: " +
                           std::error_code(code, std::system_category()).message());
    }
#else
    if (std::rename(temporary.c_str(), destination.c_str()) != 0) {
        return fail(error, "atomic input calibration replacement failed: " +
                           std::error_code(errno, std::generic_category()).message());
    }
#endif
    return true;
}

bool file_contents(const std::filesystem::path& path, std::string& contents,
                   std::string& error) {
    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error || !std::filesystem::is_regular_file(status) ||
        std::filesystem::is_symlink(status)) {
        return fail(error, "input calibration source must be a regular non-link file" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error) {
        return fail(error, "could not inspect input calibration file size: " +
                           filesystem_error.message());
    }
    if (size > kMaxDocumentBytes) {
        return fail(error, "input calibration file exceeds the 64 KiB limit");
    }

    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "could not open input calibration file");
    std::string candidate(static_cast<std::size_t>(size), '\0');
    if (!candidate.empty()) {
        input.read(candidate.data(), static_cast<std::streamsize>(candidate.size()));
        if (input.gcount() != static_cast<std::streamsize>(candidate.size())) {
            return fail(error, "input calibration file changed or ended while being read");
        }
    }
    char extra = 0;
    if (input.read(&extra, 1)) {
        return fail(error, "input calibration file grew beyond the 64 KiB limit");
    }
    if (input.bad()) return fail(error, "input calibration file read failed");
    contents = std::move(candidate);
    return true;
}

} // namespace

bool validate_profile(const Profile& profile, std::string& error) {
    error.clear();
    if (!valid_key(profile.endpoint_key) || !valid_key(profile.input_key)) {
        return fail(error, "endpoint and input keys must be bounded, printable UTF-8");
    }
    if (!std::isfinite(profile.reference_level_dbu) ||
        profile.reference_level_dbu < kMinReferenceLevelDbU ||
        profile.reference_level_dbu > kMaxReferenceLevelDbU) {
        return fail(error, "reference dBu must be finite and within -120 to +40 dBu");
    }
    if (!std::isfinite(profile.measured_reference_dbfs) ||
        profile.measured_reference_dbfs < kMinMeasuredReferenceDbfs ||
        profile.measured_reference_dbfs > kMaxMeasuredReferenceDbfs) {
        return fail(error, "measured reference dBFS must be finite and within -160 to 0 dBFS");
    }
    if (source_name(profile.reference_source) == nullptr) {
        return fail(error, "reference source must be manufacturer or manual");
    }
    return true;
}

std::size_t ProfileStore::size() const noexcept {
    return profiles_.size();
}

const std::vector<Profile>& ProfileStore::profiles() const noexcept {
    return profiles_;
}

const Profile* ProfileStore::find(std::string_view endpoint_key,
                                  std::string_view input_key) const noexcept {
    if (!valid_key(endpoint_key) || !valid_key(input_key)) return nullptr;
    const auto iterator = std::find_if(
        profiles_.begin(), profiles_.end(), [&](const Profile& profile) {
            return profile.endpoint_key == endpoint_key &&
                   profile.input_key == input_key;
        });
    return iterator == profiles_.end() ? nullptr : &*iterator;
}

std::optional<double> full_scale_reference_db_u(const Profile& profile) {
    std::string error;
    if (!validate_profile(profile, error)) return std::nullopt;
    const double reference_db_u =
        profile.reference_level_dbu - profile.measured_reference_dbfs;
    if (!std::isfinite(reference_db_u) ||
        reference_db_u < kMinFullScaleReferenceDbU ||
        reference_db_u > kMaxFullScaleReferenceDbU) {
        return std::nullopt;
    }
    return reference_db_u;
}

std::optional<double> full_scale_reference_db_u(
    const ProfileStore& store, const std::string_view endpoint_key,
    const std::string_view input_key) {
    const Profile* const profile = store.find(endpoint_key, input_key);
    return profile == nullptr ? std::nullopt
                              : full_scale_reference_db_u(*profile);
}

bool ProfileStore::upsert(const Profile& profile, std::string& error) {
    if (!validate_profile(profile, error)) return false;
    Profile candidate = profile;
    const auto iterator = std::find_if(
        profiles_.begin(), profiles_.end(), [&](const Profile& existing) {
            return existing.endpoint_key == candidate.endpoint_key &&
                   existing.input_key == candidate.input_key;
        });
    if (iterator != profiles_.end()) {
        *iterator = std::move(candidate);
        return true;
    }
    if (profiles_.size() >= kMaxProfiles) {
        return fail(error, "input calibration profile count exceeds the 64-profile limit");
    }
    profiles_.push_back(std::move(candidate));
    return true;
}

bool ProfileStore::erase(std::string_view endpoint_key,
                         std::string_view input_key) noexcept {
    const auto iterator = std::find_if(
        profiles_.begin(), profiles_.end(), [&](const Profile& profile) {
            return profile.endpoint_key == endpoint_key &&
                   profile.input_key == input_key;
        });
    if (iterator == profiles_.end()) return false;
    profiles_.erase(iterator);
    return true;
}

bool serialize(const ProfileStore& store, std::string& json_text,
               std::string& error) {
    error.clear();
    if (store.size() > kMaxProfiles) {
        return fail(error, "input calibration profile count exceeds the 64-profile limit");
    }
    std::vector<const Profile*> ordered;
    ordered.reserve(store.size());
    for (const auto& profile : store.profiles()) {
        if (!validate_profile(profile, error)) return false;
        ordered.push_back(&profile);
    }
    std::sort(ordered.begin(), ordered.end(), [](const Profile* left,
                                                  const Profile* right) {
        if (left->endpoint_key != right->endpoint_key) {
            return left->endpoint_key < right->endpoint_key;
        }
        return left->input_key < right->input_key;
    });
    for (std::size_t index = 1U; index < ordered.size(); ++index) {
        if (ordered[index - 1U]->endpoint_key == ordered[index]->endpoint_key &&
            ordered[index - 1U]->input_key == ordered[index]->input_key) {
            return fail(error, "duplicate endpoint/input profile pair");
        }
    }

    try {
        Json profiles = Json::array();
        for (const auto* profile : ordered) {
            profiles.push_back({
                {"endpoint_key", profile->endpoint_key},
                {"input_key", profile->input_key},
                {"reference_level_dbu", profile->reference_level_dbu},
                {"measured_reference_dbfs", profile->measured_reference_dbfs},
                {"reference_source", source_name(profile->reference_source)},
            });
        }
        const Json document = {
            {"format", kFormatId},
            {"schema_version", kSchemaVersion},
            {"profiles", std::move(profiles)},
        };
        auto candidate = document.dump(2, ' ', false,
                                       Json::error_handler_t::strict) + "\n";
        if (candidate.size() > kMaxDocumentBytes) {
            return fail(error, "serialized input calibration exceeds the 64 KiB limit");
        }
        json_text = std::move(candidate);
    } catch (const std::exception& exception) {
        return fail(error, std::string("input calibration serialization failed: ") +
                           exception.what());
    }
    return true;
}

bool parse(std::string_view json_text, ProfileStore& store,
           std::string& error) {
    error.clear();
    Json document;
    if (!parse_unique_json(json_text, document, error)) return false;
    if (!only_keys(document, {"format", "schema_version", "profiles"}) ||
        !document.at("format").is_string() ||
        document.at("format").get<std::string>() != kFormatId ||
        !document.at("schema_version").is_number_unsigned() ||
        document.at("schema_version").get<std::uint64_t>() != kSchemaVersion ||
        !document.at("profiles").is_array() ||
        document.at("profiles").size() > kMaxProfiles) {
        return fail(error, "input calibration format, version, or profile list is invalid");
    }

    ProfileStore candidate;
    for (const auto& item : document.at("profiles")) {
        if (!only_keys(item, {"endpoint_key", "input_key", "reference_level_dbu",
                              "measured_reference_dbfs", "reference_source"})) {
            return fail(error, "input calibration profile fields are invalid");
        }
        Profile profile;
        std::string reference_source;
        if (!read_text(item, "endpoint_key", profile.endpoint_key) ||
            !read_text(item, "input_key", profile.input_key) ||
            !read_number(item, "reference_level_dbu", profile.reference_level_dbu) ||
            !read_number(item, "measured_reference_dbfs",
                         profile.measured_reference_dbfs) ||
            !read_text(item, "reference_source", reference_source) ||
            !read_source(reference_source, profile.reference_source)) {
            return fail(error, "input calibration profile values are invalid");
        }
        if (candidate.find(profile.endpoint_key, profile.input_key) != nullptr) {
            return fail(error, "duplicate endpoint/input profile pair");
        }
        if (!candidate.upsert(profile, error)) return false;
    }
    store = std::move(candidate);
    return true;
}

std::optional<std::filesystem::path> default_profile_file_path(
    const std::filesystem::path& user_config_directory) {
    if (user_config_directory.empty() || !user_config_directory.is_absolute()) {
        return std::nullopt;
    }
    return user_config_directory / "multifx" / "input-calibration.json";
}

std::optional<std::filesystem::path> linux_default_profile_file_path(
    const std::filesystem::path& xdg_config_home,
    const std::filesystem::path& home_directory) {
    if (!xdg_config_home.empty() && xdg_config_home.is_absolute()) {
        return default_profile_file_path(xdg_config_home);
    }
    if (!home_directory.empty() && home_directory.is_absolute()) {
        return default_profile_file_path(home_directory / ".config");
    }
    return std::nullopt;
}

std::optional<std::filesystem::path> windows_default_profile_file_path(
    const std::filesystem::path& local_app_data_directory) {
    return default_profile_file_path(local_app_data_directory);
}

std::optional<std::filesystem::path> select_profile_file_path(
    const std::filesystem::path& explicit_override,
    const std::optional<std::filesystem::path>& default_path) {
    if (!explicit_override.empty()) return explicit_override;
    return default_path;
}

bool ensure_parent_directory(const std::filesystem::path& file_path,
                             std::string& error) {
    error.clear();
    if (file_path.empty() || file_path.filename().empty()) {
        return fail(error, "input calibration destination must name a file");
    }
    const auto parent = file_path.has_parent_path()
        ? file_path.parent_path() : std::filesystem::path{"."};
    std::error_code filesystem_error;
    std::filesystem::create_directories(parent, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_directory(parent, filesystem_error) ||
        filesystem_error) {
        return fail(error, "input calibration destination directory is unavailable" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }
    return true;
}

bool save_file(const std::filesystem::path& path, const ProfileStore& store,
               std::string& error) {
    error.clear();
    std::string json_text;
    if (!serialize(store, json_text, error) ||
        !validate_destination(path, error)) {
        return false;
    }
    std::filesystem::path temporary;
    if (!write_temporary_sibling(path, json_text, temporary, error)) return false;
    if (!replace_file(temporary, path, error)) {
        std::error_code ignored;
        std::filesystem::remove(temporary, ignored);
        return false;
    }
    return true;
}

bool load_file(const std::filesystem::path& path, ProfileStore& store,
               std::string& error) {
    error.clear();
    std::string contents;
    if (!file_contents(path, contents, error)) return false;
    return parse(contents, store, error);
}

ProfileFileLoadStatus load_file_if_present(
    const std::filesystem::path& path, ProfileStore& store,
    std::string& error) {
    error.clear();
    store = ProfileStore{};
    if (path.empty()) return ProfileFileLoadStatus::missing;

    std::error_code filesystem_error;
    const bool exists = std::filesystem::exists(path, filesystem_error);
    if (filesystem_error) {
        error = "could not inspect input calibration store: " +
                filesystem_error.message();
        return ProfileFileLoadStatus::invalid;
    }
    if (!exists) return ProfileFileLoadStatus::missing;

    ProfileStore candidate;
    if (!load_file(path, candidate, error)) {
        store = ProfileStore{};
        return ProfileFileLoadStatus::invalid;
    }
    store = std::move(candidate);
    return ProfileFileLoadStatus::loaded;
}

} // namespace tabletfx::audio::input_calibration
