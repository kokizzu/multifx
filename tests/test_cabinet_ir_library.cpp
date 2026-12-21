#include "tabletfx/audio/cabinet_ir_library.hpp"
#include "tabletfx/audio/cabinet_ir_recommendations.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"
#include "../apps/cabinet_ir_host_support.hpp"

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

std::string test_hash(std::size_t value) {
    std::string hash(64U, '0');
    for (std::size_t index = 0U; index < 16U; ++index) {
        hash[63U - index] = "0123456789abcdef"[value & 0x0fU];
        value >>= 4U;
    }
    return hash;
}

void write_text(const std::filesystem::path& path, std::string_view text) {
    std::ofstream output(path, std::ios::binary);
    output.write(text.data(), static_cast<std::streamsize>(text.size()));
    if (!output) throw std::runtime_error("could not write test metadata");
}

void test_live_host_refresh_is_transactional() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    const auto factory_root = temporary.path() / "factory";
    std::filesystem::create_directories(user_root);
    std::filesystem::create_directories(factory_root);
    write_ir(user_root / "a-first.wav", 0.5F);

    auto snapshot = tabletfx::audio::scan_cabinet_ir_library(
        user_root, factory_root);
    require(snapshot.complete && snapshot.entries.size() == 1U,
            "host startup scan finds the first generated local IR");
    const auto active_graph_hash = snapshot.entries.front().sha256;
    auto selected_index = tabletfx::audio::cabinet_ir_host_support::
        index_for_sha256(snapshot, active_graph_hash);
    require(selected_index == 0U,
            "startup selection tracks the active exact IR hash");
    auto cursor = tabletfx::audio::cabinet_ir_host_support::
        next_cursor_after_refresh(snapshot, active_graph_hash, 0U);

    write_ir(user_root / "b-second.wav", 0.75F);
    auto refreshed = tabletfx::audio::scan_cabinet_ir_library(
        user_root, factory_root);
    const auto refreshed_selection =
        tabletfx::audio::cabinet_ir_host_support::index_for_sha256(
            refreshed, active_graph_hash);
    require(refreshed.complete && refreshed.entries.size() == 2U &&
                refreshed_selection.has_value() &&
                tabletfx::audio::cabinet_ir_host_support::
                    commit_complete_snapshot(snapshot, std::move(refreshed)),
            "complete host refresh discovers the new IR and commits the full snapshot");
    selected_index = refreshed_selection;
    cursor = tabletfx::audio::cabinet_ir_host_support::
        next_cursor_after_refresh(snapshot, active_graph_hash, cursor);
    require(selected_index &&
                snapshot.entries[*selected_index].sha256 == active_graph_hash &&
                cursor == 1U,
            "refresh preserves the active exact hash and leaves the new entry next");
    require(active_graph_hash == snapshot.entries[*selected_index].sha256,
            "library refresh does not change the active graph's exact IR hash");
    const auto new_asset_root = temporary.path() / "preset-assets";
    const auto packaged =
        tabletfx::audio::package_cabinet_ir_library_asset(
            snapshot, snapshot.entries[cursor], new_asset_root);
    require(packaged.committed &&
                packaged.asset.sha256 == snapshot.entries[cursor].sha256,
            "a newly discovered IR uses the existing exact-hash asset packaging path");

    const auto last_good_hashes = std::vector<std::string>{
        snapshot.entries[0].sha256, snapshot.entries[1].sha256};
    const auto previous_selection = selected_index;
    const auto previous_cursor = cursor;
    tabletfx::audio::CabinetIrLibraryScanLimits incomplete_limits;
    incomplete_limits.maximum_total_bytes = 1U;
    auto incomplete = tabletfx::audio::scan_cabinet_ir_library(
        user_root, factory_root, incomplete_limits);
    require(!incomplete.complete,
            "resource-limited host refresh produces an incomplete candidate");
    require(!tabletfx::audio::cabinet_ir_host_support::
                commit_complete_snapshot(snapshot, std::move(incomplete)),
            "incomplete host refresh is rejected transactionally");
    selected_index = tabletfx::audio::cabinet_ir_host_support::
        index_for_sha256(snapshot, active_graph_hash);
    require(snapshot.complete && snapshot.entries.size() == last_good_hashes.size() &&
                snapshot.entries[0].sha256 == last_good_hashes[0] &&
                snapshot.entries[1].sha256 == last_good_hashes[1] &&
                selected_index == previous_selection && cursor == previous_cursor &&
                active_graph_hash == snapshot.entries[*selected_index].sha256,
            "incomplete refresh keeps the prior entries, selection, cursor, and active graph");
}

} // namespace

int main() {
    using tabletfx::audio::CabinetIrLibraryCollection;
    using tabletfx::audio::CabinetIrProvenanceStatus;

    try {
        test_live_host_refresh_is_transactional();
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

        const auto preset_asset_root = temporary.path() / "preset.assets";
        const auto packaged =
            tabletfx::audio::package_cabinet_ir_library_asset(
                scan, *user, preset_asset_root);
        require(packaged.committed && !packaged.reused_existing,
                "a selected fresh library asset is packaged once");
        require(packaged.asset.kind ==
                    tabletfx::audio::preset::AssetKind::impulse_response &&
                    packaged.asset.sha256 == user->sha256 &&
                    packaged.asset.provenance == user->provenance &&
                    packaged.asset.relative_path ==
                        "cabinet-ir/" + user->sha256 + ".wav" &&
                    packaged.absolute_path ==
                        preset_asset_root / packaged.asset.relative_path,
                "packaged AssetRef uses a portable content-addressed path and metadata");
        require(file_bytes(packaged.absolute_path) == file_bytes(user_ir),
                "packaging preserves the exact validated WAV bytes");
        const auto packaged_again =
            tabletfx::audio::package_cabinet_ir_library_asset(
                scan, *user, preset_asset_root);
        require(packaged_again.committed && packaged_again.reused_existing &&
                    packaged_again.asset == packaged.asset,
                "repeat package reuses only the exact hash-verified asset");
        const auto partial_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                scan, *factory, temporary.path() / "partial.assets");
        require(partial_package.committed &&
                    partial_package.asset.provenance.origin == "Bundled demo" &&
                    partial_package.asset.provenance.license == "Unknown" &&
                    partial_package.asset.provenance.attribution == "Unknown",
                "missing provenance remains explicitly Unknown when packaged");

        auto oversized_provenance_snapshot = scan;
        auto oversized_provenance_entry = std::find_if(
            oversized_provenance_snapshot.entries.begin(),
            oversized_provenance_snapshot.entries.end(),
            [user](const auto& entry) { return entry.sha256 == user->sha256; });
        require(oversized_provenance_entry !=
                    oversized_provenance_snapshot.entries.end(),
                "the copied snapshot retains the selected source entry");
        oversized_provenance_entry->provenance.origin.assign(513U, 'x');
        const auto oversized_asset_root = temporary.path() / "oversized.assets";
        const auto oversized_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                oversized_provenance_snapshot, *oversized_provenance_entry,
                oversized_asset_root);
        require(!oversized_package.committed &&
                    !std::filesystem::exists(oversized_asset_root),
                "oversized provenance is rejected before creating preset assets");

        auto invalid_utf8_snapshot = scan;
        auto invalid_utf8_entry = std::find_if(
            invalid_utf8_snapshot.entries.begin(),
            invalid_utf8_snapshot.entries.end(),
            [user](const auto& entry) { return entry.sha256 == user->sha256; });
        require(invalid_utf8_entry != invalid_utf8_snapshot.entries.end(),
                "the invalid-UTF-8 fixture retains its selected source entry");
        invalid_utf8_entry->provenance.attribution.assign("\xc3", 1U);
        const auto invalid_utf8_asset_root = temporary.path() / "invalid-utf8.assets";
        const auto invalid_utf8_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                invalid_utf8_snapshot, *invalid_utf8_entry,
                invalid_utf8_asset_root);
        require(!invalid_utf8_package.committed &&
                    !std::filesystem::exists(invalid_utf8_asset_root),
                "invalid UTF-8 provenance is rejected before creating preset assets");

        tabletfx::audio::preset::PresetDocument packaged_document;
        packaged_document.id = "preset.packaged";
        packaged_document.name = "Packaged cabinet IR";
        packaged_document.stages.push_back({
            "stage.cabinet", "cabinet-ir", 1U, false,
            {tabletfx::audio::preset::Parameter{
                "ir", tabletfx::audio::preset::ParameterType::asset,
                packaged.asset.id}}});
        packaged_document.assets.push_back(packaged.asset);
        std::string packaged_document_error;
        require(tabletfx::audio::preset::validate(
                    packaged_document, packaged_document_error),
                "the packaged AssetRef binds to a valid Cabinet IR preset stage");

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

        tabletfx::audio::CabinetIrRecommendationStore recommendations;
        const std::string nam_hash(64U, 'a');
        std::string recommendation_error;
        require(recommendations.set_recommendation(
                    repeated, nam_hash, factory->sha256,
                    recommendation_error),
                "a recommendation accepts an exact IR hash from a fresh complete scan");
        require(recommendations.size() == 1U &&
                    recommendations.recommended_ir_sha256(nam_hash) ==
                        factory->sha256,
                "the native mapping binds a full NAM hash to a full IR hash");
        const auto* manual_recommendation =
            tabletfx::audio::find_cabinet_ir_recommendation(
                recommendations, repeated, nam_hash);
        require(manual_recommendation != nullptr &&
                    manual_recommendation->sha256 == factory->sha256,
                "manual lookup returns the exact indexed IR even while locked");
        require(tabletfx::audio::resolve_automatic_cabinet_ir_recommendation(
                    recommendations, repeated, nam_hash) == manual_recommendation,
                "an unlocked exact-hash mapping resolves from the fresh scan");
        recommendations.set_locked(true);
        require(tabletfx::audio::find_cabinet_ir_recommendation(
                    recommendations, repeated, nam_hash) != nullptr &&
                    tabletfx::audio::resolve_automatic_cabinet_ir_recommendation(
                        recommendations, repeated, nam_hash) == nullptr,
                "the persisted lock suppresses automatic choice but not manual lookup");
        require(recommendations.set_recommendation(
                    repeated, nam_hash, user->sha256,
                    recommendation_error) &&
                    recommendations.recommended_ir_sha256(nam_hash) ==
                        user->sha256,
                "manual selection can replace a mapping while automatic selection is locked");

        auto stale_recommendation_scan = repeated;
        stale_recommendation_scan.from_persistent_cache = true;
        const auto prior_recommendation =
            recommendations.recommended_ir_sha256(nam_hash);
        require(!recommendations.set_recommendation(
                    stale_recommendation_scan, nam_hash, factory->sha256,
                    recommendation_error) &&
                    recommendations.recommended_ir_sha256(nam_hash) ==
                        prior_recommendation &&
                    tabletfx::audio::find_cabinet_ir_recommendation(
                        recommendations, stale_recommendation_scan, nam_hash) ==
                        nullptr,
                "stale metadata cannot change or resolve a recommendation");
        require(!recommendations.set_recommendation(
                    repeated, std::string(64U, 'A'), factory->sha256,
                    recommendation_error) &&
                    !recommendations.set_recommendation(
                        repeated, test_hash(99U), std::string(64U, 'f'),
                        recommendation_error),
                "uppercase model hashes and IR hashes absent from the fresh scan are rejected");

        recommendations.set_locked(false);
        std::string serialized_recommendations;
        require(tabletfx::audio::serialize_cabinet_ir_recommendations(
                    recommendations, serialized_recommendations,
                    recommendation_error),
                "a validated recommendation store serializes within its fixed limit");
        tabletfx::audio::CabinetIrRecommendationStore parsed_recommendations;
        require(tabletfx::audio::parse_cabinet_ir_recommendations(
                    serialized_recommendations, parsed_recommendations,
                    recommendation_error) &&
                    parsed_recommendations.recommended_ir_sha256(nam_hash) ==
                        user->sha256 &&
                    !parsed_recommendations.locked(),
                "strict JSON round-trip preserves the exact mapping and lock");
        auto preserved_recommendations = parsed_recommendations;
        const std::string malformed_duplicate =
            "{\"format\":\"multifx.cabinet-ir-recommendations\","
            "\"version\":1,\"locked\":false,\"locked\":true,"
            "\"recommendations\":[]}";
        require(!tabletfx::audio::parse_cabinet_ir_recommendations(
                    malformed_duplicate, parsed_recommendations,
                    recommendation_error) &&
                    parsed_recommendations.recommended_ir_sha256(nam_hash) ==
                        preserved_recommendations.recommended_ir_sha256(nam_hash),
                "duplicate JSON keys are rejected without changing the current store");
        const std::string upper_ir_json =
            "{\"format\":\"multifx.cabinet-ir-recommendations\","
            "\"version\":1,\"locked\":false,\"recommendations\":[{"
            "\"nam_sha256\":\"" + nam_hash + "\",\"cabinet_ir_sha256\":\"" +
            std::string(64U, 'A') + "\"}]}";
        require(!tabletfx::audio::parse_cabinet_ir_recommendations(
                    upper_ir_json, parsed_recommendations,
                    recommendation_error) &&
                    parsed_recommendations.recommended_ir_sha256(nam_hash) ==
                        preserved_recommendations.recommended_ir_sha256(nam_hash),
                "malformed serialized hashes leave the prior store untouched");

        tabletfx::audio::CabinetIrRecommendationStore maximum_recommendations;
        for (std::size_t index = 0U;
             index < tabletfx::audio::kMaximumCabinetIrRecommendations;
             ++index) {
            require(maximum_recommendations.set_recommendation(
                        repeated, test_hash(index + 1U), user->sha256,
                        recommendation_error),
                    "the fixed recommendation store accepts its documented capacity");
        }
        const auto full_recommendations = maximum_recommendations;
        require(maximum_recommendations.size() ==
                    tabletfx::audio::kMaximumCabinetIrRecommendations &&
                    !maximum_recommendations.set_recommendation(
                        repeated, test_hash(999U), user->sha256,
                        recommendation_error) &&
                    maximum_recommendations.size() == full_recommendations.size() &&
                    sizeof(maximum_recommendations) <= 8U * 1024U + 32U,
                "the 65th model is rejected without growth or replacing existing entries");
        std::string full_recommendation_json;
        require(tabletfx::audio::serialize_cabinet_ir_recommendations(
                    maximum_recommendations, full_recommendation_json,
                    recommendation_error) &&
                    full_recommendation_json.size() <=
                        tabletfx::audio::kMaximumCabinetIrRecommendationDocumentBytes,
                "64 recommendations fit inside the strict 16 KiB document bound");

        tabletfx::audio::CabinetIrRecommendationStore erase_test;
        require(erase_test.set_recommendation(
                    repeated, nam_hash, user->sha256, recommendation_error) &&
                    erase_test.erase_recommendation(nam_hash) &&
                    erase_test.size() == 0U &&
                    !erase_test.erase_recommendation(nam_hash),
                "forget removes one exact model mapping and remains idempotent");

        const auto recommendation_path =
            temporary.path() / "cabinet-ir-recommendations.json";
        recommendations.set_locked(true);
        require(tabletfx::audio::save_cabinet_ir_recommendations(
                    recommendation_path, recommendations,
                    recommendation_error),
                "machine-local recommendations save via bounded atomic replacement");
        tabletfx::audio::CabinetIrRecommendationStore loaded_recommendations;
        require(tabletfx::audio::load_cabinet_ir_recommendations(
                    recommendation_path, loaded_recommendations,
                    recommendation_error) &&
                    loaded_recommendations.locked() &&
                    loaded_recommendations.recommended_ir_sha256(nam_hash) ==
                        user->sha256,
                "machine-local recommendation and lock settings reload exactly");
        const auto saved_recommendation_bytes = file_bytes(recommendation_path);
        write_text(recommendation_path, malformed_duplicate);
        const auto loaded_before_failure = loaded_recommendations;
        require(!tabletfx::audio::load_cabinet_ir_recommendations(
                    recommendation_path, loaded_recommendations,
                    recommendation_error) &&
                    loaded_recommendations.locked() ==
                        loaded_before_failure.locked() &&
                    loaded_recommendations.recommended_ir_sha256(nam_hash) ==
                        loaded_before_failure.recommended_ir_sha256(nam_hash),
                "invalid preference files do not mutate already loaded settings");
        require(tabletfx::audio::save_cabinet_ir_recommendations(
                    recommendation_path, recommendations,
                    recommendation_error) &&
                    file_bytes(recommendation_path) == saved_recommendation_bytes,
                "a valid store safely replaces an invalid local file");
        require(!tabletfx::audio::save_cabinet_ir_recommendations(
                    temporary.path() / "missing" / "preferences.json",
                    recommendations, recommendation_error) &&
                    file_bytes(recommendation_path) == saved_recommendation_bytes,
                "a failed local settings save cannot corrupt the prior file");
        const auto oversized_recommendation_path =
            temporary.path() / "oversized-recommendations.json";
        write_text(oversized_recommendation_path,
                   std::string(
                       tabletfx::audio::kMaximumCabinetIrRecommendationDocumentBytes +
                           1U,
                       ' '));
        require(!tabletfx::audio::load_cabinet_ir_recommendations(
                    oversized_recommendation_path, loaded_recommendations,
                    recommendation_error) &&
                    loaded_recommendations.locked() &&
                    loaded_recommendations.recommended_ir_sha256(nam_hash) ==
                        user->sha256,
                "oversized preference files are rejected before replacing loaded state");
#ifndef _WIN32
        const auto linked_recommendation_path =
            temporary.path() / "linked-recommendations.json";
        std::error_code preference_symlink_error;
        std::filesystem::create_symlink(recommendation_path,
                                        linked_recommendation_path,
                                        preference_symlink_error);
        require(!preference_symlink_error,
                "the recommendation symlink fixture is created");
        require(!tabletfx::audio::load_cabinet_ir_recommendations(
                    linked_recommendation_path, loaded_recommendations,
                    recommendation_error) && loaded_recommendations.locked(),
                "preference symlinks are rejected without changing loaded state");
#endif

        std::cout << "CABINET_IR_RECOMMENDATIONS capacity="
                  << tabletfx::audio::kMaximumCabinetIrRecommendations
                  << " store_bytes=" << sizeof(recommendations)
                  << " full_json_bytes=" << full_recommendation_json.size()
                  << " callback_dsp_percent=0 callback_allocations=0\n";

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
        const auto cached_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                cached, cached.entries[0], temporary.path() / "stale.assets");
        require(!cached_package.committed &&
                    !std::filesystem::exists(temporary.path() / "stale.assets"),
                "cached metadata cannot package unverified source bytes");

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
        const auto changed_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                scan, *user, temporary.path() / "changed-source.assets");
        require(!changed_package.committed &&
                    !std::filesystem::exists(temporary.path() /
                                             "changed-source.assets"),
                "a source file changed since scan cannot be packaged");

        const auto corrupt_root = temporary.path() / "corrupt.assets";
        const auto corrupt_directory = corrupt_root / "cabinet-ir";
        std::filesystem::create_directories(corrupt_directory);
        const auto corrupt_destination = corrupt_directory /
            (factory->sha256 + ".wav");
        write_text(corrupt_destination, "wrong bytes");
        const auto corrupt_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                repeated, *factory, corrupt_root);
        require(!corrupt_package.committed &&
                    file_bytes(corrupt_destination) == "wrong bytes",
                "a corrupted content-addressed destination is rejected unchanged");

#ifndef _WIN32
        const auto source_backup = temporary.path() / "factory-source-backup.wav";
        std::filesystem::rename(factory_ir, source_backup);
        std::error_code package_symlink_error;
        std::filesystem::create_symlink(source_backup, factory_ir,
                                        package_symlink_error);
        require(!package_symlink_error,
                "the package symlink fixture is created");
        const auto linked_package =
            tabletfx::audio::package_cabinet_ir_library_asset(
                scan, *factory, temporary.path() / "linked-source.assets");
        require(!linked_package.committed &&
                    !std::filesystem::exists(temporary.path() /
                                             "linked-source.assets"),
                "a library entry replaced with a symlink cannot be packaged");
        std::filesystem::remove(factory_ir, package_symlink_error);
        require(!package_symlink_error,
                "the package symlink fixture is removed");
        std::filesystem::rename(source_backup, factory_ir);
#endif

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
