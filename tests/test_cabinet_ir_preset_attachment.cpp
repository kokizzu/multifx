#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;

void require(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("Cabinet IR preset attachment test failed");
    }
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-cabinet-attachment-" + std::to_string(nonce));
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
    audio.interleaved.assign(2048U, 0.0F);
    audio.interleaved[0U] = scale;
    audio.interleaved[71U] = -scale * 0.2F;
    tabletfx::write_wav_float32(path, audio);
}

std::string file_bytes(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("could not read Cabinet IR fixture");
    return std::string(std::istreambuf_iterator<char>(input),
                       std::istreambuf_iterator<char>());
}

PresetDocument cabinet_preset() {
    PresetDocument document;
    document.id = "preset.cabinet-attachment";
    document.name = "Cabinet attachment";
    document.revision = 7U;
    document.stages.push_back(Stage{
        "stage.cabinet", "cabinet-ir", 1U, false,
        {Parameter{"ir", ParameterType::asset, std::string("asset.old")},
         Parameter{"hpf_enabled", ParameterType::boolean, false},
         Parameter{"hpf_hz", ParameterType::number, 90.0},
         Parameter{"lpf_enabled", ParameterType::boolean, false},
         Parameter{"lpf_hz", ParameterType::number, 12000.0}}});
    document.stages.push_back(Stage{
        "stage.other", "tone-tilt", 1U, false,
        {Parameter{"gain_db", ParameterType::number, 1.5}}});
    document.assets.push_back(AssetRef{
        "asset.old", AssetKind::impulse_response, "cabinet-ir/old.wav",
        std::string(64U, '0'),
        AssetProvenance{"Old local capture", "CC0", "Test fixture"}});
    Scene scene;
    scene.id = "scene.cabinet-on";
    scene.name = "Cabinet on";
    scene.overrides.push_back(SceneOverride{
        "stage.cabinet", true,
        {Parameter{"ir", ParameterType::asset, std::string("asset.old")},
         Parameter{"hpf_hz", ParameterType::number, 160.0}}});
    document.scenes.push_back(std::move(scene));
    return document;
}

void test_attachment_updates_base_and_scene_atomically() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    std::filesystem::create_directories(user_root);
    const auto source = user_root / "clean" / "room.wav";
    std::filesystem::create_directories(source.parent_path());
    write_ir(source, 0.45F);
    const auto scan = scan_cabinet_ir_library(user_root, {});
    require(scan.complete && scan.entries.size() == 1U,
            "a fresh local library scan finds the selectable Cabinet IR");

    auto document = cabinet_preset();
    std::string validation_error;
    require(validate(document, validation_error),
            "the source preset is valid before attachment");
    const auto before = document;
    const auto asset_root = temporary.path() / "preset.assets";
    const auto attached = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), document, asset_root);
    require(attached.committed && !attached.reused_existing_asset,
            "a fresh selected entry is packaged and attached");
    require(document.assets.size() == before.assets.size() + 1U &&
                document.revision == before.revision &&
                document.stages.size() == before.stages.size() &&
                document.stages[1] == before.stages[1],
            "attachment adds only the required asset and preserves unrelated preset data");
    const auto base_ir = std::find_if(
        document.stages.front().parameters.begin(),
        document.stages.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "ir"; });
    const auto scene_ir = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "ir"; });
    const auto scene_hpf = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "hpf_hz"; });
    require(base_ir != document.stages.front().parameters.end() &&
                scene_ir != document.scenes.front().overrides.front().parameters.end() &&
                std::get<std::string>(base_ir->value) == attached.asset.id &&
                std::get<std::string>(scene_ir->value) == attached.asset.id &&
                scene_hpf != document.scenes.front().overrides.front().parameters.end() &&
                std::get<double>(scene_hpf->value) == 160.0,
            "base and scene Cabinet IR references change while other scene controls stay intact");
    require(attached.asset.kind == AssetKind::impulse_response &&
                attached.asset.sha256 == scan.entries.front().sha256 &&
                file_bytes(asset_root / attached.asset.relative_path) ==
                    file_bytes(source),
            "the attached preset reference is bound to the exact packaged WAV bytes");

    std::string serialized;
    require(serialize(document, serialized, validation_error),
            "the attached preset serializes successfully");
    PresetDocument round_trip;
    require(parse(serialized, round_trip, validation_error) &&
                round_trip == document,
            "base and scene asset references survive preset round-trip");

    const auto repeated = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), document, asset_root);
    require(repeated.committed && repeated.reused_existing_asset &&
                document.assets.size() == before.assets.size() + 1U,
            "reattaching identical content reuses the single hash-bound asset");
}

void test_stale_or_incomplete_library_leaves_document_unchanged() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    std::filesystem::create_directories(user_root);
    const auto source = user_root / "cabinet.wav";
    write_ir(source, 0.5F);
    const auto scan = scan_cabinet_ir_library(user_root, {});
    require(scan.complete && scan.entries.size() == 1U,
            "the stale-library fixture starts from a complete scan");

    auto cached = scan;
    cached.from_persistent_cache = true;
    auto document = cabinet_preset();
    const auto original = document;
    const auto cached_result = attach_cabinet_ir_library_entry(
        cached, cached.entries.front(), document, temporary.path() / "cached.assets");
    require(!cached_result.committed && document == original &&
                !std::filesystem::exists(temporary.path() / "cached.assets"),
            "a cached-only snapshot is rejected before any file or document mutation");

    write_ir(source, 0.8F);
    const auto changed_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), document, temporary.path() / "changed.assets");
    require(!changed_result.committed && document == original &&
                !std::filesystem::exists(temporary.path() / "changed.assets"),
            "changed source bytes are rejected without partial attachment or packaging");
}

void test_host_style_selection_uses_exact_collection_and_relative_path() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    std::filesystem::create_directories(user_root / "rooms");
    write_ir(user_root / "rooms" / "small.wav", 0.45F);
    write_ir(user_root / "rooms" / "wide.wav", 0.75F);
    const auto scan = scan_cabinet_ir_library(user_root, {});
    require(scan.complete && scan.entries.size() == 2U,
            "the host-selection fixture indexes both local IRs");

    const auto selected = std::find_if(
        scan.entries.begin(), scan.entries.end(), [](const auto& entry) {
            return entry.relative_path == std::filesystem::path("rooms/wide.wav");
        });
    require(selected != scan.entries.end(),
            "the selected relative path resolves within the requested collection");

    auto document = cabinet_preset();
    const auto asset_root = temporary.path() / "preset.assets";
    const auto attached = attach_cabinet_ir_library_entry(
        scan, CabinetIrLibraryCollection::user,
        std::filesystem::path("rooms/wide.wav"), document, asset_root);
    require(attached.committed && attached.asset.sha256 == selected->sha256,
            "a host can select and attach an exact collection-relative library entry");

    auto unchanged = cabinet_preset();
    const auto before = unchanged;
    const auto traversal = attach_cabinet_ir_library_entry(
        scan, CabinetIrLibraryCollection::user,
        std::filesystem::path("rooms/../rooms/wide.wav"), unchanged,
        temporary.path() / "traversal.assets");
    require(!traversal.committed && unchanged == before &&
                !std::filesystem::exists(temporary.path() / "traversal.assets"),
            "path traversal is rejected before changing the preset or creating assets");

    const auto wrong_collection = attach_cabinet_ir_library_entry(
        scan, CabinetIrLibraryCollection::factory,
        std::filesystem::path("rooms/wide.wav"), unchanged,
        temporary.path() / "wrong-collection.assets");
    require(!wrong_collection.committed && unchanged == before &&
                !std::filesystem::exists(
                    temporary.path() / "wrong-collection.assets"),
            "selection cannot silently fall back to a different collection");
}

void test_missing_ambiguous_and_malformed_stage_are_rejected() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    std::filesystem::create_directories(user_root);
    const auto source = user_root / "cabinet.wav";
    write_ir(source, 0.5F);
    const auto scan = scan_cabinet_ir_library(user_root, {});

    auto missing = cabinet_preset();
    missing.stages.erase(missing.stages.begin());
    missing.assets.clear();
    const auto missing_before = missing;
    const auto missing_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), missing, temporary.path() / "missing.assets");
    require(!missing_result.committed && missing == missing_before &&
                !std::filesystem::exists(temporary.path() / "missing.assets"),
            "a preset without a Cabinet IR slot is rejected unchanged");

    auto ambiguous = cabinet_preset();
    auto duplicate_stage = ambiguous.stages.front();
    duplicate_stage.id = "stage.cabinet.second";
    ambiguous.stages.push_back(std::move(duplicate_stage));
    const auto ambiguous_before = ambiguous;
    const auto ambiguous_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), ambiguous, temporary.path() / "ambiguous.assets");
    require(!ambiguous_result.committed && ambiguous == ambiguous_before &&
                !std::filesystem::exists(temporary.path() / "ambiguous.assets"),
            "multiple Cabinet IR slots are rejected as ambiguous");

    auto malformed = cabinet_preset();
    malformed.stages.front().parameters.front().type = ParameterType::string;
    malformed.stages.front().parameters.front().value = std::string("asset.old");
    const auto malformed_before = malformed;
    const auto malformed_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), malformed, temporary.path() / "malformed.assets");
    require(!malformed_result.committed && malformed == malformed_before &&
                !std::filesystem::exists(temporary.path() / "malformed.assets"),
            "a mistyped Cabinet IR asset parameter is rejected before packaging");

    auto collision = cabinet_preset();
    const std::string expected_id =
        "ir-" + scan.entries.front().sha256.substr(0U, 61U);
    collision.assets.push_back(AssetRef{
        expected_id, AssetKind::impulse_response, "cabinet-ir/collision.wav",
        std::string(64U, '0'), AssetProvenance{"Unknown", "Unknown", "Unknown"}});
    const auto collision_before = collision;
    const auto collision_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), collision,
        temporary.path() / "collision.assets");
    require(!collision_result.committed && collision == collision_before &&
                !std::filesystem::exists(temporary.path() / "collision.assets"),
            "a content-addressed ID collision is rejected before file or document mutation");

    auto full = cabinet_preset();
    while (full.assets.size() < kMaxAssets) {
        const auto index = full.assets.size();
        full.assets.push_back(AssetRef{
            "asset.extra-" + std::to_string(index), AssetKind::other,
            "extra/asset-" + std::to_string(index) + ".bin",
            std::string(64U, '0'),
            AssetProvenance{"Unknown", "Unknown", "Unknown"}});
    }
    const auto full_before = full;
    const auto full_result = attach_cabinet_ir_library_entry(
        scan, scan.entries.front(), full, temporary.path() / "full.assets");
    require(!full_result.committed && full == full_before &&
                !std::filesystem::exists(temporary.path() / "full.assets"),
            "asset-capacity exhaustion is rejected before file or document mutation");
}

void test_packaged_attachment_runs_through_prepared_graph() {
    TemporaryDirectory temporary;
    const auto user_root = temporary.path() / "user";
    std::filesystem::create_directories(user_root);
    const auto source = user_root / "cabinet.wav";
    write_ir(source, 0.6F);
    const auto scan = scan_cabinet_ir_library(user_root, {});
    require(scan.complete && scan.entries.size() == 1U,
            "the playback integration fixture is freshly indexed");
    auto document = cabinet_preset();
    std::string error;
    require(validate(document, error), "playback preset starts valid");

    const auto asset_root = temporary.path() / "preset.assets";
    const auto attached = attach_cabinet_ir_library_entry(
        scan, scan.entries.front().collection, scan.entries.front().relative_path,
        document, asset_root);
    require(attached.committed,
            "host-selected IR is safely attached before graph preparation");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "prepared graph configures before playback");
    const bool loaded = runtime.load_initial(document, {}, asset_root, error);
    if (!loaded) std::cerr << "load_initial error: " << error << '\n';
    require(loaded,
            "the packaged asset resolves and validates in the disabled base graph");
    const bool requested = runtime.request(
        document, "scene.cabinet-on", GraphTailPolicy::cut(), asset_root, error);
    if (!requested) std::cerr << "request error: " << error << '\n';
    require(requested,
            "the scene's updated IR reference prepares off callback");
    const auto old_graph_bytes = runtime.active_graph_memory_bytes();
    const auto pending_graph_bytes = runtime.pending_graph_memory_bytes();
    require(old_graph_bytes != 0U && pending_graph_bytes != 0U,
            "both prepared graph states are accounted during attachment handoff");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        input[frame * 2U] = 0.2F;
        input[frame * 2U + 1U] = 0.2F;
    }
    bool finite_audible = false;
    bool every_block_audible = true;
    float maximum_adjacent_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    for (std::size_t block = 0U; block < 8U; ++block) {
        require(runtime.process(input, output),
                "attached Cabinet IR graph processes during the handoff");
        bool block_audible = false;
        for (float sample : output) {
            require(std::isfinite(sample), "attached Cabinet IR output stays finite");
            finite_audible = finite_audible || std::abs(sample) > 1.0e-5F;
            block_audible = block_audible || std::abs(sample) > 1.0e-5F;
            if (have_previous) {
                maximum_adjacent_step = std::max(
                    maximum_adjacent_step, std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        every_block_audible = every_block_audible && block_audible;
    }
    require(finite_audible && every_block_audible && maximum_adjacent_step < 0.1F &&
                runtime.active_scene_id() == "scene.cabinet-on" &&
                runtime.reclaim_retired(),
            "the attached scene switches continuously and retires the old graph off callback");
    std::cout << "known prepared graph overlap: old=" << old_graph_bytes
              << " B, pending=" << pending_graph_bytes << " B, total="
              << old_graph_bytes + pending_graph_bytes << " B\n";
}

} // namespace

int main() {
    try {
        test_attachment_updates_base_and_scene_atomically();
        test_stale_or_incomplete_library_leaves_document_unchanged();
        test_host_style_selection_uses_exact_collection_and_relative_path();
        test_missing_ambiguous_and_malformed_stage_are_rejected();
        test_packaged_attachment_runs_through_prepared_graph();
        std::cout << "Cabinet IR preset attachment tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
