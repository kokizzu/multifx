#include "tabletfx/nam/model_library.hpp"

#include "tabletfx/nam/model_runtime.hpp"

#include "json.hpp"

#include <algorithm>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cctype>
#include <cstdio>
#include <fstream>
#include <limits>
#include <mutex>
#include <system_error>
#include <utility>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#elif defined(__linux__) || defined(__ANDROID__)
#include <fcntl.h>
#include <linux/fs.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif

namespace tabletfx::nam {
namespace {

using Json = nlohmann::json;
namespace fs = std::filesystem;

constexpr std::uint64_t kMegabyte = 1024ULL * 1024ULL;
constexpr std::uint64_t kMaximumModelBytes = 32ULL * kMegabyte;
constexpr std::uint64_t kMaximumLibraryBytes = 512ULL * kMegabyte;
constexpr std::size_t kMaximumLibraryEntries = 128U;
constexpr std::size_t kMaximumLabelBytes = 128U;
constexpr std::size_t kMaximumProvenanceBytes = 512U;
constexpr std::size_t kMaximumSidecarBytes = 16U * 1024U;
constexpr std::size_t kMaximumTemporaryAttempts = 64U;
constexpr std::string_view kSidecarFormat = "multifx.user-nam-model";
constexpr std::uint64_t kSidecarVersion = 1U;
constexpr std::string_view kLibraryLockFilename = ".library.lock";
constexpr std::string_view kPackRootName = ".packs";
constexpr std::string_view kPackStagingName = ".staging";
constexpr std::string_view kPackManifestFilename = "manifest.json";
constexpr std::string_view kPackModelDirectoryName = "models";
constexpr std::string_view kPackFormat = "multifx.user-nam-pack";
constexpr std::uint64_t kPackVersion = 1U;
constexpr std::size_t kMaximumPackManifestBytes = 512U * 1024U;

struct PackManifestEntry {
    std::string sha256;
    std::uint64_t byte_length = 0U;
    std::string label;
    audio::preset::AssetProvenance provenance;
};

struct PackManifest {
    std::string id;
    std::vector<PackManifestEntry> entries;
};

std::mutex& library_operation_mutex() {
    static std::mutex mutex;
    return mutex;
}

std::atomic<std::uint64_t>& temporary_sequence() {
    static std::atomic<std::uint64_t> sequence{0U};
    return sequence;
}

bool valid_hash(std::string_view hash) noexcept {
    return hash.size() == 64U && std::all_of(
        hash.begin(), hash.end(), [](const char character) {
            return (character >= '0' && character <= '9') ||
                   (character >= 'a' && character <= 'f');
        });
}

bool valid_text(std::string_view value, const std::size_t maximum_bytes,
                const bool allow_empty) noexcept {
    if ((!allow_empty && value.empty()) || value.size() > maximum_bytes) {
        return false;
    }
    return std::none_of(value.begin(), value.end(), [](const char character) {
        const auto byte = static_cast<unsigned char>(character);
        return byte < 0x20U || byte == 0x7fU;
    });
}

std::string slot_name(const std::size_t slot_index) {
    return "slot-" + std::to_string(slot_index);
}

fs::path sidecar_path(const fs::path& model_path) {
    return model_path.parent_path() / "metadata.json";
}

bool is_reparse_or_symlink(const fs::path& path,
                           const fs::file_status& status,
                           std::error_code& error) {
    if (fs::is_symlink(status)) return true;
#ifdef _WIN32
    const DWORD attributes = GetFileAttributesW(path.c_str());
    if (attributes == INVALID_FILE_ATTRIBUTES) {
        error = std::error_code(static_cast<int>(GetLastError()),
                                std::system_category());
        return false;
    }
    return (attributes & FILE_ATTRIBUTE_REPARSE_POINT) != 0U;
#else
    (void)path;
    (void)error;
    return false;
#endif
}

bool regular_non_link_file(const fs::path& path, std::uint64_t& byte_length,
                           std::string& error) {
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(path, filesystem_error);
    if (filesystem_error || !fs::is_regular_file(status) ||
        is_reparse_or_symlink(path, status, filesystem_error) ||
        filesystem_error) {
        error = "file is not a regular non-link file";
        return false;
    }
    byte_length = fs::file_size(path, filesystem_error);
    if (filesystem_error) {
        error = "file size could not be read";
        return false;
    }
    return true;
}

bool path_entry_exists(const fs::path& path, bool& exists, std::string& error) {
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(path, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory) {
        exists = false;
        return true;
    }
    if (filesystem_error) {
        error = "NAM library destination status could not be read";
        return false;
    }
    exists = status.type() != fs::file_type::not_found;
    return true;
}

bool directory_non_link(const fs::path& path, std::string& error) {
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(path, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory) {
        filesystem_error.clear();
        return false;
    }
    if (filesystem_error || !fs::is_directory(status) ||
        is_reparse_or_symlink(path, status, filesystem_error) ||
        filesystem_error) {
        error = "directory is unavailable or is a link/reparse point";
        return false;
    }
    return true;
}

bool absolute_root(const fs::path& requested, fs::path& output,
                   std::string& error) {
    std::error_code filesystem_error;
    output = fs::absolute(requested, filesystem_error).lexically_normal();
    if (filesystem_error || output.empty()) {
        error = "library root path could not be made absolute";
        return false;
    }
    return true;
}

bool canonical_root(const fs::path& requested, fs::path& output,
                    std::string& error) {
    if (!absolute_root(requested, output, error)) return false;
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(output, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory) {
        error.clear();
        return true;
    }
    if (filesystem_error || !fs::is_directory(status) ||
        is_reparse_or_symlink(output, status, filesystem_error) ||
        filesystem_error) {
        error = "library root is unavailable or is a link/reparse point";
        return false;
    }
    output = fs::canonical(output, filesystem_error);
    if (filesystem_error) {
        error = "library root could not be canonicalized";
        return false;
    }
    return true;
}

bool ensure_root(const fs::path& requested, fs::path& output,
                 std::string& error) {
    if (!absolute_root(requested, output, error)) return false;
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(output, filesystem_error);
    const bool root_missing =
        filesystem_error == std::errc::no_such_file_or_directory;
    if (root_missing) {
        filesystem_error.clear();
    } else if (filesystem_error || !fs::is_directory(status) ||
               is_reparse_or_symlink(output, status, filesystem_error) ||
               filesystem_error) {
        error = "library root is unavailable or is a link/reparse point";
        return false;
    }
    if (root_missing) {
        fs::create_directories(output, filesystem_error);
        if (filesystem_error) {
            error = "library root directory could not be created";
            return false;
        }
    }
    output = fs::canonical(output, filesystem_error);
    if (filesystem_error) {
        error = "library root could not be canonicalized";
        return false;
    }
    return true;
}

class LibraryImportLock final {
public:
    LibraryImportLock() = default;
    LibraryImportLock(const LibraryImportLock&) = delete;
    LibraryImportLock& operator=(const LibraryImportLock&) = delete;

    ~LibraryImportLock() { release(); }

    bool acquire(const fs::path& path, std::string& error) {
#ifdef _WIN32
        handle_ = CreateFileW(path.c_str(), GENERIC_READ | GENERIC_WRITE,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr,
                              OPEN_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL |
                                  FILE_FLAG_OPEN_REPARSE_POINT,
                              nullptr);
        if (handle_ == INVALID_HANDLE_VALUE) {
            error = "NAM library lock file could not be opened safely: ";
            error += std::error_code(static_cast<int>(GetLastError()),
                                     std::system_category()).message();
            return false;
        }
        BY_HANDLE_FILE_INFORMATION information{};
        if (!GetFileInformationByHandle(handle_, &information) ||
            (information.dwFileAttributes &
             (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) != 0U ||
            information.nNumberOfLinks != 1U) {
            error = "NAM library lock path is not a safe regular file";
            release();
            return false;
        }
        if (!LockFileEx(handle_, LOCKFILE_EXCLUSIVE_LOCK |
                            LOCKFILE_FAIL_IMMEDIATELY,
                        0U, MAXDWORD, MAXDWORD, &overlapped_)) {
            error = "NAM library is already locked or its lock could not be acquired: ";
            error += std::error_code(static_cast<int>(GetLastError()),
                                     std::system_category()).message();
            release();
            return false;
        }
        locked_ = true;
        return true;
#elif defined(__linux__) || defined(__ANDROID__)
#if defined(O_NOFOLLOW)
        int flags = O_CREAT | O_RDWR | O_NOFOLLOW;
#if defined(O_CLOEXEC)
        flags |= O_CLOEXEC;
#endif
        descriptor_ = ::open(path.c_str(), flags, S_IRUSR | S_IWUSR);
        if (descriptor_ < 0) {
            error = "NAM library lock file could not be opened safely: ";
            error += std::error_code(errno, std::generic_category()).message();
            return false;
        }
        struct stat opened_status{};
        if (::fstat(descriptor_, &opened_status) != 0 ||
            !S_ISREG(opened_status.st_mode) || opened_status.st_nlink != 1) {
            error = "NAM library lock path is not a safe regular file";
            release();
            return false;
        }
        if (::flock(descriptor_, LOCK_EX | LOCK_NB) != 0) {
            error = "NAM library is already locked or its lock could not be acquired: ";
            error += std::error_code(errno, std::generic_category()).message();
            release();
            return false;
        }
        struct stat named_status{};
        if (::lstat(path.c_str(), &named_status) != 0 ||
            !S_ISREG(named_status.st_mode) || named_status.st_nlink != 1 ||
            opened_status.st_dev != named_status.st_dev ||
            opened_status.st_ino != named_status.st_ino) {
            error = "NAM library lock path changed while the lock was acquired";
            release();
            return false;
        }
        locked_ = true;
        return true;
#else
        (void)path;
        error = "NAM library lock requires safe no-follow file opens";
        return false;
#endif
#else
        (void)path;
        error = "cross-process NAM library locking is unsupported on this platform";
        return false;
#endif
    }

private:
    void release() noexcept {
#ifdef _WIN32
        if (handle_ != INVALID_HANDLE_VALUE) {
            if (locked_) {
                (void)UnlockFileEx(handle_, 0U, MAXDWORD, MAXDWORD,
                                   &overlapped_);
            }
            (void)CloseHandle(handle_);
            handle_ = INVALID_HANDLE_VALUE;
        }
#elif defined(__linux__) || defined(__ANDROID__)
        if (descriptor_ >= 0) {
            if (locked_) (void)::flock(descriptor_, LOCK_UN);
            (void)::close(descriptor_);
            descriptor_ = -1;
        }
#endif
        locked_ = false;
    }

#ifdef _WIN32
    HANDLE handle_ = INVALID_HANDLE_VALUE;
    OVERLAPPED overlapped_{};
#elif defined(__linux__) || defined(__ANDROID__)
    int descriptor_ = -1;
#endif
    bool locked_ = false;
};

bool ensure_child_directory(const fs::path& root, const fs::path& child,
                            std::string& error) {
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(child, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory) {
        filesystem_error.clear();
        fs::create_directory(child, filesystem_error);
        if (filesystem_error) {
            error = "library subdirectory could not be created";
            return false;
        }
    } else if (filesystem_error || !fs::is_directory(status) ||
               is_reparse_or_symlink(child, status, filesystem_error) ||
               filesystem_error) {
        error = "library subdirectory is unavailable or is a link/reparse point";
        return false;
    }
    const auto canonical_child = fs::canonical(child, filesystem_error);
    if (filesystem_error || canonical_child.parent_path() != root) {
        error = "library subdirectory escaped its canonical root";
        return false;
    }
    return true;
}

bool safe_source_file(const fs::path& path, const UserNamModelLibraryLimits& limits,
                      std::uint64_t& byte_length, std::string& error) {
    if (!regular_non_link_file(path, byte_length, error)) return false;
    const auto maximum = std::min<std::uint64_t>(
        limits.inspection.max_file_bytes, kMaximumModelBytes);
    if (byte_length == 0U || byte_length > maximum) {
        error = "NAM model is empty or exceeds the 32 MiB library limit";
        return false;
    }
    return true;
}

Inspection inspect_explicit_48k_model(
    const fs::path& path, const UserNamModelLibraryLimits& limits,
    const std::string_view expected_hash, std::string& error) {
    auto inspection_limits = limits.inspection;
    inspection_limits.max_file_bytes = std::min<std::size_t>(
        inspection_limits.max_file_bytes,
        static_cast<std::size_t>(kMaximumModelBytes));
    const auto inspection = inspect_nam_file(path, inspection_limits);
    if (inspection.sample_rate_assumed) {
        error = "NAM personal library requires an explicit 48000 Hz model sample rate";
        return {};
    }
    if (inspection.sample_rate_hz != 48000.0) {
        error = "NAM personal library accepts only explicitly trained 48000 Hz models";
        return {};
    }
    if (!expected_hash.empty() && inspection.file_sha256 != expected_hash) {
        error = "NAM model changed after its content-hash identity was recorded";
        return {};
    }
    return inspection;
}

bool validate_mono_runtime(const fs::path& path, const Inspection& inspection,
                           const UserNamModelLibraryLimits& limits,
                           std::string& error) {
    try {
        ModelRuntimeOptions options;
        options.sample_rate_hz = 48000.0;
        options.inspection_limits = limits.inspection;
        options.inspection_limits.max_file_bytes = std::min<std::size_t>(
            options.inspection_limits.max_file_bytes,
            static_cast<std::size_t>(kMaximumModelBytes));
        options.expected_model_file_sha256 = inspection.file_sha256;
        // NamAmpModel construction validates the supported A2 graph and its
        // one-input/one-output NAM Core contract. It does no guitar processing;
        // this preparation is deliberately kept on the import/worker thread.
        auto model = NamAmpModel::load_file(path, options);
        if (model.inspection().file_sha256 != inspection.file_sha256 ||
            model.inspection().sample_rate_assumed ||
            model.inspection().sample_rate_hz != 48000.0) {
            error = "NAM runtime validation no longer matches the inspected 48 kHz model";
            return false;
        }
        return true;
    } catch (const std::exception& exception) {
        error = "NAM Core rejected the model's mono A2 runtime format: ";
        error += exception.what();
        return false;
    } catch (...) {
        error = "NAM Core rejected the model's mono A2 runtime format";
        return false;
    }
}

Json pack_manifest_core_json(const std::vector<PackManifestEntry>& entries) {
    Json models = Json::array();
    for (const auto& entry : entries) {
        models.push_back(Json{
            {"sha256", entry.sha256},
            {"byte_length", entry.byte_length},
            {"label", entry.label},
            {"provenance", Json{
                {"origin", entry.provenance.origin},
                {"license", entry.provenance.license},
                {"attribution", entry.provenance.attribution}}}});
    }
    return Json{{"format", kPackFormat}, {"version", kPackVersion},
                {"models", std::move(models)}};
}

bool serialize_pack_manifest(const std::vector<PackManifestEntry>& entries,
                             std::string& id, std::string& text,
                             std::string& error) {
    try {
        auto core = pack_manifest_core_json(entries);
        id = sha256_hex(core.dump());
        auto document = core;
        document["id"] = id;
        text = document.dump();
        if (!valid_hash(id) || text.empty() ||
            text.size() > kMaximumPackManifestBytes) {
            error = "NAM pack manifest exceeds its bounded size";
            return false;
        }
    } catch (const std::exception& exception) {
        error = "NAM pack manifest could not be serialized: ";
        error += exception.what();
        return false;
    }
    return true;
}

bool read_pack_manifest(const fs::path& path, const std::string_view expected_id,
                        const UserNamModelLibraryLimits& limits,
                        PackManifest& output, std::uint64_t& byte_length,
                        std::string& error) {
    if (!regular_non_link_file(path, byte_length, error)) return false;
    if (byte_length == 0U || byte_length > kMaximumPackManifestBytes) {
        error = "NAM pack manifest is empty or exceeds its bounded size";
        return false;
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) {
        error = "NAM pack manifest could not be opened";
        return false;
    }
    std::string text(static_cast<std::size_t>(byte_length), '\0');
    input.read(text.data(), static_cast<std::streamsize>(text.size()));
    if (input.gcount() != static_cast<std::streamsize>(text.size()) ||
        input.peek() != std::char_traits<char>::eof() || input.bad()) {
        error = "NAM pack manifest changed while being read";
        return false;
    }
    try {
        const auto document = Json::parse(text);
        if (!document.is_object() || document.size() != 4U ||
            document.value("format", std::string{}) != kPackFormat ||
            document.value("version", std::uint64_t{}) != kPackVersion ||
            !document.contains("id") || !document["id"].is_string() ||
            !document.contains("models") || !document["models"].is_array()) {
            error = "NAM pack manifest has an unsupported shape or version";
            return false;
        }
        const auto id = document["id"].get<std::string>();
        const auto& models = document["models"];
        if (!valid_hash(id) || id != expected_id || models.empty() ||
            models.size() > limits.maximum_entries) {
            error = "NAM pack identity or model count is invalid";
            return false;
        }
        PackManifest candidate;
        candidate.id = id;
        candidate.entries.reserve(models.size());
        for (const auto& model : models) {
            if (!model.is_object() || model.size() != 4U ||
                !model.contains("sha256") || !model["sha256"].is_string() ||
                !model.contains("byte_length") ||
                !model["byte_length"].is_number_unsigned() ||
                !model.contains("label") || !model["label"].is_string() ||
                !model.contains("provenance") ||
                !model["provenance"].is_object()) {
                error = "NAM pack model metadata has an unsupported shape";
                return false;
            }
            PackManifestEntry entry;
            entry.sha256 = model["sha256"].get<std::string>();
            entry.byte_length = model["byte_length"].get<std::uint64_t>();
            entry.label = model["label"].get<std::string>();
            const auto& provenance = model["provenance"];
            if (provenance.size() != 3U ||
                !provenance.contains("origin") ||
                !provenance["origin"].is_string() ||
                !provenance.contains("license") ||
                !provenance["license"].is_string() ||
                !provenance.contains("attribution") ||
                !provenance["attribution"].is_string()) {
                error = "NAM pack provenance metadata has an unsupported shape";
                return false;
            }
            entry.provenance.origin = provenance["origin"].get<std::string>();
            entry.provenance.license = provenance["license"].get<std::string>();
            entry.provenance.attribution =
                provenance["attribution"].get<std::string>();
            if (!valid_hash(entry.sha256) || entry.byte_length == 0U ||
                entry.byte_length > kMaximumModelBytes ||
                !valid_text(entry.label, kMaximumLabelBytes, false) ||
                !valid_text(entry.provenance.origin, kMaximumProvenanceBytes, true) ||
                !valid_text(entry.provenance.license, kMaximumProvenanceBytes, true) ||
                !valid_text(entry.provenance.attribution,
                            kMaximumProvenanceBytes, true) ||
                std::any_of(candidate.entries.begin(), candidate.entries.end(),
                    [&entry](const PackManifestEntry& previous) {
                        return previous.sha256 == entry.sha256;
                    })) {
                error = "NAM pack model metadata is invalid or duplicated";
                return false;
            }
            candidate.entries.push_back(std::move(entry));
        }
        const auto core = pack_manifest_core_json(candidate.entries);
        if (sha256_hex(core.dump()) != candidate.id) {
            error = "NAM pack manifest failed its content-address check";
            return false;
        }
        output = std::move(candidate);
    } catch (const std::exception& exception) {
        error = "NAM pack manifest is not valid bounded JSON: ";
        error += exception.what();
        return false;
    }
    return true;
}

fs::path pack_model_path(const fs::path& pack_directory,
                         const std::string_view hash) {
    return pack_directory / std::string(kPackModelDirectoryName) /
        (std::string(hash) + ".nam");
}

bool read_pack_bundle(const fs::path& pack_directory,
                      const std::string_view expected_id,
                      const UserNamModelLibraryLimits& limits,
                      UserNamModelPack& output, std::string& error) {
    error.clear();
    if (!directory_non_link(pack_directory, error)) {
        if (error.empty()) error = "NAM pack directory is missing";
        return false;
    }
    std::error_code filesystem_error;
    for (fs::directory_iterator iterator(pack_directory, filesystem_error), end;
         !filesystem_error && iterator != end; iterator.increment(filesystem_error)) {
        const auto name = iterator->path().filename().string();
        if (name != kPackManifestFilename && name != kPackModelDirectoryName) {
            error = "NAM pack contains an unrecognized entry";
            return false;
        }
    }
    if (filesystem_error) {
        error = "NAM pack directory could not be completely inspected";
        return false;
    }
    PackManifest manifest;
    std::uint64_t manifest_bytes = 0U;
    if (!read_pack_manifest(pack_directory / std::string(kPackManifestFilename),
                            expected_id, limits, manifest, manifest_bytes,
                            error)) {
        return false;
    }
    const auto models_directory =
        pack_directory / std::string(kPackModelDirectoryName);
    if (!directory_non_link(models_directory, error)) {
        if (error.empty()) error = "NAM pack model directory is missing";
        return false;
    }

    UserNamModelPack candidate;
    candidate.id = manifest.id;
    candidate.absolute_path = pack_directory;
    candidate.entries.reserve(manifest.entries.size());
    std::uint64_t bundle_bytes = manifest_bytes;
    for (const auto& declared : manifest.entries) {
        if (bundle_bytes > limits.maximum_total_bytes ||
            declared.byte_length > limits.maximum_total_bytes - bundle_bytes) {
            error = "NAM pack exceeds its configured storage limit";
            return false;
        }
        bundle_bytes += declared.byte_length;
        const auto path = pack_model_path(pack_directory, declared.sha256);
        std::uint64_t byte_length = 0U;
        if (!regular_non_link_file(path, byte_length, error) ||
            byte_length != declared.byte_length) {
            if (error.empty()) error = "NAM pack model is missing or has a different size";
            return false;
        }
        Inspection inspection;
        try {
            inspection = inspect_explicit_48k_model(
                path, limits, declared.sha256, error);
        } catch (const std::exception& exception) {
            error = "NAM pack model inspection failed: ";
            error += exception.what();
            return false;
        }
        if (!error.empty() || inspection.file_sha256 != declared.sha256 ||
            !validate_mono_runtime(path, inspection, limits, error)) {
            if (error.empty()) error = "NAM pack model runtime validation failed";
            return false;
        }
        candidate.entries.push_back(UserNamModelPackEntry{
            path, fs::path(kPackRootName) / manifest.id /
                std::string(kPackModelDirectoryName) /
                (declared.sha256 + ".nam"),
            declared.label, declared.sha256, declared.byte_length,
            std::move(inspection), declared.provenance});
    }
    std::size_t found_models = 0U;
    for (fs::directory_iterator iterator(models_directory, filesystem_error), end;
         !filesystem_error && iterator != end; iterator.increment(filesystem_error)) {
        ++found_models;
        const auto name = iterator->path().filename().string();
        if (name.size() != 68U || name.substr(64U) != ".nam" ||
            !valid_hash(std::string_view(name).substr(0U, 64U)) ||
            std::none_of(manifest.entries.begin(), manifest.entries.end(),
                [&name](const PackManifestEntry& entry) {
                    return name == entry.sha256 + ".nam";
                })) {
            error = "NAM pack model directory contains an unrecognized entry";
            return false;
        }
    }
    if (filesystem_error || found_models != manifest.entries.size()) {
        error = "NAM pack model directory is incomplete";
        return false;
    }
    output = std::move(candidate);
    return true;
}

bool add_library_usage(const std::uint64_t byte_length,
                       const UserNamModelLibraryLimits& limits,
                       std::uint64_t& total_bytes, const char* description,
                       std::string& error) {
    if (total_bytes > limits.maximum_total_bytes ||
        byte_length > limits.maximum_total_bytes - total_bytes) {
        error = description;
        return false;
    }
    total_bytes += byte_length;
    return true;
}

bool account_pack_staging(const fs::path& stage_path,
                          const UserNamModelLibraryLimits& limits,
                          std::size_t& entry_count, std::uint64_t& total_bytes,
                          std::string& error) {
    if (!directory_non_link(stage_path, error)) {
        if (error.empty()) error = "NAM pack staging entry is not a safe directory";
        return false;
    }
    const auto models_path = stage_path /
        std::string(kPackModelDirectoryName);
    bool models_exist = false;
    if (!path_entry_exists(models_path, models_exist, error)) return false;
    std::size_t staged_entries = 0U;
    if (models_exist) {
        if (!directory_non_link(models_path, error)) return false;
        std::error_code filesystem_error;
        fs::directory_iterator iterator(models_path, filesystem_error);
        const fs::directory_iterator end;
        if (filesystem_error) {
            error = "NAM pack staging models could not be inspected";
            return false;
        }
        while (iterator != end) {
            const auto model_path = iterator->path();
            const auto name = model_path.filename().string();
            if (name.size() != 68U || name.substr(64U) != ".nam" ||
                !valid_hash(std::string_view(name).substr(0U, 64U))) {
                error = "NAM pack staging contains an unrecognized model file";
                return false;
            }
            std::uint64_t model_bytes = 0U;
            if (!regular_non_link_file(model_path, model_bytes, error) ||
                model_bytes > kMaximumModelBytes) {
                if (error.empty()) error = "staged NAM pack model exceeds 32 MiB";
                return false;
            }
            ++staged_entries;
            if (staged_entries > limits.maximum_entries ||
                entry_count > limits.maximum_entries - staged_entries) {
                error = "NAM pack staged model count exceeds its configured limit";
                return false;
            }
            if (!add_library_usage(model_bytes, limits, total_bytes,
                    "NAM pack staged imports exceed bounded storage capacity",
                    error)) {
                return false;
            }
            iterator.increment(filesystem_error);
            if (filesystem_error) {
                error = "NAM pack staging model enumeration failed";
                return false;
            }
        }
    }

    const auto manifest_path = stage_path /
        std::string(kPackManifestFilename);
    bool manifest_exists = false;
    if (!path_entry_exists(manifest_path, manifest_exists, error)) return false;
    if (manifest_exists) {
        std::uint64_t manifest_bytes = 0U;
        if (!regular_non_link_file(manifest_path, manifest_bytes, error) ||
            manifest_bytes > kMaximumPackManifestBytes) {
            if (error.empty()) error = "staged NAM pack manifest exceeds its limit";
            return false;
        }
        if (!add_library_usage(manifest_bytes, limits, total_bytes,
                "NAM pack staged manifests exceed bounded storage capacity",
                error)) {
            return false;
        }
    }

    std::error_code filesystem_error;
    for (fs::directory_iterator iterator(stage_path, filesystem_error), end;
         !filesystem_error && iterator != end; iterator.increment(filesystem_error)) {
        const auto name = iterator->path().filename().string();
        if (name != kPackModelDirectoryName && name != kPackManifestFilename) {
            error = "NAM pack staging contains an unrecognized entry";
            return false;
        }
    }
    if (filesystem_error) {
        error = "NAM pack staging directory could not be completely inspected";
        return false;
    }
    entry_count += staged_entries;
    return true;
}

bool account_pack_storage(const fs::path& root,
                          const UserNamModelLibraryLimits& limits,
                          std::size_t& entry_count, std::uint64_t& total_bytes,
                          std::string& error) {
    const auto pack_root = root / std::string(kPackRootName);
    std::string directory_error;
    if (!directory_non_link(pack_root, directory_error)) {
        if (directory_error.empty()) return true;
        error = std::move(directory_error);
        return false;
    }
    std::error_code filesystem_error;
    fs::directory_iterator iterator(pack_root, filesystem_error);
    const fs::directory_iterator end;
    if (filesystem_error) {
        error = "NAM pack root could not be inspected for capacity";
        return false;
    }
    while (iterator != end) {
        const auto path = iterator->path();
        const auto name = path.filename().string();
        if (name == kPackStagingName) {
            if (!directory_non_link(path, error)) return false;
            std::error_code stage_error;
            fs::directory_iterator stage_iterator(path, stage_error);
            const fs::directory_iterator stage_end;
            if (stage_error) {
                error = "NAM pack staging root could not be inspected";
                return false;
            }
            while (stage_iterator != stage_end) {
                const auto stage_path = stage_iterator->path();
                if (stage_path.filename().string().rfind("import-", 0U) != 0U) {
                    error = "NAM pack staging contains an unexpected entry";
                    return false;
                }
                if (!account_pack_staging(stage_path, limits, entry_count,
                                          total_bytes, error)) {
                    return false;
                }
                stage_iterator.increment(stage_error);
                if (stage_error) {
                    error = "NAM pack staging enumeration failed";
                    return false;
                }
            }
        } else {
            if (!valid_hash(name) || !directory_non_link(path, error)) {
                if (error.empty()) error = "NAM pack root contains an unrecognized entry";
                return false;
            }
            PackManifest manifest;
            std::uint64_t manifest_bytes = 0U;
            if (!read_pack_manifest(path /
                    std::string(kPackManifestFilename), name, limits,
                    manifest, manifest_bytes, error)) {
                return false;
            }
            const auto models_path = path /
                std::string(kPackModelDirectoryName);
            if (!directory_non_link(models_path, error)) {
                if (error.empty()) error = "NAM pack model directory is missing";
                return false;
            }
            if (entry_count > limits.maximum_entries ||
                manifest.entries.size() > limits.maximum_entries - entry_count) {
                error = "NAM pack model count exceeds its configured limit";
                return false;
            }
            if (!add_library_usage(manifest_bytes, limits, total_bytes,
                    "NAM pack manifests exceed bounded storage capacity", error)) {
                return false;
            }
            for (const auto& declared : manifest.entries) {
                std::uint64_t model_bytes = 0U;
                if (!regular_non_link_file(pack_model_path(path, declared.sha256),
                                           model_bytes, error) ||
                    model_bytes != declared.byte_length) {
                    if (error.empty()) error = "NAM pack model has a different size";
                    return false;
                }
                if (!add_library_usage(model_bytes, limits, total_bytes,
                        "NAM pack models exceed bounded storage capacity", error)) {
                    return false;
                }
            }
            std::error_code model_error;
            std::size_t model_file_count = 0U;
            for (fs::directory_iterator model_iterator(models_path, model_error),
                 model_end; !model_error && model_iterator != model_end;
                 model_iterator.increment(model_error)) {
                ++model_file_count;
                const auto model_name = model_iterator->path().filename().string();
                if (model_name.size() != 68U || model_name.substr(64U) != ".nam" ||
                    std::none_of(manifest.entries.begin(), manifest.entries.end(),
                        [&model_name](const PackManifestEntry& entry) {
                            return model_name == entry.sha256 + ".nam";
                        })) {
                    error = "NAM pack model directory contains an unrecognized entry";
                    return false;
                }
            }
            if (model_error || model_file_count != manifest.entries.size()) {
                error = "NAM pack model directory is incomplete";
                return false;
            }
            entry_count += manifest.entries.size();
        }
        iterator.increment(filesystem_error);
        if (filesystem_error) {
            error = "NAM pack root enumeration failed";
            return false;
        }
    }
    return true;
}

bool sidecar_text_valid(std::string_view value, const std::size_t maximum_bytes,
                        const bool allow_empty) noexcept {
    return valid_text(value, maximum_bytes, allow_empty);
}

Json sidecar_json(const std::size_t slot_index, const std::string& hash,
                  const std::uint64_t byte_length, const std::string& label,
                  const audio::preset::AssetProvenance& provenance) {
    return Json{{"format", kSidecarFormat},
                {"version", kSidecarVersion},
                {"slot_index", slot_index},
                {"sha256", hash},
                {"byte_length", byte_length},
                {"label", label},
                {"provenance",
                 Json{{"origin", provenance.origin},
                      {"license", provenance.license},
                      {"attribution", provenance.attribution}}}};
}

bool read_sidecar(const fs::path& path, const std::size_t slot_index,
                  const std::string_view hash,
                  const std::uint64_t expected_byte_length,
                  std::string& label,
                  audio::preset::AssetProvenance& provenance,
                  std::string& error) {
    std::uint64_t byte_length = 0U;
    if (!regular_non_link_file(path, byte_length, error)) return false;
    if (byte_length == 0U || byte_length > kMaximumSidecarBytes) {
        error = "NAM library metadata sidecar is empty or oversized";
        return false;
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) {
        error = "NAM library metadata sidecar could not be opened";
        return false;
    }
    std::string text(static_cast<std::size_t>(byte_length), '\0');
    input.read(text.data(), static_cast<std::streamsize>(text.size()));
    if (input.gcount() != static_cast<std::streamsize>(text.size()) ||
        input.peek() != std::char_traits<char>::eof() || input.bad()) {
        error = "NAM library metadata sidecar changed while being read";
        return false;
    }
    try {
        const auto data = Json::parse(text);
        if (!data.is_object() || data.size() != 7U ||
            data.value("format", std::string{}) != kSidecarFormat ||
            data.value("version", std::uint64_t{}) != kSidecarVersion ||
            data.value("slot_index", kUserNamModelLibrarySlotCount) != slot_index ||
            data.value("sha256", std::string{}) != hash ||
            data.value("byte_length", std::uint64_t{}) != expected_byte_length ||
            !data.contains("label") || !data["label"].is_string() ||
            !data.contains("provenance") || !data["provenance"].is_object()) {
            error = "NAM library metadata sidecar does not match its slot/hash";
            return false;
        }
        const auto& metadata = data["provenance"];
        if (metadata.size() != 3U || !metadata.contains("origin") ||
            !metadata["origin"].is_string() || !metadata.contains("license") ||
            !metadata["license"].is_string() ||
            !metadata.contains("attribution") ||
            !metadata["attribution"].is_string()) {
            error = "NAM library provenance sidecar is malformed";
            return false;
        }
        label = data["label"].get<std::string>();
        provenance.origin = metadata["origin"].get<std::string>();
        provenance.license = metadata["license"].get<std::string>();
        provenance.attribution = metadata["attribution"].get<std::string>();
        if (!sidecar_text_valid(label, kMaximumLabelBytes, false) ||
            !sidecar_text_valid(provenance.origin, kMaximumProvenanceBytes, true) ||
            !sidecar_text_valid(provenance.license, kMaximumProvenanceBytes, true) ||
            !sidecar_text_valid(provenance.attribution,
                                kMaximumProvenanceBytes, true)) {
            error = "NAM library label or provenance exceeds its safe text bounds";
            return false;
        }
        return true;
    } catch (const std::exception&) {
        error = "NAM library metadata sidecar is not valid bounded JSON";
        return false;
    }
}

std::string serialize_sidecar(const std::size_t slot_index,
                              const std::string& hash,
                              const std::uint64_t byte_length,
                              const std::string& label,
                              const audio::preset::AssetProvenance& provenance,
                              std::string& error) {
    try {
        auto text = sidecar_json(slot_index, hash, byte_length, label,
                                 provenance).dump();
        if (text.size() > kMaximumSidecarBytes) {
            error = "NAM library metadata sidecar exceeds its 16 KiB limit";
            return {};
        }
        return text;
    } catch (const std::exception&) {
        error = "NAM library metadata contains invalid UTF-8 or JSON text";
        return {};
    }
}

bool write_file(const fs::path& path, const std::string_view bytes,
                std::string& error) {
    std::ofstream output(path, std::ios::binary | std::ios::trunc);
    if (!output) {
        error = "temporary NAM library file could not be opened";
        return false;
    }
    output.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    output.flush();
    if (!output) {
        error = "temporary NAM library file could not be written completely";
        return false;
    }
    output.close();
    if (!output) {
        error = "temporary NAM library file could not be closed cleanly";
        return false;
    }
    return true;
}

fs::path create_temporary_directory(const fs::path& staging_root,
                                    std::string& error) {
    const auto stamp = std::chrono::steady_clock::now()
                           .time_since_epoch().count();
    for (std::size_t attempt = 0U; attempt < kMaximumTemporaryAttempts;
         ++attempt) {
        const auto sequence = temporary_sequence().fetch_add(
            1U, std::memory_order_relaxed);
        const auto candidate = staging_root /
            ("import-" + std::to_string(stamp) + "-" +
             std::to_string(sequence));
        std::error_code filesystem_error;
        if (fs::create_directory(candidate, filesystem_error)) return candidate;
        if (filesystem_error && filesystem_error != std::errc::file_exists) {
            error = "temporary NAM library directory could not be created";
            return {};
        }
    }
    error = "temporary NAM library name could not be reserved";
    return {};
}

struct TemporaryDirectoryGuard {
    fs::path path;
    ~TemporaryDirectoryGuard() {
        if (path.empty()) return;
        std::error_code ignored;
        fs::remove_all(path, ignored);
    }
};

bool write_sidecar_to(const fs::path& path, const std::string_view text,
                      std::string& error) {
    return write_file(path, text, error);
}

bool publish_directory_no_replace(const fs::path& staged_path,
                                  const fs::path& destination,
                                  std::string& error) {
#ifdef _WIN32
    if (!MoveFileExW(staged_path.c_str(), destination.c_str(),
                     MOVEFILE_WRITE_THROUGH)) {
        error = "NAM library bundle could not be moved without replacing an existing directory";
        return false;
    }
    return true;
#elif defined(__linux__) && defined(SYS_renameat2) && defined(RENAME_NOREPLACE)
    const long status = ::syscall(SYS_renameat2, AT_FDCWD,
        staged_path.c_str(), AT_FDCWD, destination.c_str(), RENAME_NOREPLACE);
    if (status != 0L) {
        error = "NAM library bundle could not be atomically renamed without replacement: ";
        error += std::error_code(errno, std::generic_category()).message();
        return false;
    }
    return true;
#else
    (void)staged_path;
    (void)destination;
    error = "atomic no-replace NAM bundle publication is unsupported on this platform";
    return false;
#endif
}

bool replace_file_atomically(const fs::path& staged_path,
                             const fs::path& destination,
                             std::string& error) {
#ifdef _WIN32
    if (MoveFileExW(staged_path.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
        error = "NAM library metadata could not be atomically replaced: ";
        error += std::error_code(static_cast<int>(GetLastError()),
                                 std::system_category()).message();
        return false;
    }
#else
    if (std::rename(staged_path.c_str(), destination.c_str()) != 0) {
        error = "NAM library metadata could not be atomically replaced: ";
        error += std::error_code(errno, std::generic_category()).message();
        return false;
    }
#endif
    return true;
}

bool backfill_empty_sidecar_provenance(
    const fs::path& root, const UserNamModelLibraryEntry& existing,
    const audio::preset::AssetProvenance& provenance, std::string& error) {
    auto merged = existing.provenance;
    if (merged.origin.empty()) merged.origin = provenance.origin;
    if (merged.license.empty()) merged.license = provenance.license;
    if (merged.attribution.empty()) merged.attribution = provenance.attribution;
    if (merged.origin == existing.provenance.origin &&
        merged.license == existing.provenance.license &&
        merged.attribution == existing.provenance.attribution) {
        return true;
    }

    const auto staging_root = root / ".staging";
    if (!ensure_child_directory(root, staging_root, error)) return false;
    const auto staging_path = create_temporary_directory(staging_root, error);
    if (staging_path.empty()) return false;
    TemporaryDirectoryGuard cleanup{staging_path};
    const auto staged_metadata_path = staging_path / "metadata.json";
    const auto serialized = serialize_sidecar(
        existing.slot_index, existing.sha256, existing.byte_length,
        existing.label, merged, error);
    if (serialized.empty() ||
        !write_sidecar_to(staged_metadata_path, serialized, error)) {
        return false;
    }

    std::string staged_label;
    audio::preset::AssetProvenance staged_provenance;
    if (!read_sidecar(staged_metadata_path, existing.slot_index,
                      existing.sha256, existing.byte_length, staged_label,
                      staged_provenance, error)) {
        return false;
    }

    std::string current_label;
    audio::preset::AssetProvenance current_provenance;
    const auto metadata_path = sidecar_path(existing.absolute_path);
    if (!read_sidecar(metadata_path, existing.slot_index, existing.sha256,
                      existing.byte_length, current_label, current_provenance,
                      error)) {
        return false;
    }
    if (current_label != existing.label ||
        current_provenance.origin != existing.provenance.origin ||
        current_provenance.license != existing.provenance.license ||
        current_provenance.attribution != existing.provenance.attribution) {
        error = "NAM library metadata changed while provenance was being backfilled";
        return false;
    }
    return replace_file_atomically(staged_metadata_path, metadata_path, error);
}

/*
 * The final slot entry is one directory containing both model bytes and its
 * metadata. The only publication operation is the no-replace directory rename
 * above; scanners never inspect .staging and cannot observe a half-import.
 */

bool check_limits(const UserNamModelLibraryLimits& limits,
                  std::string& error) {
    if (limits.maximum_entries == 0U ||
        limits.maximum_entries > kMaximumLibraryEntries ||
        limits.maximum_total_bytes == 0U ||
        limits.maximum_total_bytes > kMaximumLibraryBytes ||
        limits.inspection.max_file_bytes == 0U) {
        error = "NAM personal library limits are invalid or exceed hard bounds";
        return false;
    }
    return true;
}

bool same_entry(const UserNamModelLibraryEntry& left,
                const UserNamModelLibraryEntry& right) noexcept {
    return left.slot_index == right.slot_index && left.sha256 == right.sha256;
}

std::optional<UserNamModelLibraryEntry> resolve_locked(
    const fs::path& requested_root, const std::size_t slot_index,
    const std::string_view hash, const UserNamModelLibraryLimits& limits,
    std::string& error) {
    if (slot_index >= kUserNamModelLibrarySlotCount || !valid_hash(hash)) {
        error = "NAM personal library slot or SHA-256 is invalid";
        return std::nullopt;
    }
    fs::path root;
    if (!canonical_root(requested_root, root, error)) return std::nullopt;
    bool root_exists = false;
    if (!path_entry_exists(root, root_exists, error)) return std::nullopt;
    if (!root_exists) {
        error = "NAM personal capture is missing from the library";
        return std::nullopt;
    }
    const auto slot_path = root / slot_name(slot_index);
    if (!directory_non_link(slot_path, error)) {
        if (error.empty()) error = "NAM personal capture is missing from the library";
        return std::nullopt;
    }
    const auto bundle_path = slot_path / std::string(hash);
    if (!directory_non_link(bundle_path, error)) {
        if (error.empty()) error = "NAM personal capture bundle is missing from the library";
        return std::nullopt;
    }
    std::error_code filesystem_error;
    const auto canonical_slot = fs::canonical(slot_path, filesystem_error);
    if (filesystem_error) {
        error = "NAM library slot could not be canonicalized";
        return std::nullopt;
    }
    const auto canonical_bundle = fs::canonical(bundle_path, filesystem_error);
    if (filesystem_error || canonical_bundle.parent_path() != canonical_slot) {
        error = "NAM library bundle escaped its slot directory";
        return std::nullopt;
    }
    const auto model_path = bundle_path / "model.nam";
    std::uint64_t byte_length = 0U;
    if (!regular_non_link_file(model_path, byte_length, error)) {
        error = "NAM personal capture is missing or unsafe in the library";
        return std::nullopt;
    }
    if (byte_length == 0U || byte_length > kMaximumModelBytes) {
        error = "NAM personal capture exceeds its bounded model size";
        return std::nullopt;
    }
    const auto metadata_path = sidecar_path(model_path);
    Inspection inspection;
    try {
        inspection = inspect_explicit_48k_model(model_path, limits, hash, error);
    } catch (const InspectionError& exception) {
        error = exception.what();
        return std::nullopt;
    } catch (const std::exception& exception) {
        error = "NAM model inspection failed: ";
        error += exception.what();
        return std::nullopt;
    }
    if (!error.empty() ||
        !validate_mono_runtime(model_path, inspection, limits, error)) {
        return std::nullopt;
    }
    std::string label;
    audio::preset::AssetProvenance provenance;
    if (!read_sidecar(metadata_path, slot_index, hash, byte_length, label,
                      provenance, error)) {
        return std::nullopt;
    }
    return UserNamModelLibraryEntry{
        slot_index, model_path, fs::path(slot_name(slot_index)) /
            std::string(hash) / "model.nam",
        std::move(label), std::string(hash), byte_length,
        std::move(inspection), std::move(provenance)};
}

bool calculate_usage(const fs::path& root, const UserNamModelLibraryLimits& limits,
                     std::size_t& entry_count, std::uint64_t& total_bytes,
                     std::string& error) {
    entry_count = 0U;
    total_bytes = 0U;
    const auto add_bytes = [&](const std::uint64_t byte_length,
                               const char* description) {
        if (total_bytes > limits.maximum_total_bytes ||
            byte_length > limits.maximum_total_bytes - total_bytes) {
            error = description;
            return false;
        }
        total_bytes += byte_length;
        return true;
    };
    for (std::size_t slot_index = 0U;
         slot_index < kUserNamModelLibrarySlotCount; ++slot_index) {
        const auto slot_path = root / slot_name(slot_index);
        std::string directory_error;
        if (!directory_non_link(slot_path, directory_error)) {
            if (directory_error.empty()) continue;
            error = directory_error;
            return false;
        }
        std::error_code filesystem_error;
        fs::directory_iterator iterator(slot_path, filesystem_error);
        const fs::directory_iterator end;
        if (filesystem_error) {
            error = "NAM library slot could not be inspected for capacity";
            return false;
        }
        for (; iterator != end; iterator.increment(filesystem_error)) {
            if (filesystem_error) {
                error = "NAM library slot could not be inspected for capacity";
                return false;
            }
            const auto name = iterator->path().filename().string();
            if (!valid_hash(name)) {
                error = "NAM library slot contains an unrecognized entry";
                return false;
            }
            std::string bundle_error;
            if (!directory_non_link(iterator->path(), bundle_error)) {
                error = bundle_error.empty()
                    ? "NAM library hash bundle is missing or unsafe"
                    : std::move(bundle_error);
                return false;
            }
            const auto model_path = iterator->path() / "model.nam";
            std::uint64_t byte_length = 0U;
            if (!regular_non_link_file(model_path, byte_length, error)) {
                return false;
            }
            if (byte_length == 0U || byte_length > kMaximumModelBytes) {
                error = "NAM library model is empty or exceeds 32 MiB";
                return false;
            }
            const auto metadata_path = sidecar_path(model_path);
            std::uint64_t metadata_bytes = 0U;
            if (!regular_non_link_file(metadata_path, metadata_bytes, error)) {
                return false;
            }
            if (metadata_bytes == 0U || metadata_bytes > kMaximumSidecarBytes) {
                error = "NAM library metadata is empty or exceeds 16 KiB";
                return false;
            }
            std::string stored_label;
            audio::preset::AssetProvenance stored_provenance;
            if (!read_sidecar(metadata_path, slot_index, name,
                              byte_length, stored_label, stored_provenance,
                              error)) {
                return false;
            }
            ++entry_count;
            if (entry_count > limits.maximum_entries) {
                error = "NAM library model count exceeds its configured limit";
                return false;
            }
            if (!add_bytes(byte_length,
                           "NAM library existing models exceed bounded storage capacity") ||
                !add_bytes(metadata_bytes,
                           "NAM library metadata exceeds bounded storage capacity")) {
                return false;
            }
        }
    }

    const auto staging_root = root / ".staging";
    std::string staging_error;
    if (!directory_non_link(staging_root, staging_error)) {
        if (staging_error.empty()) {
            return account_pack_storage(root, limits, entry_count, total_bytes,
                                        error);
        }
        error = std::move(staging_error);
        return false;
    }
    std::error_code filesystem_error;
    fs::directory_iterator stage_iterator(staging_root, filesystem_error);
    const fs::directory_iterator stage_end;
    if (filesystem_error) {
        error = "NAM library staging directory could not be inspected for capacity";
        return false;
    }
    while (stage_iterator != stage_end) {
        const auto stage_path = stage_iterator->path();
        const auto stage_name = stage_path.filename().string();
        if (stage_name.rfind("import-", 0U) != 0U) {
            error = "NAM library staging contains an unexpected entry";
            return false;
        }
        std::string stage_directory_error;
        if (!directory_non_link(stage_path, stage_directory_error)) {
            error = stage_directory_error.empty()
                ? "NAM library staging entry is not a safe directory"
                : std::move(stage_directory_error);
            return false;
        }
        ++entry_count;
        if (entry_count > limits.maximum_entries) {
            error = "NAM library staged import count exceeds its configured limit";
            return false;
        }
        std::error_code stage_filesystem_error;
        fs::directory_iterator file_iterator(stage_path,
                                             stage_filesystem_error);
        const fs::directory_iterator file_end;
        if (stage_filesystem_error) {
            error = "NAM library staged import could not be inspected";
            return false;
        }
        while (file_iterator != file_end) {
            const auto staged_file = file_iterator->path();
            const auto staged_name = staged_file.filename().string();
            if (staged_name != "model.nam" && staged_name != "metadata.json") {
                error = "NAM library staged import contains an unexpected entry";
                return false;
            }
            std::uint64_t staged_bytes = 0U;
            if (!regular_non_link_file(staged_file, staged_bytes, error)) {
                return false;
            }
            if (staged_name == "model.nam" &&
                staged_bytes > kMaximumModelBytes) {
                error = "staged NAM model exceeds 32 MiB";
                return false;
            }
            if (staged_name == "metadata.json" &&
                staged_bytes > kMaximumSidecarBytes) {
                error = "staged NAM metadata exceeds 16 KiB";
                return false;
            }
            if (!add_bytes(staged_bytes,
                           "NAM staged imports exceed bounded storage capacity")) {
                return false;
            }
            file_iterator.increment(stage_filesystem_error);
            if (stage_filesystem_error) {
                error = "NAM library staged import enumeration failed";
                return false;
            }
        }
        stage_iterator.increment(filesystem_error);
        if (filesystem_error) {
            error = "NAM library staging enumeration failed";
            return false;
        }
    }
    return account_pack_storage(root, limits, entry_count, total_bytes, error);
}

} // namespace

UserNamModelLibraryImportResult import_user_nam_model(
    const fs::path& library_root, const std::size_t slot_index,
    const fs::path& source, std::string label,
    audio::preset::AssetProvenance provenance,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelLibraryImportResult result;
    if (slot_index >= kUserNamModelLibrarySlotCount) {
        result.error = "NAM personal library slot is outside the supported range";
        return result;
    }
    if (!check_limits(limits, result.error)) return result;
    std::lock_guard<std::mutex> operation(library_operation_mutex());

    std::uint64_t source_bytes = 0U;
    if (!safe_source_file(source, limits, source_bytes, result.error)) return result;
    Inspection source_inspection;
    try {
        source_inspection = inspect_explicit_48k_model(source, limits, {},
                                                       result.error);
    } catch (const InspectionError& exception) {
        result.error = exception.what();
        return result;
    } catch (const std::exception& exception) {
        result.error = "NAM model inspection failed: ";
        result.error += exception.what();
        return result;
    }
    if (!result.error.empty()) return result;
    if (!valid_hash(source_inspection.file_sha256)) {
        result.error = "NAM model inspector returned an invalid SHA-256 identity";
        return result;
    }
    if (!validate_mono_runtime(source, source_inspection, limits,
                               result.error)) {
        return result;
    }

    if (label.empty()) label = source.stem().string();
    if (!valid_text(label, kMaximumLabelBytes, false) ||
        !valid_text(provenance.origin, kMaximumProvenanceBytes, true) ||
        !valid_text(provenance.license, kMaximumProvenanceBytes, true) ||
        !valid_text(provenance.attribution, kMaximumProvenanceBytes, true)) {
        result.error = "NAM library label or provenance exceeds its safe text bounds";
        return result;
    }
    const auto serialized = serialize_sidecar(
        slot_index, source_inspection.file_sha256, source_bytes, label,
        provenance, result.error);
    if (serialized.empty()) return result;

    fs::path root;
    if (!ensure_root(library_root, root, result.error)) return result;
    LibraryImportLock import_lock;
    if (!import_lock.acquire(root / std::string(kLibraryLockFilename),
                             result.error)) {
        return result;
    }
    const auto slot_path = root / slot_name(slot_index);
    if (!ensure_child_directory(root, slot_path, result.error)) return result;
    const auto bundle_path = slot_path / source_inspection.file_sha256;
    const auto final_path = bundle_path / "model.nam";
    std::error_code filesystem_error;
    bool bundle_exists = false;
    if (!path_entry_exists(bundle_path, bundle_exists, result.error)) {
        return result;
    }
    if (bundle_exists) {
        auto existing = resolve_locked(root, slot_index,
                                       source_inspection.file_sha256,
                                       limits, result.error);
        if (existing) {
            if (!backfill_empty_sidecar_provenance(root, *existing, provenance,
                                                   result.error)) {
                return result;
            }
            if (existing->provenance.origin.empty())
                existing->provenance.origin = provenance.origin;
            if (existing->provenance.license.empty())
                existing->provenance.license = provenance.license;
            if (existing->provenance.attribution.empty())
                existing->provenance.attribution = provenance.attribution;
            result.committed = true;
            result.reused_existing = true;
            result.entry = std::move(*existing);
            return result;
        }
        if (result.error.empty())
            result.error = "NAM library hash bundle is incomplete; no content was replaced";
        return result;
    }

    std::size_t existing_count = 0U;
    std::uint64_t existing_bytes = 0U;
    if (!calculate_usage(root, limits, existing_count, existing_bytes,
                         result.error)) {
        return result;
    }
    const auto required_bytes = source_bytes +
        static_cast<std::uint64_t>(serialized.size());
    if (existing_count >= limits.maximum_entries ||
        required_bytes > limits.maximum_total_bytes - existing_bytes) {
        result.error = "NAM personal library is at its configured storage limit";
        return result;
    }

    const auto staging_root = root / ".staging";
    if (!ensure_child_directory(root, staging_root, result.error)) return result;
    const auto staging_path = create_temporary_directory(staging_root,
                                                         result.error);
    if (staging_path.empty()) return result;
    TemporaryDirectoryGuard cleanup{staging_path};
    const auto staged_path = staging_path / "model.nam";
    const auto staged_metadata_path = sidecar_path(staged_path);
    if (!fs::copy_file(source, staged_path, fs::copy_options::none,
                       filesystem_error) || filesystem_error) {
        result.error = "NAM model could not be staged without replacing an existing file";
        return result;
    }
    Inspection staged_inspection;
    try {
        staged_inspection = inspect_explicit_48k_model(
            staged_path, limits, source_inspection.file_sha256,
            result.error);
    } catch (const InspectionError& exception) {
        result.error = exception.what();
        return result;
    } catch (const std::exception& exception) {
        result.error = "Staged NAM model inspection failed: ";
        result.error += exception.what();
        return result;
    }
    if (!result.error.empty()) return result;
    if (staged_inspection.file_sha256 != source_inspection.file_sha256) {
        result.error = "NAM source changed while its library copy was staged";
        return result;
    }

    if (!write_sidecar_to(staged_metadata_path, serialized, result.error)) {
        return result;
    }

    std::string staged_label;
    audio::preset::AssetProvenance staged_provenance;
    if (!read_sidecar(staged_metadata_path, slot_index,
                      staged_inspection.file_sha256, source_bytes,
                      staged_label, staged_provenance, result.error)) {
        return result;
    }
    if (!publish_directory_no_replace(staging_path, bundle_path,
                                      result.error)) {
        return result;
    }
    cleanup.path.clear();
    result.committed = true;
    result.entry = UserNamModelLibraryEntry{
        slot_index, final_path,
        fs::path(slot_name(slot_index)) / source_inspection.file_sha256 /
            "model.nam",
        std::move(staged_label), staged_inspection.file_sha256,
        source_bytes, std::move(staged_inspection),
        std::move(staged_provenance)};
    return result;
}

UserNamModelPackImportResult import_user_nam_model_pack(
    const fs::path& library_root,
    const std::vector<UserNamModelPackSource>& sources,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelPackImportResult result;
    if (!check_limits(limits, result.error)) return result;
    if (sources.empty() || sources.size() > limits.maximum_entries) {
        result.error = "NAM pack model count is empty or exceeds its configured limit";
        return result;
    }
    std::lock_guard<std::mutex> operation(library_operation_mutex());

    std::vector<PackManifestEntry> manifest_entries;
    manifest_entries.reserve(sources.size());
    std::uint64_t source_total_bytes = 0U;
    for (const auto& source : sources) {
        std::uint64_t source_bytes = 0U;
        if (!safe_source_file(source.source, limits, source_bytes,
                              result.error)) {
            return result;
        }
        Inspection inspection;
        try {
            inspection = inspect_explicit_48k_model(
                source.source, limits, {}, result.error);
        } catch (const InspectionError& exception) {
            result.error = exception.what();
            return result;
        } catch (const std::exception& exception) {
            result.error = "NAM pack source inspection failed: ";
            result.error += exception.what();
            return result;
        }
        if (!result.error.empty()) return result;
        if (!valid_hash(inspection.file_sha256)) {
            result.error = "NAM pack model inspector returned an invalid SHA-256 identity";
            return result;
        }
        if (!validate_mono_runtime(source.source, inspection, limits,
                                   result.error)) {
            return result;
        }
        if (std::any_of(manifest_entries.begin(), manifest_entries.end(),
                [&inspection](const PackManifestEntry& previous) {
                    return previous.sha256 == inspection.file_sha256;
                })) {
            result.error = "NAM pack contains duplicate model content hashes";
            return result;
        }
        auto label = source.label;
        if (label.empty()) label = source.source.stem().string();
        if (!valid_text(label, kMaximumLabelBytes, false) ||
            !valid_text(source.provenance.origin,
                        kMaximumProvenanceBytes, true) ||
            !valid_text(source.provenance.license,
                        kMaximumProvenanceBytes, true) ||
            !valid_text(source.provenance.attribution,
                        kMaximumProvenanceBytes, true)) {
            result.error = "NAM pack label or provenance exceeds its safe text bounds";
            return result;
        }
        if (source_total_bytes > limits.maximum_total_bytes ||
            source_bytes > limits.maximum_total_bytes - source_total_bytes) {
            result.error = "NAM pack model bytes exceed the configured storage limit";
            return result;
        }
        source_total_bytes += source_bytes;
        manifest_entries.push_back(PackManifestEntry{
            inspection.file_sha256, source_bytes, std::move(label),
            source.provenance});
    }

    std::string pack_id;
    std::string manifest_text;
    if (!serialize_pack_manifest(manifest_entries, pack_id, manifest_text,
                                 result.error)) {
        return result;
    }
    fs::path root;
    if (!ensure_root(library_root, root, result.error)) return result;
    LibraryImportLock import_lock;
    if (!import_lock.acquire(root / std::string(kLibraryLockFilename),
                             result.error)) {
        return result;
    }
    const auto pack_root = root / std::string(kPackRootName);
    bool pack_root_exists = false;
    if (!path_entry_exists(pack_root, pack_root_exists, result.error)) {
        return result;
    }
    if (pack_root_exists && !directory_non_link(pack_root, result.error)) {
        return result;
    }
    const auto destination = pack_root / pack_id;
    bool destination_exists = false;
    if (pack_root_exists &&
        !path_entry_exists(destination, destination_exists, result.error)) {
        return result;
    }
    if (destination_exists) {
        if (!read_pack_bundle(destination, pack_id, limits, result.pack,
                              result.error)) {
            if (result.error.empty()) {
                result.error = "existing NAM pack is incomplete; no content was replaced";
            }
            return result;
        }
        result.committed = true;
        result.reused_existing = true;
        return result;
    }

    std::size_t existing_count = 0U;
    std::uint64_t existing_bytes = 0U;
    if (!calculate_usage(root, limits, existing_count, existing_bytes,
                         result.error)) {
        return result;
    }
    if (existing_count > limits.maximum_entries ||
        sources.size() > limits.maximum_entries - existing_count ||
        existing_bytes > limits.maximum_total_bytes ||
        source_total_bytes > limits.maximum_total_bytes - existing_bytes ||
        manifest_text.size() > limits.maximum_total_bytes - existing_bytes -
                                   source_total_bytes) {
        result.error = "NAM personal library is at its configured storage limit";
        return result;
    }
    if (!ensure_child_directory(root, pack_root, result.error)) return result;
    const auto staging_root = pack_root / std::string(kPackStagingName);
    if (!ensure_child_directory(pack_root, staging_root, result.error)) {
        return result;
    }
    const auto staging_path = create_temporary_directory(staging_root,
                                                         result.error);
    if (staging_path.empty()) return result;
    TemporaryDirectoryGuard cleanup{staging_path};
    const auto staged_models = staging_path /
        std::string(kPackModelDirectoryName);
    std::error_code filesystem_error;
    if (!fs::create_directory(staged_models, filesystem_error) ||
        filesystem_error) {
        result.error = "NAM pack model staging directory could not be created";
        return result;
    }
    for (std::size_t index = 0U; index < sources.size(); ++index) {
        const auto staged_model = pack_model_path(
            staging_path, manifest_entries[index].sha256);
        if (!fs::copy_file(sources[index].source, staged_model,
                           fs::copy_options::none, filesystem_error) ||
            filesystem_error) {
            result.error = "NAM pack model could not be staged without replacing a file";
            return result;
        }
    }
    if (!write_file(staging_path / std::string(kPackManifestFilename),
                    manifest_text, result.error)) {
        return result;
    }
    UserNamModelPack staged_pack;
    if (!read_pack_bundle(staging_path, pack_id, limits, staged_pack,
                          result.error)) {
        return result;
    }
    if (!publish_directory_no_replace(staging_path, destination,
                                      result.error)) {
        return result;
    }
    cleanup.path.clear();
    staged_pack.absolute_path = destination;
    for (auto& entry : staged_pack.entries) {
        entry.absolute_path = destination /
            std::string(kPackModelDirectoryName) /
            (entry.sha256 + ".nam");
    }
    result.committed = true;
    result.pack = std::move(staged_pack);
    return result;
}

std::future<UserNamModelPackImportResult> import_user_nam_model_pack_async(
    fs::path library_root, std::vector<UserNamModelPackSource> sources,
    UserNamModelLibraryLimits limits) {
    return std::async(std::launch::async,
        [library_root = std::move(library_root),
         sources = std::move(sources), limits = std::move(limits)] {
            return import_user_nam_model_pack(library_root, sources, limits);
        });
}

std::future<UserNamModelLibraryImportResult> import_user_nam_model_async(
    fs::path library_root, const std::size_t slot_index, fs::path source,
    std::string label, audio::preset::AssetProvenance provenance,
    UserNamModelLibraryLimits limits) {
    return std::async(std::launch::async,
        [library_root = std::move(library_root), slot_index,
         source = std::move(source), label = std::move(label),
         provenance = std::move(provenance), limits = std::move(limits)] {
            return import_user_nam_model(library_root, slot_index, source,
                                         label, provenance, limits);
        });
}

UserNamModelLibraryMetadataUpdateResult update_user_nam_model_metadata(
    const fs::path& library_root, const std::size_t slot_index,
    const std::string_view model_sha256, std::string label,
    audio::preset::AssetProvenance provenance,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelLibraryMetadataUpdateResult result;
    if (slot_index >= kUserNamModelLibrarySlotCount ||
        !valid_hash(model_sha256)) {
        result.error = "NAM personal library slot or SHA-256 is invalid";
        return result;
    }
    if (!check_limits(limits, result.error)) return result;
    if (!valid_text(label, kMaximumLabelBytes, false) ||
        !valid_text(provenance.origin, kMaximumProvenanceBytes, true) ||
        !valid_text(provenance.license, kMaximumProvenanceBytes, true) ||
        !valid_text(provenance.attribution, kMaximumProvenanceBytes, true)) {
        result.error = "NAM library label or provenance exceeds its safe text bounds";
        return result;
    }

    std::lock_guard<std::mutex> operation(library_operation_mutex());
    fs::path root;
    if (!canonical_root(library_root, root, result.error)) return result;
    bool root_exists = false;
    if (!path_entry_exists(root, root_exists, result.error)) return result;
    if (!root_exists) {
        result.error = "NAM personal capture is missing from the library";
        return result;
    }

    // Resolve once before creating/opening the lock file so a missing or stale
    // request remains read-only. Resolve again after locking to reject a model
    // or sidecar changed by another process between checks.
    auto existing = resolve_locked(root, slot_index, model_sha256, limits,
                                   result.error);
    if (!existing) return result;
    LibraryImportLock import_lock;
    if (!import_lock.acquire(root / std::string(kLibraryLockFilename),
                             result.error)) {
        return result;
    }
    existing = resolve_locked(root, slot_index, model_sha256, limits,
                              result.error);
    if (!existing) return result;

    const auto serialized = serialize_sidecar(
        slot_index, existing->sha256, existing->byte_length, label,
        provenance, result.error);
    if (serialized.empty()) return result;

    const auto staging_root = root / std::string(kPackStagingName);
    if (!ensure_child_directory(root, staging_root, result.error)) return result;
    const auto staging_path = create_temporary_directory(staging_root,
                                                         result.error);
    if (staging_path.empty()) return result;
    TemporaryDirectoryGuard cleanup{staging_path};
    const auto staged_metadata_path = staging_path / "metadata.json";
    if (!write_sidecar_to(staged_metadata_path, serialized, result.error)) {
        return result;
    }
    std::string staged_label;
    audio::preset::AssetProvenance staged_provenance;
    if (!read_sidecar(staged_metadata_path, slot_index, existing->sha256,
                      existing->byte_length, staged_label, staged_provenance,
                      result.error)) {
        return result;
    }

    const auto current = resolve_locked(root, slot_index, model_sha256, limits,
                                        result.error);
    if (!current) return result;
    if (current->byte_length != existing->byte_length ||
        current->label != existing->label ||
        current->provenance != existing->provenance) {
        result.error = "NAM library metadata changed while it was being edited";
        return result;
    }
    if (!replace_file_atomically(
            staged_metadata_path, sidecar_path(existing->absolute_path),
            result.error)) {
        return result;
    }

    existing->label = std::move(staged_label);
    existing->provenance = std::move(staged_provenance);
    result.committed = true;
    result.entry = std::move(*existing);
    return result;
}

std::future<UserNamModelLibraryMetadataUpdateResult>
update_user_nam_model_metadata_async(
    fs::path library_root, const std::size_t slot_index,
    std::string model_sha256, std::string label,
    audio::preset::AssetProvenance provenance,
    UserNamModelLibraryLimits limits) {
    return std::async(std::launch::async,
        [library_root = std::move(library_root), slot_index,
         model_sha256 = std::move(model_sha256), label = std::move(label),
         provenance = std::move(provenance), limits = std::move(limits)] {
            return update_user_nam_model_metadata(
                library_root, slot_index, model_sha256, label, provenance,
                limits);
        });
}

UserNamModelLibraryRefreshResult scan_user_nam_model_library(
    const fs::path& library_root, const UserNamModelLibraryScan& last_good,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelLibraryRefreshResult result;
    if (!check_limits(limits, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    std::lock_guard<std::mutex> operation(library_operation_mutex());
    fs::path root;
    if (!canonical_root(library_root, root, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    UserNamModelLibraryScan candidate;
    candidate.root = root;
    bool root_exists = false;
    if (!path_entry_exists(root, root_exists, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    if (!root_exists) {
        if (!last_good.entries.empty()) {
            result.error = "NAM library root is missing; last-good snapshot was preserved";
            result.snapshot = last_good;
            return result;
        }
        candidate.complete = true;
        result.committed = true;
        result.snapshot = std::move(candidate);
        return result;
    }

    std::size_t scanned_model_count = 0U;
    std::uint64_t total_bytes = 0U;
    for (std::size_t slot_index = 0U;
         slot_index < kUserNamModelLibrarySlotCount; ++slot_index) {
        const auto slot_path = root / slot_name(slot_index);
        std::string directory_error;
        if (!directory_non_link(slot_path, directory_error)) {
            if (!directory_error.empty()) {
                result.error = std::move(directory_error);
                result.snapshot = last_good;
                return result;
            }
            continue;
        }
        std::error_code filesystem_error;
        fs::directory_iterator iterator(slot_path, filesystem_error);
        const fs::directory_iterator end;
        if (filesystem_error) {
            result.error = "NAM library slot could not be enumerated";
            result.snapshot = last_good;
            return result;
        }
        for (; iterator != end; iterator.increment(filesystem_error)) {
            if (filesystem_error) {
                result.error = "NAM library slot enumeration failed";
                result.snapshot = last_good;
                return result;
            }
            const auto path = iterator->path();
            const auto hash = path.filename().string();
            if (!valid_hash(hash)) {
                if (path.extension() == ".nam") {
                    candidate.issues.push_back({path,
                        "legacy NAM library file is not an atomic bundle"});
                }
                continue;
            }
            ++scanned_model_count;
            if (scanned_model_count > limits.maximum_entries) {
                result.error = "NAM library entry count exceeds its configured limit";
                result.snapshot = last_good;
                return result;
            }
            std::string bundle_error;
            if (!directory_non_link(path, bundle_error)) {
                candidate.issues.push_back({path, bundle_error.empty()
                    ? "NAM library hash bundle is missing or unsafe"
                    : std::move(bundle_error)});
                continue;
            }
            const auto model_path = path / "model.nam";
            std::uint64_t byte_length = 0U;
            std::string file_error;
            if (!regular_non_link_file(model_path, byte_length, file_error)) {
                candidate.issues.push_back({model_path,
                    "NAM library model is missing or unsafe: " + file_error});
                continue;
            }
            if (byte_length == 0U || byte_length > kMaximumModelBytes) {
                candidate.issues.push_back({model_path,
                    "NAM library model is empty or exceeds 32 MiB"});
                continue;
            }
            const auto metadata_path = sidecar_path(model_path);
            std::uint64_t metadata_bytes = 0U;
            std::string metadata_error;
            if (!regular_non_link_file(metadata_path, metadata_bytes,
                                       metadata_error) ||
                metadata_bytes == 0U || metadata_bytes > kMaximumSidecarBytes) {
                candidate.issues.push_back({metadata_path,
                    metadata_error.empty()
                        ? "NAM library metadata is empty or exceeds 16 KiB"
                        : std::move(metadata_error)});
                continue;
            }
            if (total_bytes > limits.maximum_total_bytes ||
                byte_length > limits.maximum_total_bytes - total_bytes ||
                metadata_bytes > limits.maximum_total_bytes - total_bytes - byte_length) {
                result.error = "NAM library scanned bytes exceed their configured limit";
                result.snapshot = last_good;
                return result;
            }
            total_bytes += byte_length + metadata_bytes;
            std::string resolve_error;
            auto entry = resolve_locked(root, slot_index, hash,
                                        limits, resolve_error);
            if (!entry) {
                candidate.issues.push_back({model_path, std::move(resolve_error)});
                continue;
            }
            candidate.entries.push_back(std::move(*entry));
        }
    }

    for (const auto& previous : last_good.entries) {
        if (std::none_of(candidate.entries.begin(), candidate.entries.end(),
            [&previous](const UserNamModelLibraryEntry& current) {
                return same_entry(previous, current);
            })) {
            const bool already_reported = std::any_of(
                candidate.issues.begin(), candidate.issues.end(),
                [&previous](const UserNamModelLibraryIssue& issue) {
                    return issue.path == previous.absolute_path;
                });
            if (!already_reported) {
                candidate.issues.push_back({previous.absolute_path,
                    "previously indexed NAM model is missing from the library"});
            }
        }
    }
    std::sort(candidate.entries.begin(), candidate.entries.end(),
        [](const UserNamModelLibraryEntry& left,
           const UserNamModelLibraryEntry& right) {
            if (left.slot_index != right.slot_index) {
                return left.slot_index < right.slot_index;
            }
            if (left.label != right.label) return left.label < right.label;
            return left.sha256 < right.sha256;
        });
    candidate.complete = true;
    result.committed = true;
    result.snapshot = std::move(candidate);
    return result;
}

std::future<UserNamModelLibraryRefreshResult>
scan_user_nam_model_library_async(
    fs::path library_root, UserNamModelLibraryScan last_good,
    UserNamModelLibraryLimits limits) {
    return std::async(std::launch::async,
        [library_root = std::move(library_root),
         last_good = std::move(last_good), limits = std::move(limits)] {
            return scan_user_nam_model_library(library_root, last_good, limits);
        });
}

std::optional<UserNamModelLibraryEntry> resolve_user_nam_model(
    const fs::path& library_root, const std::size_t slot_index,
    const std::string_view sha256, const UserNamModelLibraryLimits& limits,
    std::string& error) {
    if (!check_limits(limits, error)) return std::nullopt;
    std::lock_guard<std::mutex> operation(library_operation_mutex());
    return resolve_locked(library_root, slot_index, sha256, limits, error);
}

UserNamModelPackRefreshResult scan_user_nam_model_packs(
    const fs::path& library_root, const UserNamModelPackScan& last_good,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelPackRefreshResult result;
    if (!check_limits(limits, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    std::lock_guard<std::mutex> operation(library_operation_mutex());
    fs::path root;
    if (!canonical_root(library_root, root, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    UserNamModelPackScan candidate;
    candidate.root = root;
    bool root_exists = false;
    if (!path_entry_exists(root, root_exists, result.error)) {
        result.snapshot = last_good;
        return result;
    }
    if (!root_exists) {
        if (!last_good.packs.empty()) {
            result.error = "NAM library root is missing; last-good pack snapshot was preserved";
            result.snapshot = last_good;
            return result;
        }
        candidate.complete = true;
        result.committed = true;
        result.snapshot = std::move(candidate);
        return result;
    }

    const auto pack_root = root / std::string(kPackRootName);
    std::string directory_error;
    if (!directory_non_link(pack_root, directory_error)) {
        if (!directory_error.empty()) {
            result.error = std::move(directory_error);
            result.snapshot = last_good;
            return result;
        }
        if (!last_good.packs.empty()) {
            result.error = "NAM pack root is missing; last-good pack snapshot was preserved";
            result.snapshot = last_good;
            return result;
        }
        candidate.complete = true;
        result.committed = true;
        result.snapshot = std::move(candidate);
        return result;
    }
    std::error_code filesystem_error;
    fs::directory_iterator iterator(pack_root, filesystem_error);
    const fs::directory_iterator end;
    if (filesystem_error) {
        result.error = "NAM pack root could not be enumerated";
        result.snapshot = last_good;
        return result;
    }
    std::size_t entry_count = 0U;
    std::uint64_t total_bytes = 0U;
    while (iterator != end) {
        const auto path = iterator->path();
        const auto id = path.filename().string();
        if (id == kPackStagingName) {
            std::string staging_error;
            if (!directory_non_link(path, staging_error)) {
                result.error = std::move(staging_error);
                result.snapshot = last_good;
                return result;
            }
            iterator.increment(filesystem_error);
            if (filesystem_error) {
                result.error = "NAM pack root enumeration failed";
                result.snapshot = last_good;
                return result;
            }
            continue;
        }
        if (!valid_hash(id)) {
            candidate.issues.push_back({path,
                "NAM pack root contains an unrecognized entry"});
            iterator.increment(filesystem_error);
            if (filesystem_error) {
                result.error = "NAM pack root enumeration failed";
                result.snapshot = last_good;
                return result;
            }
            continue;
        }
        UserNamModelPack pack;
        std::string pack_error;
        if (!read_pack_bundle(path, id, limits, pack, pack_error)) {
            candidate.issues.push_back({path, std::move(pack_error)});
        } else {
            PackManifest manifest;
            std::uint64_t manifest_bytes = 0U;
            if (!read_pack_manifest(path /
                    std::string(kPackManifestFilename), id, limits,
                    manifest, manifest_bytes, pack_error)) {
                candidate.issues.push_back({path, std::move(pack_error)});
            } else {
                std::uint64_t pack_bytes = manifest_bytes;
                bool pack_over_limit =
                    pack_bytes > limits.maximum_total_bytes;
                for (const auto& entry : pack.entries) {
                    if (pack_bytes > limits.maximum_total_bytes ||
                        entry.byte_length > limits.maximum_total_bytes - pack_bytes) {
                        pack_over_limit = true;
                        break;
                    }
                    pack_bytes += entry.byte_length;
                }
                if (pack_over_limit || entry_count > limits.maximum_entries ||
                    pack.entries.size() > limits.maximum_entries - entry_count ||
                    total_bytes > limits.maximum_total_bytes ||
                    pack_bytes > limits.maximum_total_bytes - total_bytes) {
                    result.error = "NAM pack scan exceeds its configured storage limits";
                    result.snapshot = last_good;
                    return result;
                }
                entry_count += pack.entries.size();
                total_bytes += pack_bytes;
                candidate.packs.push_back(std::move(pack));
            }
        }
        iterator.increment(filesystem_error);
        if (filesystem_error) {
            result.error = "NAM pack root enumeration failed";
            result.snapshot = last_good;
            return result;
        }
    }
    std::sort(candidate.packs.begin(), candidate.packs.end(),
        [](const UserNamModelPack& left, const UserNamModelPack& right) {
            return left.id < right.id;
        });
    candidate.complete = true;
    result.committed = true;
    result.snapshot = std::move(candidate);
    return result;
}

std::optional<UserNamModelPackEntry> resolve_user_nam_model_pack_entry(
    const fs::path& library_root, const std::string_view pack_id,
    const std::string_view model_sha256,
    const UserNamModelLibraryLimits& limits, std::string& error) {
    error.clear();
    if (!check_limits(limits, error)) return std::nullopt;
    if (!valid_hash(pack_id) || !valid_hash(model_sha256)) {
        error = "NAM pack or model SHA-256 is invalid";
        return std::nullopt;
    }
    std::lock_guard<std::mutex> operation(library_operation_mutex());
    fs::path root;
    if (!canonical_root(library_root, root, error)) return std::nullopt;
    bool root_exists = false;
    if (!path_entry_exists(root, root_exists, error)) return std::nullopt;
    if (!root_exists) {
        error = "NAM pack is missing from the library";
        return std::nullopt;
    }
    const auto pack_root = root / std::string(kPackRootName);
    if (!directory_non_link(pack_root, error)) {
        if (error.empty()) error = "NAM pack is missing from the library";
        return std::nullopt;
    }
    const auto pack_path = pack_root / std::string(pack_id);
    if (!directory_non_link(pack_path, error)) {
        if (error.empty()) error = "NAM pack is missing from the library";
        return std::nullopt;
    }
    std::error_code filesystem_error;
    const auto canonical_pack_root = fs::canonical(pack_root, filesystem_error);
    if (filesystem_error || canonical_pack_root.parent_path() != root) {
        error = "NAM pack root escaped its library directory";
        return std::nullopt;
    }
    const auto canonical_pack = fs::canonical(pack_path, filesystem_error);
    if (filesystem_error || canonical_pack.parent_path() != canonical_pack_root) {
        error = "NAM pack escaped its pack root";
        return std::nullopt;
    }
    UserNamModelPack pack;
    if (!read_pack_bundle(canonical_pack, pack_id, limits, pack, error)) {
        return std::nullopt;
    }
    const auto found = std::find_if(pack.entries.begin(), pack.entries.end(),
        [model_sha256](const UserNamModelPackEntry& entry) {
            return entry.sha256 == model_sha256;
        });
    if (found == pack.entries.end()) {
        error = "NAM model is not a member of the requested pack";
        return std::nullopt;
    }
    return *found;
}

} // namespace tabletfx::nam
