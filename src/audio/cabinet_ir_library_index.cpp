#include "tabletfx/audio/cabinet_ir_library.hpp"

#include "json.hpp"
#include "tabletfx/audio/cabinet_ir_recommendations.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <initializer_list>
#include <iterator>
#include <limits>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <unordered_set>
#include <vector>
#include <utility>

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

namespace tabletfx::audio {
namespace {

using Json = nlohmann::json;

constexpr std::string_view kIndexFormat = "multifx.cabinet-ir-library";
constexpr std::uint64_t kIndexVersion = 1U;
constexpr std::size_t kMaximumIndexBytes = 1024U * 1024U;
constexpr std::size_t kMaximumIndexDepth = 8U;
constexpr std::string_view kRecommendationFormat =
    "multifx.cabinet-ir-recommendations";
constexpr std::uint64_t kRecommendationVersion = 1U;
constexpr std::size_t kMaximumRecommendationDepth = 4U;
constexpr std::size_t kMaximumEntries = 4096U;
constexpr std::size_t kMaximumIssues = 16384U;
constexpr std::size_t kMaximumPathBytes = 4096U;
constexpr std::size_t kMaximumFileNameBytes = 512U;
constexpr std::size_t kMaximumMessageBytes = 512U;
constexpr std::size_t kMaximumProvenanceBytes = 512U;
constexpr std::size_t kMaximumTemporaryAttempts = 64U;
constexpr std::uint64_t kMaximumCabinetIrBytes =
    static_cast<std::uint64_t>(tabletfx::kMaximumCabinetIrWavBytes);

bool fail(std::string& error, std::string message) {
    error = std::move(message);
    return false;
}

std::string path_to_utf8(const std::filesystem::path& path) {
    const auto encoded = path.generic_u8string();
    return {reinterpret_cast<const char*>(encoded.data()), encoded.size()};
}

std::filesystem::path path_from_utf8(std::string_view value) {
    std::u8string encoded;
    encoded.reserve(value.size());
    for (const unsigned char byte : value) {
        encoded.push_back(static_cast<char8_t>(byte));
    }
    return std::filesystem::path(encoded);
}

bool valid_utf8(std::string_view value) noexcept {
    std::size_t offset = 0U;
    while (offset < value.size()) {
        const auto first = static_cast<unsigned char>(value[offset]);
        if (first < 0x80U) {
            if (first < 0x20U || first == 0x7fU) return false;
            ++offset;
            continue;
        }
        std::size_t continuation_count = 0U;
        unsigned char second_min = 0x80U;
        unsigned char second_max = 0xbfU;
        if (first >= 0xc2U && first <= 0xdfU) {
            continuation_count = 1U;
        } else if (first >= 0xe0U && first <= 0xefU) {
            continuation_count = 2U;
            if (first == 0xe0U) second_min = 0xa0U;
            if (first == 0xedU) second_max = 0x9fU;
        } else if (first >= 0xf0U && first <= 0xf4U) {
            continuation_count = 3U;
            if (first == 0xf0U) second_min = 0x90U;
            if (first == 0xf4U) second_max = 0x8fU;
        } else {
            return false;
        }
        if (continuation_count > value.size() - offset - 1U) return false;
        const auto second = static_cast<unsigned char>(value[offset + 1U]);
        if (second < second_min || second > second_max) return false;
        for (std::size_t index = 2U; index <= continuation_count; ++index) {
            const auto byte = static_cast<unsigned char>(value[offset + index]);
            if (byte < 0x80U || byte > 0xbfU) return false;
        }
        offset += continuation_count + 1U;
    }
    return true;
}

bool safe_relative_path(const std::filesystem::path& path,
                        std::string_view encoded) {
    if (encoded.empty() || encoded.size() > kMaximumPathBytes ||
        !valid_utf8(encoded) || encoded.find('\\') != std::string_view::npos ||
        encoded.find(':') != std::string_view::npos || path.empty() ||
        path.is_absolute() || path.has_root_name() || path.has_root_directory() ||
        path.lexically_normal() != path) {
        return false;
    }
    for (const auto& component : path) {
        if (component.empty() || component == "." || component == "..") {
            return false;
        }
    }
    return true;
}

bool valid_sha256(std::string_view value) noexcept {
    if (value.size() != 64U) return false;
    return std::all_of(value.begin(), value.end(), [](unsigned char character) {
        return (character >= '0' && character <= '9') ||
               (character >= 'a' && character <= 'f');
    });
}

bool is_reparse_or_symlink(const std::filesystem::path& path,
                           const std::filesystem::file_status& status,
                           std::error_code& error) {
    if (std::filesystem::is_symlink(status)) return true;
#if defined(_WIN32)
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

bool path_is_within(const std::filesystem::path& root,
                    const std::filesystem::path& candidate) {
    const auto relative = candidate.lexically_relative(root);
    if (relative.empty()) return candidate == root;
    if (relative.is_absolute()) return false;
    const auto first = relative.begin();
    return first != relative.end() && *first != "..";
}

bool safe_library_relative_path(const std::filesystem::path& path) {
    if (path.empty() || path.is_absolute() || path.has_root_name() ||
        path.has_root_directory() || path.lexically_normal() != path) {
        return false;
    }
    for (const auto& component : path) {
        if (component.empty() || component == "." || component == "..") {
            return false;
        }
    }
    return true;
}

bool read_cabinet_wav_bytes(const std::filesystem::path& path,
                            std::string& bytes, std::string& error) {
    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error || !std::filesystem::is_regular_file(status) ||
        is_reparse_or_symlink(path, status, filesystem_error) ||
        filesystem_error) {
        return fail(error, "Cabinet IR source/destination is not a regular non-link file");
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error || size == 0U || size > kMaximumCabinetIrBytes ||
        size > static_cast<std::uint64_t>(
                   std::numeric_limits<std::size_t>::max()) ||
        size > static_cast<std::uint64_t>(
                   std::numeric_limits<std::streamsize>::max())) {
        return fail(error, "Cabinet IR WAV is empty or exceeds the 16 MiB limit");
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "Cabinet IR WAV could not be opened");
    bytes.assign(static_cast<std::size_t>(size), '\0');
    input.read(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    if (input.gcount() != static_cast<std::streamsize>(bytes.size()) ||
        input.peek() != std::char_traits<char>::eof() || input.bad()) {
        bytes.clear();
        return fail(error, "Cabinet IR WAV changed or failed while being read");
    }
    return true;
}

bool ensure_preset_asset_root(const std::filesystem::path& requested,
                              std::filesystem::path& canonical_root,
                              std::string& error) {
    if (requested.empty()) {
        return fail(error, "preset asset root must name a directory");
    }
    std::error_code filesystem_error;
    auto absolute = std::filesystem::absolute(requested, filesystem_error);
    if (filesystem_error) {
        return fail(error, "preset asset root could not be resolved");
    }
    absolute = absolute.lexically_normal();
    const auto leaf = absolute.filename();
    const auto parent = absolute.parent_path();
    if (leaf.empty() || leaf == "." || leaf == ".." || parent.empty()) {
        return fail(error, "preset asset root must be a child directory");
    }

    std::filesystem::file_status status;
    filesystem_error.clear();
    status = std::filesystem::symlink_status(absolute, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() ==
                                  std::filesystem::file_type::not_found)) {
        filesystem_error.clear();
        const auto canonical_parent =
            std::filesystem::canonical(parent, filesystem_error);
        if (filesystem_error ||
            !std::filesystem::is_directory(canonical_parent, filesystem_error) ||
            filesystem_error) {
            return fail(error, "preset asset root parent is unavailable");
        }
        const auto new_root = canonical_parent / leaf;
        filesystem_error.clear();
        (void)std::filesystem::create_directory(new_root, filesystem_error);
        if (filesystem_error) {
            return fail(error, "preset asset root could not be created");
        }
        absolute = new_root;
    } else if (filesystem_error) {
        return fail(error, "preset asset root could not be inspected");
    }

    filesystem_error.clear();
    status = std::filesystem::symlink_status(absolute, filesystem_error);
    if (filesystem_error || !std::filesystem::is_directory(status) ||
        is_reparse_or_symlink(absolute, status, filesystem_error) ||
        filesystem_error) {
        return fail(error, "preset asset root must be a regular non-link directory");
    }
    canonical_root = std::filesystem::canonical(absolute, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_directory(canonical_root, filesystem_error) ||
        filesystem_error) {
        return fail(error, "preset asset root could not be canonicalized");
    }
    return true;
}

bool ensure_cabinet_asset_directory(const std::filesystem::path& root,
                                    std::filesystem::path& directory,
                                    std::string& error) {
    const auto requested = root / "cabinet-ir";
    std::error_code filesystem_error;
    auto status = std::filesystem::symlink_status(requested, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() ==
                                  std::filesystem::file_type::not_found)) {
        filesystem_error.clear();
        (void)std::filesystem::create_directory(requested, filesystem_error);
        if (filesystem_error) {
            return fail(error, "Cabinet IR preset asset folder could not be created");
        }
    } else if (filesystem_error) {
        return fail(error, "Cabinet IR preset asset folder could not be inspected");
    }
    filesystem_error.clear();
    status = std::filesystem::symlink_status(requested, filesystem_error);
    if (filesystem_error || !std::filesystem::is_directory(status) ||
        is_reparse_or_symlink(requested, status, filesystem_error) ||
        filesystem_error) {
        return fail(error, "Cabinet IR preset asset folder must be a non-link directory");
    }
    directory = std::filesystem::canonical(requested, filesystem_error);
    if (filesystem_error || !path_is_within(root, directory)) {
        return fail(error, "Cabinet IR preset asset folder escaped its root");
    }
    return true;
}

bool ensure_asset_root_contains(const CabinetIrLibraryScan& snapshot,
                                const CabinetIrLibraryEntry& selected,
                                std::filesystem::path& source,
                                std::string& bytes, std::string& error) {
    if (!snapshot.complete || snapshot.from_persistent_cache) {
        return fail(error, "Cabinet IR assets require a complete fresh library scan");
    }
    const auto matching = std::find_if(
        snapshot.entries.begin(), snapshot.entries.end(),
        [&selected](const CabinetIrLibraryEntry& item) {
            return item.collection == selected.collection &&
                   item.relative_path == selected.relative_path &&
                   item.sha256 == selected.sha256;
        });
    if (matching == snapshot.entries.end()) {
        return fail(error, "selected Cabinet IR entry is not in the fresh snapshot");
    }

    const auto& root = matching->collection == CabinetIrLibraryCollection::user
        ? snapshot.user_collection_root : snapshot.factory_collection_root;
    if (root.empty() || !root.is_absolute() ||
        !safe_library_relative_path(matching->relative_path) ||
        !valid_sha256(matching->sha256)) {
        return fail(error, "selected Cabinet IR entry has an invalid library identity");
    }

    std::error_code filesystem_error;
    const auto root_status = std::filesystem::symlink_status(root, filesystem_error);
    if (filesystem_error || !std::filesystem::is_directory(root_status) ||
        is_reparse_or_symlink(root, root_status, filesystem_error) ||
        filesystem_error) {
        return fail(error, "Cabinet IR source collection is no longer a safe directory");
    }
    const auto canonical_root = std::filesystem::canonical(root, filesystem_error);
    if (filesystem_error || canonical_root != root.lexically_normal()) {
        return fail(error, "Cabinet IR source collection root changed after scanning");
    }

    auto candidate = canonical_root;
    for (auto component = matching->relative_path.begin();
         component != matching->relative_path.end(); ++component) {
        candidate /= *component;
        const auto status = std::filesystem::symlink_status(candidate,
                                                             filesystem_error);
        if (filesystem_error || !std::filesystem::exists(status) ||
            is_reparse_or_symlink(candidate, status, filesystem_error) ||
            filesystem_error) {
            return fail(error, "Cabinet IR source path changed or contains a link");
        }
        if (std::next(component) != matching->relative_path.end() &&
            !std::filesystem::is_directory(status)) {
            return fail(error, "Cabinet IR source path has a non-directory parent");
        }
    }
    const auto canonical_source = std::filesystem::canonical(candidate,
                                                              filesystem_error);
    if (filesystem_error || !path_is_within(canonical_root, canonical_source) ||
        canonical_source != matching->absolute_path.lexically_normal()) {
        return fail(error, "Cabinet IR source path changed after scanning");
    }
    if (!read_cabinet_wav_bytes(canonical_source, bytes, error)) return false;
    if (bytes.size() != matching->byte_length ||
        tabletfx::nam::sha256_hex(bytes) != matching->sha256) {
        return fail(error, "Cabinet IR source bytes changed after scanning");
    }
    try {
        const auto decoded = tabletfx::decode_cabinet_ir_wav(
            std::as_bytes(std::span<const char>(bytes.data(), bytes.size())));
        const bool non_silent = std::any_of(
            decoded.interleaved.begin(), decoded.interleaved.end(),
            [](float sample) { return sample != 0.0F; });
        if (!non_silent || decoded.sample_rate != matching->sample_rate ||
            decoded.channels != matching->channels ||
            decoded.frames() != matching->frames) {
            return fail(error, "Cabinet IR source metadata changed after scanning");
        }
    } catch (...) {
        return fail(error, "Cabinet IR source no longer passes WAV validation");
    }
    source = canonical_source;
    return true;
}

bool read_index_bytes(const std::filesystem::path& path, std::string& bytes,
                      std::string& error,
                      std::size_t maximum_bytes = kMaximumIndexBytes) {
    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error || !std::filesystem::is_regular_file(status) ||
        is_reparse_or_symlink(path, status, filesystem_error) ||
        filesystem_error) {
        return fail(error, "Cabinet IR index must be a regular non-link file");
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error || size == 0U || size > maximum_bytes ||
        size > static_cast<std::uint64_t>(
                   std::numeric_limits<std::streamsize>::max())) {
        return fail(error, "Cabinet IR index is empty, unavailable, or too large");
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "Cabinet IR index could not be opened");
    bytes.assign(static_cast<std::size_t>(size), '\0');
    input.read(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    if (input.gcount() != static_cast<std::streamsize>(bytes.size()) ||
        input.peek() != std::char_traits<char>::eof() || input.bad()) {
        bytes.clear();
        return fail(error, "Cabinet IR index changed or failed while being read");
    }
    return true;
}

bool number_as_u64(const Json& value, std::uint64_t& output) {
    if (!value.is_number_integer()) return false;
    try {
        output = value.get<std::uint64_t>();
        return true;
    } catch (...) {
        return false;
    }
}

std::string_view collection_name(CabinetIrLibraryCollection collection) {
    return collection == CabinetIrLibraryCollection::user ? "user" : "factory";
}

bool parse_collection(std::string_view value,
                      CabinetIrLibraryCollection& collection) {
    if (value == "user") {
        collection = CabinetIrLibraryCollection::user;
        return true;
    }
    if (value == "factory") {
        collection = CabinetIrLibraryCollection::factory;
        return true;
    }
    return false;
}

std::string_view provenance_status_name(CabinetIrProvenanceStatus status) {
    switch (status) {
    case CabinetIrProvenanceStatus::unknown: return "unknown";
    case CabinetIrProvenanceStatus::partial: return "partial";
    case CabinetIrProvenanceStatus::complete: return "complete";
    }
    return "unknown";
}

bool parse_provenance_status(std::string_view value,
                             CabinetIrProvenanceStatus& status) {
    if (value == "unknown") {
        status = CabinetIrProvenanceStatus::unknown;
        return true;
    }
    if (value == "partial") {
        status = CabinetIrProvenanceStatus::partial;
        return true;
    }
    if (value == "complete") {
        status = CabinetIrProvenanceStatus::complete;
        return true;
    }
    return false;
}

Json encode_snapshot(const CabinetIrLibraryScan& snapshot) {
    Json document;
    document["format"] = kIndexFormat;
    document["version"] = kIndexVersion;
    document["complete"] = snapshot.complete;
    document["user_root"] = path_to_utf8(snapshot.user_collection_root);
    document["factory_root"] = path_to_utf8(snapshot.factory_collection_root);
    document["entries"] = Json::array();
    for (const auto& entry : snapshot.entries) {
        Json item;
        item["collection"] = collection_name(entry.collection);
        item["relative_path"] = path_to_utf8(entry.relative_path);
        item["file_name"] = entry.file_name;
        item["sha256"] = entry.sha256;
        item["byte_length"] = entry.byte_length;
        item["sample_rate"] = entry.sample_rate;
        item["channels"] = entry.channels;
        item["frames"] = entry.frames;
        item["provenance_status"] = provenance_status_name(entry.provenance_status);
        item["provenance"] = {
            {"origin", entry.provenance.origin},
            {"license", entry.provenance.license},
            {"attribution", entry.provenance.attribution}};
        document["entries"].push_back(std::move(item));
    }
    document["issues"] = Json::array();
    for (const auto& issue : snapshot.issues) {
        document["issues"].push_back({
            {"path", path_to_utf8(issue.path)}, {"message", issue.message}});
    }
    return document;
}

bool decode_snapshot(const Json& document, CabinetIrLibraryScan& output,
                     std::string& error) {
    if (!document.is_object() ||
        document.value("format", std::string{}) != kIndexFormat ||
        !document.contains("version") ||
        document["version"] != kIndexVersion ||
        !document.contains("complete") || !document["complete"].is_boolean() ||
        !document["complete"].get<bool>() ||
        !document.contains("user_root") || !document["user_root"].is_string() ||
        !document.contains("factory_root") ||
        !document["factory_root"].is_string() ||
        !document.contains("entries") || !document["entries"].is_array() ||
        !document.contains("issues") || !document["issues"].is_array()) {
        return fail(error, "Cabinet IR index has an unsupported or incomplete format");
    }

    const auto& user_root_text = document["user_root"].get_ref<const std::string&>();
    const auto& factory_root_text =
        document["factory_root"].get_ref<const std::string&>();
    if (user_root_text.size() > kMaximumPathBytes ||
        factory_root_text.size() > kMaximumPathBytes ||
        !valid_utf8(user_root_text) || !valid_utf8(factory_root_text)) {
        return fail(error, "Cabinet IR index contains an invalid collection root");
    }

    CabinetIrLibraryScan decoded;
    decoded.complete = true;
    decoded.from_persistent_cache = true;
    try {
        if (!user_root_text.empty()) {
            decoded.user_collection_root = path_from_utf8(user_root_text);
        }
        if (!factory_root_text.empty()) {
            decoded.factory_collection_root = path_from_utf8(factory_root_text);
        }
    } catch (...) {
        return fail(error, "Cabinet IR index collection root could not be decoded");
    }
    if ((!decoded.user_collection_root.empty() &&
         !decoded.user_collection_root.is_absolute()) ||
        (!decoded.factory_collection_root.empty() &&
         !decoded.factory_collection_root.is_absolute()) ||
        document["entries"].size() > kMaximumEntries ||
        document["issues"].size() > kMaximumIssues) {
        return fail(error, "Cabinet IR index exceeds a metadata limit");
    }

    for (const auto& item : document["entries"]) {
        if (!item.is_object() || !item.contains("collection") ||
            !item["collection"].is_string() || !item.contains("relative_path") ||
            !item["relative_path"].is_string() || !item.contains("file_name") ||
            !item["file_name"].is_string() || !item.contains("sha256") ||
            !item["sha256"].is_string() || !item.contains("byte_length") ||
            !item.contains("sample_rate") || !item.contains("channels") ||
            !item.contains("frames") || !item.contains("provenance_status") ||
            !item["provenance_status"].is_string() ||
            !item.contains("provenance") || !item["provenance"].is_object()) {
            return fail(error, "Cabinet IR index contains an invalid entry");
        }

        CabinetIrLibraryEntry entry;
        std::uint64_t byte_length = 0U;
        std::uint64_t sample_rate = 0U;
        std::uint64_t channels = 0U;
        std::uint64_t frames = 0U;
        const auto& collection_text = item["collection"].get_ref<const std::string&>();
        const auto& relative_text = item["relative_path"].get_ref<const std::string&>();
        const auto& file_name = item["file_name"].get_ref<const std::string&>();
        const auto& sha256 = item["sha256"].get_ref<const std::string&>();
        const auto& provenance_status_text =
            item["provenance_status"].get_ref<const std::string&>();
        if (!parse_collection(collection_text, entry.collection) ||
            !safe_relative_path(path_from_utf8(relative_text), relative_text) ||
            file_name.empty() || file_name.size() > kMaximumFileNameBytes ||
            !valid_utf8(file_name) || !valid_sha256(sha256) ||
            !number_as_u64(item["byte_length"], byte_length) ||
            byte_length == 0U || byte_length > 16U * 1024U * 1024U ||
            !number_as_u64(item["sample_rate"], sample_rate) ||
            sample_rate < 8000U || sample_rate > 384000U ||
            !number_as_u64(item["channels"], channels) ||
            (channels != 1U && channels != 2U) ||
            !number_as_u64(item["frames"], frames) || frames == 0U ||
            frames > 16U * 1024U * 1024U ||
            !parse_provenance_status(provenance_status_text,
                                     entry.provenance_status)) {
            return fail(error, "Cabinet IR index entry metadata failed validation");
        }
        const auto& root = entry.collection == CabinetIrLibraryCollection::user
            ? decoded.user_collection_root : decoded.factory_collection_root;
        if (root.empty()) {
            return fail(error, "Cabinet IR index entry has no collection root");
        }
        entry.relative_path = path_from_utf8(relative_text);
        if (path_to_utf8(entry.relative_path.filename()) != file_name) {
            return fail(error, "Cabinet IR index entry filename does not match its path");
        }
        entry.absolute_path = (root / entry.relative_path).lexically_normal();
        entry.file_name = file_name;
        entry.sha256 = sha256;
        entry.byte_length = byte_length;
        entry.sample_rate = static_cast<std::uint32_t>(sample_rate);
        entry.channels = static_cast<std::uint16_t>(channels);
        entry.frames = frames;

        const auto& provenance = item["provenance"];
        if (!provenance.contains("origin") || !provenance["origin"].is_string() ||
            !provenance.contains("license") || !provenance["license"].is_string() ||
            !provenance.contains("attribution") ||
            !provenance["attribution"].is_string()) {
            return fail(error, "Cabinet IR index provenance is malformed");
        }
        entry.provenance.origin = provenance["origin"].get<std::string>();
        entry.provenance.license = provenance["license"].get<std::string>();
        entry.provenance.attribution =
            provenance["attribution"].get<std::string>();
        for (const auto* field : {&entry.provenance.origin,
                                  &entry.provenance.license,
                                  &entry.provenance.attribution}) {
            if (field->size() > kMaximumProvenanceBytes || !valid_utf8(*field)) {
                return fail(error, "Cabinet IR index provenance exceeds its limit");
            }
        }
        const auto populated =
            static_cast<std::size_t>(!entry.provenance.origin.empty()) +
            static_cast<std::size_t>(!entry.provenance.license.empty()) +
            static_cast<std::size_t>(!entry.provenance.attribution.empty());
        const auto expected_status = populated == 0U
            ? CabinetIrProvenanceStatus::unknown
            : populated == 3U ? CabinetIrProvenanceStatus::complete
                              : CabinetIrProvenanceStatus::partial;
        if (entry.provenance_status != expected_status) {
            return fail(error, "Cabinet IR index provenance status is inconsistent");
        }
        decoded.entries.push_back(std::move(entry));
    }

    for (const auto& item : document["issues"]) {
        if (!item.is_object() || !item.contains("path") ||
            !item["path"].is_string() || !item.contains("message") ||
            !item["message"].is_string()) {
            return fail(error, "Cabinet IR index contains a malformed issue");
        }
        const auto path_text = item["path"].get<std::string>();
        const auto message = item["message"].get<std::string>();
        if (path_text.size() > kMaximumPathBytes ||
            message.size() > kMaximumMessageBytes || !valid_utf8(path_text) ||
            !valid_utf8(message)) {
            return fail(error, "Cabinet IR index issue exceeds its limit");
        }
        decoded.issues.push_back({path_from_utf8(path_text), message});
    }

    std::sort(decoded.entries.begin(), decoded.entries.end(),
        [](const CabinetIrLibraryEntry& left,
           const CabinetIrLibraryEntry& right) {
            if (left.collection != right.collection) {
                return left.collection < right.collection;
            }
            return left.absolute_path < right.absolute_path;
        });
    output = std::move(decoded);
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
        return fail(error, "could not create a private Cabinet IR index temporary");
    }
    std::size_t offset = 0U;
    bool ok = true;
    DWORD failure_code = ERROR_SUCCESS;
    while (offset < contents.size()) {
        const auto remaining = contents.size() - offset;
        const DWORD chunk = static_cast<DWORD>(std::min<std::size_t>(
            remaining, static_cast<std::size_t>(std::numeric_limits<DWORD>::max())));
        DWORD written = 0U;
        if (WriteFile(handle, contents.data() + offset, chunk, &written, nullptr) == 0 ||
            written == 0U) {
            failure_code = GetLastError();
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(written);
    }
    if (ok && FlushFileBuffers(handle) == 0) {
        failure_code = GetLastError();
        ok = false;
    }
    if (CloseHandle(handle) == 0 && ok) {
        failure_code = GetLastError();
        ok = false;
    }
    if (!ok) {
        (void)DeleteFileW(path.c_str());
        return fail(error, "could not write the complete Cabinet IR index temporary: " +
            std::error_code(static_cast<int>(failure_code),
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
        return fail(error, "could not create a private Cabinet IR index temporary: " +
            std::error_code(errno, std::generic_category()).message());
    }
    std::size_t offset = 0U;
    bool ok = true;
    int failure_code = 0;
    while (offset < contents.size()) {
        const ssize_t written = ::write(descriptor, contents.data() + offset,
                                        contents.size() - offset);
        if (written < 0) {
            if (errno == EINTR) continue;
            failure_code = errno;
            ok = false;
            break;
        }
        if (written == 0) {
            failure_code = EIO;
            ok = false;
            break;
        }
        offset += static_cast<std::size_t>(written);
    }
    if (ok && ::fsync(descriptor) != 0) {
        failure_code = errno;
        ok = false;
    }
    if (::close(descriptor) != 0 && ok) {
        failure_code = errno;
        ok = false;
    }
    if (!ok) {
        std::error_code ignored;
        std::filesystem::remove(path, ignored);
        return fail(error, "could not write the complete Cabinet IR index temporary: " +
            std::error_code(failure_code, std::generic_category()).message());
    }
#endif
    return true;
}

bool valid_destination(const std::filesystem::path& destination,
                       std::filesystem::path& normalized,
                       std::string& error) {
    if (destination.empty() || destination.filename().empty()) {
        return fail(error, "Cabinet IR index destination must name a file");
    }
    std::error_code filesystem_error;
    normalized = std::filesystem::absolute(destination, filesystem_error);
    if (filesystem_error) {
        return fail(error, "Cabinet IR index destination could not be resolved");
    }
    normalized = normalized.lexically_normal();
    const auto parent = normalized.parent_path();
    if (!std::filesystem::is_directory(parent, filesystem_error) ||
        filesystem_error) {
        return fail(error, "Cabinet IR index parent directory is unavailable");
    }
    filesystem_error.clear();
    const auto status = std::filesystem::symlink_status(normalized, filesystem_error);
    if (filesystem_error &&
        filesystem_error != std::errc::no_such_file_or_directory) {
        return fail(error, "Cabinet IR index destination could not be inspected");
    }
    if (!filesystem_error && status.type() != std::filesystem::file_type::not_found &&
        (!std::filesystem::is_regular_file(status) ||
         is_reparse_or_symlink(normalized, status, filesystem_error) ||
         filesystem_error)) {
        return fail(error, "Cabinet IR index destination must be a regular non-link file");
    }
    return true;
}

bool replace_file_atomically(const std::filesystem::path& temporary,
                             const std::filesystem::path& destination,
                             std::string& error) {
#if defined(_WIN32)
    if (MoveFileExW(temporary.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
        return fail(error, "atomic Cabinet IR index replacement failed: " +
            std::error_code(static_cast<int>(GetLastError()),
                            std::system_category()).message());
    }
#else
    if (std::rename(temporary.c_str(), destination.c_str()) != 0) {
        return fail(error, "atomic Cabinet IR index replacement failed: " +
            std::error_code(errno, std::generic_category()).message());
    }
    const int directory = ::open(destination.parent_path().c_str(), O_RDONLY | O_CLOEXEC);
    if (directory >= 0) {
        (void)::fsync(directory);
        (void)::close(directory);
    }
#endif
    return true;
}

bool write_snapshot(const std::filesystem::path& destination,
                    const CabinetIrLibraryScan& snapshot, std::string& error) {
    if (!snapshot.complete || snapshot.from_persistent_cache ||
        snapshot.entries.size() > kMaximumEntries ||
        snapshot.issues.size() > kMaximumIssues) {
        return fail(error, "only a complete fresh Cabinet IR scan can be indexed");
    }
    std::filesystem::path normalized;
    if (!valid_destination(destination, normalized, error)) return false;

    std::string serialized;
    try {
        serialized = encode_snapshot(snapshot).dump(2);
    } catch (...) {
        return fail(error, "Cabinet IR metadata could not be serialized");
    }
    if (serialized.empty() || serialized.size() > kMaximumIndexBytes) {
        return fail(error, "Cabinet IR metadata exceeds the index size limit");
    }

    std::filesystem::path temporary;
    bool created = false;
    for (std::size_t attempt = 0U; attempt < kMaximumTemporaryAttempts; ++attempt) {
        const auto candidate = temporary_sibling_path(
            normalized, static_cast<std::uint64_t>(attempt));
        bool already_exists = false;
        if (write_exclusive_file(candidate, serialized, already_exists, error)) {
            temporary = candidate;
            created = true;
            break;
        }
        if (!already_exists) return false;
    }
    if (!created) {
        return fail(error, "could not reserve a unique Cabinet IR index temporary");
    }
    if (!replace_file_atomically(temporary, normalized, error)) {
        std::error_code ignored;
        std::filesystem::remove(temporary, ignored);
        return false;
    }
    return true;
}

} // namespace

bool load_cabinet_ir_library_index(const std::filesystem::path& index_path,
                                   CabinetIrLibraryScan& output,
                                   std::string& error) {
    std::string bytes;
    if (!read_index_bytes(index_path, bytes, error)) return false;
    CabinetIrLibraryScan decoded;
    try {
        std::size_t depth = 0U;
        bool depth_valid = true;
        const auto callback = [&depth, &depth_valid](
            int, Json::parse_event_t event, Json&) {
            if (event == Json::parse_event_t::object_start ||
                event == Json::parse_event_t::array_start) {
                ++depth;
                if (depth > kMaximumIndexDepth) depth_valid = false;
            } else if (event == Json::parse_event_t::object_end ||
                       event == Json::parse_event_t::array_end) {
                if (depth > 0U) --depth;
            }
            return depth_valid;
        };
        const auto document = Json::parse(bytes, callback, true, false);
        if (!depth_valid) {
            return fail(error, "Cabinet IR index exceeds the JSON nesting limit");
        }
        if (!decode_snapshot(document, decoded, error)) return false;
    } catch (...) {
        return fail(error, "Cabinet IR index could not be parsed safely");
    }
    output = std::move(decoded);
    error.clear();
    return true;
}

CabinetIrLibraryRefreshResult refresh_cabinet_ir_library_index(
    const std::filesystem::path& index_path,
    const std::filesystem::path& user_root,
    const std::filesystem::path& factory_root,
    const CabinetIrLibraryScan& last_good,
    const CabinetIrLibraryScanLimits& limits) {
    CabinetIrLibraryRefreshResult result;
    result.snapshot = last_good;
    try {
        auto fresh = scan_cabinet_ir_library(user_root, factory_root, limits);
        if (!fresh.complete) {
            result.error = fresh.issues.empty()
                ? "Cabinet IR scan was incomplete"
                : fresh.issues.front().message;
            return result;
        }
        if (!write_snapshot(index_path, fresh, result.error)) return result;
        result.committed = true;
        result.snapshot = std::move(fresh);
        result.error.clear();
        return result;
    } catch (...) {
        result.error = "Cabinet IR library refresh failed safely";
        return result;
    }
}

std::future<CabinetIrLibraryRefreshResult>
refresh_cabinet_ir_library_index_async(
    std::filesystem::path index_path,
    std::filesystem::path user_root,
    std::filesystem::path factory_root,
    CabinetIrLibraryScan last_good,
    CabinetIrLibraryScanLimits limits) {
    return std::async(std::launch::async,
        [index_path = std::move(index_path), user_root = std::move(user_root),
         factory_root = std::move(factory_root), last_good = std::move(last_good),
         limits = std::move(limits)]() mutable {
            return refresh_cabinet_ir_library_index(
                index_path, user_root, factory_root, last_good, limits);
        });
}

CabinetIrLibraryPackageResult package_cabinet_ir_library_asset(
    const CabinetIrLibraryScan& fresh_snapshot,
    const CabinetIrLibraryEntry& selected_entry,
    const std::filesystem::path& preset_asset_root) {
    CabinetIrLibraryPackageResult result;
    try {
        const auto source_item = std::find_if(
            fresh_snapshot.entries.begin(), fresh_snapshot.entries.end(),
            [&selected_entry](const CabinetIrLibraryEntry& item) {
                return item.collection == selected_entry.collection &&
                       item.relative_path == selected_entry.relative_path &&
                       item.sha256 == selected_entry.sha256;
            });
        if (source_item == fresh_snapshot.entries.end()) {
            result.error = "selected Cabinet IR entry is not in the fresh snapshot";
            return result;
        }
        for (const auto* field : {&source_item->provenance.origin,
                                  &source_item->provenance.license,
                                  &source_item->provenance.attribution}) {
            if (field->size() > kMaximumProvenanceBytes || !valid_utf8(*field)) {
                result.error = "Cabinet IR provenance must be bounded UTF-8 text";
                return result;
            }
        }

        std::filesystem::path source;
        std::string source_bytes;
        if (!ensure_asset_root_contains(fresh_snapshot, selected_entry,
                                        source, source_bytes, result.error)) {
            return result;
        }

        std::filesystem::path canonical_root;
        if (!ensure_preset_asset_root(preset_asset_root, canonical_root,
                                      result.error)) {
            return result;
        }
        std::filesystem::path asset_directory;
        if (!ensure_cabinet_asset_directory(canonical_root, asset_directory,
                                            result.error)) {
            return result;
        }

        const std::string relative_path =
            "cabinet-ir/" + selected_entry.sha256 + ".wav";
        auto destination = asset_directory / (selected_entry.sha256 + ".wav");
        std::filesystem::path normalized_destination;
        if (!valid_destination(destination, normalized_destination,
                               result.error)) {
            return result;
        }
        destination = std::move(normalized_destination);

        std::error_code filesystem_error;
        auto destination_status =
            std::filesystem::symlink_status(destination, filesystem_error);
        bool already_present = false;
        if (filesystem_error == std::errc::no_such_file_or_directory ||
            (!filesystem_error && destination_status.type() ==
                                      std::filesystem::file_type::not_found)) {
            filesystem_error.clear();
        } else if (filesystem_error) {
            result.error = "Cabinet IR package destination could not be inspected";
            return result;
        } else {
            already_present = true;
            if (!std::filesystem::is_regular_file(destination_status) ||
                is_reparse_or_symlink(destination, destination_status,
                                      filesystem_error) ||
                filesystem_error) {
                result.error = "Cabinet IR package destination is not a regular non-link file";
                return result;
            }
            std::string existing_bytes;
            if (!read_cabinet_wav_bytes(destination, existing_bytes,
                                        result.error)) {
                return result;
            }
            if (existing_bytes != source_bytes ||
                tabletfx::nam::sha256_hex(existing_bytes) !=
                    selected_entry.sha256) {
                result.error = "content-addressed Cabinet IR destination has different bytes";
                return result;
            }
        }

        if (!already_present) {
            std::filesystem::path temporary;
            bool created = false;
            for (std::size_t attempt = 0U;
                 attempt < kMaximumTemporaryAttempts; ++attempt) {
                const auto candidate = temporary_sibling_path(
                    destination, static_cast<std::uint64_t>(attempt));
                bool temporary_exists = false;
                if (write_exclusive_file(candidate, source_bytes,
                                         temporary_exists, result.error)) {
                    temporary = candidate;
                    created = true;
                    break;
                }
                if (!temporary_exists) return result;
            }
            if (!created) {
                result.error = "could not reserve a unique Cabinet IR package temporary";
                return result;
            }
            if (!replace_file_atomically(temporary, destination, result.error)) {
                std::error_code ignored;
                std::filesystem::remove(temporary, ignored);
                return result;
            }
            std::string copied_bytes;
            if (!read_cabinet_wav_bytes(destination, copied_bytes,
                                        result.error) ||
                copied_bytes != source_bytes ||
                tabletfx::nam::sha256_hex(copied_bytes) !=
                    selected_entry.sha256) {
                if (result.error.empty()) {
                    result.error = "Cabinet IR package failed exact-byte verification";
                }
                return result;
            }
        }

        result.asset.id = "ir-" + selected_entry.sha256.substr(0U, 61U);
        result.asset.kind = preset::AssetKind::impulse_response;
        result.asset.relative_path = relative_path;
        result.asset.sha256 = selected_entry.sha256;
        const auto explicit_provenance = [](const std::string& value) {
            return value.empty() ? std::string("Unknown") : value;
        };
        result.asset.provenance = preset::AssetProvenance{
            explicit_provenance(source_item->provenance.origin),
            explicit_provenance(source_item->provenance.license),
            explicit_provenance(source_item->provenance.attribution)};
        result.absolute_path = std::move(destination);
        result.reused_existing = already_present;
        result.committed = true;
        result.error.clear();
        return result;
    } catch (...) {
        result.committed = false;
        result.error = "Cabinet IR asset packaging failed safely";
        return result;
    }
}

std::string_view CabinetIrRecommendation::nam_hash() const noexcept {
    return {nam_sha256.data(), nam_sha256.size()};
}

std::string_view CabinetIrRecommendation::cabinet_ir_hash() const noexcept {
    return {cabinet_ir_sha256.data(), cabinet_ir_sha256.size()};
}

std::size_t CabinetIrRecommendationStore::size() const noexcept {
    return count_;
}

bool CabinetIrRecommendationStore::locked() const noexcept {
    return locked_;
}

void CabinetIrRecommendationStore::set_locked(bool value) noexcept {
    locked_ = value;
}

std::optional<std::string_view>
CabinetIrRecommendationStore::recommended_ir_sha256(
    std::string_view nam_sha256) const noexcept {
    if (!valid_sha256(nam_sha256) || count_ > recommendations_.size()) {
        return std::nullopt;
    }
    const auto found = std::find_if(
        recommendations_.begin(), recommendations_.begin() +
            static_cast<std::ptrdiff_t>(count_),
        [nam_sha256](const CabinetIrRecommendation& item) {
            return item.nam_hash() == nam_sha256;
        });
    if (found == recommendations_.begin() +
                     static_cast<std::ptrdiff_t>(count_)) {
        return std::nullopt;
    }
    return found->cabinet_ir_hash();
}

bool CabinetIrRecommendationStore::set_recommendation(
    const CabinetIrLibraryScan& fresh_snapshot,
    std::string_view nam_sha256, std::string_view cabinet_ir_sha256,
    std::string& error) {
    if (!fresh_snapshot.complete || fresh_snapshot.from_persistent_cache) {
        error = "Cabinet IR recommendation requires a complete fresh library scan";
        return false;
    }
    if (!valid_sha256(nam_sha256) || !valid_sha256(cabinet_ir_sha256)) {
        error = "Cabinet IR recommendation hashes must be lowercase SHA-256 values";
        return false;
    }
    const auto ir = std::find_if(
        fresh_snapshot.entries.begin(), fresh_snapshot.entries.end(),
        [cabinet_ir_sha256](const CabinetIrLibraryEntry& entry) {
            return entry.sha256 == cabinet_ir_sha256;
        });
    if (ir == fresh_snapshot.entries.end()) {
        error = "Cabinet IR recommendation target is absent from the fresh scan";
        return false;
    }

    if (count_ > recommendations_.size()) {
        error = "Cabinet IR recommendation store is invalid";
        return false;
    }
    const auto existing = std::find_if(
        recommendations_.begin(), recommendations_.begin() +
            static_cast<std::ptrdiff_t>(count_),
        [nam_sha256](const CabinetIrRecommendation& item) {
            return item.nam_hash() == nam_sha256;
        });
    if (existing == recommendations_.begin() +
                        static_cast<std::ptrdiff_t>(count_)) {
        if (count_ == recommendations_.size()) {
            error = "Cabinet IR recommendation store is full";
            return false;
        }
        recommendations_[count_].nam_sha256.fill('\0');
        recommendations_[count_].cabinet_ir_sha256.fill('\0');
        std::copy(nam_sha256.begin(), nam_sha256.end(),
                  recommendations_[count_].nam_sha256.begin());
        std::copy(cabinet_ir_sha256.begin(), cabinet_ir_sha256.end(),
                  recommendations_[count_].cabinet_ir_sha256.begin());
        ++count_;
    } else {
        existing->cabinet_ir_sha256.fill('\0');
        std::copy(cabinet_ir_sha256.begin(), cabinet_ir_sha256.end(),
                  existing->cabinet_ir_sha256.begin());
    }
    error.clear();
    return true;
}

bool CabinetIrRecommendationStore::erase_recommendation(
    std::string_view nam_sha256) noexcept {
    if (!valid_sha256(nam_sha256) || count_ > recommendations_.size()) {
        return false;
    }
    const auto end = recommendations_.begin() +
                     static_cast<std::ptrdiff_t>(count_);
    const auto found = std::find_if(
        recommendations_.begin(), end,
        [nam_sha256](const CabinetIrRecommendation& item) {
            return item.nam_hash() == nam_sha256;
        });
    if (found == end) return false;
    std::move(found + 1, end, found);
    --count_;
    recommendations_[count_] = {};
    return true;
}

const CabinetIrLibraryEntry* find_cabinet_ir_recommendation(
    const CabinetIrRecommendationStore& store,
    const CabinetIrLibraryScan& fresh_snapshot,
    std::string_view nam_sha256) noexcept {
    if (!fresh_snapshot.complete || fresh_snapshot.from_persistent_cache) {
        return nullptr;
    }
    const auto cabinet_hash = store.recommended_ir_sha256(nam_sha256);
    if (!cabinet_hash) return nullptr;
    const auto entry = std::find_if(
        fresh_snapshot.entries.begin(), fresh_snapshot.entries.end(),
        [cabinet_hash](const CabinetIrLibraryEntry& item) {
            return item.sha256 == *cabinet_hash;
        });
    return entry == fresh_snapshot.entries.end() ? nullptr : &*entry;
}

const CabinetIrLibraryEntry* resolve_automatic_cabinet_ir_recommendation(
    const CabinetIrRecommendationStore& store,
    const CabinetIrLibraryScan& fresh_snapshot,
    std::string_view nam_sha256) noexcept {
    return store.locked()
        ? nullptr
        : find_cabinet_ir_recommendation(store, fresh_snapshot, nam_sha256);
}

bool serialize_cabinet_ir_recommendations(
    const CabinetIrRecommendationStore& store, std::string& json_text,
    std::string& error) {
    if (store.count_ > store.recommendations_.size()) {
        return fail(error, "Cabinet IR recommendation store exceeds its capacity");
    }
    try {
        Json document = Json::object();
        document["format"] = kRecommendationFormat;
        document["version"] = kRecommendationVersion;
        document["locked"] = store.locked_;
        document["recommendations"] = Json::array();
        for (std::size_t index = 0U; index < store.count_; ++index) {
            const auto& item = store.recommendations_[index];
            if (!valid_sha256(item.nam_hash()) ||
                !valid_sha256(item.cabinet_ir_hash())) {
                return fail(error, "Cabinet IR recommendation contains an invalid hash");
            }
            for (std::size_t prior = 0U; prior < index; ++prior) {
                if (store.recommendations_[prior].nam_hash() == item.nam_hash()) {
                    return fail(error, "Cabinet IR recommendation duplicates a NAM hash");
                }
            }
            document["recommendations"].push_back(Json{
                {"nam_sha256", item.nam_hash()},
                {"cabinet_ir_sha256", item.cabinet_ir_hash()}});
        }
        std::string encoded = document.dump(2) + "\n";
        if (encoded.size() > kMaximumCabinetIrRecommendationDocumentBytes) {
            return fail(error, "Cabinet IR recommendation document exceeds 16 KiB");
        }
        json_text = std::move(encoded);
        error.clear();
        return true;
    } catch (...) {
        return fail(error, "Cabinet IR recommendation serialization failed safely");
    }
}

bool parse_cabinet_ir_recommendations(
    std::string_view json_text, CabinetIrRecommendationStore& store,
    std::string& error) {
    if (json_text.empty() ||
        json_text.size() > kMaximumCabinetIrRecommendationDocumentBytes) {
        return fail(error, "Cabinet IR recommendation document is empty or exceeds 16 KiB");
    }
    try {
        std::vector<std::unordered_set<std::string>> keys_by_depth;
        const auto callback = [&keys_by_depth](
            int depth, Json::parse_event_t event, Json& parsed) {
            if (depth < 0 ||
                static_cast<std::size_t>(depth) > kMaximumRecommendationDepth) {
                throw std::invalid_argument(
                    "Cabinet IR recommendation JSON exceeds its nesting limit");
            }
            const auto depth_index = static_cast<std::size_t>(depth);
            if (event == Json::parse_event_t::object_start) {
                if (keys_by_depth.size() <= depth_index) {
                    keys_by_depth.resize(depth_index + 1U);
                }
                keys_by_depth[depth_index].clear();
            } else if (event == Json::parse_event_t::key) {
                if (depth_index == 0U || !parsed.is_string()) {
                    throw std::invalid_argument(
                        "Cabinet IR recommendation JSON key is invalid");
                }
                const auto object_depth = depth_index - 1U;
                if (keys_by_depth.size() <= object_depth ||
                    !keys_by_depth[object_depth].insert(
                        parsed.get<std::string>()).second) {
                    throw std::invalid_argument(
                        "Cabinet IR recommendation JSON has a duplicate key");
                }
            } else if (event == Json::parse_event_t::object_end &&
                       keys_by_depth.size() > depth_index) {
                keys_by_depth[depth_index].clear();
            }
            return true;
        };
        const Json document = Json::parse(
            json_text.begin(), json_text.end(), callback, true, false);
        const auto only_keys = [](const Json& object,
                                  std::initializer_list<std::string_view> expected) {
            if (!object.is_object() || object.size() != expected.size()) {
                return false;
            }
            for (const auto& item : object.items()) {
                if (std::find(expected.begin(), expected.end(), item.key()) ==
                    expected.end()) {
                    return false;
                }
            }
            return true;
        };
        if (!only_keys(document, {"format", "version", "locked", "recommendations"}) ||
            !document.at("format").is_string() ||
            document.at("format").get<std::string>() != kRecommendationFormat ||
            !document.at("version").is_number_integer() ||
            document.at("version").get<std::uint64_t>() !=
                kRecommendationVersion ||
            !document.at("locked").is_boolean() ||
            !document.at("recommendations").is_array() ||
            document.at("recommendations").size() >
                kMaximumCabinetIrRecommendations) {
            return fail(error, "Cabinet IR recommendation document has an unsupported shape");
        }

        CabinetIrRecommendationStore parsed;
        parsed.locked_ = document.at("locked").get<bool>();
        for (const auto& item : document.at("recommendations")) {
            if (!only_keys(item, {"nam_sha256", "cabinet_ir_sha256"}) ||
                !item.at("nam_sha256").is_string() ||
                !item.at("cabinet_ir_sha256").is_string()) {
                return fail(error, "Cabinet IR recommendation entry has an unsupported shape");
            }
            const auto nam_hash = item.at("nam_sha256").get<std::string>();
            const auto ir_hash = item.at("cabinet_ir_sha256").get<std::string>();
            if (!valid_sha256(nam_hash) || !valid_sha256(ir_hash)) {
                return fail(error, "Cabinet IR recommendation contains an invalid hash");
            }
            for (std::size_t index = 0U; index < parsed.count_; ++index) {
                if (parsed.recommendations_[index].nam_hash() == nam_hash) {
                    return fail(error, "Cabinet IR recommendation duplicates a NAM hash");
                }
            }
            auto& recommendation = parsed.recommendations_[parsed.count_++];
            std::copy(nam_hash.begin(), nam_hash.end(),
                      recommendation.nam_sha256.begin());
            std::copy(ir_hash.begin(), ir_hash.end(),
                      recommendation.cabinet_ir_sha256.begin());
        }
        store = std::move(parsed);
        error.clear();
        return true;
    } catch (...) {
        return fail(error, "Cabinet IR recommendation document could not be parsed safely");
    }
}

bool save_cabinet_ir_recommendations(
    const std::filesystem::path& path,
    const CabinetIrRecommendationStore& store, std::string& error) {
    std::string serialized;
    if (!serialize_cabinet_ir_recommendations(store, serialized, error)) {
        return false;
    }
    std::filesystem::path normalized;
    if (!valid_destination(path, normalized, error)) return false;

    std::filesystem::path temporary;
    bool created = false;
    for (std::size_t attempt = 0U; attempt < kMaximumTemporaryAttempts; ++attempt) {
        const auto candidate = temporary_sibling_path(
            normalized, static_cast<std::uint64_t>(attempt));
        bool already_exists = false;
        if (write_exclusive_file(candidate, serialized, already_exists, error)) {
            temporary = candidate;
            created = true;
            break;
        }
        if (!already_exists) return false;
    }
    if (!created) {
        return fail(error, "could not reserve a unique Cabinet IR preference temporary");
    }
    if (!replace_file_atomically(temporary, normalized, error)) {
        std::error_code ignored;
        std::filesystem::remove(temporary, ignored);
        return false;
    }
    error.clear();
    return true;
}

bool load_cabinet_ir_recommendations(
    const std::filesystem::path& path,
    CabinetIrRecommendationStore& store, std::string& error) {
    std::string bytes;
    if (!read_index_bytes(path, bytes, error,
                          kMaximumCabinetIrRecommendationDocumentBytes)) {
        error = "Cabinet IR recommendation file could not be read: " + error;
        return false;
    }
    return parse_cabinet_ir_recommendations(bytes, store, error);
}

} // namespace tabletfx::audio
