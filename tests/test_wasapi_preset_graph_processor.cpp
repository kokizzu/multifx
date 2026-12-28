#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"
#include "tabletfx/audio/android_pcm_float_bridge.hpp"
#include "tabletfx/audio/android_oboe_full_duplex.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "preset_graph_test_support.hpp"
#include "windows_preset_host_support.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <thread>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
std::atomic<std::size_t> audio_thread_allocation_count{0U};
thread_local bool track_audio_thread_allocations = false;

void require(const bool condition, const std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("WASAPI preset graph processor test failed");
    }
}

Stage boost_stage(const float gain_db) {
    Stage result;
    result.id = "stage.boost";
    result.effect_id = "clean-boost";
    result.effect_version = 1U;
    result.enabled = true;
    result.parameters.push_back(Parameter{
        "gain_db", ParameterType::number, static_cast<double>(gain_db)});
    return result;
}

class TemporaryCabinetAssets final {
public:
    TemporaryCabinetAssets() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("multifx-wasapi-cabinet-ir-" + std::to_string(nonce));
        std::filesystem::create_directories(path_);
    }
    ~TemporaryCabinetAssets() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }
    TemporaryCabinetAssets(const TemporaryCabinetAssets&) = delete;
    TemporaryCabinetAssets& operator=(const TemporaryCabinetAssets&) = delete;
    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }

private:
    std::filesystem::path path_;
};

PresetDocument cabinet_ir_preset(const AssetRef& asset) {
    PresetDocument result;
    result.id = "preset.wasapi.cabinet-ir";
    result.name = "WASAPI Cabinet IR asset graph test";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.push_back(Stage{
        "stage.cabinet", "cabinet-ir", 1U, false,
        {Parameter{"ir", ParameterType::asset, asset.id}}});
    result.assets.push_back(asset);
    Scene enabled;
    enabled.id = "scene.cabinet-on";
    enabled.name = "Cabinet On";
    enabled.overrides.push_back(SceneOverride{"stage.cabinet", true, {}});
    result.scenes.push_back(std::move(enabled));
    return result;
}

std::string file_sha256(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("could not read the local Cabinet IR");
    const std::string bytes{std::istreambuf_iterator<char>(input),
                            std::istreambuf_iterator<char>()};
    return tabletfx::nam::sha256_hex(bytes);
}

PresetDocument boost_preset(const std::string& id, const float gain_db) {
    PresetDocument result;
    result.id = id;
    result.name = "Live preset test";
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.push_back(boost_stage(gain_db));
    return result;
}

struct AndroidGraphCallbackProbe final {
    WasapiPresetGraphProcessor* processor = nullptr;
    const float* observed_input = nullptr;
    float* observed_output = nullptr;
    std::size_t callback_calls = 0U;
};

void android_graph_callback_probe(
    void* const context, const float* const input_interleaved,
    const std::uint16_t input_channels, float* const output_interleaved,
    const std::uint16_t output_channels, const std::uint32_t frames) noexcept {
    auto* const probe = static_cast<AndroidGraphCallbackProbe*>(context);
    if (probe == nullptr || probe->processor == nullptr) return;
    probe->observed_input = input_interleaved;
    probe->observed_output = output_interleaved;
    ++probe->callback_calls;
    WasapiPresetGraphProcessor::process_callback(
        probe->processor, input_interleaved, input_channels,
        output_interleaved, output_channels, frames);
}

void test_startup_dry_passthrough_and_channel_mapping() {
    WasapiPresetGraphProcessor processor;
    std::array<float, 128U> mono{};
    std::array<float, 256U> stereo{};
    std::array<float, 256U> output{};
    for (std::size_t index = 0U; index < mono.size(); ++index) {
        mono[index] = 0.1F + static_cast<float>(index) * 0.0001F;
    }
    require(processor.process(mono.data(), 1U, stereo.data(), 2U, 128U),
            "route dry-throughs while its preset graph is prepared");
    for (std::size_t frame = 0U; frame < mono.size(); ++frame) {
        require(stereo[frame * 2U] == mono[frame] &&
                    stereo[frame * 2U + 1U] == mono[frame],
                "startup dry route duplicates mono input without a silent gap");
    }

    const PresetDocument preset = boost_preset("preset.start", 6.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 1U, 2U};
    std::string error;
    require(processor.configure_initial(preset, {}, runtime, error),
            "route configures a stereo preset over mono-in/stereo-out endpoints");
    require(processor.ready() && processor.active_preset_id() == preset.id,
            "prepared initial preset becomes visible after control-thread setup");
    require(processor.process(mono.data(), 1U, output.data(), 2U, 128U),
            "configured route processes an endpoint callback");
    require(output[20U] > stereo[20U] && output[21U] > stereo[21U],
            "configured graph processes the mapped float32 guitar signal");
    require(!processor.callback_failed(), "valid endpoint route stays healthy");

    WasapiPresetGraphProcessor matched_layout;
    const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    require(matched_layout.configure_initial(preset, {}, stereo_runtime, error),
            "route configures matching stereo endpoint and preset layouts");
    require(processor.memory_bytes() == matched_layout.memory_bytes() +
                128U * 2U * sizeof(float),
            "route allocates only the input channel-map scratch it needs");

    WasapiPresetGraphProcessor downmix_route;
    std::array<float, 256U> stereo_input{};
    std::array<float, 128U> mono_output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        stereo_input[frame * 2U] = 0.1F;
        stereo_input[frame * 2U + 1U] = 0.3F;
    }
    const WasapiRuntimeInfo downmix_runtime{48000U, 128U, 2U, 1U};
    require(downmix_route.configure_initial(
                preset, {}, downmix_runtime, error),
            "route configures stereo input and mono output around a stereo graph");
    require(downmix_route.process(
                stereo_input.data(), 2U, mono_output.data(), 1U, 128U),
            "route downmixes graph output at the final channel boundary");
    require(mono_output[20U] > 0.38F && mono_output[20U] < 0.42F,
            "stereo graph output is averaged once at its mono exit boundary");
    require(std::abs(downmix_route.take_input_peak() - 0.3F) < 1.0e-6F &&
                std::abs(downmix_route.take_output_peak() - 0.4F) < 0.01F,
            "route meters input before graph and output after final downmix");
    require(downmix_route.memory_bytes() == matched_layout.memory_bytes() +
                128U * 2U * sizeof(float),
            "route allocates only the output channel-map scratch it needs");
}

void test_global_gain_controls_are_available_on_the_wasapi_route() {
    WasapiPresetGraphProcessor processor;
    const PresetDocument preset = boost_preset("preset.global-gain", 0.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(preset, {}, runtime, error),
            "WASAPI route prepares before global gain is set");
    const std::size_t prepared_memory = processor.memory_bytes();
    require(!processor.input_gate_enabled() &&
                std::abs(processor.input_gate_threshold_db() + 62.0F) < 1.0e-4F,
            "WASAPI route starts with the global gate disabled at its default");
    require(processor.set_input_gain_db(-6.0F) &&
                processor.set_output_gain_db(6.0F) &&
                processor.set_input_gate_threshold_db(-40.0F) &&
                processor.set_input_gate_enabled(true),
            "WASAPI route exposes global trim, gate and output dB controls");
    require(std::abs(processor.input_gain_db() + 6.0F) < 1.0e-3F &&
                std::abs(processor.output_gain_db() - 6.0F) < 1.0e-3F &&
                processor.input_gate_enabled() &&
                processor.input_gate_threshold_db() == -40.0F,
            "WASAPI route reports requested global levels and gate state");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool finite = true;
    for (std::size_t block = 0U; block < 4U; ++block) {
        require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
                "WASAPI callback processes the global level ramps");
        for (const float sample : output) finite = finite && std::isfinite(sample);
    }
    // Discard the transition window so the assertions below characterize the
    // settled post-trim and post-output-gain meter positions.
    (void)processor.take_input_peak();
    (void)processor.take_output_peak();
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "WASAPI callback processes settled global levels");
    for (const float sample : output) finite = finite && std::isfinite(sample);
    count_allocations.store(false, std::memory_order_release);
    require(finite && std::abs(output.back() - 0.1F) < 2.0e-6F,
            "opposite settled levels cancel at the expected unity output");
    const float input_peak = processor.take_input_peak();
    const float output_peak = processor.take_output_peak();
    require(std::abs(input_peak - 0.1F *
                     std::pow(10.0F, -6.0F / 20.0F)) < 2.0e-5F,
            "WASAPI input peak is after global trim and before the gate");
    require(std::abs(output_peak - 0.1F) < 2.0e-5F,
            "WASAPI output peak is after global output gain");
    require(std::abs(processor.output_correlation() - 1.0F) < 1.0e-6F,
            "WASAPI exposes the final preset-graph stereo correlation");
    require(processor.take_input_peak() == 0.0F &&
                processor.take_output_peak() == 0.0F,
            "WASAPI peak reads consume their held values");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "WASAPI global level ramps allocate nothing in callbacks");
    require(processor.memory_bytes() == prepared_memory,
            "WASAPI global levels add no sample workspace after preparation");

    constexpr std::size_t warmup_callbacks = 2000U;
    constexpr std::size_t measured_callbacks = 20000U;
    constexpr double callback_budget_ns = 1'000'000'000.0 * 128.0 / 48000.0;
    WasapiPresetGraphProcessor benchmark_processor;
    const auto benchmark_preset = maximum_graph_test::make_document(
        "preset.global-gain.benchmark", 0.0);
    require(benchmark_processor.configure_initial(
                benchmark_preset, {}, runtime, error),
            "gain timing prepares the full 18-stage preset graph");
    const std::size_t full_graph_prepared_bytes =
        benchmark_processor.memory_bytes();
    std::cout << "WASAPI_GLOBAL_ROUTE_MEMORY graph=13_stage prepared_bytes="
              << full_graph_prepared_bytes << '\n';
    const auto guitar = maximum_graph_test::read_reference_guitar();
    const std::size_t guitar_start =
        maximum_graph_test::find_active_window(guitar, 4U);
    require(guitar_start < guitar.frames(),
            "global-gain timing uses an active local Guitar-TECHS window");
    const auto measure_p95 = [&](WasapiPresetGraphProcessor& measured,
                                 std::vector<double>& samples) {
        std::size_t guitar_cursor = guitar_start;
        const auto fill_guitar = [&]() {
            if (guitar_cursor + input.size() / 2U > guitar.frames()) {
                guitar_cursor = guitar_start;
            }
            std::copy_n(guitar.interleaved.data() + guitar_cursor * 2U,
                        input.size(), input.data());
            guitar_cursor += input.size() / 2U;
        };
        for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
            fill_guitar();
            require(measured.process(
                        input.data(), 2U, output.data(), 2U, 128U),
                    "gain benchmark warm-up callback succeeds");
        }
        samples.reserve(measured_callbacks);
        std::size_t misses = 0U;
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            fill_guitar();
            const auto start = std::chrono::steady_clock::now();
            const bool processed = measured.process(
                input.data(), 2U, output.data(), 2U, 128U);
            const double elapsed_ns = std::chrono::duration<double, std::nano>(
                std::chrono::steady_clock::now() - start).count();
            require(processed, "gain benchmark measured callback succeeds");
            samples.push_back(elapsed_ns);
            misses += elapsed_ns > callback_budget_ns ? 1U : 0U;
        }
        std::sort(samples.begin(), samples.end());
        const std::size_t p95_index =
            static_cast<std::size_t>(std::ceil(0.95 * samples.size())) - 1U;
        std::cout << " misses=" << misses;
        return samples[p95_index] / callback_budget_ns * 100.0;
    };
    require(benchmark_processor.set_input_gain_db(0.0F) &&
                benchmark_processor.set_output_gain_db(0.0F),
            "gain benchmark returns the route to unity");
    std::vector<double> unity_samples;
    std::cout << "WASAPI_GLOBAL_GAIN_BENCH graph=13_stage profile=unity";
    const double unity_p95_percent = measure_p95(
        benchmark_processor, unity_samples);
    std::cout << " p95_percent=" << unity_p95_percent << '\n';
    require(benchmark_processor.set_input_gain_db(-6.0F) &&
                benchmark_processor.set_output_gain_db(6.0F),
            "gain benchmark enables both global level multipliers");
    std::vector<double> gain_samples;
    std::cout << "WASAPI_GLOBAL_GAIN_BENCH graph=13_stage profile=input_-6dB_output_+6dB";
    const double gain_p95_percent = measure_p95(
        benchmark_processor, gain_samples);
    std::cout << " p95_percent=" << gain_p95_percent
              << " delta_p95_percentage_points="
              << gain_p95_percent - unity_p95_percent << '\n';
    require(benchmark_processor.set_input_gain_db(0.0F) &&
                benchmark_processor.set_output_gain_db(0.0F) &&
                benchmark_processor.set_input_gate_threshold_db(-62.0F) &&
                benchmark_processor.set_input_gate_enabled(false),
            "full-graph gate timing starts with neutral levels and gate off");
    std::vector<double> full_gate_off_samples;
    std::cout << "WASAPI_GLOBAL_GATE_BENCH graph=13_stage profile=gate_off";
    const double full_gate_off_p95_percent = measure_p95(
        benchmark_processor, full_gate_off_samples);
    std::cout << " p95_percent=" << full_gate_off_p95_percent << '\n';
    require(benchmark_processor.set_input_gate_enabled(true),
            "full-graph gate timing enables the global gate");
    std::vector<double> full_gate_on_samples;
    std::cout << "WASAPI_GLOBAL_GATE_BENCH graph=13_stage profile=gate_on_threshold_-62dB";
    const double full_gate_on_p95_percent = measure_p95(
        benchmark_processor, full_gate_on_samples);
    std::cout << " p95_percent=" << full_gate_on_p95_percent
              << " delta_p95_percentage_points="
              << full_gate_on_p95_percent - full_gate_off_p95_percent << '\n';

    auto isolated_preset = benchmark_preset;
    isolated_preset.id = "preset.global-gain.isolated";
    isolated_preset.stages.clear();
    isolated_preset.scenes.clear();
    WasapiPresetGraphProcessor isolated_processor;
    require(isolated_processor.configure_initial(
                isolated_preset, {}, runtime, error),
            "gain-only timing prepares an empty Float32 graph");
    const std::size_t empty_graph_prepared_bytes =
        isolated_processor.memory_bytes();
    std::cout << "WASAPI_GLOBAL_ROUTE_MEMORY graph=empty prepared_bytes="
              << empty_graph_prepared_bytes << '\n';
    std::vector<double> isolated_unity_samples;
    std::cout << "WASAPI_GLOBAL_GAIN_BENCH graph=empty profile=unity";
    const double isolated_unity_p95_percent = measure_p95(
        isolated_processor, isolated_unity_samples);
    std::cout << " p95_percent=" << isolated_unity_p95_percent << '\n';
    require(isolated_processor.set_input_gain_db(-6.0F) &&
                isolated_processor.set_output_gain_db(6.0F),
            "gain-only timing enables both global level multipliers");
    std::vector<double> isolated_gain_samples;
    std::cout << "WASAPI_GLOBAL_GAIN_BENCH graph=empty profile=input_-6dB_output_+6dB";
    const double isolated_gain_p95_percent = measure_p95(
        isolated_processor, isolated_gain_samples);
    std::cout << " p95_percent=" << isolated_gain_p95_percent
              << " delta_p95_percentage_points="
              << isolated_gain_p95_percent - isolated_unity_p95_percent << '\n';
    require(isolated_processor.set_input_gate_threshold_db(-62.0F) &&
                isolated_processor.set_input_gate_enabled(false),
            "empty-graph gate timing starts with the gate off");
    std::vector<double> empty_gate_off_samples;
    std::cout << "WASAPI_GLOBAL_GATE_BENCH graph=empty profile=gate_off";
    const double empty_gate_off_p95_percent = measure_p95(
        isolated_processor, empty_gate_off_samples);
    std::cout << " p95_percent=" << empty_gate_off_p95_percent << '\n';
    require(isolated_processor.set_input_gate_enabled(true),
            "empty-graph gate timing enables the global gate");
    std::vector<double> empty_gate_on_samples;
    std::cout << "WASAPI_GLOBAL_GATE_BENCH graph=empty profile=gate_on_threshold_-62dB";
    const double empty_gate_on_p95_percent = measure_p95(
        isolated_processor, empty_gate_on_samples);
    std::cout << " p95_percent=" << empty_gate_on_p95_percent
              << " delta_p95_percentage_points="
              << empty_gate_on_p95_percent - empty_gate_off_p95_percent << '\n';
}

void test_expression_controller_reaches_wasapi_graph_without_callback_work() {
    WasapiPresetGraphProcessor processor;
    auto preset = boost_preset("preset.wasapi.expression-controller", 0.0F);
    preset.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.boost", "gain_db",
        0.0, 12.0, ControllerCurve::linear, false});
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(preset, {}, runtime, error),
            "WASAPI route prepares a saved expression assignment");
    const auto prepared_memory = processor.memory_bytes();
    require(!processor.set_controller_value("expression.missing", 1.0F) &&
                !processor.set_controller_value("expression.1", 1.01F),
            "WASAPI route rejects absent sources and out-of-range positions");
    require(processor.set_controller_value("expression.1", 1.0F),
            "WASAPI route forwards a normalized expression value to the graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.02F);
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    for (std::size_t block = 0U; block < 8U; ++block) {
        callback_ok = processor.process(
            input.data(), 2U, output.data(), 2U, 128U) && callback_ok;
        for (const auto sample : output) finite = finite && std::isfinite(sample);
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && output.back() > 0.07F,
            "WASAPI output reflects the assigned expression gain while staying finite");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before &&
                processor.memory_bytes() == prepared_memory &&
                processor.active_preset_id() == preset.id,
            "expression routing adds no callback allocations, graph memory, or transition");
}

void test_gapless_live_preset_switch_has_no_callback_allocations() {
    WasapiPresetGraphProcessor processor;
    PresetDocument first = boost_preset("preset.first", 6.0F);
    PresetDocument second = boost_preset("preset.second", 12.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(first, {}, runtime, error),
            "initial preset prepares before the live processor is enabled");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "first preset is audible before switching");

    require(processor.request(second, {}, GraphTailPolicy::cut(), error),
            "control thread prepares a second saved preset");
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        const bool processed = processor.process(
            input.data(), 2U, output.data(), 2U, 128U);
        every_sample_audible = every_sample_audible && processed;
        for (const float sample : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.05F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(every_sample_audible,
            "live preset crossfade produces no silent sample");
    require(after == before,
            "live callback performs no allocations during preset switching");
    require(processor.active_preset_id() == second.id,
            "current preset identity follows the completed audio handoff");
    require(processor.reclaim_retired(),
            "control thread reclaims the old preset graph after the fade");
    require(processor.active_preset_id() == second.id &&
                !processor.callback_failed(),
            "reclaimed route remains healthy on the new preset");
}

void test_mbc_peak_maximize_preset_switch_on_wasapi() {
    const auto guitar = maximum_graph_test::read_reference_guitar();
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() > 48000U * 4U,
            "WASAPI MBC preset test requires the local stereo Guitar-TECHS DI");

    PresetDocument preset;
    preset.id = "preset.wasapi.mbc-peak";
    preset.name = "WASAPI Multiband Compressor preset";
    preset.routing.input_layout = ChannelLayout::stereo;
    preset.routing.output_layout = ChannelLayout::stereo;
    Stage mbc;
    mbc.id = "stage.mbc";
    mbc.effect_id = "multiband-compressor";
    mbc.effect_version = 2U;
    mbc.enabled = false;
    mbc.parameters = {
        Parameter{"low_mid_crossover_hz", ParameterType::number, 250.0},
        Parameter{"mid_high_crossover_hz", ParameterType::number, 2500.0},
        Parameter{"crossover_slope", ParameterType::choice,
                  std::string("24db-per-octave")},
        Parameter{"auto_attack_release", ParameterType::boolean, false},
        Parameter{"low_threshold_db", ParameterType::number, -24.0},
        Parameter{"low_ratio", ParameterType::number, 2.0},
        Parameter{"low_knee_db", ParameterType::number, 6.0},
        Parameter{"low_attack_ms", ParameterType::number, 10.0},
        Parameter{"low_release_ms", ParameterType::number, 100.0},
        Parameter{"low_level_db", ParameterType::number, 0.0},
        Parameter{"low_detector", ParameterType::choice, std::string("rms")},
        Parameter{"low_muted", ParameterType::boolean, false},
        Parameter{"mid_threshold_db", ParameterType::number, -24.0},
        Parameter{"mid_ratio", ParameterType::number, 2.0},
        Parameter{"mid_knee_db", ParameterType::number, 6.0},
        Parameter{"mid_attack_ms", ParameterType::number, 10.0},
        Parameter{"mid_release_ms", ParameterType::number, 100.0},
        Parameter{"mid_level_db", ParameterType::number, 0.0},
        Parameter{"mid_detector", ParameterType::choice, std::string("rms")},
        Parameter{"mid_muted", ParameterType::boolean, false},
        Parameter{"high_threshold_db", ParameterType::number, -24.0},
        Parameter{"high_ratio", ParameterType::number, 2.0},
        Parameter{"high_knee_db", ParameterType::number, 6.0},
        Parameter{"high_attack_ms", ParameterType::number, 10.0},
        Parameter{"high_release_ms", ParameterType::number, 100.0},
        Parameter{"high_level_db", ParameterType::number, 0.0},
        Parameter{"high_detector", ParameterType::choice, std::string("rms")},
        Parameter{"high_muted", ParameterType::boolean, false},
        Parameter{"output_level_db", ParameterType::number, 0.0},
        Parameter{"balance_percent", ParameterType::number, 0.0},
        Parameter{"bypass_mode", ParameterType::choice, std::string("thru")},
        Parameter{"cross_band_link", ParameterType::number, 0.0},
        Parameter{"low_band_audio_high_pass", ParameterType::boolean, false},
        Parameter{"peak_maximize", ParameterType::boolean, false},
        Parameter{"mix", ParameterType::number, 1.0},
        Parameter{"low_harmonic_mode", ParameterType::choice,
                  std::string("clean")},
        Parameter{"mid_harmonic_mode", ParameterType::choice,
                  std::string("clean")},
        Parameter{"high_harmonic_mode", ParameterType::choice,
                  std::string("clean")}};
    preset.stages.push_back(mbc);
    Scene scene;
    scene.id = "scene.mbc.max";
    scene.name = "MBC Max";
    scene.overrides.push_back(SceneOverride{
        "stage.mbc", true,
        {Parameter{"peak_maximize", ParameterType::boolean, true},
         Parameter{"mix", ParameterType::number, 1.0},
         Parameter{"high_harmonic_mode", ParameterType::choice,
                   std::string("dist2")}}});
    preset.scenes.push_back(scene);

    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiPresetGraphProcessor processor;
    std::string error;
    require(processor.configure_initial(preset, {}, runtime, error),
            "Windows host loads a saved MBC preset with the safe Off default");

    constexpr std::size_t block_samples = 128U * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    fill_input();
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "Windows saved MBC preset processes prerecorded guitar before switching");
    require(processor.request(preset, "scene.mbc.max",
                              GraphTailPolicy::cut(), error),
            "Windows host prepares the Peak Maximize scene off callback");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool no_silent_blocks = true;
    bool finite = true;
    float largest_step = 0.0F;
    float previous = output.back();
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
                "Windows Peak Maximize graph transition processes its callback");
        double energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            energy += static_cast<double>(sample) * sample;
            largest_step = std::max(largest_step, std::abs(sample - previous));
            previous = sample;
        }
        no_silent_blocks = no_silent_blocks && energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(no_silent_blocks && finite && largest_step < 0.75F,
            "Windows saved MBC scene stays audible, finite, and bounded through its fade");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Windows MBC preset callback allocates nothing during the scene fade");
    require(processor.active_scene_id() == "scene.mbc.max" &&
                processor.reclaim_retired(),
            "Windows MBC Peak Maximize scene activates and retires off callback");

    // This is the same control-path sequence as the host's `b` command:
    // copy the loaded document, cycle one project profile, then prepare the
    // resulting scene graph before audio callbacks consume it.
    PresetDocument profiled_preset = preset;
    std::string selected_profile_id;
    require(preset_host::cycle_multiband_compressor_profile(
                profiled_preset, "scene.mbc.max", selected_profile_id, error) &&
                selected_profile_id == "neutral-default",
            "the WASAPI profile-switch path selects a complete project snapshot");
    const auto profiled_scene = std::find_if(
        profiled_preset.scenes.begin(), profiled_preset.scenes.end(),
        [](const Scene& value) { return value.id == "scene.mbc.max"; });
    require(profiled_scene != profiled_preset.scenes.end(),
            "the profile switch preserves its active saved scene");
    const auto profiled_mbc_override = std::find_if(
        profiled_scene->overrides.begin(), profiled_scene->overrides.end(),
        [](const SceneOverride& value) { return value.stage_id == "stage.mbc"; });
    require(profiled_mbc_override != profiled_scene->overrides.end() &&
                profiled_mbc_override->enabled == std::optional<bool>{true} &&
                profiled_mbc_override->parameters.size() == 38U,
            "profile selection preserves enabled state and supplies all MBC fields");
    require(processor.request(profiled_preset, "scene.mbc.max",
                              GraphTailPolicy::cut(), error),
            "WASAPI prepares the profile graph on the control path before callbacks");

    const std::size_t profile_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    no_silent_blocks = true;
    finite = true;
    largest_step = 0.0F;
    previous = output.back();
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
                "WASAPI profile handoff processes each prerecorded-guitar callback");
        double energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            energy += static_cast<double>(sample) * sample;
            largest_step = std::max(largest_step, std::abs(sample - previous));
            previous = sample;
        }
        no_silent_blocks = no_silent_blocks && energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(no_silent_blocks && finite && largest_step < 0.75F,
            "WASAPI profile switch stays finite, audible, and bounded on every guitar block");
    require(allocation_count.load(std::memory_order_relaxed) ==
                profile_allocations_before,
            "WASAPI MBC profile fade performs zero callback allocations");
    require(processor.active_scene_id() == "scene.mbc.max" &&
                processor.reclaim_retired(),
            "WASAPI profile scene activates and retires off callback");
}

void test_gapless_scene_switch_has_no_callback_allocations() {
    WasapiPresetGraphProcessor processor;
    PresetDocument document = boost_preset("preset.scene", 0.0F);
    document.output_dsp.reverb.enabled = true;
    Scene scene;
    scene.id = "scene.lift";
    scene.name = "Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true,
        {Parameter{"gain_db", ParameterType::number, 6.0}}});
    scene.output_dsp = document.output_dsp;
    scene.output_dsp->reverb.enabled = false;
    document.scenes.push_back(std::move(scene));

    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(document, {}, runtime, error),
            "scene test prepares its base preset before playback");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::array<float, 2U> previous{};
    input.fill(0.1F);
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "base scene produces its initial callback block");
    previous = {output[254U], output[255U]};
    require(processor.request(
                document, "scene.lift", GraphTailPolicy::cut(), error),
            "control thread prepares the selected preset scene");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool continuous = true;
    float largest_adjacent_delta = 0.0F;
    for (std::size_t block = 0U; block < 4U; ++block) {
        continuous = processor.process(
            input.data(), 2U, output.data(), 2U, 128U) && continuous;
        for (std::size_t sample_index = 0U;
             sample_index < output.size(); ++sample_index) {
            const float sample = output[sample_index];
            continuous = continuous && std::isfinite(sample) &&
                         std::abs(sample) > 0.05F;
            const std::size_t channel = sample_index % 2U;
            largest_adjacent_delta = std::max(
                largest_adjacent_delta, std::abs(sample - previous[channel]));
            previous[channel] = sample;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(continuous,
            "preset scene crossfade stays audible and finite without gaps");
    require(largest_adjacent_delta < 0.04F,
            "preset scene crossfade stays continuous at sample boundaries");
    require(allocations_after == allocations_before,
            "scene-switch callback path allocates no memory");
    require(processor.active_preset_id() == document.id &&
                processor.active_scene_id() == "scene.lift",
            "active scene identity follows the completed audio handoff");
    require(processor.reclaim_retired(),
            "control thread reclaims the prior scene graph after the fade");
}

void test_maximum_graph_switch_and_effect_bypass_with_local_guitar() {
    using namespace maximum_graph_test;
    const auto guitar = read_reference_guitar();
    constexpr std::size_t kTransitionBlocks = 4U;
    constexpr std::size_t kTransitions = 3U;
    const std::size_t source_start = find_active_window(
        guitar, 1U + kTransitionBlocks * kTransitions);
    require(source_start < guitar.frames(),
            "local guitar has an active window for maximum-graph switching");

    auto first = make_document("preset.wasapi.max-a", 3.0);
    auto second = make_document("preset.wasapi.max-b", 3.5);
    const WasapiRuntimeInfo runtime_info{48000U, 128U, 2U, 2U};
    WasapiPresetGraphProcessor processor;
    std::string error;
    require(first.stages.size() == 18U && second.stages.size() == 18U &&
                processor.configure_initial(first, {}, runtime_info, error),
            "WASAPI float32 route prepares the full 18-stage graph off callback");

    std::array<float, kBlockSamples> input{};
    std::array<float, kBlockSamples> output{};
    std::size_t source_cursor = source_start;
    const auto next_input = [&]() {
        std::copy_n(guitar.interleaved.data() + source_cursor * kChannels,
                    kBlockSamples, input.data());
        source_cursor += kBlockFrames;
    };
    next_input();
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "maximum graph produces its initial prerecorded-guitar block");
    std::array<float, kChannels> previous{
        output[kBlockSamples - 2U], output[kBlockSamples - 1U]};
    double initial_energy = 0.0;
    for (const float sample : output) {
        require(std::isfinite(sample), "initial WASAPI graph output is finite");
        initial_energy += static_cast<double>(sample) * sample;
    }
    require(initial_energy > 1.0e-8,
            "maximum WASAPI graph is audible before switching");

    std::size_t stable_memory = processor.memory_bytes();
    const auto exercise_transition = [&](const PresetDocument& target,
                                        const std::string_view scene_id) {
        require(processor.request(target, scene_id, GraphTailPolicy::cut(), error),
                "WASAPI control thread prepares an 18-stage replacement");
        const std::size_t overlap_memory = processor.memory_bytes();
        require(overlap_memory > stable_memory,
                "WASAPI overlap accounts for active and pending graph memory");
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        bool callback_ok = true;
        bool finite_output = true;
        bool no_silent_blocks = true;
        std::size_t active_blocks = 0U;
        float largest_adjacent_step = 0.0F;
        for (std::size_t block = 0U; block < kTransitionBlocks; ++block) {
            const double input_rms = block_rms(guitar, source_cursor,
                                               kBlockFrames);
            next_input();
            callback_ok = processor.process(
                input.data(), 2U, output.data(), 2U, 128U) && callback_ok;
            double block_energy = 0.0;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                for (std::size_t channel = 0U; channel < kChannels; ++channel) {
                    const float sample = output[frame * kChannels + channel];
                    finite_output = finite_output && std::isfinite(sample);
                    block_energy += static_cast<double>(sample) * sample;
                    largest_adjacent_step = std::max(
                        largest_adjacent_step,
                        std::abs(sample - previous[channel]));
                    previous[channel] = sample;
                }
            }
            if (input_rms >= 0.0005) {
                ++active_blocks;
                no_silent_blocks = no_silent_blocks &&
                    std::sqrt(block_energy /
                              static_cast<double>(kBlockSamples)) > 1.0e-6;
            }
        }
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok && finite_output,
                "WASAPI maximum-graph callbacks produce finite samples");
        require(active_blocks == kTransitionBlocks && no_silent_blocks,
                "WASAPI preset/effect switches have no silent guitar blocks");
        require(largest_adjacent_step < 0.75F,
                "WASAPI maximum-graph transition stays within its sample-step bound");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "WASAPI maximum-graph callbacks allocate nothing during switching");
        require(processor.active_preset_id() == target.id &&
                    processor.active_scene_id() == scene_id &&
                    !processor.callback_failed(),
                "WASAPI route activates the requested preset or scene cleanly");
        require(processor.reclaim_retired(),
                "WASAPI control thread reclaims the outgoing maximum graph");
        stable_memory = processor.memory_bytes();
        require(stable_memory < overlap_memory,
                "WASAPI graph overlap memory drops after control-thread reclaim");
    };

    exercise_transition(second, {});
    exercise_transition(first, kEffectOffScene);
    exercise_transition(first, {});
}

void test_wasapi_cabinet_ir_asset_graph_with_local_guitar() {
    using namespace maximum_graph_test;
    constexpr std::size_t kWarmupCallbacks = 2000U;
    constexpr std::size_t kMeasuredCallbacks = 20000U;
    constexpr std::size_t kTransitionBlocks = 4U;
    constexpr double kCallbackBudgetNs =
        1'000'000'000.0 * 128.0 / 48000.0;

    TemporaryCabinetAssets temporary;
    const auto asset_root = temporary.path() / "preset.assets";
    std::filesystem::create_directories(asset_root);
    tabletfx::AudioBuffer ir;
    ir.sample_rate = 48000U;
    ir.channels = 1U;
    ir.interleaved.assign(2048U, 0.0F);
    ir.interleaved[0U] = 0.5F;
    ir.interleaved[73U] = 0.125F;
    const auto ir_path = asset_root / "local-test.wav";
    tabletfx::write_wav_float32(ir_path, ir);
    const AssetRef asset{
        "asset.cabinet", AssetKind::impulse_response, "local-test.wav",
        file_sha256(ir_path),
        AssetProvenance{"generated local test fixture", "CC0",
                        "test-only mono response"}};
    const PresetDocument document = cabinet_ir_preset(asset);

    const auto guitar = read_reference_guitar();
    const std::size_t source_start =
        find_active_window(guitar, kTransitionBlocks + 1U);
    std::size_t source_cursor = source_start;
    require(source_start < guitar.frames(),
            "local prerecorded guitar supplies the Cabinet IR route test");
    std::array<float, kBlockSamples> input{};
    std::array<float, kBlockSamples> output{};
    const auto next_input = [&]() {
        if (source_cursor + kBlockFrames > guitar.frames()) {
            source_cursor = source_start;
        }
        std::copy_n(guitar.interleaved.data() + source_cursor * kChannels,
                    kBlockSamples, input.data());
        source_cursor += kBlockFrames;
    };

    WasapiPresetGraphProcessor processor;
    std::string error;
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    require(processor.configure_initial(
                document, {}, runtime, asset_root, error),
            "WASAPI prepares the disabled, hash-checked Cabinet IR graph off callback");
    const std::size_t bypass_memory = processor.memory_bytes();

    struct CallbackBench final {
        std::uint64_t p50_ns = 0U;
        std::uint64_t p95_ns = 0U;
        std::uint64_t p99_ns = 0U;
        std::uint64_t maximum_ns = 0U;
        std::size_t deadline_misses = 0U;
        std::size_t callback_allocations = 0U;
    };
    const auto measure_callbacks = [&](const std::string_view state) {
        std::vector<std::uint64_t> durations;
        durations.reserve(kMeasuredCallbacks);
        bool callbacks_ok = true;
        bool finite = true;
        double output_energy = 0.0;
        for (std::size_t callback = 0U;
             callback < kWarmupCallbacks; ++callback) {
            next_input();
            callbacks_ok = processor.process(
                input.data(), 2U, output.data(), 2U, 128U) && callbacks_ok;
        }

        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        std::size_t deadline_misses = 0U;
        for (std::size_t callback = 0U;
             callback < kMeasuredCallbacks; ++callback) {
            next_input();
            const auto start = std::chrono::steady_clock::now();
            const bool processed = processor.process(
                input.data(), 2U, output.data(), 2U, 128U);
            const auto end = std::chrono::steady_clock::now();
            callbacks_ok = processed && callbacks_ok;
            const auto elapsed = static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(
                    end - start).count());
            durations.push_back(elapsed);
            if (static_cast<double>(elapsed) > kCallbackBudgetNs) {
                ++deadline_misses;
            }
            for (const float sample : output) {
                finite = finite && std::isfinite(sample);
                output_energy += static_cast<double>(sample) * sample;
            }
        }
        count_allocations.store(false, std::memory_order_release);
        const std::size_t callback_allocations =
            allocation_count.load(std::memory_order_relaxed) - allocations_before;
        std::sort(durations.begin(), durations.end());
        const auto percentile = [&](const std::size_t value) {
            const std::size_t index =
                ((durations.size() - 1U) * value) / 100U;
            return durations[index];
        };
        const CallbackBench result{
            percentile(50U), percentile(95U), percentile(99U), durations.back(),
            deadline_misses, callback_allocations};
        require(callbacks_ok && finite && output_energy > 1.0e-8,
                "WASAPI Cabinet IR callbacks stay finite and audible");
        require(callback_allocations == 0U,
                "WASAPI Cabinet IR steady callbacks allocate no memory");
        std::cout << "WASAPI_CABINET_IR_BENCH state=" << state
                  << " rate_hz=48000 channels=2 block_frames=128"
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks
                  << " deadline_ns=" << static_cast<std::uint64_t>(kCallbackBudgetNs)
                  << " p50_ns=" << result.p50_ns
                  << " p95_ns=" << result.p95_ns
                  << " p99_ns=" << result.p99_ns
                  << " max_ns=" << result.maximum_ns
                  << " p50_percent=" <<
                         static_cast<double>(result.p50_ns) /
                             kCallbackBudgetNs * 100.0
                  << " p95_percent=" <<
                         static_cast<double>(result.p95_ns) /
                             kCallbackBudgetNs * 100.0
                  << " p99_percent=" <<
                         static_cast<double>(result.p99_ns) /
                             kCallbackBudgetNs * 100.0
                  << " max_percent=" <<
                         static_cast<double>(result.maximum_ns) /
                             kCallbackBudgetNs * 100.0
                  << " deadline_misses=" << result.deadline_misses
                  << " allocations=" << result.callback_allocations << '\n';
        return result;
    };

    const CallbackBench bypass = measure_callbacks("bypass");
    std::size_t overlap_memory = 0U;
    const auto transition = [&](const std::string_view scene_id,
                                const std::string_view expected_state) {
        source_cursor = source_start;
        next_input();
        require(processor.process(
                    input.data(), 2U, output.data(), 2U, 128U),
                "WASAPI Cabinet IR route emits the pre-switch guitar block");
        std::array<float, kChannels> previous{
            output[kBlockSamples - 2U], output[kBlockSamples - 1U]};
        const std::size_t stable_before = processor.memory_bytes();
        require(processor.request(
                    document, scene_id, GraphTailPolicy::cut(), asset_root, error),
                "WASAPI prepares the Cabinet IR state change off callback");
        overlap_memory = processor.memory_bytes();
        require(overlap_memory > stable_before,
                "WASAPI Cabinet IR overlap accounts for both prepared graphs");
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        bool callback_ok = true;
        bool finite = true;
        bool no_silent_blocks = true;
        std::size_t active_blocks = 0U;
        float largest_adjacent_step = 0.0F;
        for (std::size_t block = 0U; block < kTransitionBlocks; ++block) {
            const double input_rms = block_rms(guitar, source_cursor, kBlockFrames);
            next_input();
            callback_ok = processor.process(
                input.data(), 2U, output.data(), 2U, 128U) && callback_ok;
            double block_energy = 0.0;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                for (std::size_t channel = 0U; channel < kChannels; ++channel) {
                    const float sample = output[frame * kChannels + channel];
                    finite = finite && std::isfinite(sample);
                    block_energy += static_cast<double>(sample) * sample;
                    largest_adjacent_step = std::max(
                        largest_adjacent_step,
                        std::abs(sample - previous[channel]));
                    previous[channel] = sample;
                }
            }
            if (input_rms >= 0.0005) {
                ++active_blocks;
                no_silent_blocks = no_silent_blocks &&
                    std::sqrt(block_energy / static_cast<double>(kBlockSamples)) >
                        1.0e-6;
            }
        }
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok && finite &&
                    active_blocks == kTransitionBlocks && no_silent_blocks,
                "WASAPI Cabinet IR switching preserves audible, finite guitar blocks");
        require(largest_adjacent_step < 0.75F,
                "WASAPI Cabinet IR switching stays within its sample-step bound");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "WASAPI Cabinet IR transition callbacks allocate no memory");
        require(processor.active_scene_id() == scene_id &&
                    !processor.callback_failed(),
                "WASAPI Cabinet IR scene becomes active without callback failure");
        require(processor.reclaim_retired(),
                "WASAPI Cabinet IR graph retires off callback");
        require(processor.memory_bytes() < overlap_memory,
                "WASAPI Cabinet IR overlap memory drops after reclamation");
        std::cout << "WASAPI_CABINET_IR_MEMORY state=" << expected_state
                  << " stable_before_bytes=" << stable_before
                  << " overlap_bytes=" << overlap_memory
                  << " stable_after_bytes=" << processor.memory_bytes()
                  << "\n";
    };

    transition("scene.cabinet-on", "on");
    const CallbackBench enabled = measure_callbacks("enabled");
    transition({}, "bypass");
    require(processor.active_scene_id().empty() && processor.ready(),
            "WASAPI returns to its default bypass scene on the same route");
    const double p95_delta_percent =
        (static_cast<double>(enabled.p95_ns) -
         static_cast<double>(bypass.p95_ns)) /
        kCallbackBudgetNs * 100.0;
    std::cout << "WASAPI_CABINET_IR_DELTA p95_percentage_points="
              << p95_delta_percent
              << "\n";
}

void test_concurrent_callback_and_graph_reclamation() {
    WasapiPresetGraphProcessor processor;
    PresetDocument initial = boost_preset("preset.concurrent.start", 0.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(initial, {}, runtime, error),
            "concurrent test prepares its initial graph on the control thread");

    std::atomic<bool> running{true};
    std::atomic<bool> callback_ok{true};
    std::atomic<std::size_t> processed_blocks{0U};
    std::atomic<bool> control_operation_active{false};
    std::atomic<std::size_t> callbacks_during_control_operation{0U};
    std::thread callback_thread([&] {
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::array<float, 2U> previous{};
        input.fill(0.1F);
        bool have_previous = false;
        float largest_adjacent_delta = 0.0F;
        track_audio_thread_allocations = true;
        while (running.load(std::memory_order_acquire)) {
            if (control_operation_active.load(std::memory_order_acquire)) {
                callbacks_during_control_operation.fetch_add(
                    1U, std::memory_order_relaxed);
            }
            if (!processor.process(
                    input.data(), 2U, output.data(), 2U, 128U)) {
                callback_ok.store(false, std::memory_order_release);
                break;
            }
            for (std::size_t index = 0U; index < output.size(); ++index) {
                const float sample = output[index];
                if (!std::isfinite(sample) || std::abs(sample) <= 0.05F) {
                    callback_ok.store(false, std::memory_order_release);
                    break;
                }
                const std::size_t channel = index % 2U;
                if (have_previous) {
                    largest_adjacent_delta = std::max(
                        largest_adjacent_delta,
                        std::abs(sample - previous[channel]));
                }
                previous[channel] = sample;
                if (index + 1U == output.size()) have_previous = true;
            }
            processed_blocks.fetch_add(1U, std::memory_order_relaxed);
            if (!callback_ok.load(std::memory_order_acquire)) break;
        }
        track_audio_thread_allocations = false;
        if (largest_adjacent_delta >= 0.04F) {
            callback_ok.store(false, std::memory_order_release);
        }
    });

    bool all_switches_succeeded = true;
    for (std::size_t index = 0U; index < 32U; ++index) {
        const std::string preset_id = "preset.concurrent." + std::to_string(index);
        const PresetDocument replacement = boost_preset(
            preset_id, index % 2U == 0U ? 6.0F : 12.0F);
        const std::size_t overlapping_callbacks_before =
            callbacks_during_control_operation.load(std::memory_order_relaxed);
        control_operation_active.store(true, std::memory_order_release);
        if (!processor.request(replacement, {}, GraphTailPolicy::cut(), error)) {
            control_operation_active.store(false, std::memory_order_release);
            all_switches_succeeded = false;
            break;
        }
        const auto deadline = std::chrono::steady_clock::now() +
                              std::chrono::seconds(2);
        bool reclaimed = false;
        bool callback_overlapped_control = false;
        while ((!reclaimed || !callback_overlapped_control) &&
               std::chrono::steady_clock::now() < deadline) {
            if (!reclaimed) reclaimed = processor.reclaim_retired();
            callback_overlapped_control =
                callbacks_during_control_operation.load(
                    std::memory_order_relaxed) > overlapping_callbacks_before;
            if (!reclaimed || !callback_overlapped_control) {
                std::this_thread::yield();
            }
        }
        control_operation_active.store(false, std::memory_order_release);
        if (!reclaimed || !callback_overlapped_control ||
            processor.active_preset_id() != preset_id) {
            all_switches_succeeded = false;
            break;
        }
    }

    running.store(false, std::memory_order_release);
    callback_thread.join();
    require(all_switches_succeeded,
            "control thread completes all graph swaps and reclamations");
    require(callback_ok.load(std::memory_order_acquire),
            "concurrent preset handoffs keep callback samples continuous");
    require(processed_blocks.load(std::memory_order_relaxed) > 0U,
            "audio callback thread processes blocks during graph requests");
    require(callbacks_during_control_operation.load(
                std::memory_order_relaxed) >= 32U,
            "audio callbacks overlap every graph request and reclamation window");
    require(audio_thread_allocation_count.load(std::memory_order_relaxed) == 0U,
            "callback thread allocates nothing during concurrent graph changes");
    require(!processor.callback_failed(),
            "concurrent graph handoffs leave the callback route healthy");
}

void test_effect_on_off_switches_keep_audio_continuous() {
    WasapiPresetGraphProcessor processor;
    PresetDocument enabled = boost_preset("preset.effect.on", 12.0F);
    PresetDocument bypassed = enabled;
    bypassed.id = "preset.effect.off";
    bypassed.stages[0].enabled = false;
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(enabled, {}, runtime, error),
            "effect toggle test prepares the enabled graph");

    constexpr float pi = 3.14159265358979323846F;
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::array<float, 2U> previous{};
    std::uint64_t frame_cursor = 0U;
    const auto fill_guitar = [&] {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float phase = 2.0F * pi * 440.0F *
                static_cast<float>(frame_cursor + frame) / 48000.0F;
            const float sample = 0.08F * std::sin(phase) +
                                 0.015F * std::sin(2.0F * phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample * 0.9F;
        }
        frame_cursor += 128U;
    };
    fill_guitar();
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "enabled effect produces its initial guitar block");
    previous[0] = output[254U];
    previous[1] = output[255U];

    const auto switch_and_check = [&](const PresetDocument& replacement) {
        require(processor.request(
                    replacement, {}, GraphTailPolicy::cut(), error),
                "control thread prepares an effect on/off replacement");
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        bool continuous = true;
        float largest_adjacent_delta = 0.0F;
        for (std::size_t block = 0U; block < 4U; ++block) {
            fill_guitar();
            continuous = processor.process(
                input.data(), 2U, output.data(), 2U, 128U) && continuous;
            double block_energy = 0.0;
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                for (std::size_t channel = 0U; channel < 2U; ++channel) {
                    const float sample = output[frame * 2U + channel];
                    continuous = continuous && std::isfinite(sample);
                    const float delta = std::abs(sample - previous[channel]);
                    largest_adjacent_delta = std::max(
                        largest_adjacent_delta, delta);
                    previous[channel] = sample;
                    block_energy += static_cast<double>(sample) * sample;
                }
            }
            continuous = continuous &&
                block_energy / 256.0 > 0.0009;
        }
        count_allocations.store(false, std::memory_order_release);
        const std::size_t allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        require(continuous,
                "effect on/off graph fade has no silent block or nonfinite audio");
        require(largest_adjacent_delta < 0.04F,
                "effect on/off graph fade stays continuous at sample boundaries");
        require(allocations_after == allocations_before,
                "effect on/off callback path allocates no memory");
        require(processor.active_preset_id() == replacement.id,
                "effect on/off handoff publishes the replacement graph");
        require(processor.reclaim_retired(),
                "control thread reclaims the old effect graph");
    };

    switch_and_check(bypassed);
    PresetDocument reenabled = enabled;
    reenabled.id = "preset.effect.on.again";
    switch_and_check(reenabled);
    require(!processor.callback_failed(),
            "effect on/off transitions leave the route healthy");
}

void test_wasapi_float32_route_switches_envelope_wah_voice_without_gap() {
    PresetDocument document = boost_preset("preset.envelope-wah-host", 0.0F);
    document.stages.clear();
    Stage wah;
    wah.id = "stage.wah";
    wah.effect_id = "envelope-wah";
    wah.effect_version = 1U;
    wah.enabled = false;
    wah.parameters = {
        Parameter{"sensitivity", ParameterType::number, 0.5},
        Parameter{"minimum_hz", ParameterType::number, 350.0},
        Parameter{"maximum_hz", ParameterType::number, 2200.0},
        Parameter{"resonance_q", ParameterType::number, 4.0},
        Parameter{"level_db", ParameterType::number, 0.0},
        Parameter{"attack_ms", ParameterType::number, 5.0},
        Parameter{"release_ms", ParameterType::number, 80.0},
        Parameter{"smoothing_ms", ParameterType::number, 5.0},
        Parameter{"direction", ParameterType::choice, std::string("up")},
        Parameter{"filter_mode", ParameterType::choice,
                  std::string("bandpass")},
        Parameter{"voicing", ParameterType::choice, std::string("custom")},
    };
    document.stages.push_back(std::move(wah));
    Scene voice_scene;
    voice_scene.id = "scene.wah-fast-quack";
    voice_scene.name = "Fast Quack";
    voice_scene.overrides.push_back(SceneOverride{
        "stage.wah", true,
        {Parameter{"voicing", ParameterType::choice,
                   std::string("fast-quack")}}});
    Scene bypass_scene;
    bypass_scene.id = "scene.wah-bypass";
    bypass_scene.name = "Wah Bypass";
    bypass_scene.overrides.push_back(SceneOverride{
        "stage.wah", false,
        {Parameter{"voicing", ParameterType::choice,
                   std::string("reverse-funk")}}});
    document.scenes = {voice_scene, bypass_scene};

    WasapiPresetGraphProcessor processor;
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(document, {}, runtime, error),
            "Windows Float32 adapter prepares a disabled custom Envelope Wah stage");
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U) &&
                output == input,
            "bypassed Envelope Wah leaves the canonical Float32 input unchanged");

    require(processor.request(document, "scene.wah-fast-quack",
                              GraphTailPolicy::cut(), error),
            "Fast Quack scene prepares away from the Windows callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool audible = true;
    float minimum_magnitude = std::numeric_limits<float>::max();
    float largest_step = 0.0F;
    float previous_sample = output.back();
    for (std::size_t block = 0U; block < 6U; ++block) {
        audible = processor.process(
            input.data(), 2U, output.data(), 2U, 128U) && audible;
        for (const float sample : output) {
            audible = audible && std::isfinite(sample) && std::abs(sample) > 0.005F;
            minimum_magnitude = std::min(minimum_magnitude, std::abs(sample));
            largest_step = std::max(largest_step,
                                    std::abs(sample - previous_sample));
            previous_sample = sample;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(audible && largest_step < 0.25F,
            "Windows preset voice fade keeps the Float32 output audible and continuous: min=" +
                std::to_string(minimum_magnitude) + ", step=" +
                std::to_string(largest_step));
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Windows Envelope Wah voice transition allocates nothing in callbacks");
    require(processor.active_scene_id() == voice_scene.id &&
                processor.reclaim_retired(),
            "Windows adapter publishes and reclaims the selected wah scene off callback");

    require(processor.request(document, "scene.wah-bypass",
                              GraphTailPolicy::cut(), error),
            "Wah bypass scene prepares an off transition without changing endpoint format");
    count_allocations.store(true, std::memory_order_release);
    audible = true;
    minimum_magnitude = std::numeric_limits<float>::max();
    for (std::size_t block = 0U; block < 6U; ++block) {
        audible = processor.process(
            input.data(), 2U, output.data(), 2U, 128U) && audible;
        for (const float sample : output) {
            audible = audible && std::isfinite(sample) && std::abs(sample) > 0.005F;
            minimum_magnitude = std::min(minimum_magnitude, std::abs(sample));
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(audible && allocation_count.load(std::memory_order_relaxed) ==
                           allocations_before,
            "Windows bypass transition stays audible with no callback allocations: min=" +
                std::to_string(minimum_magnitude) + ", allocations=" +
                std::to_string(allocation_count.load(std::memory_order_relaxed) -
                               allocations_before));
    require(processor.active_scene_id() == bypass_scene.id &&
                processor.reclaim_retired() && !processor.callback_failed(),
            "Windows Float32 route stays healthy after wah bypass and graph reclamation");
}

void test_android_float_boundary_runs_gapless_preset_scene_graph() {
    WasapiPresetGraphProcessor graph;
    PresetDocument document = boost_preset("preset.android.scene", 0.0F);
    document.output_dsp.reverb.enabled = true;
    Scene scene;
    scene.id = "scene.android.lift";
    scene.name = "Android Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true,
        {Parameter{"gain_db", ParameterType::number, 6.0}}});
    scene.output_dsp = document.output_dsp;
    scene.output_dsp->reverb.enabled = false;
    document.scenes.push_back(std::move(scene));

    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(graph.configure_initial(document, {}, runtime, error),
            "Android graph contract prepares the initial preset off callback");

    AndroidGraphCallbackProbe probe{&graph};
    AndroidPcmFloatBridge bridge;
    require(bridge.prepare(AndroidPcmFormat::Float32,
                           AndroidPcmFormat::Float32, 2U, 2U, 128U,
                           android_graph_callback_probe, &probe),
            "Android Float32 bridge accepts the shared preset graph callback");
    require(bridge.workspace_bytes() == 0U,
            "Float32 Android endpoints need no format-conversion workspace");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    bridge.process(input.data(), 128U, output.data(), 128U);
    require(probe.callback_calls == 1U &&
                probe.observed_input == input.data() &&
                probe.observed_output == output.data(),
            "Float32 endpoint buffers reach the graph without conversion copies");
    require(std::all_of(output.begin(), output.end(), [](const float sample) {
                return std::isfinite(sample) && std::abs(sample) > 0.05F;
            }),
            "initial Android preset produces audible finite guitar output");

    require(graph.request(document, "scene.android.lift",
                          GraphTailPolicy::cut(), error),
            "Android graph control path prepares the selected scene off callback");

    std::array<float, 2U> previous{output[254U], output[255U]};
    float largest_adjacent_delta = 0.0F;
    double minimum_block_energy = std::numeric_limits<double>::infinity();
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        bridge.process(input.data(), 128U, output.data(), 128U);
        double block_energy = 0.0;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float sample = output[frame * 2U + channel];
                require(std::isfinite(sample),
                        "Android graph transition returns finite samples");
                const float delta = std::abs(sample - previous[channel]);
                largest_adjacent_delta =
                    std::max(largest_adjacent_delta, delta);
                previous[channel] = sample;
                block_energy += static_cast<double>(sample) * sample;
            }
        }
        minimum_block_energy = std::min(minimum_block_energy,
                                        block_energy / 256.0);
    }
    count_allocations.store(false, std::memory_order_release);
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    require(minimum_block_energy > 0.0025,
            "Android preset/scene handoff has no silent callback block");
    require(largest_adjacent_delta < 0.01F,
            "Android scene handoff stays continuous at sample boundaries");
    require(allocations_after == allocations_before,
            "Android callback and graph switching allocate no memory");
    require(probe.callback_calls == 5U &&
                probe.observed_input == input.data() &&
                probe.observed_output == output.data(),
            "Android Float32 buffers remain direct through every graph callback");
    require(graph.active_preset_id() == document.id &&
                graph.active_scene_id() == "scene.android.lift",
            "Android callback graph publishes the scene after its 256-frame fade");
    require(graph.reclaim_retired(),
            "old Android scene graph is reclaimed on the control thread");
    require(!graph.callback_failed(),
            "Android preset graph remains healthy after the scene handoff");

    std::cout << "ANDROID_PRESET_GRAPH boundary_workspace_bytes="
              << bridge.workspace_bytes()
              << " graph_runtime_bytes=" << graph.memory_bytes()
              << " callback_allocations=" << allocations_after - allocations_before
              << " transition_callbacks=" << probe.callback_calls
              << " minimum_block_energy=" << minimum_block_energy
              << " max_adjacent_delta=" << largest_adjacent_delta << '\n';

    constexpr std::size_t kWarmupCallbacks = 2000U;
    constexpr std::size_t kMeasuredCallbacks = 20000U;
    std::vector<std::uint64_t> callback_durations_ns;
    callback_durations_ns.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        bridge.process(input.data(), 128U, output.data(), 128U);
    }
    const auto benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    std::size_t deadline_misses = 0U;
    const double deadline_ns = 128.0 * 1.0e9 / 48000.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        bridge.process(input.data(), 128U, output.data(), 128U);
        const auto stop = std::chrono::steady_clock::now();
        const auto duration_ns = static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                .count());
        callback_durations_ns.push_back(duration_ns);
        if (static_cast<double>(duration_ns) > deadline_ns) {
            ++deadline_misses;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const auto benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_durations_ns.begin(), callback_durations_ns.end());
    const auto percentile_ns = [&](const std::size_t percentile,
                                   const std::size_t scale) {
        const auto index = std::min(
            callback_durations_ns.size() - 1U,
            callback_durations_ns.size() * percentile / scale);
        return callback_durations_ns[index];
    };
    const auto p50_ns = percentile_ns(50U, 100U);
    const auto p95_ns = percentile_ns(95U, 100U);
    const auto p99_ns = percentile_ns(99U, 100U);
    const auto p999_ns = percentile_ns(999U, 1000U);
    const auto max_ns = callback_durations_ns.back();
    require(benchmark_allocations_after == benchmark_allocations_before,
            "Android preset graph benchmark callbacks allocate no memory");
    std::cout << "ANDROID_PRESET_GRAPH_BENCH rate_hz=48000 channels=2 "
              << "block_frames=128 warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " deadline_ns=" << deadline_ns
              << " p50_ns=" << p50_ns
              << " p95_ns=" << p95_ns
              << " p99_ns=" << p99_ns
              << " p999_ns=" << p999_ns
              << " max_ns=" << max_ns
              << " p50_percent=" << 100.0 * p50_ns / deadline_ns
              << " p95_percent=" << 100.0 * p95_ns / deadline_ns
              << " p99_percent=" << 100.0 * p99_ns / deadline_ns
              << " p999_percent=" << 100.0 * p999_ns / deadline_ns
              << " max_percent=" << 100.0 * max_ns / deadline_ns
              << " deadline_misses=" << deadline_misses
              << " allocations="
              << benchmark_allocations_after - benchmark_allocations_before
              << '\n';
}

void test_android_oboe_adapter_runs_the_actual_preset_graph() {
    WasapiPresetGraphProcessor graph;
    PresetDocument document = boost_preset("preset.android.oboe", 0.0F);
    Scene scene;
    scene.id = "scene.android.oboe-lift";
    scene.name = "Oboe Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true,
        {Parameter{"gain_db", ParameterType::number, 6.0}}});
    document.scenes.push_back(std::move(scene));

    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(graph.configure_initial(document, {}, runtime, error),
            "Oboe graph route prepares its initial preset off callback");

    auto input_stream = std::make_shared<oboe::AudioStream>(
        48000, 2, 128, oboe::AudioFormat::Float);
    auto output_stream = std::make_shared<oboe::AudioStream>(
        48000, 2, 128, oboe::AudioFormat::Float);
    AndroidOboeFullDuplex host;
    require(host.prepare(input_stream, output_stream,
                         WasapiPresetGraphProcessor::process_callback, &graph),
            "Oboe adapter accepts the real preset-graph callback");
    require(host.ready() && host.workspace_bytes() == 0U &&
                host.sample_rate_hz() == 48000U &&
                host.input_format() == AndroidPcmFormat::Float32 &&
                host.output_format() == AndroidPcmFormat::Float32,
            "matched Float32 Oboe streams need no endpoint conversion workspace");
    require(host.start_pair() == oboe::Result::OK && host.running(),
            "Oboe adapter starts the prepared graph route");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const auto initial_result = host.onBothStreamsReady(
        input.data(), 128, output.data(), 128);
    require(initial_result == oboe::DataCallbackResult::Continue &&
                std::all_of(output.begin(), output.end(), [](const float sample) {
                    return std::isfinite(sample) && std::abs(sample) > 0.05F;
                }),
            "actual graph callback produces finite audible Float32 output");

    require(graph.request(document, "scene.android.oboe-lift",
                          GraphTailPolicy::cut(), error),
            "Oboe graph scene is prepared off callback while the pair stays open");

    std::array<float, 2U> previous{output[254U], output[255U]};
    float largest_adjacent_delta = 0.0F;
    double minimum_block_energy = std::numeric_limits<double>::infinity();
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        const auto callback_result = host.onBothStreamsReady(
            input.data(), 128, output.data(), 128);
        require(callback_result == oboe::DataCallbackResult::Continue,
                "Oboe graph callback continues through the scene handoff");
        double block_energy = 0.0;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float sample = output[frame * 2U + channel];
                require(std::isfinite(sample),
                        "Oboe graph switch returns finite samples");
                largest_adjacent_delta = std::max(
                    largest_adjacent_delta,
                    std::abs(sample - previous[channel]));
                previous[channel] = sample;
                block_energy += static_cast<double>(sample) * sample;
            }
        }
        minimum_block_energy = std::min(minimum_block_energy,
                                        block_energy / 256.0);
    }
    count_allocations.store(false, std::memory_order_release);
    const auto callback_allocations =
        allocation_count.load(std::memory_order_relaxed) - allocations_before;

    require(minimum_block_energy > 0.0025 && largest_adjacent_delta < 0.01F,
            "Oboe preset/scene handoff has no silent block or sample gap");
    require(callback_allocations == 0U,
            "Oboe adapter and graph handoff allocate no callback memory");
    require(graph.active_preset_id() == document.id &&
                graph.active_scene_id() == "scene.android.oboe-lift" &&
                graph.reclaim_retired() && !graph.callback_failed(),
            "Oboe graph publishes the switched scene and reclaims off callback");
    require(host.stop_pair() == oboe::Result::OK && !host.running(),
            "Oboe test pair stops on the control thread");

    std::cout << "ANDROID_OBOE_PRESET_GRAPH boundary_workspace_bytes="
              << host.workspace_bytes()
              << " graph_runtime_bytes=" << graph.memory_bytes()
              << " callback_allocations=" << callback_allocations
              << " transition_callbacks=4 minimum_block_energy="
              << minimum_block_energy
              << " max_adjacent_delta=" << largest_adjacent_delta << '\n';
}

void test_android_oboe_adapter_limits_pcm16_conversion_to_the_boundary() {
    WasapiPresetGraphProcessor graph;
    const PresetDocument document = boost_preset("preset.android.pcm16", 0.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(graph.configure_initial(document, {}, runtime, error),
            "PCM16 Oboe graph route prepares off callback");

    auto input_stream = std::make_shared<oboe::AudioStream>(
        48000, 2, 128, oboe::AudioFormat::I16);
    auto output_stream = std::make_shared<oboe::AudioStream>(
        48000, 2, 128, oboe::AudioFormat::I16);
    AndroidOboeFullDuplex host;
    require(host.prepare(input_stream, output_stream,
                         WasapiPresetGraphProcessor::process_callback, &graph),
            "Oboe adapter accepts PCM16 edge formats around the Float32 graph");
    constexpr std::size_t kExpectedWorkspaceBytes = 2048U;
    require(host.workspace_bytes() == kExpectedWorkspaceBytes,
            "PCM16 conversion uses only fixed input/output boundary scratch");
    require(host.start_pair() == oboe::Result::OK,
            "PCM16 Oboe graph route starts");

    std::array<std::int16_t, 256U> input{};
    std::array<std::int16_t, 256U> output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        input[frame * 2U] = 16384;
        input[frame * 2U + 1U] = -16384;
    }
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const auto callback_result = host.onBothStreamsReady(
        input.data(), 128, output.data(), 128);
    count_allocations.store(false, std::memory_order_release);
    const auto callback_allocations =
        allocation_count.load(std::memory_order_relaxed) - allocations_before;
    const auto stats = host.stats();
    require(callback_result == oboe::DataCallbackResult::Continue &&
                output[0U] == 16384 && output[1U] == -16384 &&
                output[254U] == 16384 && output[255U] == -16384,
            "PCM16 is decoded once before the graph and encoded once at output");
    require(callback_allocations == 0U && stats.callbacks == 1U &&
                stats.input_frames == 128U && stats.output_frames == 128U &&
                stats.missing_input_frames == 0U &&
                stats.discarded_input_frames == 0U &&
                !graph.callback_failed(),
            "PCM16 host boundary stays allocation-free with aligned frames");
    require(host.stop_pair() == oboe::Result::OK,
            "PCM16 Oboe graph route stops");

    std::cout << "ANDROID_OBOE_PCM16 boundary_workspace_bytes="
              << host.workspace_bytes()
              << " callback_allocations=" << callback_allocations
              << " input_frames=" << stats.input_frames
              << " output_frames=" << stats.output_frames << '\n';
}

void test_nine_nam_slots_switch_gaplessly_on_wasapi_and_android_bridges() {
    using maximum_graph_test::block_rms;
    using maximum_graph_test::find_active_window;
    using maximum_graph_test::make_nine_nam_slot_document;
    using maximum_graph_test::read_reference_guitar;

    const std::filesystem::path source_root(TABLETFX_SOURCE_DIR);
    const auto model_root = source_root /
        "third_party/NeuralAmpModelerCore/example_models";
    const auto model_path = model_root / "A2.nam";
    const auto document = make_nine_nam_slot_document(
        "preset.tonegrid.nam-slots-wasapi", model_path);
    const auto guitar = read_reference_guitar();
    constexpr std::size_t kTransitionBlocks = 2U;
    constexpr std::size_t kSceneTransitions = 8U;
    const std::size_t first_frame = find_active_window(
        guitar, 1U + kTransitionBlocks * kSceneTransitions);
    require(first_frame < guitar.frames(),
            "WASAPI NAM-slot test finds active prerecorded guitar for all scenes");

    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiPresetGraphProcessor processor;
    std::string error;
    require(document.stages.size() == 13U &&
                processor.configure_initial(document, {}, runtime,
                                            model_root, error),
            "WASAPI prepares a 13-stage graph with nine NAM slots and four pedals");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::size_t source_cursor = first_frame;
    const auto next_block = [&]() {
        std::copy_n(guitar.interleaved.data() + source_cursor * 2U,
                    input.size(), input.data());
        source_cursor += 128U;
    };
    next_block();
    require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
            "initial WASAPI NAM-slot graph processes prerecorded Float32 guitar");
    std::array<float, 2U> previous{
        output[output.size() - 2U], output[output.size() - 1U]};

    bool finite_output = true;
    bool no_silent_blocks = true;
    float largest_adjacent_step = 0.0F;
    std::size_t callback_allocations = 0U;
    for (std::size_t transition = 0U; transition < kSceneTransitions;
         ++transition) {
        const std::size_t slot = transition + 2U;
        const std::string scene_id = "scene.nam.slot." + std::to_string(slot);
        require(processor.request(document, scene_id, GraphTailPolicy::cut(),
                                  model_root, error),
                "WASAPI control path prepares one selected NAM slot off callback");
        for (std::size_t block = 0U; block < kTransitionBlocks; ++block) {
            const std::size_t block_first_frame = source_cursor;
            next_block();
            const auto before =
                allocation_count.load(std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
            require(processor.process(input.data(), 2U, output.data(), 2U, 128U),
                    "WASAPI NAM-slot scene transition processes a Float32 guitar block");
            count_allocations.store(false, std::memory_order_release);
            callback_allocations += allocation_count.load(
                std::memory_order_relaxed) - before;
            double energy = 0.0;
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                for (std::size_t channel = 0U; channel < 2U; ++channel) {
                    const std::size_t sample_index = frame * 2U + channel;
                    const float sample = output[sample_index];
                    finite_output = finite_output && std::isfinite(sample);
                    energy += static_cast<double>(sample) * sample;
                    largest_adjacent_step = std::max(
                        largest_adjacent_step,
                        std::abs(sample - previous[channel]));
                    previous[channel] = sample;
                }
            }
            if (block_rms(guitar, block_first_frame, 128U) >= 0.0005) {
                no_silent_blocks = no_silent_blocks && energy > 1.0e-12;
            }
        }
        require(processor.active_scene_id() == scene_id &&
                    processor.reclaim_retired(),
                "WASAPI publishes the selected NAM slot and reclaims off callback");
    }
    require(finite_output && no_silent_blocks && largest_adjacent_step < 0.75F,
            "WASAPI NAM-slot scene changes stay audible and sample-continuous");
    require(callback_allocations == 0U,
            "WASAPI NAM-slot callbacks allocate nothing");

    WasapiPresetGraphProcessor android_graph;
    require(android_graph.configure_initial(document, {}, runtime,
                                            model_root, error),
            "Android callback contract prepares the same 13-stage NAM graph");
    AndroidGraphCallbackProbe probe{&android_graph};
    AndroidPcmFloatBridge android_bridge;
    require(android_bridge.prepare(AndroidPcmFormat::Float32,
                                   AndroidPcmFormat::Float32, 2U, 2U, 128U,
                                   android_graph_callback_probe, &probe) &&
                android_bridge.workspace_bytes() == 0U,
            "Android Float32 NAM graph route needs no conversion workspace");
    next_block();
    const auto* const endpoint_input = input.data();
    auto* const endpoint_output = output.data();
    auto android_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    android_bridge.process(input.data(), 128U, output.data(), 128U);
    count_allocations.store(false, std::memory_order_release);
    std::size_t android_callback_allocations = allocation_count.load(
        std::memory_order_relaxed) - android_allocations_before;
    require(probe.observed_input == endpoint_input &&
                probe.observed_output == endpoint_output,
            "Android endpoint Float32 buffers reach the shared graph directly");
    require(android_graph.request(document, "scene.nam.slot.9",
                                  GraphTailPolicy::cut(), model_root, error),
            "Android graph control path prepares one NAM model before handoff");
    bool android_finite = true;
    double android_energy = 0.0;
    std::array<float, 2U> android_previous{
        output[254U], output[255U]};
    float android_largest_step = 0.0F;
    for (std::size_t block = 0U; block < 2U; ++block) {
        next_block();
        android_allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        android_bridge.process(input.data(), 128U, output.data(), 128U);
        count_allocations.store(false, std::memory_order_release);
        android_callback_allocations += allocation_count.load(
            std::memory_order_relaxed) - android_allocations_before;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float sample = output[frame * 2U + channel];
                android_finite = android_finite && std::isfinite(sample);
                android_energy += static_cast<double>(sample) * sample;
                android_largest_step = std::max(
                    android_largest_step,
                    std::abs(sample - android_previous[channel]));
                android_previous[channel] = sample;
            }
        }
    }
    require(android_finite && android_energy > 1.0e-12 &&
                android_largest_step < 0.75F &&
                android_callback_allocations == 0U &&
                android_graph.active_scene_id() == "scene.nam.slot.9" &&
                android_graph.reclaim_retired(),
            "Android Float32 NAM-slot handoff stays audible, gapless, and bounded");
}

void test_oversized_callback_falls_back_to_audible_dry_audio() {
    WasapiPresetGraphProcessor processor;
    const PresetDocument preset = boost_preset("preset.block.limit", 6.0F);
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::string error;
    require(processor.configure_initial(preset, {}, runtime, error),
            "oversized callback test configures its bounded graph");
    std::array<float, 258U> input{};
    std::array<float, 258U> output{};
    for (std::size_t index = 0U; index < input.size(); ++index) {
        input[index] = 0.1F + static_cast<float>(index) * 0.0001F;
    }
    require(!processor.process(input.data(), 2U, output.data(), 2U, 129U),
            "route reports a host block larger than its prepared bound");
    require(input == output,
            "unsupported host block is dry-through instead of becoming silent");
    require(processor.callback_failed(),
            "route exposes the oversized callback as a recoverable host error");
}

void test_wasapi_calibration_profile_requires_exact_capture_identity() {
    input_calibration::ProfileStore profiles;
    const input_calibration::Profile profile{
        "wasapi/default-capture/opaque-id",
        std::string(preset_host::kWasapiCaptureChannelZeroInputKey),
        0.0, -20.76, input_calibration::ReferenceSource::manual};
    std::string error;
    require(profiles.upsert(profile, error),
            "valid endpoint calibration profile is accepted");

    WasapiRuntimeInfo runtime{};
    std::copy(profile.endpoint_key.begin(), profile.endpoint_key.end(),
              runtime.capture_endpoint_id_utf8.begin());
    runtime.capture_endpoint_id_utf8_length =
        static_cast<std::uint16_t>(profile.endpoint_key.size());
    const auto matched =
        preset_host::input_calibration_reference_for_capture(profiles, runtime);
    require(matched.has_value() && std::abs(*matched - 20.76) < 1.0e-12,
            "WASAPI calibration resolves for the exact endpoint and capture channel");

    input_calibration::ProfileStore other_channel_profiles;
    auto other_channel = profile;
    other_channel.input_key = "wasapi/capture/channel-1";
    require(other_channel_profiles.upsert(other_channel, error) &&
                !preset_host::input_calibration_reference_for_capture(
                    other_channel_profiles, runtime),
            "a profile for a different capture channel stays neutral");

    runtime.capture_endpoint_id_utf8[0] = 'x';
    require(!preset_host::input_calibration_reference_for_capture(profiles, runtime),
            "a different capture endpoint stays at neutral calibration");
    runtime.capture_endpoint_id_utf8_length = 0U;
    require(!preset_host::input_calibration_reference_for_capture(profiles, runtime),
            "missing endpoint identity stays at neutral calibration");
}

void test_wasapi_graph_loads_a_model_from_its_asset_root() {
    const std::filesystem::path source_root(TABLETFX_SOURCE_DIR);
    const auto model_root = source_root /
        "third_party/NeuralAmpModelerCore/example_models";
    const auto model_path = model_root / "A2.nam";
    const auto model_info = tabletfx::nam::inspect_nam_file(model_path);
    auto nam = boost_preset("preset.wasapi.nam", 0.0F);
    nam.stages.front() = Stage{
        "stage.nam", "nam-amp", 1U, true,
        {Parameter{"model", ParameterType::asset, std::string{"asset.nam"}},
         Parameter{"input_compensation_db", ParameterType::number, 0.0},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0},
         Parameter{"normalization_enabled", ParameterType::boolean, false},
         Parameter{"normalization_trim_db", ParameterType::number, 0.0},
         Parameter{"amp_eq_enabled", ParameterType::boolean, false}}};
    nam.assets.push_back(AssetRef{
        "asset.nam", AssetKind::nam_model, "A2.nam", model_info.file_sha256,
        AssetProvenance{"existing test fixture", "fixture terms remain external",
                        "NeuralAmpModelerCore example_models/A2.nam"}});
    std::string error;
    require(validate(nam, error),
            "NAM fixture records its exact model hash and provenance");

    const auto guitar = maximum_graph_test::read_reference_guitar();
    const std::size_t first_frame =
        maximum_graph_test::find_active_window(guitar, 2U);
    require(first_frame < guitar.frames(),
            "NAM adapter test finds two active prerecorded guitar blocks");

    WasapiPresetGraphProcessor processor;
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    const auto clean = boost_preset("preset.wasapi.clean", 0.0F);
    require(processor.configure_initial(clean, {}, runtime, error),
            "WASAPI route prepares a clean source graph");
    require(!processor.request(nam, {}, GraphTailPolicy::cut(), error),
            "asset-backed graph rejects a missing asset root");
    require(processor.active_preset_id() == clean.id &&
                processor.ready() && !processor.callback_failed(),
            "rootless request leaves clean playback active");

    std::filesystem::path preset_asset_root;
    require(preset_host::asset_root_for_preset(
                model_root / "local-preset.json", preset_asset_root, error),
            "Windows preset helper derives a root from the target preset path");
    require(preset_asset_root == std::filesystem::weakly_canonical(model_root),
            "derived preset asset root is the model directory");

    WasapiPresetGraphProcessor initial_model_processor;
    WasapiRuntimeInfo calibrated_runtime{48000U, 128U, 2U, 2U};
    const std::string endpoint_key = "wasapi/calibration-test-endpoint";
    std::copy(endpoint_key.begin(), endpoint_key.end(),
              calibrated_runtime.capture_endpoint_id_utf8.begin());
    calibrated_runtime.capture_endpoint_id_utf8_length =
        static_cast<std::uint16_t>(endpoint_key.size());
    input_calibration::ProfileStore profiles;
    const input_calibration::Profile profile{
        endpoint_key,
        std::string(preset_host::kWasapiCaptureChannelZeroInputKey),
        0.0, -20.76, input_calibration::ReferenceSource::manual};
    require(profiles.upsert(profile, error),
            "NAM calibration fixture stores a local endpoint profile");
    const auto calibration_reference =
        preset_host::input_calibration_reference_for_capture(
            profiles, calibrated_runtime);
    require(calibration_reference.has_value(),
            "WASAPI host resolves the exact endpoint calibration profile");
    require(initial_model_processor.configure_initial(
                nam, {}, calibrated_runtime, preset_asset_root, error,
                calibration_reference),
            "Windows host can prepare a saved NAM preset at startup");
    auto compensated_nam = nam;
    auto compensation = std::find_if(
        compensated_nam.stages.front().parameters.begin(),
        compensated_nam.stages.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "input_compensation_db";
        });
    require(compensation != compensated_nam.stages.front().parameters.end(),
            "NAM test preset contains its separate user compensation control");
    std::get<double>(compensation->value) = 6.0;
    WasapiPresetGraphProcessor equivalent_compensation_processor;
    require(equivalent_compensation_processor.configure_initial(
                compensated_nam, {}, runtime, preset_asset_root, error),
            "explicit compensation prepares through the same WASAPI graph");
    std::array<float, 256U> initial_input{};
    std::array<float, 256U> initial_output{};
    std::array<float, 256U> compensation_output{};
    const std::size_t initial_offset = first_frame * 2U;
    std::copy_n(guitar.interleaved.data() + initial_offset,
                initial_input.size(), initial_input.data());
    require(initial_model_processor.process(initial_input.data(), 2U,
                                            initial_output.data(), 2U, 128U),
            "initial saved NAM graph processes the float32 guitar input");
    require(equivalent_compensation_processor.process(
                initial_input.data(), 2U, compensation_output.data(), 2U, 128U),
            "explicit compensation graph processes the same float32 guitar input");
    require(initial_output == compensation_output,
            "matched interface calibration equals the existing NAM input-gain control");
    double initial_energy = 0.0;
    for (const float sample : initial_output) {
        require(std::isfinite(sample), "initial NAM output remains finite");
        initial_energy += static_cast<double>(sample) * sample;
    }
    require(initial_energy > 1.0e-8,
            "initial saved NAM graph produces audible output");

    const std::size_t memory_before = processor.memory_bytes();
    require(processor.request(nam, {}, GraphTailPolicy::cut(),
                             preset_asset_root, error),
            "WASAPI graph prepares the model inside its preset asset root");
    const std::size_t transition_memory = processor.memory_bytes();
    require(transition_memory > memory_before,
            "prepared NAM transition memory includes both active graphs");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    bool callback_ok = true;
    bool finite_output = true;
    double output_energy = 0.0;
    double minimum_block_energy = std::numeric_limits<double>::infinity();
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 2U; ++block) {
        const std::size_t offset =
            (first_frame + block * 128U) * 2U;
        std::copy_n(guitar.interleaved.data() + offset, input.size(), input.data());
        callback_ok = processor.process(input.data(), 2U, output.data(), 2U, 128U) &&
                      callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            const double square = static_cast<double>(sample) * sample;
            output_energy += square;
            block_energy += square;
        }
        minimum_block_energy = std::min(minimum_block_energy, block_energy);
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output && output_energy > 1.0e-8 &&
                minimum_block_energy > 1.0e-8,
            "asset-root NAM switch has no silent 128-frame block");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "WASAPI callbacks allocate nothing during the NAM graph handoff");
    require(processor.active_preset_id() == nam.id &&
                !processor.callback_failed(),
            "NAM preset becomes active after a 256-frame graph crossfade");
    require(processor.reclaim_retired(),
            "outgoing NAM source graph is reclaimed outside the callback");
}

} // namespace

void* operator new(const std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (track_audio_thread_allocations) {
        audio_thread_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* const memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* const memory) noexcept { std::free(memory); }
void operator delete(void* const memory, const std::size_t) noexcept {
    std::free(memory);
}

int main() {
    try {
        test_startup_dry_passthrough_and_channel_mapping();
        test_global_gain_controls_are_available_on_the_wasapi_route();
        test_expression_controller_reaches_wasapi_graph_without_callback_work();
        test_gapless_live_preset_switch_has_no_callback_allocations();
        test_mbc_peak_maximize_preset_switch_on_wasapi();
        test_gapless_scene_switch_has_no_callback_allocations();
        test_maximum_graph_switch_and_effect_bypass_with_local_guitar();
        test_wasapi_cabinet_ir_asset_graph_with_local_guitar();
        test_concurrent_callback_and_graph_reclamation();
        test_effect_on_off_switches_keep_audio_continuous();
        test_wasapi_float32_route_switches_envelope_wah_voice_without_gap();
        test_android_float_boundary_runs_gapless_preset_scene_graph();
        test_android_oboe_adapter_runs_the_actual_preset_graph();
        test_android_oboe_adapter_limits_pcm16_conversion_to_the_boundary();
        test_nine_nam_slots_switch_gaplessly_on_wasapi_and_android_bridges();
        test_oversized_callback_falls_back_to_audible_dry_audio();
        test_wasapi_calibration_profile_requires_exact_capture_identity();
        test_wasapi_graph_loads_a_model_from_its_asset_root();
        std::cout << "WASAPI preset graph processor tests passed\n";
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
