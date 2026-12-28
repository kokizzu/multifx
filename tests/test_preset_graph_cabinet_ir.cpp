#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/audio/cabinet_ir_library.hpp"
#include "tabletfx/audio/preset_tail_budget.hpp"
#include "tabletfx/nam/model_inspector.hpp"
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
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("preset Cabinet IR graph test failed");
    }
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-cabinet-preset-" + std::to_string(nonce));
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

std::string file_bytes(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("could not read the Cabinet IR fixture");
    return std::string(std::istreambuf_iterator<char>(input),
                       std::istreambuf_iterator<char>());
}

std::string file_sha256(const std::filesystem::path& path) {
    return tabletfx::nam::sha256_hex(file_bytes(path));
}

PresetDocument cabinet_preset(const std::string& sha256,
                              std::string relative_path = "cabinet/user.wav") {
    PresetDocument result;
    result.id = "preset.cabinet";
    result.name = "Cabinet graph test";
    result.revision = 1U;
    result.stages.push_back(Stage{
        "stage.cabinet", "cabinet-ir", 1U, false,
        {Parameter{"ir", ParameterType::asset,
                   std::string("asset.cabinet")}}});
    result.assets.push_back(AssetRef{
        "asset.cabinet", AssetKind::impulse_response,
        std::move(relative_path), sha256,
        AssetProvenance{"local-test", "CC0", "Test-only response"}});
    Scene enabled;
    enabled.id = "scene.cabinet";
    enabled.name = "Cabinet On";
    enabled.overrides.push_back(SceneOverride{
        "stage.cabinet", true, {}});
    result.scenes.push_back(std::move(enabled));
    return result;
}

struct RenderStats {
    bool callbacks_ok = true;
    double rms = 0.0;
    float maximum_adjacent_step = 0.0F;
    std::size_t allocations = 0U;
};

RenderStats render_blocks(PresetGraphRuntime& runtime,
                          std::size_t block_count) {
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        input[frame * 2U] = 0.2F;
        input[frame * 2U + 1U] = 0.2F;
    }

    RenderStats result;
    double square_sum = 0.0;
    std::size_t sample_count = 0U;
    float previous = 0.0F;
    bool have_previous = false;
    const auto before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < block_count; ++block) {
        result.callbacks_ok = runtime.process(input, output) && result.callbacks_ok;
        for (const float sample : output) {
            if (!std::isfinite(sample)) result.callbacks_ok = false;
            square_sum += static_cast<double>(sample) * sample;
            ++sample_count;
            if (have_previous) {
                result.maximum_adjacent_step = std::max(
                    result.maximum_adjacent_step,
                    std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    result.allocations = allocation_count.load(std::memory_order_relaxed) - before;
    result.rms = sample_count == 0U
        ? 0.0 : std::sqrt(square_sum / static_cast<double>(sample_count));
    return result;
}

void test_convolution_asset_and_scene() {
    TemporaryDirectory temporary;
    const auto path = temporary.path() / "convolution.wav";
    tabletfx::AudioBuffer ir{48000U, 1U, std::vector<float>(144000U, 0.0F)};
    ir.interleaved[0] = 0.5F;
    tabletfx::write_wav_float32(path, ir);
    auto document = cabinet_preset(tabletfx::nam::sha256_hex(file_bytes(path)), "convolution.wav");
    document.assets.front().id = "asset.convolution";
    auto& stage = document.stages.front();
    stage.effect_id = "convolution-reverb";
    stage.parameters = {
        {"mix", ParameterType::number, 1.0}, {"level_db", ParameterType::number, 0.0},
        {"high_pass_hz", ParameterType::number, 0.0}, {"low_pass_hz", ParameterType::number, 0.0},
        {"tails", ParameterType::number, 1.0},
    };
    document.scenes.front().overrides.front().parameters = {{"mix", ParameterType::number, 0.5}};
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000, 2, 128, error) &&
            runtime.load_initial(document, {}, temporary.path(), error), "load three-second convolution IR");
    const auto dry = render_blocks(runtime, 8);
    require(runtime.request(document, "scene.cabinet", GraphTailPolicy::cut(), temporary.path(), error),
            "select convolution mix scene");
    const auto transition = render_blocks(runtime, 8);
    const auto wet = render_blocks(runtime, 8);
    require(transition.callbacks_ok && transition.allocations == 0 && wet.allocations == 0 &&
            std::abs(wet.rms - 0.75 * dry.rms) < 1e-5 && runtime.reclaim_retired(),
            "scene blends the hashed response without callback allocation");
    document.assets.front().sha256 = std::string(64, '0');
    require(!runtime.request(document, {}, GraphTailPolicy::cut(), temporary.path(), error) &&
            runtime.active_scene_id() == "scene.cabinet", "wrong IR must leave active scene intact");
}

void test_cabinet_ir_asset_load_and_gapless_scene_switch() {
    TemporaryDirectory temporary;
    const auto library_directory = temporary.path() / "library";
    std::filesystem::create_directories(library_directory);
    const auto library_path = library_directory / "user.wav";

    tabletfx::AudioBuffer ir;
    ir.sample_rate = 48000U;
    ir.channels = 1U;
    ir.interleaved.assign(2048U, 0.0F);
    ir.interleaved[0U] = 0.5F;
    ir.interleaved[73U] = 0.125F;
    tabletfx::write_wav_float32(library_path, ir);
    const auto library = scan_cabinet_ir_library(library_directory, {});
    require(library.complete && library.entries.size() == 1U,
            "the local fixture is discovered by a fresh library scan");
    const auto package = package_cabinet_ir_library_asset(
        library, library.entries.front(), temporary.path() / "preset.assets");
    require(package.committed && package.asset.sha256 ==
                file_sha256(package.absolute_path),
            "the exact scanned Cabinet IR is atomically packaged for a preset");
    auto document = cabinet_preset(package.asset.sha256,
                                   package.asset.relative_path);
    document.assets.front() = package.asset;
    document.stages.front().parameters.front().value = package.asset.id;
    require(package.asset.provenance.origin == "Unknown" &&
                package.asset.provenance.license == "Unknown" &&
                package.asset.provenance.attribution == "Unknown",
            "absent source provenance is retained explicitly as Unknown");
    std::string preset_error;
    require(validate(document, preset_error),
            "packaged AssetRef and stage association pass preset validation");

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "cabinet preset graph configures before playback");
    const auto preset_asset_root = temporary.path() / "preset.assets";
    require(runtime.load_initial(document, {}, preset_asset_root, error),
            "disabled Cabinet IR stage loads the packaged hash-bound asset");

    const RenderStats dry = render_blocks(runtime, 4U);
    require(dry.callbacks_ok && dry.allocations == 0U,
            "disabled Cabinet IR leaves callback output finite without allocation");

    require(runtime.request(document, "scene.cabinet", GraphTailPolicy::cut(),
                            preset_asset_root, error),
            "enabled packaged Cabinet IR is hash-checked off callback");
    const RenderStats enabled = render_blocks(runtime, 6U);
    require(enabled.callbacks_ok && enabled.allocations == 0U,
            "Cabinet IR scene crossfade stays finite and allocation-free");
    require(enabled.rms > 0.01 && std::abs(enabled.rms - dry.rms) > 0.001,
            "Cabinet IR scene changes the shared Float32 audio path");
    require(enabled.maximum_adjacent_step < 0.1F,
            "Cabinet IR scene handoff has no discontinuous sample jump");
    require(runtime.active_scene_id() == "scene.cabinet" &&
                runtime.reclaim_retired(),
            "enabled Cabinet IR graph becomes active and retires off callback");

    require(runtime.request(document, {}, GraphTailPolicy::cut(),
                            preset_asset_root, error),
            "Cabinet IR bypass graph prepares without recreating the stream");
    const RenderStats bypassed = render_blocks(runtime, 6U);
    const RenderStats settled_bypass = render_blocks(runtime, 4U);
    require(bypassed.callbacks_ok && bypassed.allocations == 0U &&
                settled_bypass.callbacks_ok && settled_bypass.allocations == 0U &&
                std::abs(settled_bypass.rms - dry.rms) < 1.0e-5,
            "Cabinet IR bypass returns to dry output without a silent gap");
    require(bypassed.maximum_adjacent_step < 0.1F &&
                settled_bypass.maximum_adjacent_step < 0.1F &&
                runtime.reclaim_retired(),
            "Cabinet IR bypass crossfade stays bounded and retires off callback");

    const auto discovered_path = library_directory / "b-discovered.wav";
    ir.interleaved[0U] = 0.35F;
    ir.interleaved[139U] = -0.1F;
    tabletfx::write_wav_float32(discovered_path, ir);
    const auto refreshed_library = scan_cabinet_ir_library(library_directory, {});
    const auto discovered_entry = std::find_if(
        refreshed_library.entries.begin(), refreshed_library.entries.end(),
        [](const CabinetIrLibraryEntry& entry) {
            return entry.relative_path == "b-discovered.wav";
        });
    require(refreshed_library.complete && refreshed_library.entries.size() == 2U &&
                discovered_entry != refreshed_library.entries.end(),
            "a newly added local IR is available after the library rescan");
    const auto discovered_package = package_cabinet_ir_library_asset(
        refreshed_library, *discovered_entry, preset_asset_root);
    require(discovered_package.committed,
            "the refreshed IR packages by its exact verified hash");
    auto refreshed_document = document;
    refreshed_document.assets.front() = discovered_package.asset;
    refreshed_document.stages.front().parameters.front().value =
        discovered_package.asset.id;
    require(runtime.request(refreshed_document, "scene.cabinet",
                            GraphTailPolicy::cut(), preset_asset_root, error),
            "selecting a refreshed Cabinet IR prepares through the existing graph handoff");
    const RenderStats refreshed_enabled = render_blocks(runtime, 6U);
    require(refreshed_enabled.callbacks_ok && refreshed_enabled.allocations == 0U &&
                refreshed_enabled.maximum_adjacent_step < 0.1F &&
                runtime.active_scene_id() == "scene.cabinet" &&
                runtime.reclaim_retired(),
            "the newly discovered Cabinet IR becomes active with no silent gap or callback allocation");
}

void test_cabinet_ir_changed_missing_and_symlink_assets_fail_closed() {
    TemporaryDirectory temporary;
    const auto asset_directory = temporary.path() / "cabinet";
    std::filesystem::create_directories(asset_directory);
    const auto asset_path = asset_directory / "user.wav";
    tabletfx::AudioBuffer ir{48000U, 1U, std::vector<float>(1024U, 0.0F)};
    ir.interleaved[0U] = 0.5F;
    ir.interleaved[101U] = 0.1F;
    tabletfx::write_wav_float32(asset_path, ir);
    const std::string original_bytes = file_bytes(asset_path);
    const auto document = cabinet_preset(
        tabletfx::nam::sha256_hex(original_bytes));

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(document, "scene.cabinet",
                                     temporary.path(), error),
            "valid Cabinet IR starts as the active graph");

    ir.interleaved[101U] = 0.3F;
    tabletfx::write_wav_float32(asset_path, ir);
    require(!runtime.request(document, "scene.cabinet", GraphTailPolicy::cut(),
                             temporary.path(), error) &&
                runtime.active_scene_id() == "scene.cabinet",
            "changed Cabinet IR bytes reject before replacing the active graph");

    std::filesystem::remove(asset_path);
    require(!runtime.request(document, "scene.cabinet", GraphTailPolicy::cut(),
                             temporary.path(), error) &&
                runtime.active_scene_id() == "scene.cabinet",
            "missing Cabinet IR rejects while the active graph remains selected");

    ir.interleaved[101U] = 0.1F;
    tabletfx::write_wav_float32(asset_path, ir);
    std::string malformed_bytes = file_bytes(asset_path);
    malformed_bytes[0U] = 'N';
    {
        std::ofstream malformed_file(asset_path, std::ios::binary | std::ios::trunc);
        malformed_file.write(malformed_bytes.data(),
                             static_cast<std::streamsize>(malformed_bytes.size()));
        require(static_cast<bool>(malformed_file),
                "malformed Cabinet IR fixture is written completely");
    }
    const auto malformed = cabinet_preset(
        tabletfx::nam::sha256_hex(malformed_bytes));
    require(!runtime.request(malformed, "scene.cabinet", GraphTailPolicy::cut(),
                             temporary.path(), error) &&
                runtime.active_scene_id() == "scene.cabinet",
            "hash-matching malformed Cabinet IR rejects without replacing active audio");

    tabletfx::write_wav_float32(asset_path, ir);
    const auto alias_path = asset_directory / "alias.wav";
    std::error_code symlink_error;
    std::filesystem::create_symlink(asset_path, alias_path, symlink_error);
    if (!symlink_error) {
        auto symlinked = document;
        symlinked.assets.front().relative_path = "cabinet/alias.wav";
        require(!runtime.request(symlinked, "scene.cabinet",
                                 GraphTailPolicy::cut(), temporary.path(), error) &&
                    runtime.active_scene_id() == "scene.cabinet",
                "Cabinet IR path resolver rejects symlinks inside the asset root");
    }

    auto traversing = document;
    traversing.assets.front().relative_path = "../outside.wav";
    require(!runtime.request(traversing, "scene.cabinet", GraphTailPolicy::cut(),
                             temporary.path(), error) &&
                runtime.active_scene_id() == "scene.cabinet",
            "Cabinet IR path traversal rejects without mutating the active graph");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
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
        test_convolution_asset_and_scene();
        test_cabinet_ir_asset_load_and_gapless_scene_switch();
        test_cabinet_ir_changed_missing_and_symlink_assets_fail_closed();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << error.what() << '\n';
        return 1;
    }
    std::cout << "Preset Cabinet IR graph tests passed\n";
    return 0;
}
