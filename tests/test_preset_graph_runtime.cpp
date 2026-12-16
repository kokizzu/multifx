#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <iostream>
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
        throw std::runtime_error("preset graph runtime test failed");
    }
}

Stage stage(std::string id, std::string effect_id, bool enabled,
            std::vector<Parameter> parameters = {}) {
    Stage result;
    result.id = std::move(id);
    result.effect_id = std::move(effect_id);
    result.effect_version = 1U;
    result.enabled = enabled;
    result.parameters = std::move(parameters);
    return result;
}

PresetDocument document(std::string id, std::vector<Stage> stages) {
    PresetDocument result;
    result.id = std::move(id);
    result.name = "Runtime test";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages = std::move(stages);
    return result;
}

Parameter number(std::string id, double value) {
    return Parameter{std::move(id), ParameterType::number, value};
}

void test_scene_mapping_and_gapless_switch() {
    auto base = document("preset.base", {
        stage("stage.boost", "clean-boost", false,
              {number("gain_db", 0.0)})});
    Scene scene;
    scene.id = "scene.lift";
    scene.name = "Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true, {number("gain_db", 6.0)}});
    base.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures stereo 48 kHz blocks");
    require(runtime.load_initial(base, {}, error),
            "base preset builds before playback");
    require(runtime.active_preset_id() == "preset.base" &&
                runtime.active_scene_id().empty(),
            "base preset identity is reported before a switch");

    auto next = base;
    next.id = "preset.next";
    next.scenes.clear();
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    require(runtime.request(next, {}, GraphTailPolicy::cut(), error),
            "valid replacement graph is prepared off callback");
    require(runtime.pending_graph_memory_bytes() > 0U &&
                runtime.memory_bytes() >= runtime.active_graph_memory_bytes() +
                                           runtime.pending_graph_memory_bytes(),
            "overlap memory reports both prepared graphs and workspaces");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (float sample : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.05F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(callback_ok, "replacement graph processes every callback block");
    require(every_sample_audible,
            "preset crossfade has no silent samples on a sustained input");
    require(allocations_after == allocations_before,
            "preset preparation and crossfade allocate nothing in callbacks");
    require(runtime.active_preset_id() == "preset.next",
            "active preset identity follows the graph after its crossfade");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "old graph remains retained until control-thread reclamation");
    require(runtime.reclaim_retired(),
            "control thread reclaims the old graph after the handoff");
    require(runtime.active_preset_id() == "preset.next" &&
                runtime.pending_graph_memory_bytes() == 0U,
            "reclamation leaves the replacement graph active");

    require(runtime.request(base, "scene.lift", GraphTailPolicy::cut(), error),
            "scene overrides prepare a new graph");
    for (std::size_t block = 0U; block < 12U; ++block) {
        require(runtime.process(input, output),
                "scene replacement remains processable");
    }
    require(runtime.active_preset_id() == "preset.base" &&
                runtime.active_scene_id() == "scene.lift",
            "active scene identity is visible after crossfade");
    require(output.back() > 0.18F,
            "scene enable and gain parameters map to the clean boost");
    require(runtime.reclaim_retired(),
            "scene's prior graph is reclaimed off callback");
}

void test_grunt_boost_scene_mapping_and_gapless_handoff() {
    auto base = document("preset.grunt-scene", {
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true,
              {number("gain_db", 6.0)})});
    Scene lift;
    lift.id = "scene.lift";
    lift.name = "Lift";
    lift.overrides.push_back(SceneOverride{
        "stage.grunt", true, {number("gain_db", 12.0)}});
    base.scenes.push_back(lift);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(base, {}, error),
            "Grunt Boost v1 base stage builds with its gain_db parameter");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::size_t frame_position = 0U;
    const auto fill_sine_block = [&]() {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float phase = 6.2831853071795864769F * 997.0F *
                static_cast<float>(frame_position + frame) / 48000.0F;
            const float sample = 0.2F * std::sin(phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        frame_position += 128U;
    };
    const auto render_steady_rms = [&](bool track_continuity) {
        double square_sum = 0.0;
        std::size_t sample_count = 0U;
        bool callback_ok = true;
        float previous_sample = 0.0F;
        bool has_previous_sample = false;
        float maximum_step = 0.0F;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < 8U; ++block) {
            fill_sine_block();
            callback_ok = runtime.process(input, output) && callback_ok;
            for (const float sample : output) {
                if (!std::isfinite(sample)) callback_ok = false;
                if (track_continuity && has_previous_sample) {
                    maximum_step = std::max(maximum_step,
                                            std::abs(sample - previous_sample));
                }
                previous_sample = sample;
                has_previous_sample = true;
                if (block >= 4U) {
                    square_sum += static_cast<double>(sample) * sample;
                    ++sample_count;
                }
            }
        }
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok, "Grunt Boost graph callbacks remain finite");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "Grunt Boost scene handoff performs no callback allocations");
        if (track_continuity) {
            require(maximum_step < 0.25F,
                    "Grunt Boost 256-frame graph handoff has no output gap or jump");
        }
        return std::sqrt(square_sum / static_cast<double>(sample_count));
    };

    const double base_rms = render_steady_rms(false);
    require(base_rms > 0.25 && base_rms < 0.32,
            "base-stage gain_db=6 maps to the Grunt Boost processor");
    require(runtime.request(base, "scene.lift", GraphTailPolicy::cut(), error),
            "Grunt Boost scene gain override prepares off callback");
    const double lift_rms = render_steady_rms(true);
    require(lift_rms / base_rms > 1.9 && lift_rms / base_rms < 2.1,
            "scene gain_db=12 overrides base gain_db=6");
    require(runtime.active_preset_id() == "preset.grunt-scene" &&
                runtime.active_scene_id() == "scene.lift",
            "Grunt Boost scene identity is active after the crossfade");
    require(runtime.reclaim_retired(),
            "Grunt Boost scene's old graph is reclaimed off callback");
}

void test_grunt_boost_validation_preserves_active_graph() {
    auto valid = document("preset.grunt-valid", {
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true,
              {number("gain_db", 6.0)})});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(valid, {}, error),
            "valid Grunt Boost preset loads before invalid edits");

    auto out_of_range = valid;
    out_of_range.id = "preset.grunt-too-high";
    out_of_range.stages.front().parameters.front().value = 20.01;
    require(!runtime.request(out_of_range, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost gain_db above 20 dB is rejected");

    auto unknown_parameter = valid;
    unknown_parameter.id = "preset.grunt-unknown-parameter";
    unknown_parameter.stages.front().parameters.push_back(
        number("tone", 0.5));
    require(!runtime.request(unknown_parameter, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost rejects parameters outside its gain_db-only schema");

    auto wrong_type = valid;
    wrong_type.id = "preset.grunt-wrong-type";
    wrong_type.stages.front().parameters.front().type = ParameterType::integer;
    wrong_type.stages.front().parameters.front().value = std::int64_t{6};
    require(!runtime.request(wrong_type, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost gain_db requires the numeric parameter type");

    require(runtime.active_preset_id() == "preset.grunt-valid" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid Grunt Boost documents leave the active graph unchanged");
}

void test_grunt_boost_memory_and_neutral_default() {
    auto baseline_document = document("preset.grunt-memory", {
        stage("stage.existing", "clean-boost", false,
              {number("gain_db", 0.0)})});
    auto grunt_document = baseline_document;
    grunt_document.stages.push_back(
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true));

    PresetGraphRuntime baseline_runtime;
    PresetGraphRuntime grunt_runtime;
    std::string error;
    require(baseline_runtime.configure(48000.0F, 2U, 128U, error) &&
                grunt_runtime.configure(48000.0F, 2U, 128U, error) &&
                baseline_runtime.load_initial(baseline_document, {}, error) &&
                grunt_runtime.load_initial(grunt_document, {}, error),
            "base and Grunt Boost graphs build for state accounting");
    const std::size_t baseline_bytes =
        baseline_runtime.active_graph_memory_bytes();
    const std::size_t grunt_bytes = grunt_runtime.active_graph_memory_bytes();
    require(grunt_bytes - baseline_bytes == sizeof(tabletfx::GruntBoost),
            "Grunt Boost adds exactly its fixed processor state to the graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.25F);
    require(grunt_runtime.process(input, output),
            "neutral-default Grunt Boost stage processes a callback");
    for (const float sample : output) {
        require(sample == 0.25F,
                "omitted gain_db defaults to exact unity and bypassed filtering");
    }
}

void test_reordered_graph_handoff_is_gapless() {
    auto current = document("preset.order", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 6.0)}),
        stage("stage.delay", "delay", true,
              {number("time_ms", 350.0), number("feedback", 0.25),
               number("mix", 0.25)})});
    auto reordered = current;
    std::string error;
    require(move_stage(reordered, "stage.boost", 1U, error),
            "stage order can be prepared for a graph handoff");
    require(reordered.stages[0].id == "stage.delay" &&
                reordered.stages[1].id == "stage.boost",
            "reordered preset keeps the requested serial order");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures for stage reorder");
    require(runtime.load_initial(current, {}, error),
            "initial ordered graph loads before playback");
    require(runtime.request(reordered, {}, GraphTailPolicy::cut(), error),
            "reordered graph prepares off callback");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.01F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok, "reordered graph processes every callback block");
    require(every_sample_audible,
            "stage reorder handoff has no silent crossfade samples");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before,
            "stage reorder handoff allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "old ordered graph is reclaimed off callback");
}

void test_delay_tail_and_bounded_memory() {
    auto short_delay = document("preset.short-delay", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 10.0), number("feedback", 0.5),
               number("mix", 0.5)})});
    auto long_delay = short_delay;
    long_delay.id = "preset.long-delay";
    long_delay.stages.front().parameters.front().value = 2000.0;

    PresetGraphRuntime short_runtime;
    PresetGraphRuntime long_runtime;
    std::string error;
    require(short_runtime.configure(48000.0F, 2U, 128U, error) &&
                long_runtime.configure(48000.0F, 2U, 128U, error),
            "short and long delay runtimes configure");
    require(short_runtime.load_initial(short_delay, {}, error) &&
                long_runtime.load_initial(long_delay, {}, error),
            "short and long delays build");
    const std::size_t short_bytes = short_runtime.active_graph_memory_bytes();
    const std::size_t long_bytes = long_runtime.active_graph_memory_bytes();
    require(short_bytes > 0U && long_bytes > short_bytes + 700000U,
            "short delay reserves less memory than a two-second delay");

    auto too_short_drain = document("preset.too-short-drain", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(!long_runtime.request(
                too_short_drain, {}, GraphTailPolicy::drain(1024U, 128U), error),
            "drain request rejects a bound shorter than its outgoing delay path");
    require(long_runtime.active_preset_id() == "preset.long-delay" &&
                long_runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "undersized tail budget leaves the outgoing graph active");

    auto tail_source = document("preset.tail-source", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 1.0), number("feedback", 0.8),
               number("mix", 1.0)})});
    auto tail_destination = document("preset.tail-destination", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(tail_source, {}, error),
            "tail test starts with a configured delay graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input[0] = 0.5F;
    require(runtime.process(input, output), "delay records an impulse");
    input.fill(0.0F);
    require(runtime.request(tail_destination, {},
                            GraphTailPolicy::drain(1024U, 128U), error),
            "replacement requests a bounded old-delay tail drain");

    float tail_peak = 0.0F;
    for (std::size_t block = 0U; block < 16U &&
         runtime.state() != RealtimeEffectGraphSwitcher::State::Retired; ++block) {
        require(runtime.process(input, output),
                "tail drain processes without stopping the graph");
        for (float sample : output) {
            require(std::isfinite(sample), "tail output remains finite");
            tail_peak = std::max(tail_peak, std::abs(sample));
        }
    }
    require(tail_peak > 1.0e-3F,
            "old delay tail remains audible during the graph handoff");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "tail drain retires within its configured frame bound");
    require(runtime.reclaim_retired(),
            "old delay graph is destroyed only on the control thread");

    auto longer_tail_source = document("preset.long-tail-source", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 100.0), number("feedback", 0.8),
               number("mix", 1.0)})});
    PresetGraphRuntime longer_tail_runtime;
    require(longer_tail_runtime.configure(48000.0F, 2U, 128U, error) &&
                longer_tail_runtime.load_initial(longer_tail_source, {}, error),
            "long-delay tail test configures");
    input.fill(0.0F);
    input[0] = 0.5F;
    require(longer_tail_runtime.process(input, output),
            "long delay captures the test impulse");
    input.fill(0.0F);
    for (std::size_t block = 0U; block < 10U; ++block) {
        require(longer_tail_runtime.process(input, output),
                "long delay advances before the saved-graph switch");
    }
    require(!longer_tail_runtime.request(
                tail_destination, {}, GraphTailPolicy::drain(8192U, 128U), error),
            "tail bound that reaches only the first echo rejects repeat truncation");
    require(longer_tail_runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                longer_tail_runtime.active_preset_id() == "preset.long-tail-source",
            "insufficient repeat window preserves the active delay graph");
    require(longer_tail_runtime.request(
                tail_destination, {}, GraphTailPolicy::drain(16384U, 128U), error),
            "long-delay switch allows the initial echo and a complete repeat interval");
    float first_echo_peak = 0.0F;
    float second_echo_peak = 0.0F;
    std::size_t frames_since_request = 0U;
    for (std::size_t block = 0U; block < 140U &&
         longer_tail_runtime.state() != RealtimeEffectGraphSwitcher::State::Retired;
         ++block) {
        require(longer_tail_runtime.process(input, output),
                "long-delay tail drain keeps the callback active");
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t elapsed = frames_since_request + frame;
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float sample = output[frame * 2U + channel];
                const std::size_t first_echo_start = 50U * 48U;
                const std::size_t first_echo_end = 100U * 48U;
                const std::size_t second_echo_start = 150U * 48U;
                const std::size_t second_echo_end = 200U * 48U;
                if (elapsed >= first_echo_start && elapsed < first_echo_end) {
                    first_echo_peak = std::max(first_echo_peak, std::abs(sample));
                }
                if (elapsed >= second_echo_start && elapsed < second_echo_end) {
                    second_echo_peak = std::max(second_echo_peak, std::abs(sample));
                }
            }
        }
        frames_since_request += 128U;
    }
    require(first_echo_peak > 0.1F,
            "tail drain waits for and emits the first delayed impulse");
    require(second_echo_peak > 0.05F,
            "tail drain waits through the quiet gap and emits a feedback repeat");
    require(longer_tail_runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "long-delay tail retires within the accepted bound");
    require(longer_tail_runtime.reclaim_retired(),
            "long-delay graph is reclaimed after its delayed echo");
}

void test_unsupported_graph_leaves_active_graph_unchanged() {
    auto valid = document("preset.valid", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(valid, {}, error),
            "valid preset loads before rejection checks");

    auto unsupported = document("preset.unsupported", {
        stage("stage.unknown", "unknown-effect", true)});
    require(!runtime.request(unsupported, {}, GraphTailPolicy::cut(), error),
            "unknown effect is rejected");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.active_preset_id() == "preset.valid",
            "unknown effect leaves the active graph untouched");

    auto out_of_range = valid;
    out_of_range.id = "preset.bad-range";
    out_of_range.stages.front().parameters.front().value = 25.0;
    require(!runtime.request(out_of_range, {}, GraphTailPolicy::cut(), error),
            "out-of-range boost parameter is rejected");

    auto unknown_parameter = valid;
    unknown_parameter.id = "preset.bad-parameter";
    unknown_parameter.stages.front().parameters.push_back(
        number("hidden", 0.0));
    require(!runtime.request(unknown_parameter, {}, GraphTailPolicy::cut(), error),
            "unsupported stage parameter is rejected");

    auto unsupported_version = valid;
    unsupported_version.id = "preset.bad-version";
    unsupported_version.stages.front().effect_version = 2U;
    require(!runtime.request(unsupported_version, {}, GraphTailPolicy::cut(), error),
            "unsupported effect version is rejected");

    auto wrong_type = valid;
    wrong_type.id = "preset.integer-parameter";
    wrong_type.stages.front().parameters.front().type = ParameterType::integer;
    wrong_type.stages.front().parameters.front().value = std::int64_t{6};
    require(!runtime.request(wrong_type, {}, GraphTailPolicy::cut(), error),
            "continuous effect parameters require their declared number type");

    auto controller = valid;
    controller.id = "preset.controller";
    controller.controllers.push_back(ControllerAssignment{
        "controller.1", "expression.1", "stage.boost", "gain_db",
        0.0, 12.0, ControllerCurve::linear, false});
    require(!runtime.request(controller, {}, GraphTailPolicy::cut(), error),
            "unsupported controller assignment is rejected");

    auto synchronized = valid;
    synchronized.id = "preset.sync";
    synchronized.tempo.sync = true;
    require(!runtime.request(synchronized, {}, GraphTailPolicy::cut(), error),
            "tempo-synchronized graph is rejected until its effects support it");

    auto mismatched_layout = valid;
    mismatched_layout.id = "preset.layout";
    mismatched_layout.routing.input_layout = ChannelLayout::mono;
    require(!runtime.request(mismatched_layout, {}, GraphTailPolicy::cut(), error),
            "input/output routing that differs from the host is rejected");

    auto assets = valid;
    assets.id = "preset.asset";
    assets.assets.push_back(AssetRef{
        "asset.user", AssetKind::impulse_response, "Models/user.wav",
        std::string(64U, 'a'),
        AssetProvenance{"user", "user supplied", "user supplied"}});
    require(!runtime.request(assets, {}, GraphTailPolicy::cut(), error),
            "unsupported impulse response assets are rejected by the graph runtime");

    require(!runtime.request(valid, "scene.missing", GraphTailPolicy::cut(), error),
            "unknown scene is rejected");

    std::array<float, 256U> input{};
    std::array<float, 255U> short_output{};
    require(!runtime.process(input, short_output),
            "runtime rejects mismatched input/output span lengths");
    std::array<float, 255U> partial_frame{};
    std::array<float, 255U> partial_output{};
    require(!runtime.process(partial_frame, partial_output),
            "runtime rejects partial interleaved frames");

    require(runtime.active_preset_id() == "preset.valid" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "every failed graph preparation preserves active playback");
}

void test_workspace_and_channel_limits() {
    PresetGraphRuntime runtime;
    std::string error;
    require(!runtime.configure(192000.1F, 2U, 128U, error),
            "rates above the documented 192 kHz bound are rejected");
    require(!runtime.configure(48000.0F, 3U, 128U, error),
            "layouts other than mono/stereo are rejected");
    require(!runtime.configure(48000.0F, 2U, 8193U, error),
            "blocks larger than the preallocation bound are rejected");
    require(runtime.configure(48000.0F, 1U, 8192U, error),
            "maximum-size mono workspace configures successfully");
}

PresetDocument make_nam_graph_document(const std::filesystem::path& model_path,
                                       std::string id, bool enabled) {
    PresetDocument result = document(std::move(id), {
        stage("stage.nam", "nam-amp", enabled,
              {Parameter{"model", ParameterType::asset,
                         std::string{"asset.capture"}},
               number("input_compensation_db", 0.0),
               Parameter{"normalization_enabled", ParameterType::boolean, false},
               number("normalization_trim_db", 0.0),
               Parameter{"amp_eq_enabled", ParameterType::boolean, false}})});
    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    result.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, "A2.nam",
        inspection.file_sha256,
        AssetProvenance{"existing third-party test fixture",
                         "fixture terms remain external to this project",
                         "NeuralAmpModelerCore example_models/A2.nam"}});
    return result;
}

void test_user_supplied_nam_stage_in_versioned_graph() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_root = root /
        "third_party/NeuralAmpModelerCore/example_models";
    const auto model_path = model_root / "A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 1024U,
            "NAM graph integration requires local 48 kHz stereo guitar DI");

    std::string error;
    auto bypassed = make_nam_graph_document(model_path, "preset.nam-off", false);
    require(validate(bypassed, error),
            "NAM preset records model asset path, hash, and provenance");
    {
        PresetGraphRuntime runtime;
        require(runtime.configure(48000.0F, 2U, 128U, error),
                "NAM bypass graph configures for stereo 48 kHz callbacks");
        require(runtime.load_initial(bypassed, {}, error),
                "disabled NAM slot avoids file loading and works without an asset root");
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::copy_n(guitar.interleaved.begin(), input.size(), input.begin());
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool callback_ok = runtime.process(input, output);
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok && output == input,
                "disabled NAM stage defaults to exact dry bypass");
        require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
                "disabled NAM slot uses no callback allocation or inference work");
    }

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "NAM graph runtime configures for the integration handoff");
    auto clean = document("preset.clean", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(runtime.load_initial(clean, {}, error),
            "neutral clean graph loads before user model preparation");

    auto active = make_nam_graph_document(model_path, "preset.nam-on", true);
    active.stages.front().parameters.push_back(
        number("amp_eq_bass_db", 3.0));
    active.stages.front().parameters.push_back(
        Parameter{"amp_eq_low_cut_enabled", ParameterType::boolean, true});
    active.stages.front().parameters.push_back(
        number("amp_eq_low_cut_hz", 80.0));
    for (auto& parameter : active.stages.front().parameters) {
        if (parameter.id == "normalization_enabled") parameter.value = true;
        if (parameter.id == "amp_eq_enabled") parameter.value = true;
    }
    require(validate(active, error),
            "NAM stage accepts model-attached normalization and EQ settings");
    require(runtime.request(active, {}, GraphTailPolicy::cut(), model_root, error),
            "NAM graph and model are prepared off callback and queued for handoff");
    const std::size_t overlap_bytes = runtime.memory_bytes();
    require(runtime.pending_graph_memory_bytes() > 0U &&
                overlap_bytes >= runtime.active_graph_memory_bytes() +
                                     runtime.pending_graph_memory_bytes(),
            "overlap memory counts both the active and prepared model graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    bool callback_ok = true;
    bool finite_output = true;
    double output_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = (block * input.size()) %
            (guitar.interleaved.size() - input.size());
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            output_energy += static_cast<double>(sample) * sample;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output && output_energy > 1.0e-8,
            "NAM graph processes prerecorded guitar without a silent route");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "NAM graph handoff and processing allocate nothing in callbacks");
    require(runtime.active_preset_id() == "preset.nam-on" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "NAM preset activates after the 256-frame graph crossfade");
    require(runtime.reclaim_retired(),
            "old graph is reclaimed off callback after the NAM handoff");

    clean.id = "preset.after-nam";
    require(runtime.request(clean, {}, GraphTailPolicy::drain(2048U, 128U), error),
            "NAM outgoing state accepts an explicit bounded zero-input drain");
    input.fill(0.0F);
    callback_ok = true;
    finite_output = true;
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 20U &&
         runtime.state() != RealtimeEffectGraphSwitcher::State::Retired; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "NAM model drains zero input within the caller-selected bound");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "NAM bounded tail drain allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "old NAM state is destroyed after the explicit drain completes");

    auto bad_hash = active;
    bad_hash.id = "preset.nam-bad-hash";
    bad_hash.assets.front().sha256 = std::string(64U, '0');
    require(!runtime.request(bad_hash, {}, GraphTailPolicy::cut(), model_root, error),
            "NAM graph rejects a mismatch against the exact-file asset digest");
    require(runtime.active_preset_id() == "preset.after-nam" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "bad NAM asset does not mutate active preset playback");

    auto multiple_models = active;
    multiple_models.id = "preset.two-nam-models";
    multiple_models.stages.push_back(stage(
        "stage.nam.2", "nam-amp", false,
        {Parameter{"model", ParameterType::asset,
                   std::string{"asset.capture"}}}));
    require(!runtime.request(multiple_models, {}, GraphTailPolicy::cut(),
                             model_root, error),
            "preset graph enforces one bounded NAM model slot");
    require(runtime.active_preset_id() == "preset.after-nam" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "excess NAM model stages fail without changing active playback");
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
        test_scene_mapping_and_gapless_switch();
        test_grunt_boost_scene_mapping_and_gapless_handoff();
        test_grunt_boost_validation_preserves_active_graph();
        test_grunt_boost_memory_and_neutral_default();
        test_reordered_graph_handoff_is_gapless();
        test_delay_tail_and_bounded_memory();
        test_unsupported_graph_leaves_active_graph_unchanged();
        test_workspace_and_channel_limits();
        test_user_supplied_nam_stage_in_versioned_graph();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << error.what() << '\n';
        return 1;
    }
    std::cout << "Preset graph runtime tests passed\n";
    return 0;
}
