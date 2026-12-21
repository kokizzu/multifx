#include "tabletfx/audio/global_audio_settings.hpp"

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
#include <stdexcept>
#include <string>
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

namespace tabletfx::audio::global_audio {
namespace {

using Json = nlohmann::json;

constexpr std::string_view kFormatId = "multifx.global-audio-settings";
constexpr std::uint64_t kSchemaVersion = 1U;
constexpr std::size_t kMaxJsonDepth = 2U;
constexpr std::size_t kMaxTempAttempts = 64U;

bool fail(std::string& error, std::string message) {
    error = std::move(message);
    return false;
}

bool scan_json_depth(const std::string_view text, std::string& error) {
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
                return fail(error, "global audio settings JSON exceeds its nesting limit");
            }
        } else if (byte == '}' || byte == ']') {
            if (depth == 0U) {
                return fail(error, "global audio settings JSON closes an unopened container");
            }
            --depth;
        }
    }
    return true;
}

bool parse_unique_json(const std::string_view text, Json& output,
                       std::string& error) {
    if (text.size() > kMaxDocumentBytes) {
        return fail(error, "global audio settings document exceeds the 4 KiB limit");
    }
    if (!scan_json_depth(text, error)) return false;

    std::vector<std::unordered_set<std::string>> keys_by_depth;
    const auto callback = [&keys_by_depth](const int depth,
                                           const Json::parse_event_t event,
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
            if (keys_by_depth.size() <= object_depth ||
                !keys_by_depth[object_depth].insert(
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
        return fail(error, std::string("global audio settings JSON is invalid: ") +
                           exception.what());
    }
    return true;
}

bool only_keys(const Json& object,
               const std::initializer_list<std::string_view> keys) noexcept {
    if (!object.is_object() || object.size() != keys.size()) return false;
    for (const auto& item : object.items()) {
        if (std::find(keys.begin(), keys.end(), item.key()) == keys.end()) {
            return false;
        }
    }
    return true;
}

bool read_number(const Json& object, const std::string_view key,
                 double& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_number()) return false;
    value = iterator->get<double>();
    return std::isfinite(value);
}

bool validate_destination(const std::filesystem::path& path,
                          std::string& error) {
    if (path.empty() || path.filename().empty()) {
        return fail(error, "global audio settings destination must name a file");
    }
    const auto parent = path.has_parent_path() ? path.parent_path()
                                                : std::filesystem::path{"."};
    std::error_code filesystem_error;
    if (!std::filesystem::is_directory(parent, filesystem_error) ||
        filesystem_error) {
        return fail(error, "global audio settings destination directory is unavailable" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }

    filesystem_error.clear();
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error &&
        filesystem_error != std::errc::no_such_file_or_directory) {
        return fail(error, "could not inspect global audio settings destination: " +
                           filesystem_error.message());
    }
    if (!filesystem_error && status.type() != std::filesystem::file_type::not_found &&
        (std::filesystem::is_symlink(status) ||
         !std::filesystem::is_regular_file(status))) {
        return fail(error, "global audio settings destination must be a regular file");
    }
    return true;
}

std::filesystem::path temporary_sibling_path(
    const std::filesystem::path& destination, const std::uint64_t sequence) {
    static std::atomic<std::uint64_t> counter{0U};
    const auto tick = std::chrono::steady_clock::now().time_since_epoch().count();
    auto temporary = destination;
    temporary += ".tmp." + std::to_string(tick) + "." +
                 std::to_string(sequence) + "." +
                 std::to_string(counter.fetch_add(1U, std::memory_order_relaxed));
    return temporary;
}

bool write_exclusive_file(const std::filesystem::path& path,
                          const std::string_view contents,
                          bool& already_exists, std::string& error) {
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
        return fail(error, "could not create global audio settings temporary file: " +
                           std::error_code(static_cast<int>(code),
                                           std::system_category()).message());
    }
    std::size_t offset = 0U;
    bool ok = true;
    while (offset < contents.size()) {
        const auto remaining = contents.size() - offset;
        const DWORD chunk = static_cast<DWORD>(std::min<std::size_t>(
            remaining, static_cast<std::size_t>(MAXDWORD)));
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
        return fail(error, "could not write complete global audio settings file: " +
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
        return fail(error, "could not create global audio settings temporary file: " +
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
        return fail(error, "could not write complete global audio settings file: " +
                           std::error_code(code, std::generic_category()).message());
    }
#endif
    return true;
}

bool write_temporary_sibling(const std::filesystem::path& destination,
                             const std::string_view contents,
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
    return fail(error, "could not reserve a unique global audio settings temporary file");
}

bool replace_file(const std::filesystem::path& temporary,
                  const std::filesystem::path& destination,
                  std::string& error) {
#if defined(_WIN32)
    if (MoveFileExW(temporary.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
        const auto code = static_cast<int>(GetLastError());
        return fail(error, "atomic global audio settings replacement failed: " +
                           std::error_code(code, std::system_category()).message());
    }
#else
    if (std::rename(temporary.c_str(), destination.c_str()) != 0) {
        return fail(error, "atomic global audio settings replacement failed: " +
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
        return fail(error, "global audio settings source must be a regular non-link file" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error) {
        return fail(error, "could not inspect global audio settings file size: " +
                           filesystem_error.message());
    }
    if (size > kMaxDocumentBytes) {
        return fail(error, "global audio settings file exceeds the 4 KiB limit");
    }

    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "could not open global audio settings file");
    std::string candidate(static_cast<std::size_t>(size), '\0');
    if (!candidate.empty()) {
        input.read(candidate.data(), static_cast<std::streamsize>(candidate.size()));
        if (input.gcount() != static_cast<std::streamsize>(candidate.size())) {
            return fail(error, "global audio settings file changed or ended while being read");
        }
    }
    char extra = 0;
    if (input.read(&extra, 1)) {
        return fail(error, "global audio settings file grew beyond the 4 KiB limit");
    }
    if (input.bad()) return fail(error, "global audio settings file read failed");
    contents = std::move(candidate);
    return true;
}

} // namespace

bool validate(const Settings& settings, std::string& error) {
    error.clear();
    if (!std::isfinite(settings.input_gain_db) ||
        settings.input_gain_db < kMinGainDb ||
        settings.input_gain_db > kMaxGainDb) {
        return fail(error, "input gain must be finite and within -24 to +12 dB");
    }
    if (!std::isfinite(settings.output_gain_db) ||
        settings.output_gain_db < kMinGainDb ||
        settings.output_gain_db > kMaxGainDb) {
        return fail(error, "output gain must be finite and within -24 to +12 dB");
    }
    if (!std::isfinite(settings.input_gate_threshold_db) ||
        settings.input_gate_threshold_db < kMinGateThresholdDb ||
        settings.input_gate_threshold_db > kMaxGateThresholdDb) {
        return fail(error, "input gate threshold must be finite and within -80 to -20 dB");
    }
    return true;
}

bool serialize(const Settings& settings, std::string& json_text,
               std::string& error) {
    if (!validate(settings, error)) return false;
    try {
        const Json document = {
            {"format", kFormatId},
            {"schema_version", kSchemaVersion},
            {"input_gain_db", settings.input_gain_db},
            {"output_gain_db", settings.output_gain_db},
            {"input_gate_enabled", settings.input_gate_enabled},
            {"input_gate_threshold_db", settings.input_gate_threshold_db},
        };
        auto candidate = document.dump(2, ' ', false,
                                       Json::error_handler_t::strict) + "\n";
        if (candidate.size() > kMaxDocumentBytes) {
            return fail(error, "serialized global audio settings exceed the 4 KiB limit");
        }
        json_text = std::move(candidate);
    } catch (const std::exception& exception) {
        return fail(error, std::string("global audio settings serialization failed: ") +
                           exception.what());
    }
    return true;
}

bool parse(const std::string_view json_text, Settings& settings,
           std::string& error) {
    error.clear();
    Json document;
    if (!parse_unique_json(json_text, document, error)) return false;
    if (!only_keys(document, {"format", "schema_version", "input_gain_db",
                              "output_gain_db", "input_gate_enabled",
                              "input_gate_threshold_db"}) ||
        !document.at("format").is_string() ||
        document.at("format").get<std::string>() != kFormatId ||
        !document.at("schema_version").is_number_unsigned() ||
        document.at("schema_version").get<std::uint64_t>() != kSchemaVersion ||
        !document.at("input_gate_enabled").is_boolean()) {
        return fail(error, "global audio settings format, version, or fields are invalid");
    }

    Settings candidate;
    if (!read_number(document, "input_gain_db", candidate.input_gain_db) ||
        !read_number(document, "output_gain_db", candidate.output_gain_db) ||
        !read_number(document, "input_gate_threshold_db",
                     candidate.input_gate_threshold_db)) {
        return fail(error, "global audio settings values are invalid");
    }
    candidate.input_gate_enabled = document.at("input_gate_enabled").get<bool>();
    if (!validate(candidate, error)) return false;
    settings = candidate;
    return true;
}

std::optional<std::filesystem::path> default_file_path(
    const std::filesystem::path& user_config_directory) {
    if (user_config_directory.empty() || !user_config_directory.is_absolute()) {
        return std::nullopt;
    }
    return user_config_directory / "multifx" / "global-audio.json";
}

std::optional<std::filesystem::path> linux_default_file_path(
    const std::filesystem::path& xdg_config_home,
    const std::filesystem::path& home_directory) {
    if (!xdg_config_home.empty() && xdg_config_home.is_absolute()) {
        return default_file_path(xdg_config_home);
    }
    if (!home_directory.empty() && home_directory.is_absolute()) {
        return default_file_path(home_directory / ".config");
    }
    return std::nullopt;
}

std::optional<std::filesystem::path> windows_default_file_path(
    const std::filesystem::path& local_app_data_directory) {
    if (local_app_data_directory.empty() ||
        !local_app_data_directory.is_absolute()) {
        return std::nullopt;
    }
    return local_app_data_directory / "Multifx" / "global-audio.json";
}

bool ensure_parent_directory(const std::filesystem::path& file_path,
                             std::string& error) {
    error.clear();
    if (file_path.empty() || file_path.filename().empty()) {
        return fail(error, "global audio settings destination must name a file");
    }
    const auto parent = file_path.has_parent_path()
        ? file_path.parent_path() : std::filesystem::path{"."};
    std::error_code filesystem_error;
    std::filesystem::create_directories(parent, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_directory(parent, filesystem_error) ||
        filesystem_error) {
        return fail(error, "global audio settings destination directory is unavailable" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }
    return true;
}

bool save_file(const std::filesystem::path& path, const Settings& settings,
               std::string& error) {
    error.clear();
    std::string json_text;
    if (!serialize(settings, json_text, error) ||
        !ensure_parent_directory(path, error) ||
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

bool load_file(const std::filesystem::path& path, Settings& settings,
               std::string& error) {
    error.clear();
    std::string contents;
    if (!file_contents(path, contents, error)) return false;
    return parse(contents, settings, error);
}

FileLoadStatus load_file_if_present(const std::filesystem::path& path,
                                    Settings& settings,
                                    std::string& error) {
    error.clear();
    settings = Settings{};
    if (path.empty()) return FileLoadStatus::missing;

    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error &&
         status.type() == std::filesystem::file_type::not_found)) {
        return FileLoadStatus::missing;
    }
    if (filesystem_error) {
        error = "could not inspect global audio settings file: " +
                filesystem_error.message();
        return FileLoadStatus::invalid;
    }

    Settings candidate;
    if (!load_file(path, candidate, error)) return FileLoadStatus::invalid;
    settings = candidate;
    return FileLoadStatus::loaded;
}

} // namespace tabletfx::audio::global_audio
