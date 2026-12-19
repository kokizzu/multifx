#include "tabletfx/audio/cabinet_ir_library.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {

void require(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("Cabinet IR library test failed");
    }
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-cabinet-library-" + std::to_string(nonce));
        std::filesystem::create_directories(path_);
    }
    ~TemporaryDirectory() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }
    TemporaryDirectory(const TemporaryDirectory&) = delete;
    TemporaryDirectory& operator=(const TemporaryDirectory&) = delete;
    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }

private:
    std::filesystem::path path_;
};

void write_ir(const std::filesystem::path& path, float scale) {
    tabletfx::AudioBuffer audio;
    audio.sample_rate = 48000U;
    audio.channels = 1U;
    audio.interleaved.resize(256U);
    audio.interleaved[0] = scale;
    audio.interleaved[1] = -scale * 0.25F;
    tabletfx::write_wav_float32(path, audio);
}

std::string file_bytes(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("could not read test IR bytes");
    return std::string(std::istreambuf_iterator<char>(input),
                       std::istreambuf_iterator<char>());
}

void write_text(const std::filesystem::path& path, std::string_view text) {
    std::ofstream output(path, std::ios::binary);
    output.write(text.data(), static_cast<std::streamsize>(text.size()));
    if (!output) throw std::runtime_error("could not write test metadata");
}

} // namespace

int main() {
    using tabletfx::audio::CabinetIrLibraryCollection;
    using tabletfx::audio::CabinetIrProvenanceStatus;

    try {
        TemporaryDirectory temporary;
        const auto user_root = temporary.path() / "user";
        const auto factory_root = temporary.path() / "factory";
        const auto nested = user_root / "amps" / "clean";
        std::filesystem::create_directories(nested);
        std::filesystem::create_directories(factory_root);
        const auto user_ir = nested / "user.wav";
        const auto factory_ir = factory_root / "factory.WAV";
        const auto factory_unknown_ir = factory_root / "unknown.wav";
        write_ir(user_ir, 0.5F);
        write_ir(factory_ir, 0.75F);
        write_ir(factory_unknown_ir, 0.25F);
        auto user_provenance = user_ir;
        user_provenance += ".provenance";
        write_text(user_provenance,
                   "origin=Local capture\nlicense=CC BY 4.0\nattribution=Test user\n");
        auto factory_provenance = factory_ir;
        factory_provenance += ".provenance";
        write_text(factory_provenance, "origin=Bundled demo\n");
        auto unknown_provenance = factory_unknown_ir;
        unknown_provenance += ".provenance";
        write_text(unknown_provenance,
                   "origin=first\norigin=duplicate\nlicense=CC0\nattribution=Test\n");
        write_text(nested / "broken.wav", "not a WAV");
        write_ir(nested / "silent.wav", 0.0F);
        write_text(nested / "ignore.txt", "not an impulse response");

        const auto scan = tabletfx::audio::scan_cabinet_ir_library(
            user_root, factory_root);
        require(scan.complete, "valid folders produce a complete snapshot");
        require(scan.entries.size() == 3U,
                "valid nested WAVs from both collections are indexed");
        require(scan.issues.size() == 3U,
                "malformed WAV, silent audio, and malformed provenance are reported");
        require(scan.entries[0].collection == CabinetIrLibraryCollection::user &&
                    scan.entries[1].collection == CabinetIrLibraryCollection::factory &&
                    scan.entries[2].collection == CabinetIrLibraryCollection::factory &&
                    scan.entries[1].absolute_path < scan.entries[2].absolute_path,
                "entries have deterministic collection and path order");
        const auto user = std::find_if(scan.entries.begin(), scan.entries.end(),
            [](const auto& entry) {
                return entry.collection == CabinetIrLibraryCollection::user;
            });
        const auto factory = std::find_if(scan.entries.begin(), scan.entries.end(),
            [](const auto& entry) {
                return entry.collection == CabinetIrLibraryCollection::factory;
            });
        require(user != scan.entries.end() && factory != scan.entries.end(),
                "collection origin is retained");
        require(user->sha256 == tabletfx::nam::sha256_hex(file_bytes(user_ir)),
                "the exact indexed WAV bytes determine SHA-256 identity");
        require(user->sample_rate == 48000U && user->channels == 1U &&
                    user->frames == 256U,
                "validated WAV metadata is recorded");
        require(!user->relative_path.empty() &&
                    user->relative_path.is_relative() &&
                    user->absolute_path ==
                        scan.user_collection_root / user->relative_path,
                "each indexed path is rooted and has a safe relative identity");
        require(user->provenance_status == CabinetIrProvenanceStatus::complete &&
                    user->provenance.origin == "Local capture" &&
                    user->provenance.license == "CC BY 4.0" &&
                    user->provenance.attribution == "Test user",
                "sidecar provenance is retained without inference");
        require(factory->provenance_status == CabinetIrProvenanceStatus::partial &&
                    factory->provenance.origin == "Bundled demo" &&
                    factory->provenance.license.empty(),
                "partial provenance remains explicitly partial");
        const auto unknown = std::find_if(scan.entries.begin(), scan.entries.end(),
            [](const auto& entry) { return entry.file_name == "unknown.wav"; });
        require(unknown != scan.entries.end() &&
                    unknown->provenance_status == CabinetIrProvenanceStatus::unknown &&
                    unknown->provenance.origin.empty() &&
                    unknown->provenance.license.empty() &&
                    unknown->provenance.attribution.empty(),
                "missing or malformed provenance remains unknown");

        const auto repeated = tabletfx::audio::scan_cabinet_ir_library(
            user_root, factory_root);
        require(repeated.complete && repeated.entries.size() == scan.entries.size(),
                "repeated refresh returns a full snapshot");
        for (std::size_t index = 0U; index < scan.entries.size(); ++index) {
            require(repeated.entries[index].absolute_path ==
                        scan.entries[index].absolute_path &&
                        repeated.entries[index].sha256 == scan.entries[index].sha256,
                    "refresh order and identities are deterministic");
        }

        const auto index_path = temporary.path() / "cabinet-ir-index.json";
        const auto first_refresh =
            tabletfx::audio::refresh_cabinet_ir_library_index(
                index_path, user_root, factory_root, {});
        require(first_refresh.committed && first_refresh.snapshot.complete &&
                    !first_refresh.snapshot.from_persistent_cache &&
                    first_refresh.snapshot.entries.size() == scan.entries.size(),
                "a complete scan is atomically committed as the first index");
        tabletfx::audio::CabinetIrLibraryScan cached;
        std::string index_error;
        require(tabletfx::audio::load_cabinet_ir_library_index(
                    index_path, cached, index_error) &&
                    cached.complete && cached.from_persistent_cache &&
                    cached.entries.size() == scan.entries.size(),
                "the persisted metadata cache reloads as explicitly stale");
        require(cached.entries[0].sha256 == scan.entries[0].sha256 &&
                    cached.entries[0].relative_path == scan.entries[0].relative_path,
                "the persistent index preserves asset identity and rooted paths");

        auto asynchronous =
            tabletfx::audio::refresh_cabinet_ir_library_index_async(
                index_path, user_root, factory_root, cached);
        const auto async_refresh = asynchronous.get();
        require(async_refresh.committed &&
                    !async_refresh.snapshot.from_persistent_cache,
                "worker refresh returns a verified snapshot before replacement");

        write_ir(user_ir, 0.6F);
        const auto changed_refresh =
            tabletfx::audio::refresh_cabinet_ir_library_index(
                index_path, user_root, factory_root, async_refresh.snapshot);
        const auto changed_user = std::find_if(
            changed_refresh.snapshot.entries.begin(),
            changed_refresh.snapshot.entries.end(),
            [](const auto& entry) {
                return entry.collection == CabinetIrLibraryCollection::user;
            });
        require(changed_refresh.committed &&
                    changed_user != changed_refresh.snapshot.entries.end() &&
                    changed_user->sha256 != user->sha256,
                "refresh detects changed bytes and updates their exact hash");

        const auto last_good_bytes = file_bytes(index_path);

        tabletfx::audio::CabinetIrLibraryScanLimits tight_limits;
        tight_limits.maximum_total_bytes = 1U;
        const auto limited = tabletfx::audio::scan_cabinet_ir_library(
            user_root, factory_root, tight_limits);
        require(!limited.complete && limited.entries.empty(),
                "resource-limit failure cannot replace a previous snapshot");

        auto shallow_limits = tabletfx::audio::CabinetIrLibraryScanLimits{};
        shallow_limits.maximum_depth = 0U;
        const auto too_deep = tabletfx::audio::scan_cabinet_ir_library(
            user_root, factory_root, shallow_limits);
        require(!too_deep.complete && too_deep.entries.empty(),
                "depth-limit failure cannot return a misleading partial snapshot");

        auto entry_limits = tabletfx::audio::CabinetIrLibraryScanLimits{};
        entry_limits.maximum_directory_entries = 1U;
        const auto too_many_entries = tabletfx::audio::scan_cabinet_ir_library(
            user_root, factory_root, entry_limits);
        require(!too_many_entries.complete && too_many_entries.entries.empty(),
                "directory-entry limit bounds refresh work transactionally");

        const auto empty = tabletfx::audio::scan_cabinet_ir_library(
            temporary.path() / "missing-user",
            temporary.path() / "missing-factory");
        require(empty.complete && empty.entries.empty(),
                "not-yet-created library folders are a valid empty snapshot");

        const auto overlapping = tabletfx::audio::scan_cabinet_ir_library(
            user_root, nested);
        require(!overlapping.complete && overlapping.entries.empty(),
                "overlapping user/factory roots are rejected transactionally");

        const auto outside_ir = temporary.path() / "outside.wav";
        write_ir(outside_ir, 0.4F);
        const auto linked_ir = user_root / "linked.wav";
        std::error_code symlink_error;
        std::filesystem::create_symlink(outside_ir, linked_ir,
                                        symlink_error);
#ifndef _WIN32
        require(!symlink_error, "the symlink security fixture is created");
#endif
        if (!symlink_error) {
            const auto linked =
                tabletfx::audio::refresh_cabinet_ir_library_index(
                    index_path, user_root, factory_root,
                    changed_refresh.snapshot);
            require(!linked.committed &&
                        linked.snapshot.entries.size() ==
                            changed_refresh.snapshot.entries.size() &&
                        file_bytes(index_path) == last_good_bytes,
                    "failed refresh preserves last good memory and disk snapshots");
            std::filesystem::remove(linked_ir, symlink_error);
            require(!symlink_error, "the symlink fixture is removed before root testing");
        }

        const auto linked_root = temporary.path() / "linked-root";
        symlink_error.clear();
        std::filesystem::create_directory_symlink(factory_root, linked_root,
                                                  symlink_error);
#ifndef _WIN32
        require(!symlink_error, "the root symlink security fixture is created");
#endif
        if (!symlink_error) {
            const auto root_link =
                tabletfx::audio::refresh_cabinet_ir_library_index(
                    index_path, user_root, linked_root,
                    changed_refresh.snapshot);
            require(!root_link.committed &&
                        file_bytes(index_path) == last_good_bytes,
                    "failed root validation preserves the last index file");
        }

        const auto failed_write =
            tabletfx::audio::refresh_cabinet_ir_library_index(
                temporary.path() / "missing-parent" / "index.json",
                user_root, factory_root, changed_refresh.snapshot);
        require(!failed_write.committed &&
                    failed_write.snapshot.entries.size() ==
                        changed_refresh.snapshot.entries.size() &&
                    file_bytes(index_path) == last_good_bytes,
                "failed index writes retain the caller's snapshot and index file");

        const auto saved_snapshot = changed_refresh.snapshot;
        auto unsafe_index = last_good_bytes;
        const std::string safe_path =
            "\"relative_path\": \"amps/clean/user.wav\"";
        const auto safe_path_position = unsafe_index.find(safe_path);
        require(safe_path_position != std::string::npos,
                "the cache contains the expected rooted relative identity");
        unsafe_index.replace(safe_path_position, safe_path.size(),
            "\"relative_path\": \"../outside.wav\"");
        write_text(index_path, unsafe_index);
        auto preserved_output = saved_snapshot;
        index_error.clear();
        require(!tabletfx::audio::load_cabinet_ir_library_index(
                    index_path, preserved_output, index_error) &&
                    preserved_output.entries.size() == saved_snapshot.entries.size() &&
                    preserved_output.entries[0].sha256 ==
                        saved_snapshot.entries[0].sha256,
                "a traversal path in the metadata cache is rejected transactionally");

        write_text(index_path, "{\"broken\":true}");
        preserved_output = saved_snapshot;
        index_error.clear();
        require(!tabletfx::audio::load_cabinet_ir_library_index(
                    index_path, preserved_output, index_error) &&
                    preserved_output.entries.size() == saved_snapshot.entries.size() &&
                    preserved_output.entries[0].sha256 ==
                        saved_snapshot.entries[0].sha256,
                "invalid cache data is rejected without mutating the prior snapshot");

        std::cout << "Cabinet IR native library tests passed\n";
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << exception.what() << '\n';
        return 1;
    }
}
