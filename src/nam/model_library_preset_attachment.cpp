#include "tabletfx/nam/model_library_preset_attachment.hpp"

#include "tabletfx/nam/model_inspector.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <limits>
#include <string_view>
#include <system_error>
#include <utility>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace tabletfx::nam {
namespace {

namespace fs = std::filesystem;

constexpr std::uint64_t kMaximumModelBytes = 32ULL * 1024ULL * 1024ULL;
constexpr std::size_t kMaximumTemporaryAttempts = 64U;

std::atomic<std::uint64_t>& temporary_sequence() {
    static std::atomic<std::uint64_t> sequence{0U};
    return sequence;
}

bool valid_sha256(std::string_view value) noexcept {
    return value.size() == 64U && std::all_of(
        value.begin(), value.end(), [](const char character) {
            return (character >= '0' && character <= '9') ||
                   (character >= 'a' && character <= 'f');
        });
}

bool is_link_or_reparse(const fs::path& path, const fs::file_status& status,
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

bool path_is_within(const fs::path& root, const fs::path& candidate) {
    const auto relative = candidate.lexically_relative(root);
    if (relative.empty()) return candidate == root;
    if (relative.is_absolute()) return false;
    const auto first = relative.begin();
    return first != relative.end() && *first != "..";
}

bool read_verified_model(const fs::path& path, std::string_view expected_hash,
                         std::uint64_t expected_size, std::string& bytes,
                         std::string& error) {
    if (expected_size == 0U || expected_size > kMaximumModelBytes ||
        expected_size > static_cast<std::uint64_t>(
                            std::numeric_limits<std::size_t>::max())) {
        error = "NAM model size is empty or exceeds the 32 MiB library limit";
        return false;
    }
    const auto wanted = static_cast<std::size_t>(expected_size);
    bytes.assign(wanted, '\0');
#ifdef _WIN32
    HANDLE handle = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ,
        nullptr, OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (handle == INVALID_HANDLE_VALUE) {
        bytes.clear();
        error = "NAM model could not be opened for exact-byte verification";
        return false;
    }
    FILE_ATTRIBUTE_TAG_INFO tag_info{};
    BY_HANDLE_FILE_INFORMATION file_info{};
    LARGE_INTEGER file_size{};
    const bool safe_file =
        GetFileInformationByHandleEx(handle, FileAttributeTagInfo, &tag_info,
                                     sizeof(tag_info)) != 0 &&
        (tag_info.FileAttributes &
         (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) == 0U &&
        GetFileInformationByHandle(handle, &file_info) != 0 &&
        GetFileSizeEx(handle, &file_size) != 0 && file_size.QuadPart >= 0 &&
        static_cast<std::uint64_t>(file_size.QuadPart) == expected_size;
    if (!safe_file) {
        (void)CloseHandle(handle);
        bytes.clear();
        error = "NAM model changed or is not a regular non-link file";
        return false;
    }
    std::size_t offset = 0U;
    bool read_ok = true;
    while (offset < wanted) {
        const DWORD chunk = static_cast<DWORD>(std::min<std::size_t>(
            wanted - offset,
            static_cast<std::size_t>(std::numeric_limits<DWORD>::max())));
        DWORD count = 0U;
        if (ReadFile(handle, bytes.data() + offset, chunk, &count, nullptr) == 0 ||
            count == 0U) {
            read_ok = false;
            break;
        }
        offset += static_cast<std::size_t>(count);
    }
    char extra = 0;
    DWORD extra_count = 0U;
    if (read_ok && ReadFile(handle, &extra, 1U, &extra_count, nullptr) == 0) {
        read_ok = false;
    }
    const bool closed = CloseHandle(handle) != 0;
    if (!read_ok || !closed || offset != wanted || extra_count != 0U) {
        bytes.clear();
        error = "NAM model changed or failed while being read";
        return false;
    }
#else
    const int descriptor = ::open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (descriptor < 0) {
        bytes.clear();
        error = "NAM model could not be opened as a regular non-link file";
        return false;
    }
    struct stat information {};
    const bool safe_file = ::fstat(descriptor, &information) == 0 &&
        S_ISREG(information.st_mode) && information.st_size > 0 &&
        static_cast<std::uint64_t>(information.st_size) == expected_size;
    if (!safe_file) {
        (void)::close(descriptor);
        bytes.clear();
        error = "NAM model changed or is not a regular non-link file";
        return false;
    }
    std::size_t offset = 0U;
    bool read_ok = true;
    while (offset < wanted) {
        const ssize_t count = ::read(descriptor, bytes.data() + offset,
                                     wanted - offset);
        if (count < 0) {
            if (errno == EINTR) continue;
            read_ok = false;
            break;
        }
        if (count == 0) {
            read_ok = false;
            break;
        }
        offset += static_cast<std::size_t>(count);
    }
    char extra = 0;
    ssize_t extra_count = 0;
    if (read_ok) {
        do {
            extra_count = ::read(descriptor, &extra, 1U);
        } while (extra_count < 0 && errno == EINTR);
        if (extra_count < 0) read_ok = false;
    }
    const bool closed = ::close(descriptor) == 0;
    if (!read_ok || !closed || offset != wanted || extra_count != 0) {
        bytes.clear();
        error = "NAM model changed or failed while being read";
        return false;
    }
#endif
    if (sha256_hex(bytes) != expected_hash) {
        bytes.clear();
        error = "NAM model changed after the fresh library scan";
        return false;
    }
    error.clear();
    return true;
}

std::string explicit_provenance(const std::string& value) {
    return value.empty() ? std::string("Unknown") : value;
}

bool ensure_asset_directory(const fs::path& requested_root, fs::path& output,
                            std::string& error) {
    if (requested_root.empty()) {
        error = "preset asset root must name a directory";
        return false;
    }
    std::error_code filesystem_error;
    auto absolute = fs::absolute(requested_root, filesystem_error);
    if (filesystem_error) {
        error = "preset asset root could not be resolved";
        return false;
    }
    absolute = absolute.lexically_normal();
    const auto parent = absolute.parent_path();
    const auto leaf = absolute.filename();
    if (parent.empty() || leaf.empty() || leaf == "." || leaf == "..") {
        error = "preset asset root must be a child directory";
        return false;
    }

    auto status = fs::symlink_status(absolute, filesystem_error);
    const bool root_missing = filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() == fs::file_type::not_found);
    if (root_missing) {
        filesystem_error.clear();
        const auto canonical_parent = fs::canonical(parent, filesystem_error);
        if (filesystem_error ||
            !fs::is_directory(canonical_parent, filesystem_error) ||
            filesystem_error) {
            error = "preset asset root parent is unavailable";
            return false;
        }
        const auto new_root = canonical_parent / leaf;
        filesystem_error.clear();
        if (!fs::create_directory(new_root, filesystem_error) || filesystem_error) {
            error = "preset asset root could not be created";
            return false;
        }
        absolute = new_root;
    } else if (filesystem_error) {
        error = "preset asset root could not be inspected";
        return false;
    }
    filesystem_error.clear();
    status = fs::symlink_status(absolute, filesystem_error);
    if (filesystem_error || !fs::is_directory(status) ||
        is_link_or_reparse(absolute, status, filesystem_error) || filesystem_error) {
        error = "preset asset root must be a regular non-link directory";
        return false;
    }
    output = fs::canonical(absolute, filesystem_error);
    if (filesystem_error || !fs::is_directory(output, filesystem_error) ||
        filesystem_error) {
        error = "preset asset root could not be canonicalized";
        return false;
    }

    const auto requested_models = output / "nam-models";
    filesystem_error.clear();
    status = fs::symlink_status(requested_models, filesystem_error);
    const bool models_missing =
        filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() == fs::file_type::not_found);
    if (models_missing) {
        filesystem_error.clear();
        if (!fs::create_directory(requested_models, filesystem_error) ||
            filesystem_error) {
            error = "NAM preset asset folder could not be created";
            return false;
        }
    } else if (filesystem_error) {
        error = "NAM preset asset folder could not be inspected";
        return false;
    }
    filesystem_error.clear();
    status = fs::symlink_status(requested_models, filesystem_error);
    if (filesystem_error || !fs::is_directory(status) ||
        is_link_or_reparse(requested_models, status, filesystem_error) ||
        filesystem_error) {
        error = "NAM preset asset folder must be a regular non-link directory";
        return false;
    }
    const auto canonical_models = fs::canonical(requested_models, filesystem_error);
    if (filesystem_error || !path_is_within(output, canonical_models)) {
        error = "NAM preset asset folder escaped its root";
        return false;
    }
    output = canonical_models;
    return true;
}

fs::path temporary_sibling(const fs::path& destination,
                           std::size_t attempt) {
    const auto tick = std::chrono::steady_clock::now().time_since_epoch().count();
    auto candidate = destination;
    candidate += ".tmp." + std::to_string(tick) + "." +
        std::to_string(attempt) + "." +
        std::to_string(temporary_sequence().fetch_add(
            1U, std::memory_order_relaxed));
    return candidate;
}

bool write_exclusive_file(const fs::path& path, std::string_view bytes,
                          bool& already_exists, std::string& error) {
    already_exists = false;
#ifdef _WIN32
    HANDLE handle = CreateFileW(path.c_str(), GENERIC_WRITE, 0, nullptr,
        CREATE_NEW, FILE_ATTRIBUTE_TEMPORARY, nullptr);
    if (handle == INVALID_HANDLE_VALUE) {
        const DWORD code = GetLastError();
        if (code == ERROR_FILE_EXISTS || code == ERROR_ALREADY_EXISTS) {
            already_exists = true;
            return false;
        }
        error = "could not reserve a private NAM model package temporary";
        return false;
    }
    std::size_t offset = 0U;
    bool ok = true;
    while (offset < bytes.size()) {
        const DWORD chunk = static_cast<DWORD>(std::min<std::size_t>(
            bytes.size() - offset,
            static_cast<std::size_t>(std::numeric_limits<DWORD>::max())));
        DWORD count = 0U;
        if (WriteFile(handle, bytes.data() + offset, chunk, &count, nullptr) == 0 ||
            count == 0U) {
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(count);
    }
    if (ok && FlushFileBuffers(handle) == 0) ok = false;
    if (CloseHandle(handle) == 0) ok = false;
    if (!ok) {
        (void)DeleteFileW(path.c_str());
        error = "could not write the complete NAM model package temporary";
        return false;
    }
#else
    const int descriptor = ::open(path.c_str(),
        O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, S_IRUSR | S_IWUSR);
    if (descriptor < 0) {
        if (errno == EEXIST) {
            already_exists = true;
            return false;
        }
        error = "could not reserve a private NAM model package temporary";
        return false;
    }
    std::size_t offset = 0U;
    bool ok = true;
    while (offset < bytes.size()) {
        const ssize_t count = ::write(descriptor, bytes.data() + offset,
                                      bytes.size() - offset);
        if (count < 0) {
            if (errno == EINTR) continue;
            ok = false;
            break;
        }
        if (count == 0) {
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(count);
    }
    if (ok && ::fsync(descriptor) != 0) ok = false;
    if (::close(descriptor) != 0) ok = false;
    if (!ok) {
        std::error_code ignored;
        fs::remove(path, ignored);
        error = "could not write the complete NAM model package temporary";
        return false;
    }
#endif
    return true;
}

bool publish_no_replace(const fs::path& temporary, const fs::path& destination,
                        std::string& error) {
#ifdef _WIN32
    if (MoveFileExW(temporary.c_str(), destination.c_str(),
                    MOVEFILE_WRITE_THROUGH) == 0) {
        error = "NAM model package could not be published without replacement";
        return false;
    }
    return true;
#else
    if (::link(temporary.c_str(), destination.c_str()) != 0) {
        error = errno == EEXIST
            ? "NAM model package destination appeared during publication"
            : "NAM model package could not be published without replacement";
        return false;
    }
    if (::unlink(temporary.c_str()) != 0) {
        // Destination is complete and already durable; leaving the temporary
        // hard link is harmless and safer than removing the published asset.
        error = "NAM model package published but temporary link cleanup failed";
        return false;
    }
    return true;
#endif
}

bool package_model(const fs::path& requested_root, std::string_view sha256,
                   std::string_view source_bytes, fs::path& destination,
                   std::string& error) {
    fs::path model_directory;
    if (!ensure_asset_directory(requested_root, model_directory, error)) {
        return false;
    }
    destination = model_directory / (std::string(sha256) + ".nam");
    std::error_code filesystem_error;
    const auto status = fs::symlink_status(destination, filesystem_error);
    const bool destination_missing =
        filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() == fs::file_type::not_found);
    if (destination_missing) {
        filesystem_error.clear();
    } else if (filesystem_error) {
        error = "NAM model package destination could not be inspected";
        return false;
    } else {
        if (!fs::is_regular_file(status) ||
            is_link_or_reparse(destination, status, filesystem_error) ||
            filesystem_error) {
            error = "NAM model package destination is not a regular non-link file";
            return false;
        }
        std::string existing;
        const auto existing_size = fs::file_size(destination, filesystem_error);
        if (filesystem_error || existing_size != source_bytes.size() ||
            !read_verified_model(destination, sha256, existing_size, existing,
                                 error) || existing != source_bytes) {
            if (error.empty()) {
                error = "content-addressed NAM destination contains different bytes";
            }
            return false;
        }
        error.clear();
        return true;
    }

    fs::path temporary;
    bool created = false;
    for (std::size_t attempt = 0U; attempt < kMaximumTemporaryAttempts; ++attempt) {
        const auto candidate = temporary_sibling(destination, attempt);
        bool collision = false;
        if (write_exclusive_file(candidate, source_bytes, collision, error)) {
            temporary = candidate;
            created = true;
            break;
        }
        if (!collision) return false;
    }
    if (!created) {
        error = "could not reserve a unique NAM model package temporary";
        return false;
    }
    if (!publish_no_replace(temporary, destination, error)) {
        std::error_code ignored;
        fs::remove(temporary, ignored);
        return false;
    }
    std::string copied;
    if (!read_verified_model(destination, sha256, source_bytes.size(), copied,
                             error) || copied != source_bytes) {
        if (error.empty()) error = "NAM model package failed exact-byte verification";
        return false;
    }
    error.clear();
    return true;
}

const UserNamModelLibraryEntry* find_snapshot_entry(
    const UserNamModelLibraryScan& snapshot,
    const UserNamModelLibraryEntry& selected) noexcept {
    const auto found = std::find_if(snapshot.entries.begin(), snapshot.entries.end(),
        [&selected](const UserNamModelLibraryEntry& entry) {
            return entry.slot_index == selected.slot_index &&
                   entry.relative_path == selected.relative_path &&
                   entry.sha256 == selected.sha256;
        });
    return found == snapshot.entries.end() ? nullptr : &*found;
}

UserNamModelPresetAttachmentResult attach_verified_model(
    const fs::path& model_path, const std::string_view model_sha256,
    const std::uint64_t model_byte_length,
    const audio::preset::AssetProvenance& provenance,
    const std::string_view stage_id,
    audio::preset::PresetDocument& document,
    const fs::path& preset_asset_root) {
    UserNamModelPresetAttachmentResult result;
    if (stage_id.empty()) {
        result.error = "NAM attachment requires an explicit stage ID";
        return result;
    }
    std::string validation_error;
    if (!audio::preset::validate(document, validation_error)) {
        result.error = "preset document is invalid: " + validation_error;
        return result;
    }
    auto selected_stage = std::find_if(
        document.stages.begin(), document.stages.end(),
        [stage_id](const audio::preset::Stage& stage) {
            return stage.id == stage_id;
        });
    if (selected_stage == document.stages.end() ||
        selected_stage->effect_id != "nam-amp") {
        result.error = "selected stage ID does not name an existing NAM stage";
        return result;
    }
    audio::preset::Parameter* model_parameter = nullptr;
    audio::preset::Parameter* quality_identity = nullptr;
    for (auto& parameter : selected_stage->parameters) {
        if (parameter.id == "model") {
            if (model_parameter != nullptr ||
                parameter.type != audio::preset::ParameterType::asset ||
                std::get_if<std::string>(&parameter.value) == nullptr) {
                result.error = "selected NAM stage requires one asset-valued model parameter";
                return result;
            }
            model_parameter = &parameter;
        } else if (parameter.id == "model_quality_sha256") {
            quality_identity = &parameter;
        }
    }
    if (model_parameter == nullptr) {
        result.error = "selected NAM stage has no asset-valued model parameter";
        return result;
    }
    if (selected_stage->effect_version == 2U &&
        (quality_identity == nullptr ||
         quality_identity->type != audio::preset::ParameterType::string ||
         std::get_if<std::string>(&quality_identity->value) == nullptr)) {
        result.error = "selected NAM v2 stage has no model quality identity";
        return result;
    }

    audio::preset::AssetRef expected_asset{
        "nam-" + std::string(model_sha256.substr(0U, 60U)),
        audio::preset::AssetKind::nam_model,
        "nam-models/" + std::string(model_sha256) + ".nam",
        std::string(model_sha256),
        audio::preset::AssetProvenance{
            explicit_provenance(provenance.origin),
            explicit_provenance(provenance.license),
            explicit_provenance(provenance.attribution)}};
    const auto existing_asset = std::find_if(
        document.assets.begin(), document.assets.end(),
        [&expected_asset](const audio::preset::AssetRef& asset) {
            return asset.id == expected_asset.id;
        });
    const bool reuses_document_asset = existing_asset != document.assets.end();
    if (reuses_document_asset && *existing_asset != expected_asset) {
        result.error = "preset asset ID collides with different NAM metadata";
        return result;
    }
    if (!reuses_document_asset &&
        document.assets.size() >= audio::preset::kMaxAssets) {
        result.error = "preset has no available asset slot for the selected NAM model";
        return result;
    }

    audio::preset::PresetDocument candidate = document;
    auto candidate_stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const audio::preset::Stage& stage) {
            return stage.id == stage_id;
        });
    for (auto& parameter : candidate_stage->parameters) {
        if (parameter.id == "model") parameter.value = expected_asset.id;
        else if (parameter.id == "model_quality_sha256") {
            parameter.value = expected_asset.sha256;
        }
    }
    if (!reuses_document_asset) candidate.assets.push_back(expected_asset);
    for (auto& scene : candidate.scenes) {
        for (auto& override_value : scene.overrides) {
            if (override_value.stage_id != stage_id) continue;
            for (auto& parameter : override_value.parameters) {
                if (parameter.id == "model") parameter.value = expected_asset.id;
            }
        }
    }
    if (!audio::preset::validate(candidate, validation_error)) {
        result.error = "NAM attachment would make the preset invalid: " +
                       validation_error;
        return result;
    }

    std::string source_bytes;
    if (!read_verified_model(model_path, expected_asset.sha256,
                             model_byte_length, source_bytes, result.error)) {
        return result;
    }
    fs::path packaged_path;
    if (!package_model(preset_asset_root, expected_asset.sha256,
                       source_bytes, packaged_path, result.error)) {
        return result;
    }
    (void)packaged_path;

    result.asset = expected_asset;
    result.reused_existing_asset = reuses_document_asset;
    document = std::move(candidate);
    result.committed = true;
    result.error.clear();
    return result;
}

} // namespace

UserNamModelPresetAttachmentResult attach_user_nam_model_library_entry(
    const UserNamModelLibraryScan& fresh_snapshot,
    const UserNamModelLibraryEntry& selected_entry,
    const std::string_view stage_id,
    audio::preset::PresetDocument& document,
    const fs::path& preset_asset_root,
    const UserNamModelLibraryLimits& limits) {
    try {
        if (!fresh_snapshot.complete) {
            UserNamModelPresetAttachmentResult result;
            result.error = "NAM attachment requires a complete fresh library scan";
            return result;
        }
        const auto* snapshot_entry = find_snapshot_entry(fresh_snapshot, selected_entry);
        if (snapshot_entry == nullptr || !valid_sha256(snapshot_entry->sha256)) {
            UserNamModelPresetAttachmentResult result;
            result.error = "selected NAM entry is absent or has an invalid content hash";
            return result;
        }

        std::string resolve_error;
        const auto verified_entry = resolve_user_nam_model(
            fresh_snapshot.root, snapshot_entry->slot_index,
            snapshot_entry->sha256, limits, resolve_error);
        if (!verified_entry ||
            verified_entry->relative_path != snapshot_entry->relative_path ||
            verified_entry->byte_length != snapshot_entry->byte_length) {
            UserNamModelPresetAttachmentResult result;
            result.error = resolve_error.empty()
                ? "NAM selection changed after the fresh library scan"
                : std::move(resolve_error);
            return result;
        }
        return attach_verified_model(
            verified_entry->absolute_path, verified_entry->sha256,
            verified_entry->byte_length, verified_entry->provenance,
            stage_id, document, preset_asset_root);
    } catch (const std::exception& exception) {
        UserNamModelPresetAttachmentResult result;
        result.error = std::string("NAM model preset attachment failed safely: ") +
                       exception.what();
        return result;
    } catch (...) {
        UserNamModelPresetAttachmentResult result;
        result.error = "NAM model preset attachment failed safely";
        return result;
    }
}

UserNamModelPresetAttachmentResult attach_user_nam_model_pack_entry(
    const UserNamModelPackScan& fresh_snapshot,
    const std::string_view pack_id,
    const std::string_view model_sha256,
    const std::string_view stage_id,
    audio::preset::PresetDocument& document,
    const fs::path& preset_asset_root,
    const UserNamModelLibraryLimits& limits) {
    UserNamModelPresetAttachmentResult result;
    try {
        if (!fresh_snapshot.complete) {
            result.error = "NAM pack attachment requires a complete fresh pack scan";
            return result;
        }
        const auto pack = std::find_if(
            fresh_snapshot.packs.begin(), fresh_snapshot.packs.end(),
            [pack_id](const UserNamModelPack& candidate) {
                return candidate.id == pack_id;
            });
        if (pack == fresh_snapshot.packs.end()) {
            result.error = "selected NAM pack is absent from the fresh scan";
            return result;
        }
        const auto selected_entry = std::find_if(
            pack->entries.begin(), pack->entries.end(),
            [model_sha256](const UserNamModelPackEntry& candidate) {
                return candidate.sha256 == model_sha256;
            });
        if (selected_entry == pack->entries.end() ||
            !valid_sha256(selected_entry->sha256)) {
            result.error = "selected NAM hash is not a valid member of the requested pack";
            return result;
        }
        std::string resolve_error;
        const auto verified_entry = resolve_user_nam_model_pack_entry(
            fresh_snapshot.root, pack_id, model_sha256, limits, resolve_error);
        if (!verified_entry ||
            verified_entry->relative_path != selected_entry->relative_path ||
            verified_entry->byte_length != selected_entry->byte_length ||
            verified_entry->label != selected_entry->label ||
            verified_entry->provenance != selected_entry->provenance) {
            result.error = resolve_error.empty()
                ? "NAM pack member changed after the fresh pack scan"
                : std::move(resolve_error);
            return result;
        }
        return attach_verified_model(
            verified_entry->absolute_path, verified_entry->sha256,
            verified_entry->byte_length, verified_entry->provenance,
            stage_id, document, preset_asset_root);
    } catch (const std::exception& exception) {
        result.error = std::string("NAM pack preset attachment failed safely: ") +
                       exception.what();
        return result;
    } catch (...) {
        result.error = "NAM pack preset attachment failed safely";
        return result;
    }
}

} // namespace tabletfx::nam
