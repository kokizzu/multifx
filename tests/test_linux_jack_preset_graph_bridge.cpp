#include "tabletfx/audio/linux_jack_preset_graph_bridge.hpp"
#include "tabletfx/audio/wasapi_session_recorder.hpp"
#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"
#include "tabletfx/nam/model_library.hpp"
#include "tabletfx/nam/model_library_preset_attachment.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"
#include "linux_jack_preset_host_support.hpp"
#include "preset_graph_test_support.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <new>
#include <numeric>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocations{0U};

void note_allocation() noexcept {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocations.fetch_add(1U, std::memory_order_relaxed);
    }
}

bool expect(const bool condition, const char* label) {
    if (!condition) std::fprintf(stderr, "LINUX_JACK_PRESET_GRAPH_FAIL %s\n", label);
    return condition;
}

class ScopedTempDirectory final {
public:
    explicit ScopedTempDirectory(const char* label)
        : path_(std::filesystem::temp_directory_path() /
                (std::string("multifx-") + label + "-" +
                 std::to_string(std::chrono::steady_clock::now()
                                    .time_since_epoch().count()))) {}
    ~ScopedTempDirectory() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }
    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }
private:
    std::filesystem::path path_;
};

Stage clean_boost(const double gain_db) {
    Stage stage;
    stage.id = "stage.clean";
    stage.effect_id = "clean-boost";
    stage.effect_version = 1U;
    stage.enabled = true;
    stage.parameters.push_back(
        Parameter{"gain_db", ParameterType::number, gain_db});
    return stage;
}

PresetDocument boost_preset(const std::string& id, const double gain_db) {
    PresetDocument document;
    document.id = id;
    document.name = "Linux JACK graph bridge test";
    document.routing.input_layout = ChannelLayout::stereo;
    document.routing.output_layout = ChannelLayout::stereo;
    document.stages.push_back(clean_boost(gain_db));
    return document;
}

PresetDocument delay_preset(const std::string& id) {
    PresetDocument document;
    document.id = id;
    document.name = "Linux JACK delay-tail policy test";
    document.routing.input_layout = ChannelLayout::stereo;
    document.routing.output_layout = ChannelLayout::stereo;
    Stage delay;
    delay.id = "stage.delay";
    delay.effect_id = "delay";
    delay.effect_version = 1U;
    delay.enabled = true;
    delay.parameters = {
        Parameter{"time_ms", ParameterType::number, 100.0},
        Parameter{"feedback", ParameterType::number, 0.5},
        Parameter{"mix", ParameterType::number, 0.5},
    };
    document.stages.push_back(std::move(delay));
    return document;
}

std::size_t percentile_index(const std::size_t count,
                             const unsigned percentile) noexcept {
    if (count == 0U) return 0U;
    return std::min(count - 1U, (count * percentile) / 100U);
}

bool test_prerecorded_guitar_scene_switch() {
#ifndef TABLETFX_SOURCE_DIR
    return expect(false, "build defines the source directory for the local guitar fixture");
#else
    const auto path = std::string(TABLETFX_SOURCE_DIR) +
        "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar;
    try {
        guitar = tabletfx::read_wav(path);
    } catch (const std::exception& error) {
        std::fprintf(stderr, "Could not load local prerecorded guitar: %s\n",
                     error.what());
        return false;
    }
    constexpr std::size_t kBenchmarkStartFrame = 24000U;
    constexpr std::uint32_t kBlockFrames = 128U;
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    guitar.frames() > kBenchmarkStartFrame + kBlockFrames,
                "load local stereo 48 kHz Guitar-TECHS DI recording")) {
        return false;
    }

    auto document = boost_preset("preset.jack.guitar", 0.0);
    Scene lift;
    lift.id = "scene.lift";
    lift.name = "Lift";
    lift.overrides.push_back(SceneOverride{
        "stage.clean", true,
        {Parameter{"gain_db", ParameterType::number, 12.0}}});
    document.scenes.push_back(std::move(lift));

    constexpr std::size_t kCapacityFrames = 512U;
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    if (!expect(bridge.prepare(document, {}, guitar.sample_rate, guitar.channels,
                               kCapacityFrames, error),
                "prepare graph and interleaving workspaces before callbacks")) {
        if (!error.empty()) std::fprintf(stderr, "prepare: %s\n", error.c_str());
        return false;
    }
    if (!expect(bridge.ready() && bridge.active_preset_id() == document.id &&
                    bridge.active_scene_id().empty(),
                "initial preset is prepared on the control thread")) {
        return false;
    }

    std::array<std::vector<float>, 2U> input_planes{
        std::vector<float>(guitar.frames()),
        std::vector<float>(guitar.frames())};
    std::array<std::vector<float>, 2U> output_planes{
        std::vector<float>(guitar.frames(), 0.0F),
        std::vector<float>(guitar.frames(), 0.0F)};
    for (std::size_t frame = 0U; frame < guitar.frames(); ++frame) {
        input_planes[0][frame] = guitar.interleaved[frame * 2U];
        input_planes[1][frame] = guitar.interleaved[frame * 2U + 1U];
    }

    // A malformed replacement must be rejected before any active-state change.
    auto unsupported = boost_preset("preset.unsupported", 0.0);
    unsupported.stages.front().effect_id = "not-implemented";
    if (!expect(!bridge.request(unsupported, {}, GraphTailPolicy::cut(), error) &&
                    bridge.active_preset_id() == document.id &&
                    !bridge.callback_failed(),
                "unsupported replacement leaves the active graph and callback healthy")) {
        return false;
    }

    std::size_t offset = 12000U;
    std::array<const float*, 2U> inputs{
        input_planes[0].data() + offset,
        input_planes[1].data() + offset};
    std::array<float*, 2U> outputs{
        output_planes[0].data() + offset,
        output_planes[1].data() + offset};
    bridge.process(inputs, outputs, kBlockFrames);
    bool base_exact = true;
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        base_exact = base_exact &&
            std::abs(output_planes[0][offset + frame] -
                     input_planes[0][offset + frame]) < 1.0e-6F &&
            std::abs(output_planes[1][offset + frame] -
                     input_planes[1][offset + frame]) < 1.0e-6F;
    }
    if (!expect(base_exact,
                "planar/interleaved float32 host movement preserves neutral gain exactly")) {
        return false;
    }

    if (!expect(bridge.request(document, "scene.lift", GraphTailPolicy::cut(), error),
                "request a prepared scene without touching the process callback")) {
        if (!error.empty()) std::fprintf(stderr, "scene request: %s\n", error.c_str());
        return false;
    }

    ScopedTempDirectory recording_directory("linux-jack-switch-recording");
    PairedSessionRecorder recorder;
    if (!expect(recorder.configure_route(guitar.sample_rate, guitar.channels,
                                         guitar.channels) &&
                    recorder.start_recording(recording_directory.path(), error),
                "start paired capture before the graph scene transition")) {
        return false;
    }

    float largest_adjacent_delta = 0.0F;
    std::array<float, 2U> previous{
        output_planes[0][offset + kBlockFrames - 1U],
        output_planes[1][offset + kBlockFrames - 1U]};
    double input_energy = 0.0;
    double output_energy = 0.0;
    std::size_t nonzero_input_samples = 0U;
    std::array<double, 4U> block_energy{};
    const std::size_t switch_offset = offset + kBlockFrames;
    const std::size_t transition_frames = 4U * kBlockFrames;
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool process_ok = true;
    for (std::size_t block = 0U; block < 4U; ++block) {
        offset = switch_offset + block * kBlockFrames;
        inputs = {input_planes[0].data() + offset,
                  input_planes[1].data() + offset};
        outputs = {output_planes[0].data() + offset,
                   output_planes[1].data() + offset};
        bridge.process(inputs, outputs, kBlockFrames);
        const std::array<const float*, 2U> processed_planes{
            outputs[0], outputs[1]};
        recorder.append_planar_block(
            inputs.data(), guitar.channels, processed_planes.data(),
            guitar.channels, kBlockFrames);
        process_ok = process_ok && !bridge.callback_failed();
        for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
            double sample_energy = 0.0;
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const auto index = offset + frame;
                const float input = input_planes[channel][index];
                const float output = output_planes[channel][index];
                process_ok = process_ok && std::isfinite(output);
                if (std::abs(input) > 1.0e-5F) {
                    process_ok = process_ok && std::abs(output) > 1.0e-6F;
                    ++nonzero_input_samples;
                }
                input_energy += static_cast<double>(input) * input;
                output_energy += static_cast<double>(output) * output;
                sample_energy += static_cast<double>(output) * output;
                largest_adjacent_delta = std::max(
                    largest_adjacent_delta,
                    std::abs(output - previous[channel]));
                previous[channel] = output;
            }
            block_energy[block] += sample_energy;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const auto callback_allocations = allocations.load(std::memory_order_relaxed);
    if (!expect(process_ok && nonzero_input_samples > 100U,
                "recorded-guitar graph scene switch remains finite and gap-free")) {
        return false;
    }
    if (!expect(callback_allocations == 0U,
                "scene handoff and host planar/float32 bridge allocate nothing on callbacks")) {
        return false;
    }
    if (!expect(largest_adjacent_delta < 0.5F,
                "prepared scene handoff stays within the recorded-guitar continuity bound")) {
        std::fprintf(stderr, "largest_adjacent_delta=%.9g\n",
                     largest_adjacent_delta);
        return false;
    }
    for (const auto energy : block_energy) {
        if (!expect(energy > 1.0e-8,
                    "every graph-switch callback block retains audible guitar energy")) {
            return false;
        }
    }
    if (!expect(bridge.active_preset_id() == document.id &&
                    bridge.active_scene_id() == "scene.lift" &&
                    bridge.reclaim_retired(),
                "control thread observes and reclaims the completed scene handoff")) {
        return false;
    }

    recorder.audio_stopped();
    const bool recorder_completed =
        recorder.wait_for_completion(std::chrono::seconds(5));
    const auto recording_stats = recorder.stats();
    bool recording_pair_ok = false;
    if (recorder_completed) {
        try {
            const auto paths = recorder.output_paths();
            const auto recorded_dry = tabletfx::read_wav(paths[0]);
            const auto recorded_processed = tabletfx::read_wav(paths[1]);
            recording_pair_ok =
                recorded_dry.sample_rate == guitar.sample_rate &&
                recorded_processed.sample_rate == guitar.sample_rate &&
                recorded_dry.channels == guitar.channels &&
                recorded_processed.channels == guitar.channels &&
                recorded_dry.frames() == transition_frames &&
                recorded_processed.frames() == transition_frames &&
                recording_stats.frames == transition_frames &&
                recording_stats.dropped_frames == 0U;
            for (std::size_t frame = 0U;
                 frame < transition_frames && recording_pair_ok; ++frame) {
                const std::size_t source_frame = switch_offset + frame;
                for (std::size_t channel = 0U; channel < guitar.channels;
                     ++channel) {
                    const std::size_t sample = frame * guitar.channels + channel;
                    const float dry = input_planes[channel][source_frame];
                    const float processed = output_planes[channel][source_frame];
                    recording_pair_ok =
                        recording_pair_ok &&
                        std::abs(recorded_dry.interleaved[sample] - dry) <=
                            1.1F / 32768.0F &&
                        std::abs(recorded_processed.interleaved[sample] -
                                 processed) <= 1.1F / 32768.0F;
                }
            }
        } catch (...) {
            recording_pair_ok = false;
        }
    }
    if (!expect(recorder_completed && recording_pair_ok,
                "paired JACK take preserves exact dry/output alignment across every scene-switch block")) {
        return false;
    }

    const double deadline_ns =
        static_cast<double>(kBlockFrames) * 1.0e9 / guitar.sample_rate;
    std::vector<std::uint64_t> durations_ns;
    constexpr std::size_t kWarmupCallbacks = 64U;
    constexpr std::size_t kMeasuredCallbacks = 2000U;
    durations_ns.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        offset = kBenchmarkStartFrame +
            (callback * kBlockFrames) %
                (guitar.frames() - kBlockFrames - kBenchmarkStartFrame);
        inputs = {input_planes[0].data() + offset,
                  input_planes[1].data() + offset};
        outputs = {output_planes[0].data() + offset,
                   output_planes[1].data() + offset};
        const auto start = std::chrono::steady_clock::now();
        bridge.process(inputs, outputs, kBlockFrames);
        const auto stop = std::chrono::steady_clock::now();
        if (callback >= kWarmupCallbacks) {
            durations_ns.push_back(static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                    .count()));
        }
    }
    if (!expect(!bridge.callback_failed(),
                "benchmarked preset graph remains callback-safe")) {
        return false;
    }
    std::sort(durations_ns.begin(), durations_ns.end());
    const double p50 = static_cast<double>(durations_ns[
        percentile_index(durations_ns.size(), 50U)]);
    const double p95 = static_cast<double>(durations_ns[
        percentile_index(durations_ns.size(), 95U)]);
    const double p99 = static_cast<double>(durations_ns[
        percentile_index(durations_ns.size(), 99U)]);
    const auto p999_index = std::min(
        durations_ns.size() - 1U, (durations_ns.size() * 999U) / 1000U);
    const double p999 = static_cast<double>(durations_ns[
        p999_index]);
    const auto deadline_misses = static_cast<std::size_t>(std::count_if(
        durations_ns.begin(), durations_ns.end(),
        [deadline_ns](const std::uint64_t duration) {
            return static_cast<double>(duration) > deadline_ns;
        }));
    std::printf(
        "LINUX_JACK_PRESET_GRAPH rate_hz=%u block_frames=%u channels=%u "
        "warmup_callbacks=%zu measured_callbacks=%zu deadline_ns=%.1f "
        "p50_ns=%.1f p95_ns=%.1f p99_ns=%.1f p999_ns=%.1f max_ns=%llu "
        "p50_percent=%.5f p95_percent=%.5f p99_percent=%.5f "
        "p999_percent=%.5f max_percent=%.5f deadline_misses=%zu "
        "transition_input_rms=%.8f transition_output_rms=%.8f "
        "max_adjacent_delta=%.8f workspace_bytes=%zu total_known_bytes=%zu "
        "callback_allocations=%zu\n",
        guitar.sample_rate, kBlockFrames, guitar.channels, kWarmupCallbacks,
        kMeasuredCallbacks, deadline_ns, p50, p95, p99, p999,
        static_cast<unsigned long long>(durations_ns.back()),
        100.0 * p50 / deadline_ns, 100.0 * p95 / deadline_ns,
        100.0 * p99 / deadline_ns, 100.0 * p999 / deadline_ns,
        100.0 * static_cast<double>(durations_ns.back()) / deadline_ns,
        deadline_misses,
        std::sqrt(input_energy / (transition_frames * 2.0)),
        std::sqrt(output_energy / (transition_frames * 2.0)),
        largest_adjacent_delta, bridge.workspace_bytes(), bridge.memory_bytes(),
        callback_allocations);
    return true;
#endif
}

bool test_prerecorded_guitar_cabinet_library_handoff() {
#ifndef TABLETFX_SOURCE_DIR
    return expect(false, "build defines the source directory for the local guitar fixture");
#else
    const auto guitar_path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar;
    try {
        guitar = tabletfx::read_wav(guitar_path);
    } catch (const std::exception& exception) {
        std::fprintf(stderr, "Could not load local prerecorded guitar: %s\n",
                     exception.what());
        return false;
    }
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    guitar.frames() > 13000U,
                "Cabinet IR handoff uses the local stereo Guitar-TECHS DI recording")) {
        return false;
    }

    const auto temporary = std::filesystem::temp_directory_path() /
        ("multifx-linux-cabinet-handoff-" +
         std::to_string(std::chrono::steady_clock::now()
                            .time_since_epoch().count()));
    const auto cleanup = [&temporary]() {
        std::error_code ignored;
        std::filesystem::remove_all(temporary, ignored);
    };
    try {
        const auto user_root = temporary / "user";
        std::filesystem::create_directories(user_root);
        const auto write_ir = [](const std::filesystem::path& path,
                                 const float gain) {
            tabletfx::AudioBuffer ir;
            ir.sample_rate = 48000U;
            ir.channels = 1U;
            ir.interleaved.assign(2048U, 0.0F);
            ir.interleaved[0U] = gain;
            ir.interleaved[73U] = gain * 0.2F;
            tabletfx::write_wav_float32(path, ir);
        };
        write_ir(user_root / "a.wav", 0.45F);
        write_ir(user_root / "b.wav", 0.60F);
        const auto library = scan_cabinet_ir_library(user_root, {});
        if (!expect(library.complete && library.entries.size() == 2U,
                    "fresh library scan has two safe selectable local IR entries")) {
            cleanup();
            return false;
        }

        PresetDocument initial;
        initial.id = "preset.linux-cabinet-handoff";
        initial.name = "Linux Cabinet IR handoff test";
        initial.routing.input_layout = ChannelLayout::stereo;
        initial.routing.output_layout = ChannelLayout::stereo;
        initial.stages.push_back(Stage{
            "stage.cabinet", "cabinet-ir", 1U, false,
            {Parameter{"ir", ParameterType::asset, std::string("asset.old")}}});
        initial.assets.push_back(AssetRef{
            "asset.old", AssetKind::impulse_response,
            "cabinet-ir/old.wav", std::string(64U, '0'),
            AssetProvenance{"Local test", "CC0", "Test fixture"}});
        Scene active_scene;
        active_scene.id = "scene.cabinet-on";
        active_scene.name = "Cabinet on";
        active_scene.overrides.push_back(SceneOverride{
            "stage.cabinet", true,
            {Parameter{"ir", ParameterType::asset, std::string("asset.old")}}});
        initial.scenes.push_back(active_scene);
        Scene alternate_scene = active_scene;
        alternate_scene.id = "scene.cabinet-alt";
        alternate_scene.name = "Cabinet alternate";
        initial.scenes.push_back(alternate_scene);
        const auto asset_root = temporary / "preset-assets";
        const auto first = attach_cabinet_ir_library_entry(
            library, library.entries[0U], initial, asset_root);
        if (!expect(first.committed,
                    "first fresh Cabinet IR selection attaches transactionally")) {
            cleanup();
            return false;
        }

        LinuxJackPresetGraphBridge bridge;
        std::string error;
        if (!expect(bridge.prepare(initial, active_scene.id, guitar.sample_rate,
                                   guitar.channels, 512U, asset_root, error),
                    "prepare the selected IR graph in a named scene before processing audio")) {
            if (!error.empty()) std::fprintf(stderr, "prepare: %s\n", error.c_str());
            cleanup();
            return false;
        }
        const auto stable_memory = bridge.memory_bytes();

        auto rejected = initial;
        const auto unchanged = rejected;
        const auto bad_selection = attach_cabinet_ir_library_entry(
            library, CabinetIrLibraryCollection::user, "../escape.wav",
            rejected, asset_root);
        if (!expect(!bad_selection.committed && rejected == unchanged &&
                        bridge.active_preset_id() == initial.id &&
                        bridge.active_scene_id() == active_scene.id,
                    "unsafe failed selection preserves preset and active graph state")) {
            cleanup();
            return false;
        }

        PresetDocument replacement;
        std::string replacement_scene;
        if (!expect(tabletfx::audio::linux_jack::prepare_cabinet_ir_selection(
                        library, library.entries[1U], initial, active_scene.id,
                        asset_root, replacement, replacement_scene, error),
                    "prepare the next Cabinet IR from the base while retaining the live scene")) {
            if (!error.empty()) std::fprintf(stderr, "attach: %s\n", error.c_str());
            cleanup();
            return false;
        }
        const auto base_ir = std::find_if(
            replacement.stages.front().parameters.begin(),
            replacement.stages.front().parameters.end(),
            [](const auto& parameter) { return parameter.id == "ir"; });
        const auto second_asset = std::find_if(
            replacement.assets.begin(), replacement.assets.end(),
            [&](const auto& asset) { return asset.id ==
                (base_ir == replacement.stages.front().parameters.end()
                     ? std::string{} : std::get<std::string>(base_ir->value)); });
        std::size_t updated_scene_references = 0U;
        bool every_scene_uses_selected_ir = true;
        for (const auto& scene : replacement.scenes) {
            for (const auto& override_value : scene.overrides) {
                if (override_value.stage_id != "stage.cabinet") continue;
                const auto scene_ir = std::find_if(
                    override_value.parameters.begin(),
                    override_value.parameters.end(),
                    [](const auto& parameter) { return parameter.id == "ir"; });
                if (scene_ir == override_value.parameters.end() ||
                    base_ir == replacement.stages.front().parameters.end() ||
                    scene_ir->value != base_ir->value) {
                    every_scene_uses_selected_ir = false;
                } else {
                    ++updated_scene_references;
                }
            }
        }
        if (!expect(replacement_scene == active_scene.id &&
                        bridge.active_scene_id() == active_scene.id &&
                        base_ir != replacement.stages.front().parameters.end() &&
                        second_asset != replacement.assets.end() &&
                        updated_scene_references == replacement.scenes.size() &&
                        every_scene_uses_selected_ir,
                    "live selection retains the named scene and updates every base/scene IR reference")) {
            cleanup();
            return false;
        }
        if (!expect(bridge.request(replacement, replacement_scene,
                                   GraphTailPolicy::cut(), asset_root, error),
                    "prepare the next selected Cabinet IR graph on the named scene")) {
            if (!error.empty()) std::fprintf(stderr, "request: %s\n", error.c_str());
            cleanup();
            return false;
        }
        const auto overlap_memory = bridge.memory_bytes();

        constexpr std::size_t block_frames = 128U;
        std::array<float, block_frames> input_left{};
        std::array<float, block_frames> input_right{};
        std::array<float, block_frames> output_left{};
        std::array<float, block_frames> output_right{};
        std::array<const float*, 2U> inputs{input_left.data(), input_right.data()};
        std::array<float*, 2U> outputs{output_left.data(), output_right.data()};
        std::size_t cursor = 12000U;
        float previous_left = 0.0F;
        float previous_right = 0.0F;
        float largest_step = 0.0F;
        bool finite_and_audible = true;
        allocations.store(0U, std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < 16U; ++block) {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const auto source = (cursor + frame) % guitar.frames();
                input_left[frame] = guitar.interleaved[source * 2U];
                input_right[frame] = guitar.interleaved[source * 2U + 1U];
            }
            cursor += block_frames;
            bridge.process(inputs, outputs, block_frames);
            double energy = 0.0;
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                finite_and_audible = finite_and_audible &&
                    std::isfinite(output_left[frame]) &&
                    std::isfinite(output_right[frame]);
                energy += static_cast<double>(output_left[frame]) * output_left[frame] +
                          static_cast<double>(output_right[frame]) * output_right[frame];
                largest_step = std::max(largest_step,
                    std::abs(output_left[frame] - previous_left));
                largest_step = std::max(largest_step,
                    std::abs(output_right[frame] - previous_right));
                previous_left = output_left[frame];
                previous_right = output_right[frame];
            }
            finite_and_audible = finite_and_audible && energy > 1.0e-10;
        }
        count_allocations.store(false, std::memory_order_release);
        const auto callback_allocations = allocations.load(std::memory_order_relaxed);
        const bool handoff_ok = finite_and_audible && largest_step < 0.75F &&
            callback_allocations == 0U && !bridge.callback_failed() &&
            bridge.active_preset_id() == replacement.id &&
            bridge.active_scene_id() == active_scene.id &&
            bridge.reclaim_retired();

        constexpr std::size_t measured_callbacks = 2000U;
        constexpr std::size_t warmup_callbacks = 128U;
        constexpr std::size_t overlap_transitions = 64U;
        constexpr std::size_t overlap_callbacks_per_transition = 2U;
        const double deadline_ns = static_cast<double>(block_frames) * 1.0e9 /
                                   static_cast<double>(guitar.sample_rate);
        const auto measure_steady = [&](LinuxJackPresetGraphBridge& route,
                                        const char* const state) {
            std::vector<std::uint64_t> durations;
            durations.reserve(measured_callbacks);
            std::array<float, block_frames> input_l{};
            std::array<float, block_frames> input_r{};
            std::array<float, block_frames> output_l{};
            std::array<float, block_frames> output_r{};
            std::array<const float*, 2U> route_inputs{
                input_l.data(), input_r.data()};
            std::array<float*, 2U> route_outputs{
                output_l.data(), output_r.data()};
            std::size_t source_frame = 12000U;
            bool audio_ok = true;
            allocations.store(0U, std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
            for (std::size_t callback = 0U;
                 callback < warmup_callbacks + measured_callbacks; ++callback) {
                for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                    const auto source = (source_frame + frame) % guitar.frames();
                    input_l[frame] = guitar.interleaved[source * 2U];
                    input_r[frame] = guitar.interleaved[source * 2U + 1U];
                }
                source_frame = (source_frame + block_frames) % guitar.frames();
                const auto start = std::chrono::steady_clock::now();
                route.process(route_inputs, route_outputs,
                              static_cast<std::uint32_t>(block_frames));
                const auto stop = std::chrono::steady_clock::now();
                if (callback >= warmup_callbacks) {
                    durations.push_back(static_cast<std::uint64_t>(
                        std::chrono::duration_cast<std::chrono::nanoseconds>(
                            stop - start).count()));
                }
                double energy = 0.0;
                for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                    audio_ok = audio_ok && std::isfinite(output_l[frame]) &&
                               std::isfinite(output_r[frame]);
                    energy += static_cast<double>(output_l[frame]) * output_l[frame] +
                              static_cast<double>(output_r[frame]) * output_r[frame];
                }
                audio_ok = audio_ok && energy > 1.0e-10;
            }
            count_allocations.store(false, std::memory_order_release);
            const auto route_allocations =
                allocations.load(std::memory_order_relaxed);
            std::sort(durations.begin(), durations.end());
            const double p50 = static_cast<double>(durations[
                percentile_index(durations.size(), 50U)]);
            const double p95 = static_cast<double>(durations[
                percentile_index(durations.size(), 95U)]);
            const double p99 = static_cast<double>(durations[
                percentile_index(durations.size(), 99U)]);
            const auto misses = static_cast<std::size_t>(std::count_if(
                durations.begin(), durations.end(), [deadline_ns](const auto ns) {
                    return static_cast<double>(ns) > deadline_ns;
                }));
            std::printf("LINUX_CABINET_DSP state=%s rate_hz=%u block_frames=%zu "
                        "warmup_callbacks=%zu measured_callbacks=%zu "
                        "deadline_ns=%.1f p50_ns=%.1f p95_ns=%.1f p99_ns=%.1f "
                        "max_ns=%llu p50_percent=%.5f p95_percent=%.5f "
                        "p99_percent=%.5f max_percent=%.5f deadline_misses=%zu "
                        "callback_allocations=%zu audio_ok=%s\n",
                        state, guitar.sample_rate, block_frames, warmup_callbacks,
                        measured_callbacks, deadline_ns, p50, p95, p99,
                        static_cast<unsigned long long>(durations.back()),
                        100.0 * p50 / deadline_ns, 100.0 * p95 / deadline_ns,
                        100.0 * p99 / deadline_ns,
                        100.0 * static_cast<double>(durations.back()) / deadline_ns,
                        misses, route_allocations, audio_ok ? "true" : "false");
            return audio_ok && route_allocations == 0U &&
                   !route.callback_failed();
        };

        auto bypassed = initial;
        bypassed.scenes.clear();
        LinuxJackPresetGraphBridge bypass_bridge;
        if (!expect(bypass_bridge.prepare(
                        bypassed, {}, guitar.sample_rate, guitar.channels,
                        512U, asset_root, error),
                    "prepare the existing Cabinet IR stage bypassed for comparison")) {
            if (!error.empty()) std::fprintf(stderr, "bypass prepare: %s\n", error.c_str());
            cleanup();
            return false;
        }
        const bool bypass_benchmark_ok = measure_steady(bypass_bridge, "bypassed");
        const bool active_benchmark_ok = measure_steady(bridge, "active");

        std::array<float, block_frames> overlap_input_l{};
        std::array<float, block_frames> overlap_input_r{};
        std::array<float, block_frames> overlap_output_l{};
        std::array<float, block_frames> overlap_output_r{};
        std::array<const float*, 2U> overlap_inputs{
            overlap_input_l.data(), overlap_input_r.data()};
        std::array<float*, 2U> overlap_outputs{
            overlap_output_l.data(), overlap_output_r.data()};
        std::vector<std::uint64_t> overlap_durations;
        overlap_durations.reserve(overlap_transitions *
                                  overlap_callbacks_per_transition);
        std::size_t overlap_callback_allocations = 0U;
        std::size_t overlap_deadline_misses = 0U;
        std::size_t overlap_source_frame = 12000U;
        std::size_t maximum_overlap_memory = overlap_memory;
        bool overlap_audio_ok = true;
        float overlap_previous_left = previous_left;
        float overlap_previous_right = previous_right;
        float overlap_largest_step = largest_step;
        allocations.store(0U, std::memory_order_relaxed);
        for (std::size_t transition = 0U;
             transition < overlap_transitions; ++transition) {
            const auto& candidate = transition % 2U == 0U ? initial : replacement;
            if (!bridge.request(candidate, active_scene.id, GraphTailPolicy::cut(),
                                asset_root, error)) {
                overlap_audio_ok = false;
                if (!error.empty()) std::fprintf(stderr, "overlap request: %s\n", error.c_str());
                break;
            }
            maximum_overlap_memory = std::max(maximum_overlap_memory,
                                              bridge.memory_bytes());
            count_allocations.store(true, std::memory_order_release);
            for (std::size_t block = 0U;
                 block < overlap_callbacks_per_transition; ++block) {
                for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                    const auto source = (overlap_source_frame + frame) % guitar.frames();
                    overlap_input_l[frame] = guitar.interleaved[source * 2U];
                    overlap_input_r[frame] = guitar.interleaved[source * 2U + 1U];
                }
                overlap_source_frame =
                    (overlap_source_frame + block_frames) % guitar.frames();
                const auto start = std::chrono::steady_clock::now();
                bridge.process(overlap_inputs, overlap_outputs,
                               static_cast<std::uint32_t>(block_frames));
                const auto stop = std::chrono::steady_clock::now();
                const auto duration = static_cast<std::uint64_t>(
                    std::chrono::duration_cast<std::chrono::nanoseconds>(
                        stop - start).count());
                overlap_durations.push_back(duration);
                if (static_cast<double>(duration) > deadline_ns) {
                    ++overlap_deadline_misses;
                }
                double energy = 0.0;
                for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                    const float left = overlap_output_l[frame];
                    const float right = overlap_output_r[frame];
                    overlap_audio_ok = overlap_audio_ok && std::isfinite(left) &&
                                       std::isfinite(right);
                    energy += static_cast<double>(left) * left +
                              static_cast<double>(right) * right;
                    overlap_largest_step = std::max(overlap_largest_step,
                        std::abs(left - overlap_previous_left));
                    overlap_largest_step = std::max(overlap_largest_step,
                        std::abs(right - overlap_previous_right));
                    overlap_previous_left = left;
                    overlap_previous_right = right;
                }
                overlap_audio_ok = overlap_audio_ok && energy > 1.0e-10 &&
                                   !bridge.callback_failed();
            }
            count_allocations.store(false, std::memory_order_release);
            if (!overlap_audio_ok || !bridge.reclaim_retired()) {
                overlap_audio_ok = false;
                break;
            }
        }
        overlap_callback_allocations = allocations.load(std::memory_order_relaxed);
        std::sort(overlap_durations.begin(), overlap_durations.end());
        const auto overlap_percentile = [&](const unsigned percentile) {
            return overlap_durations.empty() ? 0.0 : static_cast<double>(
                overlap_durations[percentile_index(overlap_durations.size(),
                                                   percentile)]);
        };
        const double overlap_p50 = overlap_percentile(50U);
        const double overlap_p95 = overlap_percentile(95U);
        const double overlap_p99 = overlap_percentile(99U);
        const auto overlap_max = overlap_durations.empty()
            ? 0U : overlap_durations.back();
        std::printf("LINUX_CABINET_DSP state=prepared-overlap transitions=%zu "
                    "measured_callbacks=%zu deadline_ns=%.1f p50_ns=%.1f "
                    "p95_ns=%.1f p99_ns=%.1f max_ns=%llu p50_percent=%.5f "
                    "p95_percent=%.5f p99_percent=%.5f max_percent=%.5f "
                    "deadline_misses=%zu overlap_graph_bytes=%zu "
                    "callback_allocations=%zu largest_adjacent_step=%.8f "
                    "audio_ok=%s\n",
                    overlap_transitions, overlap_durations.size(), deadline_ns,
                    overlap_p50, overlap_p95, overlap_p99,
                    static_cast<unsigned long long>(overlap_max),
                    100.0 * overlap_p50 / deadline_ns,
                    100.0 * overlap_p95 / deadline_ns,
                    100.0 * overlap_p99 / deadline_ns,
                    100.0 * static_cast<double>(overlap_max) / deadline_ns,
                    overlap_deadline_misses, maximum_overlap_memory,
                    overlap_callback_allocations, overlap_largest_step,
                    overlap_audio_ok ? "true" : "false");
        std::printf("LINUX_CABINET_IR_HANDOFF stable_graph_bytes=%zu "
                    "prepared_overlap_bytes=%zu reclaimed_graph_bytes=%zu "
                    "callback_allocations=%zu largest_adjacent_step=%.8f\n",
                    stable_memory, overlap_memory, bridge.memory_bytes(),
                    callback_allocations, largest_step);
        cleanup();
        return expect(handoff_ok && bypass_benchmark_ok && active_benchmark_ok &&
                          overlap_audio_ok && overlap_callback_allocations == 0U &&
                          overlap_largest_step < 0.75F &&
                          overlap_durations.size() ==
                              overlap_transitions * overlap_callbacks_per_transition,
                      "prerecorded guitar Cabinet IR switch stays audible, bounded, allocation-free, and reclaims off callback");
    } catch (const std::exception& exception) {
        cleanup();
        std::fprintf(stderr, "Cabinet handoff fixture failed: %s\n",
                     exception.what());
        return false;
    }
#endif
}

bool test_capture_calibration_requires_exact_selected_ports() {
    using tabletfx::audio::input_calibration::Profile;
    using tabletfx::audio::input_calibration::ProfileStore;
    using tabletfx::audio::input_calibration::ReferenceSource;

    ProfileStore profiles;
    std::string error;
    if (!expect(profiles.upsert(Profile{
                    "system:capture_1", "jack/capture/channel-0",
                    0.0, -20.76, ReferenceSource::manual}, error) &&
                profiles.upsert(Profile{
                    "system:capture_2", "jack/capture/channel-1",
                    0.0, -20.76, ReferenceSource::manual}, error),
                "store exact local profiles for both explicitly selected JACK ports")) {
        return false;
    }

    const std::array<std::string, 1U> mono_ports{"system:capture_1"};
    const auto mono_reference =
        tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
            profiles, mono_ports, false, 1U);
    if (!expect(mono_reference.has_value() &&
                    std::abs(*mono_reference - 20.76) < 1.0e-12,
                "exact explicitly selected mono capture port resolves its profile")) {
        return false;
    }

    const std::array<std::string, 2U> stereo_ports{
        "system:capture_1", "system:capture_2"};
    const std::array<std::string, 1U> unknown_port{"system:capture_unknown"};
    if (!expect(
            !tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
                profiles, unknown_port, false, 1U).has_value(),
            "an unknown explicit capture port stays at neutral calibration")) {
        return false;
    }
    if (!expect(
            tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
                profiles, stereo_ports, false, 2U).has_value(),
            "stereo route resolves only when both channel profiles match")) {
        return false;
    }
    if (!expect(
            !tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
                profiles, stereo_ports, true, 2U).has_value(),
            "automatic JACK routing never selects a persistent calibration profile")) {
        return false;
    }
    if (!expect(
            !tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
                profiles, std::span<const std::string>(stereo_ports.data(), 1U),
                false, 2U).has_value(),
            "a missing explicitly routed stereo channel stays neutral")) {
        return false;
    }

    auto mismatched_right = Profile{
        "system:capture_2", "jack/capture/channel-1",
        0.0, -19.0, ReferenceSource::manual};
    if (!expect(profiles.upsert(mismatched_right, error),
                "store a valid but different right-channel calibration")) {
        return false;
    }
    return expect(
        !tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
            profiles, stereo_ports, false, 2U).has_value(),
        "different per-channel references stay neutral because the NAM runtime uses one scalar");
}

bool test_mbc_peak_maximize_saved_preset_switch_on_linux_jack() {
    using namespace maximum_graph_test;
    const auto guitar = read_reference_guitar();
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    guitar.frames() > 48000U * 4U,
                "Linux JACK MBC preset test uses local stereo guitar DI")) {
        return false;
    }

    PresetDocument document;
    document.id = "preset.jack.mbc-peak";
    document.name = "Linux JACK Multiband Compressor preset";
    document.routing.input_layout = ChannelLayout::stereo;
    document.routing.output_layout = ChannelLayout::stereo;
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
        Parameter{"low_threshold_db", ParameterType::number, -18.0},
        Parameter{"low_ratio", ParameterType::number, 1.0},
        Parameter{"low_knee_db", ParameterType::number, 6.0},
        Parameter{"low_attack_ms", ParameterType::number, 10.0},
        Parameter{"low_release_ms", ParameterType::number, 100.0},
        Parameter{"low_level_db", ParameterType::number, 0.0},
        Parameter{"low_detector", ParameterType::choice, std::string("rms")},
        Parameter{"low_muted", ParameterType::boolean, false},
        Parameter{"mid_threshold_db", ParameterType::number, -18.0},
        Parameter{"mid_ratio", ParameterType::number, 1.0},
        Parameter{"mid_knee_db", ParameterType::number, 6.0},
        Parameter{"mid_attack_ms", ParameterType::number, 10.0},
        Parameter{"mid_release_ms", ParameterType::number, 100.0},
        Parameter{"mid_level_db", ParameterType::number, 0.0},
        Parameter{"mid_detector", ParameterType::choice, std::string("rms")},
        Parameter{"mid_muted", ParameterType::boolean, false},
        Parameter{"high_threshold_db", ParameterType::number, -18.0},
        Parameter{"high_ratio", ParameterType::number, 1.0},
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
        Parameter{"low_harmonic_mode", ParameterType::choice, std::string("clean")},
        Parameter{"mid_harmonic_mode", ParameterType::choice, std::string("clean")},
        Parameter{"high_harmonic_mode", ParameterType::choice, std::string("clean")}};
    document.stages.push_back(mbc);
    Scene scene;
    scene.id = "scene.mbc.max";
    scene.name = "MBC Max";
    scene.overrides.push_back(SceneOverride{
        "stage.mbc", true,
        {Parameter{"peak_maximize", ParameterType::boolean, true},
         Parameter{"mix", ParameterType::number, 0.0},
         Parameter{"mid_harmonic_mode", ParameterType::choice,
                   std::string("dist3")}}});
    document.scenes.push_back(scene);
    Scene alternate_scene;
    alternate_scene.id = "scene.mbc.alternate";
    alternate_scene.name = "Alternate MBC";
    alternate_scene.overrides.push_back(SceneOverride{
        "stage.mbc", std::nullopt,
        {Parameter{"cross_band_link", ParameterType::number, 0.2}}});
    document.scenes.push_back(std::move(alternate_scene));

    std::string json;
    std::string error;
    PresetDocument loaded;
    if (!expect(serialize(document, json, error) &&
                    parse(json, loaded, error) && loaded == document,
                "Linux JACK loads native schema-v11 MBC preset round-trip")) {
        if (!error.empty()) std::fprintf(stderr, "native preset: %s\n", error.c_str());
        return false;
    }
    auto profile_document = loaded;
    auto unrelated_stage = clean_boost(0.0);
    unrelated_stage.id = "stage.clean";
    profile_document.stages.push_back(unrelated_stage);
    const auto profile_scene_before_apply = std::find_if(
        profile_document.scenes.begin(), profile_document.scenes.end(),
        [](const Scene& item) { return item.id == "scene.mbc.max"; });
    if (!expect(profile_scene_before_apply != profile_document.scenes.end(),
                "profile preservation fixture has its target scene")) {
        return false;
    }
    profile_scene_before_apply->overrides.push_back(SceneOverride{
        "stage.clean", false,
        {Parameter{"gain_db", ParameterType::number, -6.0}}});
    const auto unrelated_stage_before = profile_document.stages.back();
    const auto unrelated_override_before = profile_scene_before_apply->overrides.back();
    const auto before_unknown_profile = profile_document;
    if (!expect(!tabletfx::audio::linux_jack::
                    apply_multiband_compressor_profile(
                        profile_document, "scene.mbc.max", "stage.mbc",
                        "unknown-profile", error) &&
                    profile_document == before_unknown_profile,
                "unknown project profile is rejected without changing the saved graph")) {
        return false;
    }
    const auto base_mbc_before_profile = profile_document.stages.front();
    if (!expect(tabletfx::audio::linux_jack::apply_multiband_compressor_profile(
                    profile_document, "scene.mbc.max", "stage.mbc", "parallel-density",
                    error) &&
                    profile_document.stages.front() == base_mbc_before_profile,
                "Linux profile selection adds a complete scene-specific MBC snapshot")) {
        if (!error.empty()) std::fprintf(stderr, "MBC profile: %s\n", error.c_str());
        return false;
    }
    const auto selected_scene = std::find_if(
        profile_document.scenes.begin(), profile_document.scenes.end(), [](const Scene& item) {
            return item.id == "scene.mbc.max";
        });
    if (!expect(selected_scene != profile_document.scenes.end(),
                "profile target scene remains present")) {
        return false;
    }
    const auto selected_override = std::find_if(
        selected_scene->overrides.begin(), selected_scene->overrides.end(),
        [](const auto& item) { return item.stage_id == "stage.mbc"; });
    if (!expect(selected_override != selected_scene->overrides.end() &&
                    selected_override->enabled == std::optional<bool>(true) &&
                    selected_override->parameters.size() == 38U,
                "profile selection keeps the MBC enabled override and stores all 38 typed values")) {
        return false;
    }
    const auto profile_parameter = [&selected_override](
        const std::string_view id) -> const Parameter* {
        const auto found = std::find_if(
            selected_override->parameters.begin(),
            selected_override->parameters.end(), [id](const Parameter& item) {
                return item.id == id;
            });
        return found == selected_override->parameters.end() ? nullptr : &*found;
    };
    const auto low_mid = profile_parameter("low_mid_crossover_hz");
    const auto mid_high = profile_parameter("mid_high_crossover_hz");
    const auto low_ratio = profile_parameter("low_ratio");
    const auto mix = profile_parameter("mix");
    const auto link = profile_parameter("cross_band_link");
    if (!expect(low_mid != nullptr && mid_high != nullptr && low_ratio != nullptr &&
                    mix != nullptr && link != nullptr &&
                    low_mid->type == ParameterType::number &&
                    mid_high->type == ParameterType::number &&
                    low_ratio->type == ParameterType::number &&
                    mix->type == ParameterType::number &&
                    link->type == ParameterType::number &&
                    std::get_if<double>(&low_mid->value) != nullptr &&
                    std::get_if<double>(&mid_high->value) != nullptr &&
                    std::get_if<double>(&low_ratio->value) != nullptr &&
                    std::get_if<double>(&mix->value) != nullptr &&
                    std::get_if<double>(&link->value) != nullptr &&
                    *std::get_if<double>(&low_mid->value) == 160.0 &&
                    *std::get_if<double>(&mid_high->value) == 2400.0 &&
                    *std::get_if<double>(&low_ratio->value) == 4.0 &&
                    *std::get_if<double>(&mix->value) == static_cast<double>(0.68F) &&
                    *std::get_if<double>(&link->value) == static_cast<double>(0.45F),
                "scene snapshot receives the selected project's complete MBC settings")) {
        return false;
    }
    if (!expect(tabletfx::audio::linux_jack::apply_multiband_compressor_profile(
                    profile_document, {}, "stage.mbc", "low-anchor", error),
                "base profile selection leaves scene profiles independently stored")) {
        if (!error.empty()) std::fprintf(stderr, "base MBC profile: %s\n", error.c_str());
        return false;
    }
    const auto base_low_mid = std::find_if(
        profile_document.stages.front().parameters.begin(),
        profile_document.stages.front().parameters.end(), [](const Parameter& item) {
            return item.id == "low_mid_crossover_hz";
        });
    const auto selected_scene_after_base = std::find_if(
        profile_document.scenes.begin(), profile_document.scenes.end(), [](const Scene& item) {
            return item.id == "scene.mbc.max";
        });
    if (!expect(selected_scene_after_base != profile_document.scenes.end(),
                "scene remains present after base selection")) {
        return false;
    }
    const auto selected_override_after_base = std::find_if(
        selected_scene_after_base->overrides.begin(),
        selected_scene_after_base->overrides.end(), [](const auto& item) {
            return item.stage_id == "stage.mbc";
        });
    if (!expect(selected_override_after_base !=
                    selected_scene_after_base->overrides.end(),
                "scene profile remains present after base selection")) {
        return false;
    }
    const auto scene_low_mid = std::find_if(
        selected_override_after_base->parameters.begin(),
        selected_override_after_base->parameters.end(),
        [](const Parameter& item) { return item.id == "low_mid_crossover_hz"; });
    if (!expect(base_low_mid != profile_document.stages.front().parameters.end() &&
                    scene_low_mid != selected_override_after_base->parameters.end() &&
                    std::get_if<double>(&base_low_mid->value) != nullptr &&
                    std::get_if<double>(&scene_low_mid->value) != nullptr &&
                    *std::get_if<double>(&base_low_mid->value) == 130.0 &&
                    *std::get_if<double>(&scene_low_mid->value) == 160.0,
                "base and scene MBC profiles remain distinct and correctly applied")) {
        return false;
    }
    const auto alternate_scene_after_profile = std::find_if(
        profile_document.scenes.begin(), profile_document.scenes.end(), [](const Scene& item) {
            return item.id == "scene.mbc.alternate";
        });
    if (!expect(alternate_scene_after_profile != profile_document.scenes.end(),
                "alternate scene remains present after profile updates")) {
        return false;
    }
    const auto alternate_override = std::find_if(
        alternate_scene_after_profile->overrides.begin(),
        alternate_scene_after_profile->overrides.end(),
        [](const SceneOverride& item) { return item.stage_id == "stage.mbc"; });
    if (!expect(alternate_override != alternate_scene_after_profile->overrides.end(),
                "alternate scene's MBC override remains present")) {
        return false;
    }
    const auto alternate_link = std::find_if(
        alternate_override->parameters.begin(), alternate_override->parameters.end(),
        [](const Parameter& item) { return item.id == "cross_band_link"; });
    if (!expect(alternate_link != alternate_override->parameters.end() &&
                    std::get_if<double>(&alternate_link->value) != nullptr &&
                    *std::get_if<double>(&alternate_link->value) == 0.2,
                "base and selected-scene profile updates preserve a different scene override")) {
        return false;
    }
    const auto unrelated_stage_after = std::find_if(
        profile_document.stages.begin(), profile_document.stages.end(),
        [](const Stage& item) { return item.id == "stage.clean"; });
    const auto scene_with_unrelated_override = std::find_if(
        profile_document.scenes.begin(), profile_document.scenes.end(),
        [](const Scene& item) { return item.id == "scene.mbc.max"; });
    if (!expect(unrelated_stage_after != profile_document.stages.end() &&
                    *unrelated_stage_after == unrelated_stage_before &&
                    scene_with_unrelated_override != profile_document.scenes.end(),
                "profile updates preserve an unrelated effect stage and target-scene override")) {
        return false;
    }
    const auto unrelated_override_after = std::find_if(
        scene_with_unrelated_override->overrides.begin(),
        scene_with_unrelated_override->overrides.end(),
        [](const SceneOverride& item) { return item.stage_id == "stage.clean"; });
    if (!expect(unrelated_override_after != scene_with_unrelated_override->overrides.end() &&
                    *unrelated_override_after == unrelated_override_before,
                "unrelated stage override remains unchanged through both profile updates")) {
        return false;
    }
    if (!expect(loaded == document,
                "profile tests leave the graph-transition regression fixture unchanged")) {
        return false;
    }

    constexpr std::size_t block_frames = 128U;
    std::array<float, block_frames> input_left{};
    std::array<float, block_frames> input_right{};
    std::array<float, block_frames> output_left{};
    std::array<float, block_frames> output_right{};
    std::array<const float*, 2U> inputs{
        input_left.data(), input_right.data()};
    std::array<float*, 2U> outputs{
        output_left.data(), output_right.data()};
    std::size_t cursor = 48000U * 4U;
    const auto fill_input = [&]() {
        if (cursor + block_frames > guitar.frames()) cursor = 0U;
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            input_left[frame] = guitar.interleaved[(cursor + frame) * 2U];
            input_right[frame] = guitar.interleaved[(cursor + frame) * 2U + 1U];
        }
        cursor += block_frames;
    };

    LinuxJackPresetGraphBridge bridge;
    if (!expect(bridge.prepare(loaded, {}, 48000U, 2U, 512U, error),
                "Linux JACK prepares imported MBC preset before callbacks")) {
        if (!error.empty()) std::fprintf(stderr, "prepare: %s\n", error.c_str());
        return false;
    }
    fill_input();
    bridge.process(inputs, outputs, block_frames);
    if (!expect(!bridge.callback_failed(),
                "Linux JACK MBC Off preset processes initial guitar block")) {
        return false;
    }
    if (!expect(bridge.request(loaded, "scene.mbc.max",
                               GraphTailPolicy::cut(), error),
                "Linux JACK prepares the MBC Peak Maximize scene off callback")) {
        if (!error.empty()) std::fprintf(stderr, "scene request: %s\n", error.c_str());
        return false;
    }

    float previous_left = output_left.back();
    float previous_right = output_right.back();
    float largest_step = 0.0F;
    bool no_silent_blocks = true;
    bool finite = true;
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        bridge.process(inputs, outputs, block_frames);
        double energy = 0.0;
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            finite = finite && std::isfinite(output_left[frame]) &&
                     std::isfinite(output_right[frame]);
            energy += static_cast<double>(output_left[frame]) * output_left[frame] +
                      static_cast<double>(output_right[frame]) * output_right[frame];
            largest_step = std::max(largest_step,
                std::abs(output_left[frame] - previous_left));
            largest_step = std::max(largest_step,
                std::abs(output_right[frame] - previous_right));
            previous_left = output_left[frame];
            previous_right = output_right[frame];
        }
        no_silent_blocks = no_silent_blocks && energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    if (!expect(!bridge.callback_failed() && finite && no_silent_blocks &&
                    largest_step < 0.75F,
                "Linux JACK MBC preset/scene transition remains audible and bounded")) {
        return false;
    }
    if (!expect(allocations.load(std::memory_order_relaxed) == 0U,
                "Linux JACK MBC callback uses no processing allocations")) {
        return false;
    }
    if (!expect(bridge.active_scene_id() == "scene.mbc.max" &&
                    bridge.reclaim_retired(),
                "Linux JACK Peak Maximize scene activates and retires off callback")) {
        return false;
    }

    PresetDocument profiled = loaded;
    if (!expect(tabletfx::audio::linux_jack::apply_multiband_compressor_profile(
                    profiled, "scene.mbc.max", "stage.mbc", "parallel-density",
                    error),
                "Linux JACK prepares an active-scene MBC profile snapshot")) {
        if (!error.empty()) std::fprintf(stderr, "MBC profile: %s\n", error.c_str());
        return false;
    }
    if (!expect(bridge.request(profiled, "scene.mbc.max",
                               GraphTailPolicy::cut(), error),
                "Linux JACK prepares the selected MBC profile graph off callback")) {
        if (!error.empty()) std::fprintf(stderr, "MBC profile graph: %s\n", error.c_str());
        return false;
    }
    previous_left = output_left.back();
    previous_right = output_right.back();
    largest_step = 0.0F;
    no_silent_blocks = true;
    finite = true;
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        bridge.process(inputs, outputs, block_frames);
        double energy = 0.0;
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            finite = finite && std::isfinite(output_left[frame]) &&
                     std::isfinite(output_right[frame]);
            energy += static_cast<double>(output_left[frame]) * output_left[frame] +
                      static_cast<double>(output_right[frame]) * output_right[frame];
            largest_step = std::max(largest_step,
                std::abs(output_left[frame] - previous_left));
            largest_step = std::max(largest_step,
                std::abs(output_right[frame] - previous_right));
            previous_left = output_left[frame];
            previous_right = output_right[frame];
        }
        no_silent_blocks = no_silent_blocks && energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    if (!expect(!bridge.callback_failed() && finite && no_silent_blocks &&
                    largest_step < 0.75F,
                "Linux JACK profile handoff remains finite, audible, and bounded")) {
        return false;
    }
    if (!expect(allocations.load(std::memory_order_relaxed) == 0U,
                "Linux JACK MBC profile handoff allocates nothing in callbacks")) {
        return false;
    }
    if (!expect(bridge.active_scene_id() == "scene.mbc.max" &&
                    bridge.reclaim_retired(),
                "Linux JACK profile scene activates and retires off callback")) {
        return false;
    }

    PresetDocument disabled = loaded;
    disabled.id = "preset.jack.mbc-off";
    disabled.scenes.clear();
    if (!expect(bridge.request(disabled, {}, GraphTailPolicy::cut(), error),
                "Linux JACK prepares MBC and Peak Maximize bypass")) {
        return false;
    }
    bool disabled_no_silent_blocks = true;
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        bridge.process(inputs, outputs, block_frames);
        const double energy = std::inner_product(
            output_left.begin(), output_left.end(), output_left.begin(), 0.0) +
            std::inner_product(output_right.begin(), output_right.end(),
                               output_right.begin(), 0.0);
        disabled_no_silent_blocks = disabled_no_silent_blocks &&
                                    !bridge.callback_failed() && energy > 1.0e-9;
    }
    return expect(disabled_no_silent_blocks && bridge.reclaim_retired(),
                  "Linux JACK MBC stage and Peak Maximize switch Off without a gap");
}

bool test_maximum_graph_preset_and_effect_switches_on_prerecorded_guitar() {
    using namespace maximum_graph_test;
    const auto guitar = read_reference_guitar();
    constexpr std::size_t kTransitionBlocks = 4U;
    constexpr std::size_t kTransitions = 3U;
    const std::size_t source_start = find_active_window(
        guitar, 1U + kTransitionBlocks * kTransitions);
    if (!expect(source_start < guitar.frames(),
                "local guitar has active frames across all maximum-graph switches")) {
        return false;
    }

    auto first = make_document("preset.jack.max-a", 3.0);
    auto second = make_document("preset.jack.max-b", 3.5);
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    if (!expect(first.stages.size() == 13U && second.stages.size() == 13U &&
                    bridge.prepare(first, {}, guitar.sample_rate, guitar.channels,
                                   kBlockFrames, error),
                "prepare the full 13-stage JACK graph off callback")) {
        if (!error.empty()) std::fprintf(stderr, "prepare: %s\n", error.c_str());
        return false;
    }

    std::array<float, kBlockFrames> input_left{};
    std::array<float, kBlockFrames> input_right{};
    std::array<float, kBlockFrames> output_left{};
    std::array<float, kBlockFrames> output_right{};
    const std::array<const float*, 2U> inputs{
        input_left.data(), input_right.data()};
    const std::array<float*, 2U> outputs{
        output_left.data(), output_right.data()};
    std::size_t source_cursor = source_start;
    double current_input_rms = 0.0;
    const auto next_input = [&]() {
        double square_sum = 0.0;
        for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
            const std::size_t source_frame = source_cursor + frame;
            input_left[frame] = guitar.interleaved[source_frame * kChannels];
            input_right[frame] =
                guitar.interleaved[source_frame * kChannels + 1U];
            square_sum += static_cast<double>(input_left[frame]) * input_left[frame];
            square_sum += static_cast<double>(input_right[frame]) * input_right[frame];
        }
        current_input_rms = std::sqrt(
            square_sum / static_cast<double>(kBlockFrames * kChannels));
        source_cursor += kBlockFrames;
    };
    next_input();
    bridge.process(inputs, outputs, kBlockFrames);
    if (!expect(!bridge.callback_failed(),
                "initial maximum graph callback accepts local guitar Float32")) {
        return false;
    }
    std::array<float, kChannels> previous{
        output_left.back(), output_right.back()};

    std::size_t stable_memory = bridge.memory_bytes();
    const auto exercise_transition = [&](
        const PresetDocument& target, const std::string_view scene_id) {
        if (!expect(bridge.request(target, scene_id, GraphTailPolicy::cut(), error),
                    "prepare a full-graph preset or effect switch on control thread")) {
            if (!error.empty()) std::fprintf(stderr, "request: %s\n", error.c_str());
            return false;
        }
        const std::size_t overlap_memory = bridge.memory_bytes();
        if (!expect(overlap_memory > stable_memory,
                    "JACK reports both graphs while a maximum-size replacement is pending")) {
            return false;
        }

        allocations.store(0U, std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        bool finite_output = true;
        bool no_silent_blocks = true;
        std::size_t active_blocks = 0U;
        float largest_adjacent_delta = 0.0F;
        for (std::size_t block = 0U; block < kTransitionBlocks; ++block) {
            next_input();
            bridge.process(inputs, outputs, kBlockFrames);
            finite_output = finite_output && !bridge.callback_failed();
            double output_square_sum = 0.0;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                const std::array<float, kChannels> samples{
                    output_left[frame], output_right[frame]};
                for (std::size_t channel = 0U; channel < kChannels; ++channel) {
                    const float sample = samples[channel];
                    finite_output = finite_output && std::isfinite(sample);
                    output_square_sum += static_cast<double>(sample) * sample;
                    largest_adjacent_delta = std::max(
                        largest_adjacent_delta,
                        std::abs(sample - previous[channel]));
                    previous[channel] = sample;
                }
            }
            if (current_input_rms >= 0.0005) {
                ++active_blocks;
                const double block_rms = std::sqrt(
                    output_square_sum /
                    static_cast<double>(kBlockFrames * kChannels));
                no_silent_blocks = no_silent_blocks && block_rms > 1.0e-6;
            }
        }
        count_allocations.store(false, std::memory_order_release);
        if (!expect(finite_output && active_blocks == kTransitionBlocks &&
                        no_silent_blocks,
                    "13-stage JACK preset/effect transition has audible finite blocks")) {
            return false;
        }
        if (!expect(largest_adjacent_delta < 0.75F,
                    "13-stage JACK transition stays within the sample-step bound")) {
            std::fprintf(stderr, "max_adjacent_delta=%.9g\n",
                         largest_adjacent_delta);
            return false;
        }
        if (!expect(allocations.load(std::memory_order_relaxed) == 0U,
                    "JACK maximum-graph callbacks allocate nothing")) {
            return false;
        }
        if (!expect(bridge.active_preset_id() == target.id &&
                        bridge.active_scene_id() == scene_id &&
                        bridge.reclaim_retired(),
                    "JACK activates the requested preset/scene and reclaims off callback")) {
            return false;
        }
        stable_memory = bridge.memory_bytes();
        return expect(stable_memory < overlap_memory,
                      "JACK releases the outgoing graph after control-thread reclaim");
    };

    return exercise_transition(second, {}) &&
           exercise_transition(first, kEffectOffScene) &&
           exercise_transition(first, {});
}

struct NamCallbackMeasurement {
    std::uint64_t p95_ns = 0U;
    std::uint64_t maximum_ns = 0U;
    std::size_t deadline_misses = 0U;
    std::size_t warmup_allocations = 0U;
    std::size_t measured_allocations = 0U;
    bool callbacks_ok = false;
};

NamCallbackMeasurement measure_nam_steady_callbacks(
    LinuxJackPresetGraphBridge& bridge, const tabletfx::AudioBuffer& guitar,
    const std::size_t first_frame, const std::size_t warmup_callbacks,
    const std::size_t measured_callbacks) {
    constexpr std::uint32_t kBlockFrames = 128U;
    std::array<float, kBlockFrames> input_left{};
    std::array<float, kBlockFrames> input_right{};
    std::array<float, kBlockFrames> output_left{};
    std::array<float, kBlockFrames> output_right{};
    std::vector<std::uint64_t> durations_ns(measured_callbacks);
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callbacks_ok = true;
    const auto process_block = [&](const std::size_t callback) {
        const std::size_t audio_frame = first_frame + callback * kBlockFrames;
        for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
            const auto sample = (audio_frame + frame) * 2U;
            input_left[frame] = guitar.interleaved[sample];
            input_right[frame] = guitar.interleaved[sample + 1U];
        }
        const auto start = std::chrono::steady_clock::now();
        bridge.process({input_left.data(), input_right.data()},
                       {output_left.data(), output_right.data()}, kBlockFrames);
        const auto finish = std::chrono::steady_clock::now();
        callbacks_ok = callbacks_ok && !bridge.callback_failed();
        return static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start)
                .count());
    };
    for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
        (void)process_block(callback);
    }
    const auto warmup_allocations = allocations.load(std::memory_order_relaxed);
    allocations.store(0U, std::memory_order_relaxed);
    const auto deadline_ns = static_cast<double>(kBlockFrames) * 1.0e9 /
                             static_cast<double>(guitar.sample_rate);
    std::size_t deadline_misses = 0U;
    std::uint64_t maximum_ns = 0U;
    for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
        const auto duration_ns = process_block(warmup_callbacks + callback);
        durations_ns[callback] = duration_ns;
        maximum_ns = std::max(maximum_ns, duration_ns);
        if (static_cast<double>(duration_ns) > deadline_ns) ++deadline_misses;
    }
    count_allocations.store(false, std::memory_order_release);
    const auto measured_allocations = allocations.load(std::memory_order_relaxed);
    std::sort(durations_ns.begin(), durations_ns.end());
    return NamCallbackMeasurement{
        durations_ns[percentile_index(durations_ns.size(), 95U)],
        maximum_ns, deadline_misses, warmup_allocations,
        measured_allocations, callbacks_ok};
}

std::size_t enabled_nam_stages(const PresetDocument& document,
                               const std::string_view scene_id) {
    std::size_t enabled = 0U;
    for (const auto& stage : document.stages) {
        if (stage.effect_id != "nam-amp") continue;
        bool stage_enabled = stage.enabled;
        if (!scene_id.empty()) {
            const auto scene = std::find_if(
                document.scenes.begin(), document.scenes.end(),
                [scene_id](const Scene& item) { return item.id == scene_id; });
            if (scene == document.scenes.end()) return 0U;
            const auto override_value = std::find_if(
                scene->overrides.begin(), scene->overrides.end(),
                [&stage](const SceneOverride& item) {
                    return item.stage_id == stage.id;
                });
            if (override_value != scene->overrides.end() &&
                override_value->enabled.has_value()) {
                stage_enabled = *override_value->enabled;
            }
        }
        if (stage_enabled) ++enabled;
    }
    return enabled;
}

bool test_linux_nam_library_saved_stage_assignment() {
#ifndef TABLETFX_SOURCE_DIR
    return expect(false, "build defines the source directory for the NAM fixture");
#else
    const std::filesystem::path source_root(TABLETFX_SOURCE_DIR);
    const auto source_model = source_root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    if (!expect(std::filesystem::is_regular_file(source_model),
                "use the repository-local A2 NAM model for the Linux assignment test")) {
        return false;
    }

    const auto fixture_root = std::filesystem::temp_directory_path() /
        ("multifx-linux-nam-assignment-" +
         std::to_string(std::chrono::steady_clock::now()
                            .time_since_epoch().count()));
    std::error_code filesystem_error;
    if (!expect(std::filesystem::create_directory(fixture_root, filesystem_error) &&
                    !filesystem_error,
                "create an isolated temporary NAM assignment fixture")) {
        return false;
    }
    struct FixtureCleanup final {
        std::filesystem::path path;
        ~FixtureCleanup() {
            std::error_code ignored;
            std::filesystem::remove_all(path, ignored);
        }
    } cleanup{fixture_root};

    const auto preset_root = fixture_root / "preset";
    if (!expect(std::filesystem::create_directory(preset_root),
                "create the sibling preset and asset directory")) {
        return false;
    }
    const auto preset_model = preset_root / "A2.nam";
    std::filesystem::copy_file(source_model, preset_model,
                               std::filesystem::copy_options::none,
                               filesystem_error);
    if (!expect(!filesystem_error,
                "copy the local NAM fixture beside the temporary preset")) {
        return false;
    }

    const auto library_root = fixture_root / "nam-library";
    const auto imported = tabletfx::nam::import_user_nam_model(
        library_root, 2U, source_model, "Linux assignment fixture");
    if (!expect(imported.committed && imported.entry.slot_index == 2U,
                "import the local model into explicit library slot three")) {
        if (!imported.error.empty()) std::fprintf(stderr, "NAM import: %s\n",
                                                  imported.error.c_str());
        return false;
    }
    const auto& embedded_metadata = imported.entry.inspection.metadata;
    const auto nam_library_path =
        imported.entry.relative_path.generic_string();
    const bool safe_relative_path = !imported.entry.relative_path.is_absolute() &&
        nam_library_path.size() <= 256U &&
        std::all_of(imported.entry.relative_path.begin(),
                    imported.entry.relative_path.end(), [](const auto& component) {
                        return component != ".." && component != ".";
                    });
    if (!expect(imported.entry.sha256.size() == 64U &&
                    safe_relative_path && !imported.entry.relative_path.empty() &&
                    imported.entry.byte_length <= 32U * 1024U * 1024U &&
                    tabletfx::nam::calibration_metadata_status(
                        embedded_metadata) ==
                        tabletfx::nam::CalibrationMetadataStatus::Partial &&
                    embedded_metadata.input_level_dbu.has_value() &&
                    std::abs(*embedded_metadata.input_level_dbu - 14.76) < 1.0e-9 &&
                    !embedded_metadata.output_level_dbu.has_value(),
                "imported library entry exposes bounded path/bytes and partial embedded level metadata")) {
        return false;
    }
    std::printf(
        "LINUX_JACK_NAM_LIBRARY slot=%zu path=%s sha256=%s bytes=%llu "
        "calibration=Partial input_dbu=%.2f output_dbu=missing\n",
        imported.entry.slot_index + 1U, nam_library_path.c_str(),
        imported.entry.sha256.c_str(),
        static_cast<unsigned long long>(imported.entry.byte_length),
        *embedded_metadata.input_level_dbu);
    const auto refresh = tabletfx::nam::scan_user_nam_model_library(
        library_root, {});
    if (!expect(refresh.committed && refresh.snapshot.complete &&
                    refresh.snapshot.entries.size() == 1U,
                "select only from a complete fresh exact-hash library scan")) {
        if (!refresh.error.empty()) std::fprintf(stderr, "NAM scan: %s\n",
                                                refresh.error.c_str());
        return false;
    }

    auto initial = maximum_graph_test::make_nine_nam_slot_document(
        "preset.linux-nam-assignment", preset_model);
    const auto input_path = preset_root / "input.preset.json";
    const auto output_path = preset_root / "assigned.preset.json";
    std::string error;
    if (!expect(tabletfx::audio::preset::save_atomic(
                    input_path, initial, nullptr, error),
                "save the original preset before exact-hash assignment")) {
        if (!error.empty()) std::fprintf(stderr, "save input: %s\n", error.c_str());
        return false;
    }

    auto rejected = initial;
    const auto unchanged = rejected;
    auto stale_entry = refresh.snapshot.entries.front();
    stale_entry.sha256.front() = stale_entry.sha256.front() == '0' ? '1' : '0';
    const auto failed_attachment =
        tabletfx::nam::attach_user_nam_model_library_entry(
            refresh.snapshot, stale_entry, "stage.nam.slot.1", rejected,
            preset_root);
    if (!expect(!failed_attachment.committed && rejected == unchanged &&
                    !std::filesystem::exists(preset_root / "nam-models"),
                "stale exact-hash assignment rolls back without changing the document or assets")) {
        if (!failed_attachment.error.empty()) {
            std::fprintf(stderr, "stale attachment: %s\n",
                         failed_attachment.error.c_str());
        }
        return false;
    }

    auto assigned = initial;
    const auto attached = tabletfx::nam::attach_user_nam_model_library_entry(
        refresh.snapshot, refresh.snapshot.entries.front(),
        "stage.nam.slot.1", assigned, preset_root);
    if (!expect(attached.committed &&
                    attached.asset.sha256 == imported.entry.sha256,
                "assign the freshly scanned slot using its exact whole-file hash")) {
        if (!attached.error.empty()) std::fprintf(stderr, "attach: %s\n",
                                                  attached.error.c_str());
        return false;
    }
    for (const auto& scene : assigned.scenes) {
        if (!expect(enabled_nam_stages(assigned, scene.id) == 1U,
                    "model assignment preserves exactly one active NAM stage per scene")) {
            return false;
        }
    }
    if (!expect(enabled_nam_stages(assigned, {}) == 1U,
                "model assignment preserves one active NAM stage in the base preset")) {
        return false;
    }

    if (!expect(tabletfx::audio::preset::validate_save_as_destination(
                    output_path, {input_path}, error) &&
                    tabletfx::audio::preset::save_as_file(
                        output_path, assigned, {input_path}, error),
                "save the assignment to a new sibling preset without replacing its source")) {
        if (!error.empty()) std::fprintf(stderr, "save as: %s\n", error.c_str());
        return false;
    }
    PresetDocument reloaded_input;
    PresetDocument reloaded_output;
    if (!expect(tabletfx::audio::preset::load_file(input_path, reloaded_input, error) &&
                    tabletfx::audio::preset::load_file(output_path, reloaded_output,
                                                       error) &&
                    reloaded_input == initial && reloaded_output == assigned,
                "reload both presets and verify the source is unchanged")) {
        if (!error.empty()) std::fprintf(stderr, "reload assigned preset: %s\n",
                                         error.c_str());
        return false;
    }
    const auto assigned_stage = std::find_if(
        reloaded_output.stages.begin(), reloaded_output.stages.end(),
        [](const Stage& stage) { return stage.id == "stage.nam.slot.1"; });
    if (!expect(assigned_stage != reloaded_output.stages.end(),
                "reloaded preset retains the explicitly selected NAM stage")) {
        return false;
    }
    const auto model_parameter = std::find_if(
        assigned_stage->parameters.begin(), assigned_stage->parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "model"; });
    if (!expect(model_parameter != assigned_stage->parameters.end(),
                "reloaded NAM stage has a model AssetRef")) {
        return false;
    }
    const auto selected_asset = std::find_if(
        reloaded_output.assets.begin(), reloaded_output.assets.end(),
        [&model_parameter](const AssetRef& asset) {
            return asset.id == std::get<std::string>(model_parameter->value);
        });
    if (!expect(selected_asset != reloaded_output.assets.end() &&
                    selected_asset->sha256 == imported.entry.sha256,
                "reloaded stage resolves to the selected exact-hash NAM asset")) {
        return false;
    }

    const auto guitar = maximum_graph_test::read_reference_guitar();
    constexpr std::uint32_t kBlockFrames = 128U;
    constexpr std::size_t kWarmupCallbacks = 3000U;
    constexpr std::size_t kMeasuredCallbacks = 20000U;
    constexpr std::size_t kTransitionWindows = 15U;
    constexpr std::size_t kBlocksPerTransitionWindow = 4U;
    constexpr std::size_t kTransitionCallbacks =
        kTransitionWindows * kBlocksPerTransitionWindow;
    const std::size_t first_frame =
        maximum_graph_test::find_active_window(guitar, 4U);
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    first_frame +
                            (kWarmupCallbacks + kMeasuredCallbacks) *
                                kBlockFrames <=
                        guitar.frames(),
                "load prerecorded stereo Guitar-TECHS DI for the selected NAM route")) {
        return false;
    }
    NamCallbackMeasurement baseline_measurement;
    std::size_t baseline_memory_bytes = 0U;
    {
        LinuxJackPresetGraphBridge baseline_bridge;
        if (!expect(baseline_bridge.prepare(
                        reloaded_input, {}, guitar.sample_rate, guitar.channels,
                        512U, preset_root, error),
                    "prepare one steady A2 graph for an identical callback baseline")) {
            if (!error.empty()) std::fprintf(stderr, "NAM baseline prepare: %s\n",
                                             error.c_str());
            return false;
        }
        baseline_memory_bytes = baseline_bridge.memory_bytes();
        baseline_measurement = measure_nam_steady_callbacks(
            baseline_bridge, guitar, first_frame, kWarmupCallbacks,
            kMeasuredCallbacks);
    }
    if (!expect(baseline_measurement.callbacks_ok &&
                    baseline_measurement.warmup_allocations == 0U &&
                    baseline_measurement.measured_allocations == 0U,
                "single-A2 steady baseline processes prerecorded guitar with no allocations")) {
        return false;
    }

    LinuxJackPresetGraphBridge bridge;
    if (!expect(bridge.prepare(reloaded_input, {}, guitar.sample_rate,
                               guitar.channels, 512U, preset_root, error),
                "prepare the original NAM graph before switching to the assignment")) {
        if (!error.empty()) std::fprintf(stderr, "NAM bridge prepare: %s\n",
                                         error.c_str());
        return false;
    }
    const auto steady_memory_bytes = bridge.memory_bytes();
    auto graph_replacement = reloaded_output;
    graph_replacement.id = "preset.linux-nam-assignment-active";
    if (!expect(bridge.request(graph_replacement, {}, GraphTailPolicy::cut(),
                               preset_root, error),
                "prepare a replacement NAM graph off the audio callback")) {
        if (!error.empty()) std::fprintf(stderr, "NAM graph request: %s\n",
                                         error.c_str());
        return false;
    }
    const auto overlap_memory_bytes = bridge.memory_bytes();
    if (!expect(overlap_memory_bytes > steady_memory_bytes,
                "gapless NAM graph transition accounts for both live graphs")) {
        return false;
    }

    std::array<float, kBlockFrames> input_left{};
    std::array<float, kBlockFrames> input_right{};
    std::array<float, kBlockFrames> output_left{};
    std::array<float, kBlockFrames> output_right{};
    std::vector<std::uint64_t> transition_durations_ns(kTransitionCallbacks);
    std::array<double, kTransitionCallbacks> transition_block_energy{};
    const double deadline_ns = static_cast<double>(kBlockFrames) * 1.0e9 /
                               static_cast<double>(guitar.sample_rate);
    double output_energy = 0.0;
    float largest_adjacent_delta = 0.0F;
    std::array<float, 2U> previous_output{};
    bool have_previous_output = false;
    bool transition_ok = true;
    std::size_t transition_allocations = 0U;
    std::size_t transition_deadline_misses = 0U;
    std::size_t reclaimed_memory_bytes = 0U;
    std::size_t peak_overlap_memory_bytes = overlap_memory_bytes;
    for (std::size_t window = 0U; window < kTransitionWindows; ++window) {
        const PresetDocument& target = window % 2U == 0U
            ? graph_replacement : reloaded_input;
        if (window != 0U &&
            !expect(bridge.request(target, {}, GraphTailPolicy::cut(),
                                   preset_root, error),
                    "queue each alternating NAM replacement off the callback")) {
            if (!error.empty()) std::fprintf(stderr, "NAM window request: %s\n",
                                             error.c_str());
            return false;
        }
        peak_overlap_memory_bytes = std::max(
            peak_overlap_memory_bytes, bridge.memory_bytes());
        allocations.store(0U, std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < kBlocksPerTransitionWindow; ++block) {
            const std::size_t callback =
                window * kBlocksPerTransitionWindow + block;
            double block_energy = 0.0;
            const std::size_t audio_frame = first_frame + callback * kBlockFrames;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                const auto sample = (audio_frame + frame) * 2U;
                input_left[frame] = guitar.interleaved[sample];
                input_right[frame] = guitar.interleaved[sample + 1U];
            }
            const auto start = std::chrono::steady_clock::now();
            bridge.process({input_left.data(), input_right.data()},
                           {output_left.data(), output_right.data()}, kBlockFrames);
            const auto finish = std::chrono::steady_clock::now();
            const auto duration_ns = static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start)
                    .count());
            transition_durations_ns[callback] = duration_ns;
            transition_ok = transition_ok && !bridge.callback_failed();
            if (static_cast<double>(duration_ns) > deadline_ns) {
                ++transition_deadline_misses;
            }
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                const std::array<float, 2U> current{
                    output_left[frame], output_right[frame]};
                for (std::size_t channel = 0U; channel < current.size(); ++channel) {
                    output_energy += static_cast<double>(current[channel]) *
                                     static_cast<double>(current[channel]);
                    block_energy += static_cast<double>(current[channel]) *
                                    static_cast<double>(current[channel]);
                    if (have_previous_output) {
                        largest_adjacent_delta = std::max(
                            largest_adjacent_delta,
                            std::abs(current[channel] - previous_output[channel]));
                    }
                }
                previous_output = current;
                have_previous_output = true;
            }
            transition_block_energy[callback] = block_energy;
        }
        count_allocations.store(false, std::memory_order_release);
        transition_allocations += allocations.load(std::memory_order_relaxed);
        if (!expect(bridge.active_preset_id() == target.id &&
                        bridge.reclaim_retired(),
                    "each gapless NAM transition finishes and reclaims off callback")) {
            return false;
        }
        reclaimed_memory_bytes = bridge.memory_bytes();
    }
    if (!expect(transition_ok && transition_allocations == 0U &&
                    transition_deadline_misses == 0U &&
                    output_energy > 1.0e-6 && largest_adjacent_delta < 0.75F,
                "NAM assignment switches are audible, continuous, allocation-free, and meet deadline")) {
        std::fprintf(stderr,
                     "NAM output_energy=%.9g max_adjacent_delta=%.9g "
                     "allocations=%zu deadline_misses=%zu/%zu\n",
                     output_energy, largest_adjacent_delta,
                     transition_allocations, transition_deadline_misses,
                     kTransitionCallbacks);
        return false;
    }
    if (!expect(reclaimed_memory_bytes < overlap_memory_bytes,
                "reclaiming the outgoing NAM graph returns to one-graph memory")) {
        return false;
    }

    const auto assigned_measurement = measure_nam_steady_callbacks(
        bridge, guitar, first_frame, kWarmupCallbacks, kMeasuredCallbacks);
    if (!expect(assigned_measurement.callbacks_ok &&
                    assigned_measurement.warmup_allocations == 0U &&
                    assigned_measurement.measured_allocations == 0U,
                "assigned A2 steady route matches the no-allocation callback contract")) {
        return false;
    }
    std::sort(transition_durations_ns.begin(), transition_durations_ns.end());
    const auto transition_p95_ns = transition_durations_ns[
        percentile_index(transition_durations_ns.size(), 95U)];
    const auto transition_max_ns = *std::max_element(
        transition_durations_ns.begin(), transition_durations_ns.end());
    const bool every_transition_block_audible = std::all_of(
        transition_block_energy.begin(), transition_block_energy.end(),
        [](const double energy) { return energy > 1.0e-8; });
    if (!every_transition_block_audible) {
        std::fprintf(stderr, "NAM transition contained a silent callback block.\n");
        return false;
    }
    std::printf(
        "LINUX_JACK_NAM_ASSIGNMENT block_frames=%u warmup=%zu callbacks=%zu "
        "steady_memory_bytes=%zu overlap_memory_bytes=%zu "
        "peak_overlap_memory_bytes=%zu reclaimed_memory_bytes=%zu "
        "baseline_memory_bytes=%zu "
        "baseline_p95_ns=%llu baseline_p95_percent=%.5f "
        "baseline_max_ns=%llu baseline_max_percent=%.5f "
        "baseline_deadline_misses=%zu/%zu baseline_warmup_allocations=%zu/%zu "
        "baseline_measured_allocations=%zu/%zu "
        "assigned_p95_ns=%llu assigned_p95_percent=%.5f "
        "assigned_max_ns=%llu assigned_max_percent=%.5f "
        "assigned_deadline_misses=%zu/%zu assigned_warmup_allocations=%zu/%zu "
        "assigned_measured_allocations=%zu/%zu "
        "transition_windows=%zu transition_callbacks=%zu "
        "transition_p95_ns=%llu transition_p95_percent=%.5f "
        "transition_max_ns=%llu transition_max_percent=%.5f "
        "transition_deadline_misses=%zu/%zu transition_allocations=%zu\n",
        kBlockFrames, kWarmupCallbacks, kMeasuredCallbacks, steady_memory_bytes,
        overlap_memory_bytes, peak_overlap_memory_bytes,
        reclaimed_memory_bytes, baseline_memory_bytes,
        static_cast<unsigned long long>(baseline_measurement.p95_ns),
        100.0 * static_cast<double>(baseline_measurement.p95_ns) / deadline_ns,
        static_cast<unsigned long long>(baseline_measurement.maximum_ns),
        100.0 * static_cast<double>(baseline_measurement.maximum_ns) / deadline_ns,
        baseline_measurement.deadline_misses, kMeasuredCallbacks,
        baseline_measurement.warmup_allocations, kWarmupCallbacks,
        baseline_measurement.measured_allocations, kMeasuredCallbacks,
        static_cast<unsigned long long>(assigned_measurement.p95_ns),
        100.0 * static_cast<double>(assigned_measurement.p95_ns) / deadline_ns,
        static_cast<unsigned long long>(assigned_measurement.maximum_ns),
        100.0 * static_cast<double>(assigned_measurement.maximum_ns) / deadline_ns,
        assigned_measurement.deadline_misses, kMeasuredCallbacks,
        assigned_measurement.warmup_allocations, kWarmupCallbacks,
        assigned_measurement.measured_allocations, kMeasuredCallbacks,
        kTransitionWindows, kTransitionCallbacks,
        static_cast<unsigned long long>(transition_p95_ns),
        100.0 * static_cast<double>(transition_p95_ns) / deadline_ns,
        static_cast<unsigned long long>(transition_max_ns),
        100.0 * static_cast<double>(transition_max_ns) / deadline_ns,
        transition_deadline_misses, kTransitionCallbacks, transition_allocations);
    return true;
#endif
}

bool test_user_supplied_nam_preset_uses_asset_root() {
#ifndef TABLETFX_SOURCE_DIR
    return expect(false, "build defines the source directory for the NAM fixture");
#else
    const std::filesystem::path source_root(TABLETFX_SOURCE_DIR);
    const auto source_model = source_root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    if (!expect(std::filesystem::is_regular_file(source_model),
                "use the locally present NAM integration model")) {
        return false;
    }

    const auto nonce = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto fixture_root = source_root /
        (".multifx-nam-host-fixture-" + std::to_string(nonce));
    std::error_code filesystem_error;
    if (!expect(std::filesystem::create_directory(fixture_root, filesystem_error) &&
                    !filesystem_error,
                "create an isolated temporary preset/assets fixture")) {
        return false;
    }
    struct FixtureCleanup final {
        std::filesystem::path path;
        ~FixtureCleanup() {
            std::error_code ignored;
            std::filesystem::remove_all(path, ignored);
        }
    } cleanup{fixture_root};

    const auto model_path = fixture_root / "A2.nam";
    std::filesystem::create_hard_link(source_model, model_path, filesystem_error);
    if (!expect(!filesystem_error,
                "reuse the local NAM model by hardlink without copying bytes")) {
        return false;
    }

    PresetDocument document = boost_preset("preset.user-nam", 0.0);
    document.stages.clear();
    Stage nam;
    nam.id = "stage.nam";
    nam.effect_id = "nam-amp";
    nam.effect_version = 1U;
    nam.enabled = true;
    nam.parameters = {
        Parameter{"model", ParameterType::asset, std::string{"asset.capture"}},
        Parameter{"input_compensation_db", ParameterType::number, 0.0},
        Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0},
        Parameter{"normalization_enabled", ParameterType::boolean, false},
        Parameter{"normalization_trim_db", ParameterType::number, 0.0},
        Parameter{"amp_eq_enabled", ParameterType::boolean, false},
    };
    document.stages.push_back(std::move(nam));
    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    document.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, "A2.nam", inspection.file_sha256,
        AssetProvenance{"user-supplied integration fixture",
                         "fixture terms remain external to this project",
                         "NeuralAmpModelerCore example_models/A2.nam"}});

    std::string error;
    const auto preset_path = fixture_root / "user-nam.preset.json";
    if (!expect(tabletfx::audio::preset::save_atomic(
                    preset_path, document, nullptr, error),
                "write the isolated user preset fixture")) {
        std::fprintf(stderr, "save fixture: %s\n", error.c_str());
        return false;
    }
    PresetDocument loaded;
    if (!expect(tabletfx::audio::preset::load_file(
                    preset_path, loaded, error),
                "load the selected user preset from its temporary file")) {
        std::fprintf(stderr, "load fixture: %s\n", error.c_str());
        return false;
    }

    LinuxJackPresetGraphBridge rootless_bridge;
    if (!expect(!rootless_bridge.prepare(
                    loaded, {}, 48000U, 2U, 256U, error) &&
                    error.find("preset asset root") != std::string::npos &&
                    !rootless_bridge.ready(),
                "reject an enabled NAM preset when the host omits its asset root")) {
        if (!error.empty()) std::fprintf(stderr, "rootless prepare: %s\n", error.c_str());
        return false;
    }

    LinuxJackPresetGraphBridge bridge;
    const auto asset_root = preset_path.parent_path();
    if (!expect(bridge.prepare(loaded, {}, 48000U, 2U, 256U,
                               asset_root, error),
                "prepare an enabled user NAM stage from the selected preset's asset root")) {
        if (!error.empty()) std::fprintf(stderr, "NAM prepare: %s\n", error.c_str());
        return false;
    }
    if (!expect(bridge.ready() && bridge.active_preset_id() == loaded.id &&
                    !bridge.callback_failed(),
                "user NAM preset becomes active on the prepared JACK bridge")) {
        return false;
    }

    LinuxJackPresetGraphBridge non_48k_bridge;
    if (!expect(non_48k_bridge.prepare(loaded, {}, 44100U, 2U, 256U,
                                       asset_root, error),
                "adapt a 44.1 kHz JACK boundary to the fixed 48 kHz NAM graph")) {
        if (!error.empty()) {
            std::fprintf(stderr, "44.1 kHz NAM prepare: %s\n", error.c_str());
        }
        return false;
    }

    if (!expect(inspection.metadata.input_level_dbu.has_value() &&
                    std::abs(20.76 - *inspection.metadata.input_level_dbu - 6.0) <
                        1.0e-9,
                "the local A2 metadata makes the test profile equivalent to +6 dB compensation")) {
        return false;
    }
    input_calibration::ProfileStore calibration_profiles;
    if (!expect(calibration_profiles.upsert(
                    input_calibration::Profile{
                        "system:capture_1", "jack/capture/channel-0",
                        0.0, -20.76,
                        input_calibration::ReferenceSource::manual}, error) &&
                calibration_profiles.upsert(
                    input_calibration::Profile{
                        "system:capture_2", "jack/capture/channel-1",
                        0.0, -20.76,
                        input_calibration::ReferenceSource::manual}, error),
                "build matching selected-port calibration profiles for the NAM graph")) {
        return false;
    }
    const std::array<std::string, 2U> selected_capture_ports{
        "system:capture_1", "system:capture_2"};
    const auto calibration_reference =
        tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
            calibration_profiles, selected_capture_ports, false, 2U);
    if (!expect(calibration_reference.has_value(),
                "resolve the same reference from exact selected-port profiles")) {
        return false;
    }
    auto compensated_document = loaded;
    auto compensation_parameter = std::find_if(
        compensated_document.stages.front().parameters.begin(),
        compensated_document.stages.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "input_compensation_db";
        });
    if (!expect(compensation_parameter !=
                    compensated_document.stages.front().parameters.end(),
                "the NAM preset exposes its separate input-compensation control")) {
        return false;
    }
    std::get<double>(compensation_parameter->value) = 6.0;
    LinuxJackPresetGraphBridge calibrated_bridge;
    LinuxJackPresetGraphBridge compensated_bridge;
    if (!expect(calibrated_bridge.prepare(
                    loaded, {}, 48000U, 2U, 256U, asset_root, error,
                    calibration_reference) &&
                compensated_bridge.prepare(
                    compensated_document, {}, 48000U, 2U, 256U,
                    asset_root, error),
                "prepare calibrated and equivalent-compensation graphs off callback")) {
        if (!error.empty()) std::fprintf(stderr, "calibration prepare: %s\n", error.c_str());
        return false;
    }
    tabletfx::AudioBuffer calibration_guitar;
    try {
        calibration_guitar = tabletfx::read_wav(source_root /
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
            "directinput/directinput_01.wav");
    } catch (const std::exception& exception) {
        std::fprintf(stderr, "Could not load local Guitar-TECHS DI: %s\n",
                     exception.what());
        return false;
    }
    if (!expect(calibration_guitar.sample_rate == 48000U &&
                    calibration_guitar.channels == 2U &&
                    calibration_guitar.frames() >= 256U,
                "load the existing local stereo Guitar-TECHS recording for NAM calibration")) {
        return false;
    }

    constexpr std::uint32_t kRateBlockFrames = 128U;
    constexpr std::size_t kRateWarmupCallbacks = 128U;
    constexpr std::size_t kRateMeasuredCallbacks = 2000U;
    const std::size_t first_rate_frame =
        maximum_graph_test::find_active_window(calibration_guitar, 4U);
    const std::size_t required_source_frames = static_cast<std::size_t>(
        std::ceil(static_cast<double>(
                      (kRateWarmupCallbacks + kRateMeasuredCallbacks) *
                          kRateBlockFrames) *
                  48000.0 / 44100.0)) + 1U;
    if (!expect(first_rate_frame + required_source_frames <=
                    calibration_guitar.frames(),
                "recorded guitar provides enough samples for the 44.1 kHz host fixture")) {
        return false;
    }
    std::array<float, kRateBlockFrames> rate_input_left{};
    std::array<float, kRateBlockFrames> rate_input_right{};
    std::array<float, kRateBlockFrames> rate_output_left{};
    std::array<float, kRateBlockFrames> rate_output_right{};
    std::vector<std::uint64_t> rate_durations_ns(kRateMeasuredCallbacks, 0U);
    std::uint64_t rate_callback_allocations = 0U;
    std::size_t rate_deadline_misses = 0U;
    std::size_t rate_silent_callbacks = 0U;
    double rate_output_energy = 0.0;
    const double rate_deadline_ns =
        static_cast<double>(kRateBlockFrames) * 1.0e9 / 44100.0;
    for (std::size_t callback = 0U;
         callback < kRateWarmupCallbacks + kRateMeasuredCallbacks;
         ++callback) {
        for (std::size_t frame = 0U; frame < kRateBlockFrames; ++frame) {
            const double source_position = static_cast<double>(first_rate_frame) +
                static_cast<double>(callback * kRateBlockFrames + frame) *
                    48000.0 / 44100.0;
            const std::size_t source_frame =
                static_cast<std::size_t>(source_position);
            const float fraction = static_cast<float>(
                source_position - static_cast<double>(source_frame));
            const std::size_t source_offset = source_frame * 2U;
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float first = calibration_guitar.interleaved[
                    source_offset + channel];
                const float second = calibration_guitar.interleaved[
                    source_offset + 2U + channel];
                const float sample = first + (second - first) * fraction;
                (channel == 0U ? rate_input_left : rate_input_right)[frame] = sample;
            }
        }

        const bool measured = callback >= kRateWarmupCallbacks;
        if (measured) {
            allocations.store(0U, std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
        }
        const auto start = std::chrono::steady_clock::now();
        non_48k_bridge.process(
            {rate_input_left.data(), rate_input_right.data()},
            {rate_output_left.data(), rate_output_right.data()}, kRateBlockFrames);
        const auto finish = std::chrono::steady_clock::now();
        if (measured) count_allocations.store(false, std::memory_order_release);
        if (non_48k_bridge.callback_failed()) {
            std::fprintf(stderr, "44.1 kHz NAM bridge callback failed\n");
            return false;
        }

        double block_energy = 0.0;
        for (std::size_t frame = 0U; frame < kRateBlockFrames; ++frame) {
            const float left = rate_output_left[frame];
            const float right = rate_output_right[frame];
            if (!std::isfinite(left) || !std::isfinite(right)) {
                return expect(false,
                              "44.1 kHz NAM conversion keeps prerecorded output finite");
            }
            block_energy += static_cast<double>(left) * left +
                            static_cast<double>(right) * right;
        }
        if (measured) {
            const std::size_t measured_index = callback - kRateWarmupCallbacks;
            const auto duration_ns = static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start)
                    .count());
            rate_durations_ns[measured_index] = duration_ns;
            rate_callback_allocations +=
                allocations.load(std::memory_order_relaxed);
            if (static_cast<double>(duration_ns) > rate_deadline_ns) {
                ++rate_deadline_misses;
            }
            rate_output_energy += block_energy;
            if (block_energy <= 1.0e-8) ++rate_silent_callbacks;
        }
    }
    std::sort(rate_durations_ns.begin(), rate_durations_ns.end());
    const std::uint64_t rate_p95_ns = rate_durations_ns[
        percentile_index(rate_durations_ns.size(), 95U)];
    const std::uint64_t rate_maximum_ns = rate_durations_ns.back();
    std::printf(
        "LINUX_JACK_NAM_44100 block_frames=%u graph_rate=%u callbacks=%zu "
        "warmup=%zu boundary_latency_frames=%zu boundary_memory_bytes=%zu "
        "workspace_bytes=%zu route_memory_bytes=%zu "
        "p95_ns=%llu p95_percent=%.5f max_ns=%llu max_percent=%.5f "
        "deadline_misses=%zu/%zu allocations=%llu silent_callbacks=%zu "
        "underflow_frames=%llu output_energy=%.9g\n",
        kRateBlockFrames, LinuxJackPresetGraphBridge::kEngineSampleRateHz,
        kRateMeasuredCallbacks, kRateWarmupCallbacks,
        non_48k_bridge.rate_boundary_latency_frames(),
        non_48k_bridge.rate_boundary_memory_bytes(),
        non_48k_bridge.workspace_bytes(), non_48k_bridge.memory_bytes(),
        static_cast<unsigned long long>(rate_p95_ns),
        100.0 * static_cast<double>(rate_p95_ns) / rate_deadline_ns,
        static_cast<unsigned long long>(rate_maximum_ns),
        100.0 * static_cast<double>(rate_maximum_ns) / rate_deadline_ns,
        rate_deadline_misses, kRateMeasuredCallbacks,
        static_cast<unsigned long long>(rate_callback_allocations),
        rate_silent_callbacks,
        static_cast<unsigned long long>(
            non_48k_bridge.rate_boundary_underflow_frames()),
        rate_output_energy);
    if (!expect(rate_deadline_misses == 0U &&
                    rate_callback_allocations == 0U &&
                    rate_silent_callbacks == 0U && rate_output_energy > 1.0e-5 &&
                    non_48k_bridge.rate_boundary_underflow_frames() == 0U,
                "44.1 kHz prerecorded NAM audio stays audible without callback allocations, deadline misses, or converter underflow")) {
        return false;
    }

    const std::size_t first_calibration_frame =
        maximum_graph_test::find_active_window(calibration_guitar, 4U);
    if (!expect(first_calibration_frame + 512U <= calibration_guitar.frames(),
                "find active prerecorded guitar blocks for the calibrated graph")) {
        return false;
    }
    std::array<float, 128U> calibration_guitar_left{};
    std::array<float, 128U> calibration_guitar_right{};
    std::array<float, 128U> calibrated_left{};
    std::array<float, 128U> calibrated_right{};
    std::array<float, 128U> compensated_left{};
    std::array<float, 128U> compensated_right{};
    for (std::size_t block = 0U; block < 2U; ++block) {
        const std::size_t input_offset =
            (first_calibration_frame + block * 128U) * 2U;
        for (std::size_t frame = 0U; frame < calibration_guitar_left.size(); ++frame) {
            calibration_guitar_left[frame] =
                calibration_guitar.interleaved[input_offset + frame * 2U];
            calibration_guitar_right[frame] =
                calibration_guitar.interleaved[input_offset + frame * 2U + 1U];
        }
        calibrated_bridge.process(
            {calibration_guitar_left.data(), calibration_guitar_right.data()},
            {calibrated_left.data(), calibrated_right.data()}, 128U);
        compensated_bridge.process(
            {calibration_guitar_left.data(), calibration_guitar_right.data()},
            {compensated_left.data(), compensated_right.data()}, 128U);
        if (!expect(!calibrated_bridge.callback_failed() &&
                        !compensated_bridge.callback_failed(),
                    "Linux NAM graph processes prerecorded guitar through Float32")) {
            return false;
        }
        if (!expect(calibrated_left == compensated_left &&
                        calibrated_right == compensated_right,
                    "Linux interface calibration is bit-identical to +6 dB NAM input compensation")) {
            return false;
        }
    }

    auto replacement_document = loaded;
    replacement_document.id = "preset.user-nam-replacement";
    auto compensated_replacement_document = compensated_document;
    compensated_replacement_document.id = replacement_document.id;
    if (!expect(calibrated_bridge.request(
                    replacement_document, {}, GraphTailPolicy::cut(),
                    asset_root, error) &&
                compensated_bridge.request(
                    compensated_replacement_document, {}, GraphTailPolicy::cut(),
                    asset_root, error),
                "prepare calibrated and equivalent input-gain replacement graphs")) {
        if (!error.empty()) std::fprintf(stderr, "calibration replacement: %s\n", error.c_str());
        return false;
    }
    const std::size_t allocations_before_transition =
        allocations.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool transition_finite_and_audible = true;
    for (std::size_t block = 0U; block < 2U; ++block) {
        const std::size_t input_offset =
            (first_calibration_frame + 256U + block * 128U) * 2U;
        for (std::size_t frame = 0U; frame < calibration_guitar_left.size(); ++frame) {
            calibration_guitar_left[frame] =
                calibration_guitar.interleaved[input_offset + frame * 2U];
            calibration_guitar_right[frame] =
                calibration_guitar.interleaved[input_offset + frame * 2U + 1U];
        }
        calibrated_bridge.process(
            {calibration_guitar_left.data(), calibration_guitar_right.data()},
            {calibrated_left.data(), calibrated_right.data()}, 128U);
        compensated_bridge.process(
            {calibration_guitar_left.data(), calibration_guitar_right.data()},
            {compensated_left.data(), compensated_right.data()}, 128U);
        double block_energy = 0.0;
        for (std::size_t frame = 0U; frame < calibrated_left.size(); ++frame) {
            transition_finite_and_audible =
                transition_finite_and_audible &&
                std::isfinite(calibrated_left[frame]) &&
                std::isfinite(calibrated_right[frame]);
            block_energy += static_cast<double>(calibrated_left[frame]) *
                            calibrated_left[frame] +
                            static_cast<double>(calibrated_right[frame]) *
                            calibrated_right[frame];
        }
        transition_finite_and_audible = transition_finite_and_audible &&
            block_energy > 1.0e-10 &&
            calibrated_left == compensated_left &&
            calibrated_right == compensated_right &&
            !calibrated_bridge.callback_failed() &&
            !compensated_bridge.callback_failed();
    }
    count_allocations.store(false, std::memory_order_release);
    if (!expect(transition_finite_and_audible &&
                    allocations.load(std::memory_order_relaxed) ==
                        allocations_before_transition,
                "replacement NAM calibration stays equivalent, audible, and allocation-free across the 256-frame fade")) {
        return false;
    }
    if (!expect(calibrated_bridge.reclaim_retired() &&
                    compensated_bridge.reclaim_retired(),
                "replacement NAM graphs retire on the control thread")) {
        return false;
    }

    auto bad_hash = loaded;
    bad_hash.assets.front().sha256 = std::string(64U, '0');
    if (!expect(!bridge.request(bad_hash, {}, GraphTailPolicy::cut(),
                                asset_root, error) &&
                    error.find("SHA-256") != std::string::npos &&
                    bridge.active_preset_id() == loaded.id &&
                    !bridge.callback_failed(),
                "reject a changed NAM digest without replacing active playback")) {
        return false;
    }

    std::array<float, 128U> input_left{};
    std::array<float, 128U> input_right{};
    std::array<float, 128U> output_left{};
    std::array<float, 128U> output_right{};
    for (std::size_t frame = 0U; frame < input_left.size(); ++frame) {
        const float sample = 0.1F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        input_left[frame] = sample;
        input_right[frame] = sample;
    }
    const std::array<const float*, 2U> inputs{
        input_left.data(), input_right.data()};
    const std::array<float*, 2U> outputs{
        output_left.data(), output_right.data()};
    const auto allocations_before = allocations.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bridge.process(inputs, outputs, 128U);
    count_allocations.store(false, std::memory_order_release);
    bool finite_output = !bridge.callback_failed();
    double output_energy = 0.0;
    for (std::size_t frame = 0U; frame < output_left.size(); ++frame) {
        finite_output = finite_output && std::isfinite(output_left[frame]) &&
                        std::isfinite(output_right[frame]);
        output_energy += static_cast<double>(output_left[frame]) * output_left[frame] +
                         static_cast<double>(output_right[frame]) * output_right[frame];
    }
    if (!expect(finite_output && output_energy > 1.0e-8 &&
                    allocations.load(std::memory_order_relaxed) == allocations_before,
                "NAM callback processes float32 audio without allocations or silence")) {
        return false;
    }

    auto nine_slots = maximum_graph_test::make_nine_nam_slot_document(
        "preset.user-nam-nine-slots", model_path);
    const auto nine_slot_preset_path = fixture_root / "nine-slots.preset.json";
    if (!expect(tabletfx::audio::preset::save_atomic(
                    nine_slot_preset_path, nine_slots, nullptr, error),
                "save the local 13-stage nine-model-slot regression preset")) {
        std::fprintf(stderr, "save nine-slot fixture: %s\n", error.c_str());
        return false;
    }
    PresetDocument loaded_nine_slots;
    if (!expect(tabletfx::audio::preset::load_file(
                    nine_slot_preset_path, loaded_nine_slots, error),
                "reload the local 13-stage nine-model-slot regression preset")) {
        std::fprintf(stderr, "load nine-slot fixture: %s\n", error.c_str());
        return false;
    }
    const auto guitar = maximum_graph_test::read_reference_guitar();
    constexpr std::size_t kSceneTransitionCount = 8U;
    const std::size_t first_active_frame = maximum_graph_test::find_active_window(
        guitar, 1U + kSceneTransitionCount * 2U);
    if (!expect(first_active_frame < guitar.frames(),
                "local Guitar-TECHS DI contains active blocks for all NAM scenes")) {
        return false;
    }
    LinuxJackPresetGraphBridge nine_slot_bridge;
    if (!expect(nine_slot_bridge.prepare(
                    loaded_nine_slots, {}, 48000U, 2U, 256U,
                    nine_slot_preset_path.parent_path(), error),
                "Linux JACK prepares all 13 graph slots with one active NAM engine")) {
        std::fprintf(stderr, "prepare nine-slot graph: %s\n", error.c_str());
        return false;
    }
    std::array<float, 128U> guitar_left{};
    std::array<float, 128U> guitar_right{};
    std::array<float, 128U> graph_left{};
    std::array<float, 128U> graph_right{};
    std::array<float, 2U> previous{};
    std::size_t cursor = first_active_frame;
    const auto process_guitar_block = [&]() {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            guitar_left[frame] = guitar.interleaved[(cursor + frame) * 2U];
            guitar_right[frame] = guitar.interleaved[(cursor + frame) * 2U + 1U];
        }
        cursor += 128U;
        const std::array<const float*, 2U> block_inputs{
            guitar_left.data(), guitar_right.data()};
        const std::array<float*, 2U> block_outputs{
            graph_left.data(), graph_right.data()};
        nine_slot_bridge.process(block_inputs, block_outputs, 128U);
        return !nine_slot_bridge.callback_failed();
    };
    if (!expect(process_guitar_block(),
                "Linux JACK initial nine-slot graph processes local Float32 DI")) {
        return false;
    }
    previous = {graph_left.back(), graph_right.back()};
    std::size_t nine_slot_callback_allocations = 0U;
    float largest_adjacent_step = 0.0F;
    bool gapless = true;
    for (std::size_t transition = 0U;
         transition < kSceneTransitionCount; ++transition) {
        const std::size_t slot = transition + 2U;
        const std::string scene_id = "scene.nam.slot." + std::to_string(slot);
        if (!expect(nine_slot_bridge.request(
                        loaded_nine_slots, scene_id, GraphTailPolicy::cut(),
                        nine_slot_preset_path.parent_path(), error),
                    "Linux JACK control path prepares one NAM scene outside callback")) {
            std::fprintf(stderr, "request nine-slot scene: %s\n", error.c_str());
            return false;
        }
        for (std::size_t block = 0U; block < 2U; ++block) {
            const auto before = allocations.load(std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
            const bool callback_ok = process_guitar_block();
            count_allocations.store(false, std::memory_order_release);
            nine_slot_callback_allocations +=
                allocations.load(std::memory_order_relaxed) - before;
            double input_energy = 0.0;
            double output_energy_block = 0.0;
            bool block_finite = callback_ok;
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                for (std::size_t channel = 0U; channel < 2U; ++channel) {
                    const float input_sample = channel == 0U
                        ? guitar_left[frame] : guitar_right[frame];
                    const float output_sample = channel == 0U
                        ? graph_left[frame] : graph_right[frame];
                    block_finite = block_finite && std::isfinite(output_sample);
                    input_energy += static_cast<double>(input_sample) * input_sample;
                    output_energy_block +=
                        static_cast<double>(output_sample) * output_sample;
                    largest_adjacent_step = std::max(
                        largest_adjacent_step,
                        std::abs(output_sample - previous[channel]));
                    previous[channel] = output_sample;
                }
            }
            gapless = gapless && block_finite &&
                (input_energy <= 1.0e-12 || output_energy_block > 1.0e-12);
        }
        if (!expect(nine_slot_bridge.active_scene_id() == scene_id &&
                        nine_slot_bridge.reclaim_retired(),
                    "Linux JACK publishes the selected NAM scene and reclaims its old graph")) {
            return false;
        }
    }
    return expect(gapless && largest_adjacent_step < 0.5F &&
                      nine_slot_callback_allocations == 0U,
                  "Linux JACK switches all eight NAM scenes without silence, clicks, or callback allocations");
#endif
}

bool test_delay_tail_rejection_preserves_active_graph() {
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    const auto source = delay_preset("preset.jack.delay");
    if (!expect(bridge.prepare(source, {}, 48000U, 2U, 256U, error),
                "prepare saved delay graph for tail-policy validation")) {
        return false;
    }
    const auto replacement = boost_preset("preset.jack.replacement", 0.0);
    if (!expect(!bridge.request(replacement, {},
                                GraphTailPolicy::drain(1024U, 128U), error),
                "reject a delay tail budget that truncates its scheduled echo")) {
        return false;
    }
    if (!expect(bridge.active_preset_id() == source.id &&
                    bridge.active_scene_id().empty() && !bridge.callback_failed(),
                "rejected tail policy leaves the active graph unchanged")) {
        return false;
    }

    std::array<float, 128U> input_left{};
    std::array<float, 128U> input_right{};
    std::array<float, 128U> output_left{};
    std::array<float, 128U> output_right{};
    input_left.fill(0.1F);
    input_right.fill(0.1F);
    const std::array<const float*, 2U> inputs{
        input_left.data(), input_right.data()};
    const std::array<float*, 2U> outputs{
        output_left.data(), output_right.data()};
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bridge.process(inputs, outputs, 128U);
    count_allocations.store(false, std::memory_order_release);
    return expect(allocations.load(std::memory_order_relaxed) == 0U &&
                      std::all_of(output_left.begin(), output_left.end(),
                                  [](float sample) { return std::isfinite(sample); }) &&
                      bridge.active_preset_id() == source.id,
                  "active delay continues with finite allocation-free output after rejection");
}

bool test_global_gate_and_peaks_on_linux_jack_bridge() {
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    const auto document = boost_preset("preset.jack.global-gate", 0.0);
    if (!expect(bridge.prepare(document, {}, 48000U, 2U, 128U, error),
                "prepare Linux JACK bridge for global gate controls")) {
        return false;
    }
    const auto prepared_memory = bridge.memory_bytes();
    if (!expect(!bridge.input_gate_enabled() &&
                    std::abs(bridge.input_gate_threshold_db() + 62.0F) < 1.0e-4F,
                "Linux JACK global gate starts disabled at the default threshold")) {
        return false;
    }

    std::array<float, 128U> left{};
    std::array<float, 128U> right{};
    std::array<float, 128U> out_left{};
    std::array<float, 128U> out_right{};
    left.fill(0.0005F);
    right.fill(0.0005F);
    const std::array<const float*, 2U> low_inputs{left.data(), right.data()};
    const std::array<float*, 2U> outputs{out_left.data(), out_right.data()};
    bridge.process(low_inputs, outputs, 128U);
    if (!expect(!bridge.callback_failed() &&
                    std::abs(out_left.back() - 0.0005F) < 1.0e-7F &&
                    std::abs(bridge.take_input_peak() - 0.0005F) < 1.0e-7F &&
                    std::abs(bridge.take_output_peak() - 0.0005F) < 1.0e-7F &&
                    std::abs(bridge.output_correlation() - 1.0F) < 1.0e-6F,
                "disabled gate preserves Float32 audio and reports both boundary peaks")) {
        return false;
    }
    if (!expect(bridge.take_input_peak() == 0.0F &&
                    bridge.take_output_peak() == 0.0F,
                "reading the Linux JACK peak meters resets their holds")) {
        return false;
    }

    if (!expect(bridge.set_input_gain_db(-6.0F) &&
                    bridge.set_output_gain_db(6.0F) &&
                    std::abs(bridge.input_gain_db() + 6.0F) < 1.0e-4F &&
                    std::abs(bridge.output_gain_db() - 6.0F) < 1.0e-4F,
                "Linux JACK exposes the bounded global input and output level targets")) {
        return false;
    }
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool gain_callbacks_ok = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        bridge.process(low_inputs, outputs, 128U);
        gain_callbacks_ok = gain_callbacks_ok && !bridge.callback_failed();
    }
    count_allocations.store(false, std::memory_order_release);
    if (!expect(gain_callbacks_ok &&
                    allocations.load(std::memory_order_relaxed) == 0U,
                "10 ms global level ramps allocate nothing in JACK callbacks")) {
        return false;
    }
    (void)bridge.take_input_peak();
    (void)bridge.take_output_peak();
    bridge.process(low_inputs, outputs, 128U);
    const float trimmed_low = 0.0005F * std::pow(10.0F, -6.0F / 20.0F);
    if (!expect(std::abs(bridge.take_input_peak() - trimmed_low) < 1.0e-7F &&
                    std::abs(bridge.take_output_peak() - 0.0005F) < 1.0e-7F,
                "gain ramps preserve one Float32 chain and meter post-trim/post-output values")) {
        return false;
    }

    if (!expect(bridge.set_input_gate_threshold_db(-40.0F) &&
                    bridge.set_input_gate_enabled(true) &&
                    bridge.input_gate_enabled() &&
                    bridge.input_gate_threshold_db() == -40.0F,
                "Linux JACK exposes global gate enable and threshold controls")) {
        return false;
    }
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    for (std::size_t block = 0U; block < 150U; ++block) {
        bridge.process(low_inputs, outputs, 128U);
        callback_ok = callback_ok && !bridge.callback_failed();
    }
    count_allocations.store(false, std::memory_order_release);
    if (!expect(callback_ok && allocations.load(std::memory_order_relaxed) == 0U,
                "gate detector and peak holds add no JACK callback allocations")) {
        return false;
    }
    const float post_trim_pre_gate_peak = bridge.take_input_peak();
    const float transition_output_peak = bridge.take_output_peak();
    bridge.process(low_inputs, outputs, 128U);
    if (!expect(std::abs(out_left.back()) < 1.0e-5F &&
                    std::abs(post_trim_pre_gate_peak - trimmed_low) < 1.0e-7F &&
                    transition_output_peak <= 0.00051F &&
                    bridge.take_output_peak() < 1.0e-5F,
                "sub-threshold input fades out while its pre-gate meter remains active")) {
        return false;
    }

    left.fill(0.5F);
    right.fill(0.5F);
    const float trimmed_high = 0.5F * std::pow(10.0F, -6.0F / 20.0F);
    for (std::size_t block = 0U; block < 8U; ++block) {
        bridge.process(low_inputs, outputs, 128U);
        callback_ok = callback_ok && !bridge.callback_failed();
    }
    if (!expect(callback_ok && out_left.back() > 0.49F &&
                    std::abs(bridge.take_input_peak() - trimmed_high) < 1.0e-6F &&
                    bridge.take_output_peak() > 0.49F &&
                    bridge.memory_bytes() == prepared_memory,
                "above-threshold guitar signal opens the gate with bounded prepared memory")) {
        return false;
    }
    return true;
}

bool test_expression_controller_reaches_linux_jack_graph_without_callback_work() {
    auto document = boost_preset("preset.jack.expression-controller", 0.0);
    document.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.clean", "gain_db",
        0.0, 12.0, ControllerCurve::linear, false});
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    if (!expect(bridge.prepare(document, {}, 48000U, 2U, 128U, error),
                "prepare Linux JACK graph with an expression assignment")) {
        if (!error.empty()) std::fprintf(stderr, "prepare: %s\n", error.c_str());
        return false;
    }
    const auto prepared_memory = bridge.memory_bytes();
    if (!expect(!bridge.set_controller_value("expression.missing", 1.0F) &&
                    !bridge.set_controller_value("expression.1", -0.01F) &&
                    bridge.set_controller_value("expression.1", 1.0F),
                "Linux JACK bridge validates and forwards expression positions")) {
        return false;
    }

    std::array<float, 128U> left{};
    std::array<float, 128U> right{};
    std::array<float, 128U> out_left{};
    std::array<float, 128U> out_right{};
    left.fill(0.02F);
    right.fill(0.02F);
    const std::array<const float*, 2U> inputs{left.data(), right.data()};
    const std::array<float*, 2U> outputs{out_left.data(), out_right.data()};
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    for (std::size_t block = 0U; block < 8U; ++block) {
        bridge.process(inputs, outputs, 128U);
        callback_ok = callback_ok && !bridge.callback_failed();
    }
    count_allocations.store(false, std::memory_order_release);
    return expect(callback_ok && out_left.back() > 0.07F &&
                      allocations.load(std::memory_order_relaxed) == 0U &&
                      bridge.memory_bytes() == prepared_memory &&
                      bridge.active_preset_id() == document.id,
                  "expression input changes the Linux JACK output without callback work");
}

bool test_oversized_callback_dry_through_requests_reprepare() {
    constexpr std::size_t kCapacity = 128U;
    constexpr std::uint32_t kOversized = 129U;
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    const auto document = boost_preset("preset.jack.bounds", 0.0);
    if (!expect(bridge.prepare(document, {}, 48000U, 2U, kCapacity, error),
                "prepare bounded stereo graph bridge")) {
        return false;
    }
    std::array<float, kOversized> input_left{};
    std::array<float, kOversized> input_right{};
    std::array<float, kOversized> output_left{};
    std::array<float, kOversized> output_right{};
    for (std::size_t frame = 0U; frame < kOversized; ++frame) {
        input_left[frame] = 0.1F + static_cast<float>(frame) * 0.001F;
        input_right[frame] = -0.2F - static_cast<float>(frame) * 0.002F;
    }
    output_left.fill(1.0F);
    output_right.fill(1.0F);
    const std::array<const float*, 2U> inputs{
        input_left.data(), input_right.data()};
    const std::array<float*, 2U> outputs{
        output_left.data(), output_right.data()};
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bridge.process(inputs, outputs, kOversized);
    count_allocations.store(false, std::memory_order_release);
    return expect(input_left == output_left && input_right == output_right &&
                      bridge.oversized_callback_count() == 1U &&
                      bridge.requested_capacity_frames() == kOversized &&
                      !bridge.callback_failed() &&
                      allocations.load(std::memory_order_relaxed) == 0U &&
                      bridge.workspace_bytes() ==
                          2U * kCapacity * 2U * sizeof(float),
                  "oversized JACK callback dry-throughs planar Float32 without callback allocation and requests control-thread reprepare");
}

bool test_large_jack_block_is_split_into_bounded_graph_calls() {
    constexpr std::uint32_t kFrames =
        LinuxJackPresetGraphBridge::kMaximumProcessorBlockFrames + 1U;
    LinuxJackPresetGraphBridge bridge;
    std::string error;
    const auto document = boost_preset("preset.jack.large-block", 0.0);
    if (!expect(bridge.prepare(document, {}, 48000U, 1U, kFrames, error),
                "prepare graph workspace for a block larger than the graph block bound")) {
        return false;
    }
    std::vector<float> input(kFrames);
    std::vector<float> output(kFrames, 0.0F);
    for (std::size_t frame = 0U; frame < input.size(); ++frame) {
        input[frame] = 0.1F * std::sin(static_cast<float>(frame) * 0.013F);
    }
    const std::array<const float*, 2U> inputs{input.data(), nullptr};
    const std::array<float*, 2U> outputs{output.data(), nullptr};
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bridge.process(inputs, outputs, kFrames);
    count_allocations.store(false, std::memory_order_release);
    bool exact = !bridge.callback_failed();
    for (std::size_t frame = 0U; frame < input.size(); ++frame) {
        exact = exact && std::abs(output[frame] - input[frame]) < 1.0e-6F;
    }
    return expect(exact && allocations.load(std::memory_order_relaxed) == 0U &&
                      bridge.workspace_bytes() ==
                          2U * LinuxJackPresetGraphBridge::kMaximumProcessorBlockFrames *
                              sizeof(float),
                  "large host event splits into bounded float32 graph calls without gaps or callback allocation");
}

bool test_jack_fixed_rate_graph_adaptation() {
    constexpr std::array<std::uint32_t, 5U> kDeviceRates{
        8000U, 44100U, 48000U, 96000U, 192000U};
    constexpr std::uint32_t kBlockFrames = 128U;
    constexpr std::size_t kCallbacks = 512U;
    constexpr std::size_t kSwitchCallback = 256U;
    constexpr double kPi = 3.14159265358979323846;

    for (const std::uint32_t device_rate : kDeviceRates) {
        LinuxJackPresetGraphBridge bridge;
        std::string error;
        const auto initial = boost_preset(
            "preset.jack.rate-adaptation", 0.0);
        const auto replacement = boost_preset(
            "preset.jack.rate-adaptation-switched", 3.0);
        if (!expect(bridge.prepare(initial, {}, device_rate, 2U,
                                   kBlockFrames, error),
                    "prepare a fixed 48 kHz graph for each supported JACK rate")) {
            if (!error.empty()) {
                std::fprintf(stderr, "rate %u prepare: %s\n", device_rate,
                             error.c_str());
            }
            return false;
        }
        const bool conversion_expected =
            device_rate != LinuxJackPresetGraphBridge::kEngineSampleRateHz;
        if (!expect(bridge.sample_rate_conversion_active() == conversion_expected &&
                        bridge.sample_rate_hz() == device_rate &&
                        (conversion_expected
                             ? bridge.rate_boundary_latency_frames() > 0U &&
                                   bridge.rate_boundary_latency_frames() < 64U &&
                                   bridge.rate_boundary_memory_bytes() > 0U
                             : bridge.rate_boundary_latency_frames() == 0U &&
                                   bridge.rate_boundary_memory_bytes() == 0U),
                    "report active bounded rate conversion, latency, and storage")) {
            return false;
        }

        std::array<float, kBlockFrames> input_left{};
        std::array<float, kBlockFrames> input_right{};
        std::array<float, kBlockFrames> output_left{};
        std::array<float, kBlockFrames> output_right{};
        std::vector<std::uint64_t> durations_ns(kCallbacks, 0U);
        std::uint64_t callback_allocations = 0U;
        std::uint32_t deadline_misses = 0U;
        double output_energy = 0.0;
        std::array<double, kCallbacks> block_energy{};
        float largest_adjacent_delta = 0.0F;
        std::array<float, 2U> previous_output{};
        bool have_previous_output = false;
        bool switched = false;
        const double deadline_ns = static_cast<double>(kBlockFrames) * 1.0e9 /
                                   static_cast<double>(device_rate);

        for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
            if (callback == kSwitchCallback) {
                if (!expect(bridge.request(replacement, {},
                                           GraphTailPolicy::cut(), error),
                            "prepare a no-gap effect switch on the converted graph")) {
                    if (!error.empty()) {
                        std::fprintf(stderr, "rate %u switch: %s\n",
                                     device_rate, error.c_str());
                    }
                    return false;
                }
            }
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                const double time = static_cast<double>(
                    callback * kBlockFrames + frame) / device_rate;
                const float sample = static_cast<float>(
                    0.1 * std::sin(2.0 * kPi * 440.0 * time));
                input_left[frame] = sample;
                input_right[frame] = sample;
            }

            allocations.store(0U, std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
            const auto start = std::chrono::steady_clock::now();
            bridge.process({input_left.data(), input_right.data()},
                           {output_left.data(), output_right.data()},
                           kBlockFrames);
            const auto finish = std::chrono::steady_clock::now();
            count_allocations.store(false, std::memory_order_release);
            callback_allocations += allocations.load(std::memory_order_relaxed);
            const auto duration_ns = static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start)
                    .count());
            durations_ns[callback] = duration_ns;
            if (static_cast<double>(duration_ns) > deadline_ns) {
                ++deadline_misses;
            }

            double current_block_energy = 0.0;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                const std::array<float, 2U> current{
                    output_left[frame], output_right[frame]};
                for (std::size_t channel = 0U; channel < current.size(); ++channel) {
                    current_block_energy += static_cast<double>(current[channel]) *
                                            static_cast<double>(current[channel]);
                    output_energy += static_cast<double>(current[channel]) *
                                     static_cast<double>(current[channel]);
                    if (have_previous_output) {
                        largest_adjacent_delta = std::max(
                            largest_adjacent_delta,
                            std::abs(current[channel] - previous_output[channel]));
                    }
                }
                previous_output = current;
                have_previous_output = true;
            }
            block_energy[callback] = current_block_energy;
            if (callback >= kSwitchCallback && !switched &&
                bridge.active_preset_id() == replacement.id) {
                switched = bridge.active_preset_id() == replacement.id &&
                           bridge.reclaim_retired();
            }
        }

        std::sort(durations_ns.begin(), durations_ns.end());
        const std::uint64_t p95_ns =
            durations_ns[percentile_index(durations_ns.size(), 95U)];
        const std::uint64_t maximum_ns = durations_ns.back();
        const bool all_blocks_audible = std::all_of(
            block_energy.begin(), block_energy.end(),
            [](const double energy) { return energy > 1.0e-8; });
        std::printf(
            "LINUX_JACK_RATE_BOUNDARY device_rate=%u graph_rate=%u "
            "latency_frames=%zu boundary_memory_bytes=%zu "
            "workspace_bytes=%zu callbacks=%zu p95_ns=%llu "
            "p95_percent=%.5f max_ns=%llu max_percent=%.5f "
            "deadline_misses=%u/%zu allocations=%llu underflow_frames=%llu "
            "output_energy=%.9g max_adjacent_delta=%.9g switched=%s\n",
            device_rate, LinuxJackPresetGraphBridge::kEngineSampleRateHz,
            bridge.rate_boundary_latency_frames(),
            bridge.rate_boundary_memory_bytes(), bridge.workspace_bytes(),
            kCallbacks, static_cast<unsigned long long>(p95_ns),
            100.0 * static_cast<double>(p95_ns) / deadline_ns,
            static_cast<unsigned long long>(maximum_ns),
            100.0 * static_cast<double>(maximum_ns) / deadline_ns,
            deadline_misses, kCallbacks,
            static_cast<unsigned long long>(callback_allocations),
            static_cast<unsigned long long>(
                bridge.rate_boundary_underflow_frames()),
            output_energy, largest_adjacent_delta, switched ? "yes" : "no");
        if (!expect(!bridge.callback_failed() && switched &&
                        all_blocks_audible && output_energy > 1.0e-5 &&
                        largest_adjacent_delta < 0.2F &&
                        deadline_misses == 0U && callback_allocations == 0U &&
                        bridge.rate_boundary_underflow_frames() == 0U,
                    "converted JACK graph preserves continuous audio and no-allocation deadline service")) {
            return false;
        }
    }
    return true;
}

} // namespace

void* operator new(const std::size_t size) {
    note_allocation();
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    note_allocation();
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new(const std::size_t size, const std::align_val_t alignment) {
    note_allocation();
    void* memory = nullptr;
    if (posix_memalign(&memory, static_cast<std::size_t>(alignment),
                       size == 0U ? 1U : size) == 0) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size,
                     const std::align_val_t alignment) {
    return ::operator new(size, alignment);
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete[](void* memory, std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept {
    std::free(memory);
}
void operator delete(void* memory, std::size_t,
                     std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete[](void* memory, std::size_t,
                       std::align_val_t) noexcept {
    std::free(memory);
}

int main() {
    if (!test_capture_calibration_requires_exact_selected_ports() ||
        !test_prerecorded_guitar_scene_switch() ||
        !test_prerecorded_guitar_cabinet_library_handoff() ||
        !test_mbc_peak_maximize_saved_preset_switch_on_linux_jack() ||
        !test_maximum_graph_preset_and_effect_switches_on_prerecorded_guitar() ||
        !test_linux_nam_library_saved_stage_assignment() ||
        !test_user_supplied_nam_preset_uses_asset_root() ||
        !test_delay_tail_rejection_preserves_active_graph() ||
        !test_global_gate_and_peaks_on_linux_jack_bridge() ||
        !test_expression_controller_reaches_linux_jack_graph_without_callback_work() ||
        !test_oversized_callback_dry_through_requests_reprepare() ||
        !test_large_jack_block_is_split_into_bounded_graph_calls() ||
        !test_jack_fixed_rate_graph_adaptation()) {
        return 1;
    }
    std::puts("Linux JACK preset graph bridge tests passed");
    return 0;
}
