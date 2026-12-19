#include "tabletfx/audio/cabinet_ir_library.hpp"

#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <limits>
#include <span>
#include <string_view>
#include <system_error>
#include <utility>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace tabletfx::audio {
namespace {

constexpr std::uint64_t kMaximumCabinetIrFileBytes =
    static_cast<std::uint64_t>(tabletfx::kMaximumCabinetIrWavBytes);
constexpr std::size_t kMaximumProvenanceBytes = 4096U;
constexpr std::size_t kMaximumProvenanceFieldBytes = 512U;

struct ScanContext {
    CabinetIrLibraryScan result;
    CabinetIrLibraryScanLimits limits;
    std::size_t directory_entry_count = 0U;
    std::size_t wav_file_count = 0U;
    std::uint64_t bytes_scanned = 0U;
    bool failed = false;
};

void add_issue(ScanContext& context, const std::filesystem::path& path,
               std::string message) {
    context.result.issues.push_back({path, std::move(message)});
}

void fail_scan(ScanContext& context, const std::filesystem::path& path,
               std::string message) {
    add_issue(context, path, std::move(message));
    context.failed = true;
}

bool exists_without_error(const std::filesystem::path& path,
                          std::filesystem::file_status& status,
                          std::error_code& error) {
    status = std::filesystem::symlink_status(path, error);
    if (error == std::errc::no_such_file_or_directory) {
        error.clear();
        return false;
    }
    if (error) return false;
    return std::filesystem::exists(status);
}

bool is_reparse_or_symlink(const std::filesystem::path& path,
                           const std::filesystem::file_status& status,
                           std::error_code& error) {
    if (std::filesystem::is_symlink(status)) return true;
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

bool path_is_within(const std::filesystem::path& root,
                    const std::filesystem::path& candidate) {
    const auto relative = candidate.lexically_relative(root);
    if (relative.empty()) return candidate == root;
    if (relative.is_absolute()) return false;
    const auto first = relative.begin();
    return first != relative.end() && *first != "..";
}

std::string path_to_utf8(const std::filesystem::path& path) {
    const auto encoded = path.generic_u8string();
    return {reinterpret_cast<const char*>(encoded.data()), encoded.size()};
}

bool read_bounded_file(const std::filesystem::path& path,
                       std::uint64_t maximum_bytes,
                       std::string& bytes, std::string& error) {
    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error || !std::filesystem::is_regular_file(status) ||
        is_reparse_or_symlink(path, status, filesystem_error) ||
        filesystem_error) {
        error = "file is not a regular non-link file";
        return false;
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error) {
        error = "file size could not be read";
        return false;
    }
    if (size == 0U || size > maximum_bytes ||
        size > static_cast<std::uint64_t>(
                   std::numeric_limits<std::size_t>::max()) ||
        size > static_cast<std::uint64_t>(
                   std::numeric_limits<std::streamsize>::max())) {
        error = "file is empty or exceeds its byte limit";
        return false;
    }

    std::ifstream input(path, std::ios::binary);
    if (!input) {
        error = "file could not be opened";
        return false;
    }
    bytes.assign(static_cast<std::size_t>(size), '\0');
    input.read(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    if (input.gcount() != static_cast<std::streamsize>(bytes.size())) {
        bytes.clear();
        error = "file changed or ended while being read";
        return false;
    }
    if (input.peek() != std::char_traits<char>::eof() || input.bad()) {
        bytes.clear();
        error = "file grew or failed while being read";
        return false;
    }
    return true;
}

bool valid_utf8_text(std::string_view text) noexcept {
    std::size_t offset = 0U;
    while (offset < text.size()) {
        const auto first = static_cast<unsigned char>(text[offset]);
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
        if (continuation_count > text.size() - offset - 1U) return false;
        const auto second = static_cast<unsigned char>(text[offset + 1U]);
        if (second < second_min || second > second_max) return false;
        for (std::size_t index = 2U; index <= continuation_count; ++index) {
            const auto continuation =
                static_cast<unsigned char>(text[offset + index]);
            if (continuation < 0x80U || continuation > 0xbfU) return false;
        }
        offset += continuation_count + 1U;
    }
    return true;
}

bool safe_metadata_field(std::string_view value) noexcept {
    return value.size() <= kMaximumProvenanceFieldBytes &&
           valid_utf8_text(value);
}

void read_provenance(const std::filesystem::path& wav_path,
                     const std::filesystem::path& canonical_root,
                     preset::AssetProvenance& provenance,
                     CabinetIrProvenanceStatus& status,
                     std::vector<CabinetIrLibraryIssue>& issues) {
    std::filesystem::path sidecar(wav_path);
    sidecar += ".provenance";
    std::error_code filesystem_error;
    std::filesystem::file_status sidecar_status;
    if (!exists_without_error(sidecar, sidecar_status, filesystem_error)) {
        if (filesystem_error) {
            issues.push_back({sidecar, "provenance sidecar status could not be read"});
        }
        return;
    }
    if (is_reparse_or_symlink(sidecar, sidecar_status, filesystem_error) ||
        filesystem_error || !std::filesystem::is_regular_file(sidecar_status)) {
        issues.push_back({sidecar, "provenance sidecar is not a regular non-link file"});
        return;
    }
    const auto canonical_sidecar = std::filesystem::canonical(sidecar,
                                                               filesystem_error);
    if (filesystem_error || !path_is_within(canonical_root, canonical_sidecar)) {
        issues.push_back({sidecar, "provenance sidecar resolves outside its library root"});
        return;
    }
    std::string bytes;
    std::string error;
    if (!read_bounded_file(canonical_sidecar, kMaximumProvenanceBytes,
                           bytes, error)) {
        issues.push_back({sidecar, "provenance sidecar " + error});
        return;
    }

    std::array<bool, 3U> seen{};
    preset::AssetProvenance parsed;
    std::size_t line_start = 0U;
    while (line_start < bytes.size()) {
        const auto newline = bytes.find('\n', line_start);
        const auto line_end = newline == std::string::npos ? bytes.size() : newline;
        std::string_view line(bytes.data() + line_start, line_end - line_start);
        if (!line.empty() && line.back() == '\r') line.remove_suffix(1U);
        if (!line.empty()) {
            const auto equals = line.find('=');
            if (equals == std::string_view::npos) {
                issues.push_back({sidecar, "provenance line has no key=value separator"});
                return;
            }
            const auto key = line.substr(0U, equals);
            const auto value = line.substr(equals + 1U);
            std::size_t field_index = 0U;
            std::string* field = nullptr;
            if (key == "origin") {
                field_index = 0U;
                field = &parsed.origin;
            } else if (key == "license") {
                field_index = 1U;
                field = &parsed.license;
            } else if (key == "attribution") {
                field_index = 2U;
                field = &parsed.attribution;
            } else {
                issues.push_back({sidecar, "provenance key is not recognized"});
                return;
            }
            if (seen[field_index] || !safe_metadata_field(value)) {
                issues.push_back({sidecar, "provenance field is duplicated or invalid"});
                return;
            }
            seen[field_index] = true;
            field->assign(value);
        }
        if (newline == std::string::npos) break;
        line_start = newline + 1U;
    }

    const std::size_t populated =
        static_cast<std::size_t>(!parsed.origin.empty()) +
        static_cast<std::size_t>(!parsed.license.empty()) +
        static_cast<std::size_t>(!parsed.attribution.empty());
    status = populated == 0U ? CabinetIrProvenanceStatus::unknown
        : populated == 3U ? CabinetIrProvenanceStatus::complete
                          : CabinetIrProvenanceStatus::partial;
    provenance = std::move(parsed);
}

bool has_wav_extension(const std::filesystem::path& path) {
    std::string extension = path.extension().string();
    std::transform(extension.begin(), extension.end(), extension.begin(),
        [](unsigned char character) {
            return static_cast<char>(std::tolower(character));
        });
    return extension == ".wav";
}

void scan_root(const std::filesystem::path& requested_root,
               CabinetIrLibraryCollection collection,
               const std::filesystem::path& canonical_root,
               ScanContext& context) {
    if (requested_root.empty() || canonical_root.empty() || context.failed) return;

    std::error_code error;
    std::filesystem::recursive_directory_iterator iterator(
        canonical_root, std::filesystem::directory_options::none, error);
    const std::filesystem::recursive_directory_iterator end;
    if (error) {
        fail_scan(context, requested_root, "library folder could not be listed");
        return;
    }

    while (iterator != end && !context.failed) {
        const auto entry_path = iterator->path();
        ++context.directory_entry_count;
        if (context.directory_entry_count >
            context.limits.maximum_directory_entries) {
            fail_scan(context, entry_path,
                      "library directory-entry limit exceeded");
            break;
        }
        const auto status = iterator->symlink_status(error);
        if (error) {
            fail_scan(context, entry_path, "entry status could not be read");
            break;
        }
        if (is_reparse_or_symlink(entry_path, status, error)) {
            fail_scan(context, entry_path,
                      "library scan refuses symlink and reparse-point entries");
            iterator.disable_recursion_pending();
        } else if (error) {
            fail_scan(context, entry_path, "entry attributes could not be read");
        } else if (std::filesystem::is_directory(status)) {
            const auto depth = static_cast<std::size_t>(iterator.depth());
            if (depth >= context.limits.maximum_depth) {
                fail_scan(context, entry_path, "library folder depth limit exceeded");
                iterator.disable_recursion_pending();
            }
        } else if (std::filesystem::is_regular_file(status) &&
                   has_wav_extension(entry_path)) {
            ++context.wav_file_count;
            if (context.wav_file_count > context.limits.maximum_wav_files) {
                fail_scan(context, entry_path, "WAV file-count limit exceeded");
                break;
            }

            std::error_code canonical_error;
            const auto canonical_path = std::filesystem::canonical(
                entry_path, canonical_error);
            if (canonical_error || !path_is_within(canonical_root, canonical_path)) {
                fail_scan(context, entry_path,
                          "WAV path could not be safely resolved inside its library root");
            } else {
                std::error_code size_error;
                const auto byte_length = std::filesystem::file_size(
                    canonical_path, size_error);
                if (size_error) {
                    fail_scan(context, entry_path, "WAV size could not be read");
                } else if (byte_length == 0U ||
                           byte_length > kMaximumCabinetIrFileBytes) {
                    add_issue(context, entry_path,
                              "WAV is empty or exceeds the 16 MiB Cabinet IR limit");
                } else if (byte_length > context.limits.maximum_total_bytes -
                                           std::min(context.bytes_scanned,
                                                    context.limits.maximum_total_bytes)) {
                    fail_scan(context, entry_path,
                              "library total-byte scan limit exceeded");
                } else {
                    std::string encoded;
                    std::string read_error;
                    if (!read_bounded_file(canonical_path,
                                           kMaximumCabinetIrFileBytes,
                                           encoded, read_error)) {
                        fail_scan(context, entry_path,
                                  "WAV " + read_error);
                    } else {
                        context.bytes_scanned +=
                            static_cast<std::uint64_t>(encoded.size());
                        const auto encoded_span = std::span<const char>(
                            encoded.data(), encoded.size());
                        try {
                            const auto decoded = tabletfx::decode_cabinet_ir_wav(
                                std::as_bytes(encoded_span));
                            const bool non_silent = std::any_of(
                                decoded.interleaved.begin(),
                                decoded.interleaved.end(),
                                [](float sample) { return sample != 0.0F; });
                            if (!non_silent) {
                                add_issue(context, entry_path,
                                          "WAV contains a silent impulse response");
                            } else if (context.result.entries.size() >=
                                       context.limits.maximum_assets) {
                                fail_scan(context, entry_path,
                                          "library asset-count limit exceeded");
                            } else {
                                CabinetIrLibraryEntry item;
                                item.collection = collection;
                                item.absolute_path = canonical_path;
                                item.relative_path =
                                    canonical_path.lexically_relative(canonical_root);
                                if (item.relative_path.empty() ||
                                    item.relative_path.is_absolute() ||
                                    item.relative_path.has_root_name() ||
                                    item.relative_path.has_root_directory() ||
                                    item.relative_path.lexically_normal() !=
                                        item.relative_path) {
                                    fail_scan(context, entry_path,
                                              "WAV path has no safe library-relative identity");
                                    continue;
                                }
                                item.file_name = path_to_utf8(
                                    canonical_path.filename());
                                item.sha256 = tabletfx::nam::sha256_hex(encoded);
                                item.byte_length =
                                    static_cast<std::uint64_t>(encoded.size());
                                item.sample_rate = decoded.sample_rate;
                                item.channels = decoded.channels;
                                item.frames = decoded.frames();
                                read_provenance(
                                    canonical_path, canonical_root, item.provenance,
                                    item.provenance_status, context.result.issues);
                                context.result.entries.push_back(std::move(item));
                            }
                        } catch (const std::exception& exception) {
                            add_issue(context, entry_path,
                                      std::string("WAV failed Cabinet IR validation: ") +
                                          exception.what());
                        }
                    }
                }
            }
        }

        if (context.failed) break;
        iterator.increment(error);
        if (error) {
            fail_scan(context, canonical_root,
                      "library traversal stopped because a directory entry could not be read");
            break;
        }
    }
}

bool prepare_root(const std::filesystem::path& root,
                  std::filesystem::path& canonical_root,
                  ScanContext& context) {
    if (root.empty()) return true;
    std::error_code error;
    std::filesystem::file_status status;
    if (!exists_without_error(root, status, error)) {
        if (error) {
            fail_scan(context, root, "library folder status could not be read");
            return false;
        }
        return true;
    }
    if (is_reparse_or_symlink(root, status, error) || error) {
        fail_scan(context, root, "library root must not be a symlink or reparse point");
        return false;
    }
    if (!std::filesystem::is_directory(status)) {
        fail_scan(context, root, "library root is not a directory");
        return false;
    }
    canonical_root = std::filesystem::canonical(root, error);
    if (error) {
        fail_scan(context, root, "library root could not be resolved");
        return false;
    }
    return true;
}

} // namespace

CabinetIrLibraryScan scan_cabinet_ir_library(
    const std::filesystem::path& user_root,
    const std::filesystem::path& factory_root,
    const CabinetIrLibraryScanLimits& limits) {
    ScanContext context;
    context.limits = limits;
    if (limits.maximum_directory_entries == 0U ||
        limits.maximum_wav_files == 0U || limits.maximum_assets == 0U ||
        limits.maximum_total_bytes == 0U) {
        fail_scan(context, {}, "Cabinet IR library limits must be non-zero");
    }

    std::filesystem::path canonical_user;
    std::filesystem::path canonical_factory;
    if (!context.failed) {
        (void)prepare_root(user_root, canonical_user, context);
    }
    if (!context.failed) {
        (void)prepare_root(factory_root, canonical_factory, context);
    }
    if (!context.failed && !canonical_user.empty() &&
        !canonical_factory.empty() &&
        (path_is_within(canonical_user, canonical_factory) ||
         path_is_within(canonical_factory, canonical_user))) {
        fail_scan(context, factory_root,
                  "user and factory library roots must not overlap");
    }

    if (!context.failed) {
        context.result.user_collection_root = canonical_user;
        context.result.factory_collection_root = canonical_factory;
    }

    if (!context.failed) {
        scan_root(user_root, CabinetIrLibraryCollection::user,
                  canonical_user, context);
    }
    if (!context.failed) {
        scan_root(factory_root, CabinetIrLibraryCollection::factory,
                  canonical_factory, context);
    }

    if (context.failed) {
        context.result.entries.clear();
        context.result.complete = false;
        return std::move(context.result);
    }
    std::sort(context.result.entries.begin(), context.result.entries.end(),
        [](const CabinetIrLibraryEntry& left,
           const CabinetIrLibraryEntry& right) {
            if (left.collection != right.collection) {
                return left.collection < right.collection;
            }
            return left.absolute_path < right.absolute_path;
        });
    context.result.complete = true;
    return std::move(context.result);
}

} // namespace tabletfx::audio
