#include "tabletfx/nam/model_library.hpp"
#include "tabletfx/nam/model_library_preset_attachment.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <new>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

using namespace tabletfx::audio::preset;

std::atomic<bool> count_callback_allocations{false};
std::atomic<std::size_t> callback_allocation_count{0U};

void require(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("NAM model preset attachment test failed");
    }
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-nam-preset-attachment-" + std::to_string(nonce));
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

std::filesystem::path source_fixture() {
    return std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
}

PresetDocument nam_preset() {
    PresetDocument result;
    result.id = "preset.nam-library-attachment";
    result.name = "NAM library attachment";
    result.stages.push_back(Stage{
        "stage.nam", "nam-amp", 2U, true,
        {Parameter{"model", ParameterType::asset, std::string{"asset.old"}},
         Parameter{"input_compensation_db", ParameterType::number, 0.0},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0},
         Parameter{"normalization_enabled", ParameterType::boolean, false},
         Parameter{"normalization_trim_db", ParameterType::number, 0.0},
         Parameter{"amp_eq_enabled", ParameterType::boolean, false},
         Parameter{"model_quality", ParameterType::choice, std::string{"full"}},
         Parameter{"model_quality_sha256", ParameterType::string,
                   std::string(64U, '0')}}});
    result.stages.push_back(Stage{
        "stage.nam.other", "nam-amp", 2U, false,
        {Parameter{"model", ParameterType::asset, std::string{"asset.old"}},
         Parameter{"input_compensation_db", ParameterType::number, 0.0},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0},
         Parameter{"normalization_enabled", ParameterType::boolean, false},
         Parameter{"normalization_trim_db", ParameterType::number, 0.0},
         Parameter{"amp_eq_enabled", ParameterType::boolean, false},
         Parameter{"model_quality", ParameterType::choice, std::string{"full"}},
         Parameter{"model_quality_sha256", ParameterType::string,
                   std::string(64U, '0')}}});
    result.assets.push_back(AssetRef{
        "asset.old", AssetKind::nam_model, "nam/old.nam",
        std::string(64U, '0'),
        AssetProvenance{"Previous model", "test-only", "test fixture"}});
    Scene scene;
    scene.id = "scene.nam-library-attachment";
    scene.name = "Attached NAM";
    scene.overrides.push_back(SceneOverride{
        "stage.nam", true,
        {Parameter{"model", ParameterType::asset, std::string{"asset.old"}},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 2.0},
         Parameter{"model_quality", ParameterType::choice,
                   std::string{"lite"}}}});
    scene.overrides.push_back(SceneOverride{
        "stage.nam.other", false,
        {Parameter{"model", ParameterType::asset, std::string{"asset.old"}}}});
    result.scenes.push_back(std::move(scene));
    return result;
}

std::string file_bytes(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("could not read NAM attachment fixture");
    return std::string(std::istreambuf_iterator<char>(input),
                       std::istreambuf_iterator<char>());
}

void test_fresh_library_model_attaches_to_one_stage_and_all_scenes() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 2U, source_fixture(), "Local A2 fixture",
        {"local test fixture", "NAM Core fixture", "NeuralAmpModelerCore"});
    require(imported.committed, "fixture model imports into native NAM library");
    const auto fresh = tabletfx::nam::scan_user_nam_model_library(library);
    require(fresh.committed && fresh.snapshot.complete &&
                fresh.snapshot.entries.size() == 1U,
            "fresh complete library scan returns the selectable model");

    auto document = nam_preset();
    std::string validation_error;
    require(validate(document, validation_error),
            "source preset with one exact-identity NAM slot validates");
    const auto before = document;
    const auto asset_root = temporary.path() / "preset-assets";
    const auto attached = tabletfx::nam::attach_user_nam_model_library_entry(
        fresh.snapshot, fresh.snapshot.entries.front(), "stage.nam",
        document, asset_root);
    require(attached.committed && !attached.reused_existing_asset,
            "fresh model bytes package and attach to the selected NAM stage");
    require(document.revision == before.revision &&
                document.stages.size() == before.stages.size() &&
                document.scenes.size() == before.scenes.size() &&
                document.assets.size() == before.assets.size() + 1U,
            "attachment adds one exact asset without changing preset structure");

    const auto base_model = std::find_if(
        document.stages.front().parameters.begin(),
        document.stages.front().parameters.end(), [](const Parameter& item) {
            return item.id == "model";
        });
    const auto quality_identity = std::find_if(
        document.stages.front().parameters.begin(),
        document.stages.front().parameters.end(), [](const Parameter& item) {
            return item.id == "model_quality_sha256";
        });
    const auto scene_model = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& item) { return item.id == "model"; });
    const auto scene_tilt = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& item) { return item.id == "tone_tilt_gain_db"; });
    const auto scene_quality = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& item) { return item.id == "model_quality"; });
    const auto other_base_model = std::find_if(
        document.stages[1U].parameters.begin(),
        document.stages[1U].parameters.end(), [](const Parameter& item) {
            return item.id == "model";
        });
    const auto other_scene_model = std::find_if(
        document.scenes.front().overrides[1U].parameters.begin(),
        document.scenes.front().overrides[1U].parameters.end(),
        [](const Parameter& item) { return item.id == "model"; });
    require(base_model != document.stages.front().parameters.end() &&
                scene_model != document.scenes.front().overrides.front().parameters.end() &&
                std::get<std::string>(base_model->value) == attached.asset.id &&
                std::get<std::string>(scene_model->value) == attached.asset.id &&
                quality_identity != document.stages.front().parameters.end() &&
                std::get<std::string>(quality_identity->value) == attached.asset.sha256 &&
                scene_tilt != document.scenes.front().overrides.front().parameters.end() &&
                std::get<double>(scene_tilt->value) == 2.0 &&
                scene_quality != document.scenes.front().overrides.front().parameters.end() &&
                std::get<std::string>(scene_quality->value) == "lite" &&
                other_base_model != document.stages[1U].parameters.end() &&
                std::get<std::string>(other_base_model->value) == "asset.old" &&
                other_scene_model != document.scenes.front().overrides[1U].parameters.end() &&
                std::get<std::string>(other_scene_model->value) == "asset.old",
            "only the selected NAM stage and its scenes change; v2 identity and Lite scene quality remain valid");
    require(attached.asset.kind == AssetKind::nam_model &&
                attached.asset.sha256 == fresh.snapshot.entries.front().sha256 &&
                file_bytes(asset_root / attached.asset.relative_path) ==
                    file_bytes(fresh.snapshot.entries.front().absolute_path),
            "packaged preset asset contains the exact fresh model bytes and hash");

    std::string serialized;
    require(serialize(document, serialized, validation_error),
            "attached NAM preset serializes with valid references");
    PresetDocument round_trip;
    require(parse(serialized, round_trip, validation_error) &&
                round_trip == document,
            "attached base and scene bindings survive JSON round-trip");
    const auto repeated = tabletfx::nam::attach_user_nam_model_library_entry(
        fresh.snapshot, fresh.snapshot.entries.front(), "stage.nam",
        document, asset_root);
    require(repeated.committed && repeated.reused_existing_asset &&
                document.assets.size() == before.assets.size() + 1U,
            "same exact model reuses one preset asset on repeat attachment");
}

void test_fresh_pack_member_attaches_by_exact_hash() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const tabletfx::nam::UserNamModelPackSource source{
        source_fixture(), "Pack A2 fixture",
        {"local test fixture", "NAM Core fixture", "NeuralAmpModelerCore"}};
    const auto imported = tabletfx::nam::import_user_nam_model_pack(
        library, {source});
    require(imported.committed && imported.pack.entries.size() == 1U,
            "fixture model imports as one complete native NAM pack");
    const auto fresh = tabletfx::nam::scan_user_nam_model_packs(library);
    require(fresh.committed && fresh.snapshot.complete &&
                fresh.snapshot.packs.size() == 1U &&
                fresh.snapshot.packs.front().entries.size() == 1U,
            "fresh complete pack scan returns its exact member");

    auto document = nam_preset();
    const auto before = document;
    const auto& member = fresh.snapshot.packs.front().entries.front();
    const auto asset_root = temporary.path() / "preset-assets";
    const auto attached = tabletfx::nam::attach_user_nam_model_pack_entry(
        fresh.snapshot, fresh.snapshot.packs.front().id, member.sha256,
        "stage.nam", document, asset_root);
    require(attached.committed && !attached.reused_existing_asset &&
                attached.asset.sha256 == member.sha256 &&
                document.assets.size() == before.assets.size() + 1U,
            "exact-hash pack member attaches as a new preset NAM asset");
    require(attached.asset.provenance == member.provenance &&
                file_bytes(asset_root / attached.asset.relative_path) ==
                    file_bytes(member.absolute_path),
            "pack assignment preserves declared provenance and exact model bytes");
    const auto assigned_stage = std::find_if(
        document.stages.begin(), document.stages.end(),
        [](const Stage& stage) { return stage.id == "stage.nam"; });
    require(assigned_stage != document.stages.end(),
            "pack assignment keeps the explicitly selected NAM stage");
    const auto assigned_model = std::find_if(
        assigned_stage->parameters.begin(), assigned_stage->parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "model"; });
    const auto assigned_quality_hash = std::find_if(
        assigned_stage->parameters.begin(), assigned_stage->parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "model_quality_sha256";
        });
    require(assigned_model != assigned_stage->parameters.end() &&
                std::get<std::string>(assigned_model->value) == attached.asset.id &&
                assigned_quality_hash != assigned_stage->parameters.end() &&
                std::get<std::string>(assigned_quality_hash->value) == member.sha256,
            "saved stage binds the selected model and exact quality identity");

    auto missing_hash_document = before;
    const auto missing_hash_original = missing_hash_document;
    const auto missing_hash_root = temporary.path() / "missing-hash-assets";
    const auto missing_hash = tabletfx::nam::attach_user_nam_model_pack_entry(
        fresh.snapshot, fresh.snapshot.packs.front().id, std::string(64U, 'f'),
        "stage.nam", missing_hash_document, missing_hash_root);
    require(!missing_hash.committed && missing_hash_document == missing_hash_original &&
                !std::filesystem::exists(missing_hash_root),
            "a hash that is not a pack member leaves the preset and assets untouched");

    const auto repeated = tabletfx::nam::attach_user_nam_model_pack_entry(
        fresh.snapshot, fresh.snapshot.packs.front().id, member.sha256,
        "stage.nam", document, asset_root);
    require(repeated.committed && repeated.reused_existing_asset &&
                document.assets.size() == before.assets.size() + 1U,
            "repeat assignment reuses the same exact-hash preset asset");

    std::string serialized;
    std::string validation_error;
    PresetDocument round_trip;
    require(serialize(document, serialized, validation_error) &&
                parse(serialized, round_trip, validation_error) &&
                round_trip == document,
            "pack-backed assignment preserves valid base and scene references");

    auto stale_document = before;
    const auto stale_original = stale_document;
    const auto stale_asset_root = temporary.path() / "stale-pack-assets";
    {
        std::ofstream changed(member.absolute_path,
                              std::ios::binary | std::ios::trunc);
        changed << "changed after complete pack scan";
    }
    const auto stale = tabletfx::nam::attach_user_nam_model_pack_entry(
        fresh.snapshot, fresh.snapshot.packs.front().id, member.sha256,
        "stage.nam", stale_document, stale_asset_root);
    require(!stale.committed && stale_document == stale_original &&
                !std::filesystem::exists(stale_asset_root),
            "changed pack bytes after scanning fail closed without preset or asset mutation");
}

void test_rejected_attachments_do_not_mutate_document_or_asset_root() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 3U, source_fixture(), "Local A2 fixture");
    require(imported.committed, "rejection fixture model imports");
    const auto fresh = tabletfx::nam::scan_user_nam_model_library(library);
    require(fresh.committed && fresh.snapshot.entries.size() == 1U,
            "rejection fixture has a complete fresh scan");

    const auto assert_rejected_without_mutation = [&temporary, &fresh](
        const tabletfx::nam::UserNamModelLibraryScan& scan,
        const tabletfx::nam::UserNamModelLibraryEntry& selected,
        std::string_view stage_id, std::string_view root_name,
        std::string_view label) {
        auto document = nam_preset();
        const auto original = document;
        const auto asset_root = temporary.path() / std::string(root_name);
        const auto result = tabletfx::nam::attach_user_nam_model_library_entry(
            scan, selected, stage_id, document, asset_root);
        require(!result.committed && document == original &&
                    !std::filesystem::exists(asset_root), label);
    };

    auto incomplete = fresh.snapshot;
    incomplete.complete = false;
    assert_rejected_without_mutation(
        incomplete, fresh.snapshot.entries.front(), "stage.nam", "incomplete-assets",
        "incomplete scan leaves the document and asset root unchanged");
    auto traversal_entry = fresh.snapshot.entries.front();
    traversal_entry.relative_path = "../outside/model.nam";
    assert_rejected_without_mutation(
        fresh.snapshot, traversal_entry, "stage.nam", "traversal-assets",
        "a traversal selection absent from the fresh scan leaves no mutation");
    assert_rejected_without_mutation(
        fresh.snapshot, fresh.snapshot.entries.front(), "stage.missing", "stage-assets",
        "a missing NAM stage leaves the document and asset root unchanged");

    auto changed = fresh.snapshot.entries.front();
    {
        std::ofstream output(changed.absolute_path,
                             std::ios::binary | std::ios::trunc);
        output << "changed after fresh scan";
    }
    assert_rejected_without_mutation(
        fresh.snapshot, changed, "stage.nam", "changed-assets",
        "changed source bytes after scanning leave no preset or asset mutation");

    const auto symlink_library = temporary.path() / "symlink-library";
    const auto linked_import = tabletfx::nam::import_user_nam_model(
        symlink_library, 4U, source_fixture(), "Symlink test model");
    require(linked_import.committed, "symlink fixture model imports");
    const auto symlink_scan = tabletfx::nam::scan_user_nam_model_library(
        symlink_library);
    require(symlink_scan.committed && symlink_scan.snapshot.entries.size() == 1U,
            "symlink fixture has a complete fresh scan");
    std::error_code filesystem_error;
    std::filesystem::remove(linked_import.entry.absolute_path, filesystem_error);
    require(!filesystem_error, "symlink fixture removes its model before replacement");
    std::filesystem::create_symlink(source_fixture(),
        linked_import.entry.absolute_path, filesystem_error);
    if (!filesystem_error) {
        assert_rejected_without_mutation(
            symlink_scan.snapshot, symlink_scan.snapshot.entries.front(),
            "stage.nam", "symlink-assets",
            "a linked source model is rejected before preset or asset mutation");
    }

    const auto linked_asset_target = temporary.path() / "asset-target";
    std::filesystem::create_directory(linked_asset_target, filesystem_error);
    require(!filesystem_error, "asset link fixture target directory is created");
    const auto linked_asset_root = temporary.path() / "linked-asset-root";
    std::filesystem::create_directory_symlink(
        linked_asset_target, linked_asset_root, filesystem_error);
    if (!filesystem_error) {
        auto document = nam_preset();
        const auto original = document;
        const auto result = tabletfx::nam::attach_user_nam_model_library_entry(
            fresh.snapshot, fresh.snapshot.entries.front(), "stage.nam",
            document, linked_asset_root);
        require(!result.committed && document == original &&
                    std::filesystem::is_empty(linked_asset_target),
                "linked preset asset root is rejected without following the link");
    }
}

PresetDocument clean_baseline_preset() {
    PresetDocument result;
    result.id = "preset.nam-attachment-baseline";
    result.name = "Neutral prepared baseline";
    result.stages.push_back(Stage{
        "stage.clean", "clean-boost", 1U, true,
        {Parameter{"gain_db", ParameterType::number, 0.0}}});
    return result;
}

void test_attached_model_uses_prepared_guitar_graph_handoff() {
    TemporaryDirectory temporary;
    const tabletfx::nam::UserNamModelPackSource source{
        source_fixture(), "Local A2 fixture",
        {"repository-local test fixture", "fixture terms", "NeuralAmpModelerCore"}};
    const auto imported = tabletfx::nam::import_user_nam_model_pack(
        temporary.path() / "library", {source});
    require(imported.committed, "runtime fixture model imports in a native pack");
    const auto fresh = tabletfx::nam::scan_user_nam_model_packs(
        temporary.path() / "library");
    require(fresh.committed && fresh.snapshot.packs.size() == 1U &&
                fresh.snapshot.packs.front().entries.size() == 1U,
            "runtime fixture uses a freshly scanned pack member");
    auto attached_document = nam_preset();
    const auto asset_root = temporary.path() / "preset-assets";
    const auto& member = fresh.snapshot.packs.front().entries.front();
    const auto attached = tabletfx::nam::attach_user_nam_model_pack_entry(
        fresh.snapshot, fresh.snapshot.packs.front().id, member.sha256,
        "stage.nam", attached_document, asset_root);
    require(attached.committed,
            "fresh pack model attaches before graph preparation");

    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "prepared attachment handoff requires local stereo Guitar-TECHS DI");

    tabletfx::audio::PresetGraphRuntime switching;
    tabletfx::audio::PresetGraphRuntime attached_reference;
    std::string error;
    const auto baseline = clean_baseline_preset();
    require(switching.configure(48000.0F, 2U, 128U, error) &&
                switching.load_initial(baseline, {}, error),
            "neutral clean graph is prepared before the attached NAM request");
    require(attached_reference.configure(48000.0F, 2U, 128U, error) &&
                attached_reference.load_initial(
                    attached_document, "scene.nam-library-attachment",
                    asset_root, error),
            "attached NAM scene independently prepares as the audible reference graph");
    require(switching.request(attached_document,
                              "scene.nam-library-attachment",
                              tabletfx::audio::GraphTailPolicy::cut(),
                              asset_root, error),
            "attached preset prepares off callback and queues graph replacement");
    require(switching.pending_graph_memory_bytes() > 0U &&
                switching.memory_bytes() >=
                    switching.active_graph_memory_bytes() +
                        switching.pending_graph_memory_bytes(),
            "prepared model graph reports overlap with the outgoing graph");
    std::cout << "Known prepared NAM attachment graph memory: active="
              << switching.active_graph_memory_bytes() << " B, pending="
              << switching.pending_graph_memory_bytes() << " B, overlap="
              << switching.memory_bytes() << " B\n";

    constexpr std::size_t block_samples = 256U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::array<float, block_samples> reference{};
    std::size_t cursor = 48000U * 3U * 2U;
    const std::size_t allocations_before =
        callback_allocation_count.load(std::memory_order_relaxed);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    double first_block_dry_difference = 0.0;
    double first_block_new_difference = 0.0;
    double final_reference_difference = 0.0;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    count_callback_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor,
                    block_samples, input.begin());
        cursor += block_samples;
        callback_ok = switching.process(input, output) && callback_ok;
        callback_ok = attached_reference.process(input, reference) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            finite = finite && std::isfinite(output[sample]) &&
                     std::isfinite(reference[sample]);
            block_energy += static_cast<double>(output[sample]) * output[sample];
            if (block == 0U) {
                const double dry_difference = output[sample] - input[sample];
                const double new_difference = output[sample] - reference[sample];
                first_block_dry_difference += dry_difference * dry_difference;
                first_block_new_difference += new_difference * new_difference;
            }
            if (block >= 3U) {
                const double difference = output[sample] - reference[sample];
                final_reference_difference += difference * difference;
            }
            if (has_previous) {
                largest_step = std::max(largest_step,
                    std::abs(output[sample] - previous_sample));
            }
            previous_sample = output[sample];
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-10;
    }
    count_callback_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible,
            "attached model graph processes Guitar-TECHS without silent or nonfinite blocks");
    require(first_block_dry_difference > 1.0e-10 &&
                first_block_new_difference > 1.0e-10 &&
                final_reference_difference < 1.0e-8,
            "handoff contains audible outgoing and incoming output then reaches the prepared NAM graph");
    require(largest_step < 1.0F,
            "prepared NAM handoff keeps adjacent sample steps bounded");
    require(callback_allocation_count.load(std::memory_order_relaxed) ==
                allocations_before,
            "attached model graph handoff and processing allocate nothing in callbacks");
    require(switching.active_scene_id() == "scene.nam-library-attachment" &&
                switching.state() ==
                    tabletfx::audio::RealtimeEffectGraphSwitcher::State::Retired &&
                switching.reclaim_retired(),
            "attached preset activates after prepared crossfade and retires old graph off callback");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_callback_allocations.load(std::memory_order_relaxed)) {
        callback_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_fresh_library_model_attaches_to_one_stage_and_all_scenes();
        test_fresh_pack_member_attaches_by_exact_hash();
        test_rejected_attachments_do_not_mutate_document_or_asset_root();
        test_attached_model_uses_prepared_guitar_graph_handoff();
        std::cout << "NAM model preset attachment tests passed\n";
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << exception.what() << '\n';
        return 1;
    }
}
