#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;

constexpr float kSampleRateHz = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 5000U;
constexpr std::size_t kMeasuredCallbacks = 100000U;
constexpr double kCallbackBudgetNs =
    1'000'000'000.0 * static_cast<double>(kFrames) / kSampleRateHz;
constexpr std::string_view kDefaultAudioPath =
    "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
    "directinput/directinput_01.wav";

struct CallbackProfile final {
    std::vector<double> elapsed_ns;
    std::size_t deadline_misses = 0U;
    std::size_t memory_bytes = 0U;
    double checksum = 0.0;
};

PresetDocument make_preset(std::string id, double gain_db,
                           double time_ms, double feedback, double mix) {
    PresetDocument result;
    result.id = std::move(id);
    result.name = "Preset overlap benchmark";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.push_back(Stage{
        "stage.boost", "clean-boost", 1U, true,
        {Parameter{"gain_db", ParameterType::number, gain_db}}});
    result.stages.push_back(Stage{
        "stage.delay", "delay", 1U, true,
        {Parameter{"time_ms", ParameterType::number, time_ms},
         Parameter{"feedback", ParameterType::number, feedback},
         Parameter{"mix", ParameterType::number, mix}}});
    return result;
}

PresetDocument make_maximum_preset(std::string id, const double gain_db) {
    constexpr std::array<std::string_view, 13U> effect_ids{
        "clean-boost", tabletfx::GruntBoost::kStableId, "compressor", "delay",
        "dattorro-reverb", "envelope-wah", "guitar-graphic-eq", "clean-boost",
        "compressor", "delay", "dattorro-reverb", "envelope-wah",
        "guitar-graphic-eq"};
    PresetDocument result;
    result.id = std::move(id);
    result.name = "Maximum supported graph benchmark";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.reserve(effect_ids.size());
    for (std::size_t index = 0U; index < effect_ids.size(); ++index) {
        const std::string effect_id(effect_ids[index]);
        std::vector<Parameter> parameters;
        if (index == 0U) {
            parameters.push_back(
                Parameter{"gain_db", ParameterType::number, gain_db});
        } else if (effect_id == "clean-boost" ||
                   effect_id == tabletfx::GruntBoost::kStableId) {
            parameters.push_back(
                Parameter{"gain_db", ParameterType::number, 0.0});
        } else if (effect_id == "delay") {
            parameters = {
                Parameter{"time_ms", ParameterType::number, 180.0},
                Parameter{"feedback", ParameterType::number, 0.18},
                Parameter{"mix", ParameterType::number, 0.12}};
        } else if (effect_id == "dattorro-reverb") {
            parameters = {
                Parameter{"mode", ParameterType::choice, std::string{"room"}},
                Parameter{"time_seconds", ParameterType::number, 0.8},
                Parameter{"predelay_ms", ParameterType::number, 8.0},
                Parameter{"color_percent", ParameterType::number, 40.0},
                Parameter{"mix_percent", ParameterType::number, 12.0}};
        }
        result.stages.push_back(Stage{
            "stage.slot." + std::to_string(index), effect_id, 1U, true,
            std::move(parameters)});
    }
    return result;
}

PresetDocument make_nam_preset(const std::filesystem::path& model_path) {
    auto result = make_preset("preset.nam-plus-effects", 0.0, 350.0, 0.25, 0.25);
    result.stages.insert(result.stages.begin(), Stage{
        "stage.nam", "nam-amp", 1U, true,
        {Parameter{"model", ParameterType::asset, std::string{"asset.user-model"}},
         Parameter{"normalization_enabled", ParameterType::boolean, true},
         Parameter{"input_compensation_db", ParameterType::number, 0.0},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0}}});
    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    result.assets.push_back(AssetRef{
        "asset.user-model", AssetKind::nam_model, model_path.filename().string(),
        inspection.file_sha256,
        AssetProvenance{"local benchmark fixture",
                         "original model terms remain external",
                         model_path.filename().string()}});
    return result;
}

PresetDocument make_nam_slot_preset(const std::filesystem::path& model_path,
                                    const std::size_t nam_slot_count,
                                    const std::size_t active_nam_count = 1U) {
    if (nam_slot_count < 1U || nam_slot_count > 9U) {
        throw std::runtime_error("NAM slot benchmark count must be from one through nine");
    }
    if (active_nam_count < 1U || active_nam_count > nam_slot_count) {
        throw std::runtime_error("active NAM benchmark count must fit its model slots");
    }
    PresetDocument result;
    result.id = "preset.nam-" + std::to_string(nam_slot_count) +
        "-slots-" + std::to_string(active_nam_count) + "-active";
    result.name = "NAM model-slot graph benchmark";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.reserve(nam_slot_count + 4U);
    for (std::size_t slot = 1U; slot <= nam_slot_count; ++slot) {
        result.stages.push_back(Stage{
            "stage.nam.slot." + std::to_string(slot), "nam-amp", 1U,
            slot <= active_nam_count,
            {Parameter{"model", ParameterType::asset,
                       std::string{"asset.user-model"}},
             Parameter{"normalization_enabled", ParameterType::boolean, true},
             Parameter{"input_compensation_db", ParameterType::number, 0.0},
             Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0}}});
    }
    result.stages.push_back(Stage{"stage.pedal.wah", "envelope-wah", 1U, true, {}});
    result.stages.push_back(Stage{"stage.pedal.compressor", "compressor", 1U, true, {}});
    result.stages.push_back(Stage{
        "stage.pedal.graphic-eq", "guitar-graphic-eq", 1U, true, {}});
    result.stages.push_back(Stage{
        "stage.pedal.clean-boost", "clean-boost", 1U, true,
        {Parameter{"gain_db", ParameterType::number, 0.0}}});
    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    result.assets.push_back(AssetRef{
        "asset.user-model", AssetKind::nam_model, model_path.filename().string(),
        inspection.file_sha256,
        AssetProvenance{"local benchmark fixture",
                         "original model terms remain external",
                         model_path.filename().string()}});
    for (std::size_t slot = 2U; slot <= nam_slot_count; ++slot) {
        Scene scene;
        scene.id = "scene.nam.slot." + std::to_string(slot);
        scene.name = "NAM model slot " + std::to_string(slot);
        scene.overrides.push_back(SceneOverride{
            "stage.nam.slot.1", false, {}});
        scene.overrides.push_back(SceneOverride{
            "stage.nam.slot." + std::to_string(slot), true, {}});
        result.scenes.push_back(std::move(scene));
    }
    return result;
}

void next_input_block(const tabletfx::AudioBuffer& audio,
                      std::size_t& cursor,
                      std::array<float, kSamples>& input) noexcept {
    const std::size_t sample_count = audio.interleaved.size();
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        input[sample] = audio.interleaved[cursor];
        ++cursor;
        if (cursor == sample_count) cursor = 0U;
    }
}

template <typename Message>
void require(bool condition, Message&& message) {
    if (!condition) throw std::runtime_error(std::string(std::forward<Message>(message)));
}

CallbackProfile measure_steady(const tabletfx::AudioBuffer& audio,
                               const PresetDocument& preset,
                               const std::filesystem::path& asset_root = {},
                               const std::size_t measured_callbacks =
                                   kMeasuredCallbacks) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(preset, {}, asset_root, error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    CallbackProfile profile;
    profile.memory_bytes = runtime.memory_bytes();
    profile.elapsed_ns.reserve(measured_callbacks);
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + measured_callbacks; ++callback) {
        next_input_block(audio, cursor, input);
        const auto start = Clock::now();
        require(runtime.process(input, output), "steady graph rejected an audio block");
        const double elapsed = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        if (callback < kWarmupCallbacks) continue;
        profile.elapsed_ns.push_back(elapsed);
        if (elapsed > kCallbackBudgetNs) ++profile.deadline_misses;
        profile.checksum += output[0U] + output[1U];
    }
    return profile;
}

CallbackProfile measure_controller_updates(
    const tabletfx::AudioBuffer& audio, const PresetDocument& preset,
    const std::size_t measured_callbacks = kMeasuredCallbacks) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(preset, {}, error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    CallbackProfile profile;
    profile.memory_bytes = runtime.memory_bytes();
    profile.elapsed_ns.reserve(measured_callbacks);
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + measured_callbacks; ++callback) {
        next_input_block(audio, cursor, input);
        const float position = callback % 2U == 0U ? 0.0F : 1.0F;
        require(runtime.set_controller_value("expression.1", position),
                "benchmark controller source is bound");
        const auto start = Clock::now();
        require(runtime.process(input, output),
                "controller graph rejected an audio block");
        const double elapsed = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        if (callback < kWarmupCallbacks) continue;
        profile.elapsed_ns.push_back(elapsed);
        if (elapsed > kCallbackBudgetNs) ++profile.deadline_misses;
        profile.checksum += output[0U] + output[1U];
    }
    return profile;
}

struct NamActiveTransitionProfile final {
    CallbackProfile crossfade;
    std::vector<double> preparation_ms;
    std::size_t peak_overlap_bytes = 0U;
    std::size_t peak_active_graph_bytes = 0U;
    std::size_t peak_pending_graph_bytes = 0U;
    std::size_t completed_switches = 0U;
};

NamActiveTransitionProfile measure_nam_active_transitions(
    const tabletfx::AudioBuffer& audio, const PresetDocument& first,
    const PresetDocument& second, const std::filesystem::path& asset_root,
    const std::size_t switch_count) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(first, {}, asset_root, error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    NamActiveTransitionProfile result;
    result.crossfade.elapsed_ns.reserve(switch_count * 2U);
    result.preparation_ms.reserve(switch_count);
    using Clock = std::chrono::steady_clock;
    for (std::size_t change = 0U; change < switch_count; ++change) {
        const PresetDocument& replacement = change % 2U == 0U ? second : first;
        const auto preparation_start = Clock::now();
        require(runtime.request(replacement, {}, GraphTailPolicy::cut(),
                                asset_root, error), error);
        result.preparation_ms.push_back(
            std::chrono::duration<double, std::milli>(
                Clock::now() - preparation_start).count());
        const std::size_t overlap = runtime.memory_bytes();
        if (overlap > result.peak_overlap_bytes) {
            result.peak_overlap_bytes = overlap;
            result.peak_active_graph_bytes = runtime.active_graph_memory_bytes();
            result.peak_pending_graph_bytes = runtime.pending_graph_memory_bytes();
        }
        for (std::size_t callback = 0U; callback < 2U; ++callback) {
            next_input_block(audio, cursor, input);
            const auto start = Clock::now();
            require(runtime.process(input, output),
                    "multi-NAM graph transition rejected a guitar block");
            const double elapsed = std::chrono::duration<double, std::nano>(
                Clock::now() - start).count();
            result.crossfade.elapsed_ns.push_back(elapsed);
            if (elapsed > kCallbackBudgetNs) ++result.crossfade.deadline_misses;
            double energy = 0.0;
            for (const float sample : output) {
                require(std::isfinite(sample),
                        "multi-NAM graph transition produced non-finite audio");
                energy += static_cast<double>(sample) * sample;
            }
            require(energy > 1.0e-12,
                    "multi-NAM graph transition produced a silent callback");
            result.crossfade.checksum += output[0U] + output[1U];
        }
        require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                    runtime.active_preset_id() == replacement.id,
                "multi-NAM transition did not complete in two callbacks");
        require(runtime.reclaim_retired(),
                "old multi-NAM graph was not reclaimed off callback");
        ++result.completed_switches;
    }
    result.crossfade.memory_bytes = result.peak_overlap_bytes;
    return result;
}

struct TransitionProfiles final {
    CallbackProfile crossfade;
    CallbackProfile tail_drain;
    std::size_t peak_overlap_bytes = 0U;
    std::size_t active_graph_bytes_at_peak = 0U;
    std::size_t retained_graph_bytes_at_peak = 0U;
    std::size_t completed_switches = 0U;
};

TransitionProfiles measure_transitions(const tabletfx::AudioBuffer& audio,
                                       const PresetDocument& first,
                                       const PresetDocument& second,
                                       const std::filesystem::path& asset_root = {}) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(first, {}, asset_root, error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    TransitionProfiles profiles;
    profiles.crossfade.elapsed_ns.reserve(kMeasuredCallbacks / 100U);
    profiles.tail_drain.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        next_input_block(audio, cursor, input);
        const auto before = runtime.state();
        const auto start = Clock::now();
        require(runtime.process(input, output), "transition graph rejected an audio block");
        const double elapsed = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        if (callback >= kWarmupCallbacks) {
            CallbackProfile* profile = nullptr;
            if (before == RealtimeEffectGraphSwitcher::State::Pending ||
                before == RealtimeEffectGraphSwitcher::State::Fading) {
                profile = &profiles.crossfade;
            } else if (before == RealtimeEffectGraphSwitcher::State::DrainingTail) {
                profile = &profiles.tail_drain;
            }
            if (profile != nullptr) {
                profile->elapsed_ns.push_back(elapsed);
                if (elapsed > kCallbackBudgetNs) ++profile->deadline_misses;
                profile->checksum += output[0U] + output[1U];
            }
        }

        const auto after = runtime.state();
        if (after == RealtimeEffectGraphSwitcher::State::Retired &&
            runtime.reclaim_retired()) {
            ++profiles.completed_switches;
        }
        if (runtime.pending_graph_memory_bytes() > 0U) {
            const std::size_t overlap_bytes = runtime.memory_bytes();
            if (overlap_bytes > profiles.peak_overlap_bytes) {
                profiles.peak_overlap_bytes = overlap_bytes;
                profiles.active_graph_bytes_at_peak =
                    runtime.active_graph_memory_bytes();
                profiles.retained_graph_bytes_at_peak =
                    runtime.pending_graph_memory_bytes();
            }
        }

        if (runtime.state() == RealtimeEffectGraphSwitcher::State::Idle) {
            const PresetDocument& replacement =
                runtime.active_preset_id() == first.id ? second : first;
            require(runtime.request(
                        replacement, {}, GraphTailPolicy::drain(144000U, 128U),
                        asset_root, error),
                    error);
            const std::size_t overlap_bytes = runtime.memory_bytes();
            if (overlap_bytes > profiles.peak_overlap_bytes) {
                profiles.peak_overlap_bytes = overlap_bytes;
                profiles.active_graph_bytes_at_peak =
                    runtime.active_graph_memory_bytes();
                profiles.retained_graph_bytes_at_peak =
                    runtime.pending_graph_memory_bytes();
            }
        }
    }
    return profiles;
}

struct NamSlotSwitchProfile final {
    CallbackProfile crossfade;
    std::vector<double> preparation_ms;
    std::size_t peak_overlap_bytes = 0U;
    std::size_t completed_switches = 0U;
};

NamSlotSwitchProfile measure_nam_slot_switches(
    const tabletfx::AudioBuffer& audio, const PresetDocument& preset,
    const std::filesystem::path& model_path) {
    constexpr std::size_t kSwitchCount = 100U;
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(preset, {}, model_path.parent_path(), error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    NamSlotSwitchProfile result;
    result.crossfade.elapsed_ns.reserve(kSwitchCount * 2U);
    result.preparation_ms.reserve(kSwitchCount);
    using Clock = std::chrono::steady_clock;
    for (std::size_t change = 0U; change < kSwitchCount; ++change) {
        const std::size_t slot = 2U + change % 8U;
        const std::string scene_id = "scene.nam.slot." + std::to_string(slot);
        const auto preparation_start = Clock::now();
        require(runtime.request(preset, scene_id, GraphTailPolicy::cut(),
                                model_path.parent_path(), error), error);
        result.preparation_ms.push_back(
            std::chrono::duration<double, std::milli>(
                Clock::now() - preparation_start).count());
        result.peak_overlap_bytes = std::max(
            result.peak_overlap_bytes, runtime.memory_bytes());
        for (std::size_t callback = 0U; callback < 2U; ++callback) {
            next_input_block(audio, cursor, input);
            const auto start = Clock::now();
            require(runtime.process(input, output),
                    "NAM slot scene switch rejected a guitar block");
            const double elapsed = std::chrono::duration<double, std::nano>(
                Clock::now() - start).count();
            result.crossfade.elapsed_ns.push_back(elapsed);
            if (elapsed > kCallbackBudgetNs) {
                ++result.crossfade.deadline_misses;
            }
            bool finite_output = true;
            double output_energy = 0.0;
            for (const float sample : output) {
                finite_output = finite_output && std::isfinite(sample);
                output_energy += static_cast<double>(sample) * sample;
            }
            require(finite_output && output_energy > 1.0e-12,
                    "NAM slot scene switch produced a silent or non-finite block");
            result.crossfade.checksum += output[0U] + output[1U];
        }
        require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                    runtime.active_scene_id() == scene_id,
                "NAM slot scene switch did not complete at 256 frames");
        require(runtime.reclaim_retired(),
                "outgoing NAM model graph was not reclaimed off callback");
        ++result.completed_switches;
    }
    result.crossfade.memory_bytes = result.peak_overlap_bytes;
    return result;
}

CallbackProfile measure_wasapi_route(
    const tabletfx::AudioBuffer& audio, const PresetDocument& preset,
    const std::uint16_t input_channels,
    const std::uint16_t output_channels) {
    WasapiPresetGraphProcessor processor;
    std::string error;
    const WasapiRuntimeInfo runtime{
        48000U, static_cast<std::uint32_t>(kFrames),
        input_channels, output_channels};
    require(processor.configure_initial(preset, {}, runtime, error), error);

    std::array<float, kSamples> stereo_input{};
    std::array<float, kFrames> mono_input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    CallbackProfile profile;
    profile.memory_bytes = processor.memory_bytes();
    profile.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        next_input_block(audio, cursor, stereo_input);
        const float* input = stereo_input.data();
        if (input_channels == 1U) {
            for (std::size_t frame = 0U; frame < kFrames; ++frame) {
                mono_input[frame] =
                    0.5F * (stereo_input[frame * 2U] +
                            stereo_input[frame * 2U + 1U]);
            }
            input = mono_input.data();
        }

        const auto start = Clock::now();
        const bool processed = processor.process(
            input, input_channels, output.data(), output_channels,
            static_cast<std::uint32_t>(kFrames));
        const double elapsed = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        require(processed, "WASAPI preset route rejected an audio block");
        if (callback < kWarmupCallbacks) continue;
        profile.elapsed_ns.push_back(elapsed);
        if (elapsed > kCallbackBudgetNs) ++profile.deadline_misses;
        profile.checksum += output[0U];
    }
    return profile;
}

struct WasapiTransitionProfile final {
    CallbackProfile crossfade;
    std::size_t peak_overlap_bytes = 0U;
    std::size_t completed_switches = 0U;
};

WasapiTransitionProfile measure_wasapi_switches(
    const tabletfx::AudioBuffer& audio, const PresetDocument& base) {
    WasapiPresetGraphProcessor processor;
    PresetDocument enabled = base;
    enabled.id = "preset.route.enabled";
    enabled.stages.resize(1U);
    PresetDocument bypassed = enabled;
    bypassed.id = "preset.route.bypassed";
    bypassed.stages[0U].enabled = false;

    std::string error;
    const WasapiRuntimeInfo runtime{
        48000U, static_cast<std::uint32_t>(kFrames), 2U, 2U};
    require(processor.configure_initial(enabled, {}, runtime, error), error);
    WasapiTransitionProfile result;
    result.peak_overlap_bytes = processor.memory_bytes();
    result.crossfade.elapsed_ns.reserve(200U);
    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    using Clock = std::chrono::steady_clock;

    for (std::size_t change = 0U; change < 100U; ++change) {
        const PresetDocument& replacement = change % 2U == 0U
            ? bypassed : enabled;
        require(processor.request(
                    replacement, {}, GraphTailPolicy::cut(), error), error);
        result.peak_overlap_bytes = std::max(
            result.peak_overlap_bytes, processor.memory_bytes());
        for (std::size_t callback = 0U; callback < 2U; ++callback) {
            next_input_block(audio, cursor, input);
            const auto start = Clock::now();
            const bool processed = processor.process(
                input.data(), 2U, output.data(), 2U,
                static_cast<std::uint32_t>(kFrames));
            const double elapsed = std::chrono::duration<double, std::nano>(
                Clock::now() - start).count();
            require(processed, "WASAPI preset crossfade rejected a guitar block");
            result.crossfade.elapsed_ns.push_back(elapsed);
            if (elapsed > kCallbackBudgetNs) {
                ++result.crossfade.deadline_misses;
            }
            result.crossfade.checksum += output[0U] + output[1U];
            double input_energy = 0.0;
            double output_energy = 0.0;
            bool finite_output = true;
            for (std::size_t sample = 0U; sample < kSamples; ++sample) {
                input_energy += static_cast<double>(input[sample]) * input[sample];
                output_energy += static_cast<double>(output[sample]) * output[sample];
                finite_output = finite_output && std::isfinite(output[sample]);
            }
            require(finite_output &&
                        (input_energy <= 1.0e-12 ||
                         output_energy > input_energy * 0.25),
                    "WASAPI preset toggle lost an audible guitar-DI block");
        }
        require(processor.active_preset_id() == replacement.id,
                "WASAPI preset crossfade did not complete in two blocks");
        require(processor.reclaim_retired(),
                "WASAPI preset crossfade did not retire its previous graph");
        ++result.completed_switches;
    }
    result.crossfade.memory_bytes = result.peak_overlap_bytes;
    return result;
}

double percentile(const std::vector<double>& sorted, double fraction) {
    require(!sorted.empty(), "benchmark phase produced no callback samples");
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

void print_profile(std::string_view name, CallbackProfile profile) {
    std::sort(profile.elapsed_ns.begin(), profile.elapsed_ns.end());
    std::cout << name << " callbacks=" << profile.elapsed_ns.size()
              << " budget_pct_p50/p95/p99/p99.9/max="
              << percentile(profile.elapsed_ns, 0.50) / kCallbackBudgetNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.95) / kCallbackBudgetNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.99) / kCallbackBudgetNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.999) / kCallbackBudgetNs * 100.0
              << '/' << profile.elapsed_ns.back() / kCallbackBudgetNs * 100.0
              << " deadline_misses=" << profile.deadline_misses
              << " checksum=" << profile.checksum << '\n';
}

} // namespace

int main(int argc, char** argv) {
    try {
        require(argc <= 3,
                "usage: tabletfx_preset_graph_runtime_bench [guitar-di.wav [model.nam]]");
        const std::filesystem::path audio_path = argc > 1
            ? std::filesystem::path(argv[1])
            : std::filesystem::path(kDefaultAudioPath);
        const tabletfx::AudioBuffer audio = tabletfx::read_wav(audio_path);
        require(audio.sample_rate == 48000U && audio.channels == kChannels &&
                    !audio.interleaved.empty(),
                "benchmark input must be nonempty 48 kHz stereo guitar DI");

        const auto first = make_preset("preset.a", 0.0, 350.0, 0.25, 0.25);
        const auto second = make_preset("preset.b", 2.0, 500.0, 0.35, 0.25);
        const auto steady = measure_steady(audio, first);
        auto controller_preset = first;
        controller_preset.id = "preset.controller-bench";
        controller_preset.controllers.push_back(ControllerAssignment{
            "controller.volume", "expression.1", "stage.boost", "gain_db",
            0.0, 12.0, ControllerCurve::linear, false});
        const auto controller_idle = measure_steady(
            audio, controller_preset, {}, kMeasuredCallbacks);
        const auto controller_changes = measure_controller_updates(
            audio, controller_preset, kMeasuredCallbacks);
        const auto maximum_first = make_maximum_preset("preset.max.a", 3.0);
        const auto maximum_second = make_maximum_preset("preset.max.b", 3.5);
        const auto maximum_steady = measure_steady(audio, maximum_first);
        auto maximum_transitions = measure_transitions(
            audio, maximum_first, maximum_second);
        CallbackProfile nam_graph;
        TransitionProfiles nam_transitions;
        CallbackProfile one_nam_slot_graph;
        CallbackProfile nine_nam_slot_graph;
        NamSlotSwitchProfile nam_slot_switches;
        std::vector<std::pair<std::size_t, CallbackProfile>> multi_nam_steady;
        std::vector<std::pair<std::size_t, NamActiveTransitionProfile>>
            multi_nam_transitions;
        std::filesystem::path nam_model_path;
        if (argc > 2) {
            nam_model_path = std::filesystem::path(argv[2]);
            const auto nam_preset = make_nam_preset(nam_model_path);
            nam_graph = measure_steady(
                audio, nam_preset, nam_model_path.parent_path());
            nam_transitions = measure_transitions(
                audio, first, nam_preset, nam_model_path.parent_path());
            const auto one_slot = make_nam_slot_preset(nam_model_path, 1U);
            const auto nine_slots = make_nam_slot_preset(nam_model_path, 9U);
            one_nam_slot_graph = measure_steady(
                audio, one_slot, nam_model_path.parent_path());
            nine_nam_slot_graph = measure_steady(
                audio, nine_slots, nam_model_path.parent_path());
            nam_slot_switches = measure_nam_slot_switches(
                audio, nine_slots, nam_model_path);
            constexpr std::array<std::size_t, 3U> active_counts{1U, 2U, 4U};
            for (const std::size_t active_count : active_counts) {
                auto active_preset = make_nam_slot_preset(
                    nam_model_path, 9U, active_count);
                auto changed_preset = active_preset;
                changed_preset.id += ".tone-tilt-change";
                for (auto& stage : changed_preset.stages) {
                    if (stage.effect_id != "nam-amp" || !stage.enabled) continue;
                    for (auto& parameter : stage.parameters) {
                        if (parameter.id == "tone_tilt_gain_db") {
                            parameter.value = 1.0;
                        }
                    }
                }
                multi_nam_steady.emplace_back(
                    active_count,
                    measure_steady(audio, active_preset,
                                   nam_model_path.parent_path(), 20'000U));
                multi_nam_transitions.emplace_back(
                    active_count,
                    measure_nam_active_transitions(
                        audio, active_preset, changed_preset,
                        nam_model_path.parent_path(), 12U));
            }
        }
        auto transitions = measure_transitions(audio, first, second);
        const auto wasapi_stereo = measure_wasapi_route(audio, first, 2U, 2U);
        const auto wasapi_mono_input = measure_wasapi_route(audio, first, 1U, 2U);
        const auto wasapi_mono_output = measure_wasapi_route(audio, first, 2U, 1U);
        const auto wasapi_switches = measure_wasapi_switches(audio, first);

        std::cout << "cpu_profile=48kHz_stereo_128_frames callback_budget_ms="
                  << kCallbackBudgetNs / 1'000'000.0
                  << " audio=" << audio_path.string()
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks
                  << " effects_per_graph=CleanBoost+Delay"
                  << " graph-switches=" << transitions.completed_switches
                  << " nam-graph-switches=" << nam_transitions.completed_switches
                  << " wasapi-effect-switches=" << wasapi_switches.completed_switches
                  << " route_latency_frames=0 route_pcm_conversions_inside_graph=0\n";
        std::cout << "memory_bytes one_graph_total=" << steady.memory_bytes
                  << " peak_overlap_total=" << transitions.peak_overlap_bytes
                  << " peak_pair_current_graph="
                  << transitions.active_graph_bytes_at_peak
                  << " peak_pair_retained_graph="
                  << transitions.retained_graph_bytes_at_peak
                  << " workspace=" << (kSamples * 3U * sizeof(float))
                  << " allocator_metadata_and_fixture_buffer=excluded\n";
        std::cout << "max_graph_stages=" << maximum_first.stages.size()
                  << " effects=CleanBoost+GruntBoost+Compressor+Delay+"
                     "Dattorro+EnvelopeWah+GuitarGraphicEQ(repeated)"
                  << " graph_switches=" << maximum_transitions.completed_switches
                  << " peak_overlap_total_bytes="
                  << maximum_transitions.peak_overlap_bytes
                  << " active_graph_bytes_at_peak="
                  << maximum_transitions.active_graph_bytes_at_peak
                  << " retained_graph_bytes_at_peak="
                  << maximum_transitions.retained_graph_bytes_at_peak
                  << " workspace_bytes=" << (kSamples * 3U * sizeof(float))
                  << " allocator_metadata_and_fixture_buffer=excluded\n";
        print_profile("steady_single_graph", steady);
        std::cout << "controller_assignment_count=1"
                  << " controller_graph_memory_bytes="
                  << controller_idle.memory_bytes
                  << " controller_updates_each_measured_callback=1\n";
        print_profile("controller_assignment_idle", controller_idle);
        print_profile("controller_assignment_updates_each_callback",
                      controller_changes);
        print_profile("steady_max_graph_13_stage", maximum_steady);
        if (argc > 2) {
            std::cout << "nam_graph_model=" << nam_model_path.filename().string()
                      << " effects_per_graph=NAM+CleanBoost+Delay"
                      << " nam_fixed_latency_samples=0"
                      << " nam_graph_memory_lower_bound_bytes="
                      << nam_graph.memory_bytes << '\n';
            std::cout << "nam_graph_overlap_memory_bytes total="
                      << nam_transitions.peak_overlap_bytes
                      << " current=" << nam_transitions.active_graph_bytes_at_peak
                      << " retained=" << nam_transitions.retained_graph_bytes_at_peak
                      << " allocator_metadata_and_NAM_Core_activations=excluded\n";
            print_profile("steady_nam_graph", std::move(nam_graph));
            print_profile("nam_graph_crossfade",
                          std::move(nam_transitions.crossfade));
            print_profile("nam_graph_tail_drain",
                          std::move(nam_transitions.tail_drain));
            std::cout << "nam_slot_graphs one_model_5_stage_graph_bytes="
                      << one_nam_slot_graph.memory_bytes
                      << " nine_model_13_stage_graph_bytes="
                      << nine_nam_slot_graph.memory_bytes
                      << " disabled_slot_memory_delta_bytes="
                      << static_cast<std::ptrdiff_t>(nine_nam_slot_graph.memory_bytes) -
                             static_cast<std::ptrdiff_t>(one_nam_slot_graph.memory_bytes)
                      << " peak_transition_pair_bytes="
                      << nam_slot_switches.peak_overlap_bytes
                      << " completed_256_frame_scene_switches="
                      << nam_slot_switches.completed_switches
                      << " all_slots_share_A2_fixture=1"
                      << " outgoing_and_incoming_NAM_overlap_is_intentional=1\n";
            print_profile("steady_one_nam_plus_four_pedals_5_stages",
                          std::move(one_nam_slot_graph));
            print_profile("steady_nine_nam_slots_plus_four_pedals_13_stages",
                          std::move(nine_nam_slot_graph));
            print_profile("nine_nam_slot_scene_crossfade_200_callbacks",
                          std::move(nam_slot_switches.crossfade));
            std::sort(nam_slot_switches.preparation_ms.begin(),
                      nam_slot_switches.preparation_ms.end());
            std::cout << "nine_nam_slot_scene_prepare_ms_p50/p95/max="
                      << percentile(nam_slot_switches.preparation_ms, 0.50)
                      << '/' << percentile(nam_slot_switches.preparation_ms, 0.95)
                      << '/' << nam_slot_switches.preparation_ms.back()
                      << " thread=control\n";
            for (std::size_t index = 0U; index < multi_nam_steady.size(); ++index) {
                const std::size_t active_count = multi_nam_steady[index].first;
                auto& steady_profile = multi_nam_steady[index].second;
                auto& transition_profile = multi_nam_transitions[index].second;
                std::cout << "multi_nam_active_count=" << active_count
                          << " slots_per_graph=9 pedals_per_graph=4"
                          << " steady_graph_memory_lower_bound_bytes="
                          << steady_profile.memory_bytes
                          << " peak_transition_pair_memory_lower_bound_bytes="
                          << transition_profile.peak_overlap_bytes
                          << " transition_old_graph_lower_bound_bytes="
                          << transition_profile.peak_active_graph_bytes
                          << " transition_new_graph_lower_bound_bytes="
                          << transition_profile.peak_pending_graph_bytes
                          << " concurrent_models_during_crossfade="
                          << active_count * 2U
                          << " completed_256_frame_switches="
                          << transition_profile.completed_switches
                          << " preparation_thread=control"
                          << " repeated_A2_fixture=1"
                          << " allocator_metadata_and_Core_activation_history=excluded\n";
                print_profile("steady_nam_active_" +
                                  std::to_string(active_count) + "_20k",
                              std::move(steady_profile));
                print_profile("crossfade_nam_active_" +
                                  std::to_string(active_count),
                              std::move(transition_profile.crossfade));
                std::sort(transition_profile.preparation_ms.begin(),
                          transition_profile.preparation_ms.end());
                std::cout << "multi_nam_active_" << active_count
                          << "_prepare_ms_p50/p95/max="
                          << percentile(transition_profile.preparation_ms, 0.50)
                          << '/' << percentile(transition_profile.preparation_ms, 0.95)
                          << '/' << transition_profile.preparation_ms.back()
                          << " thread=control\n";
            }
        }
        print_profile("two_graph_crossfade", std::move(transitions.crossfade));
        print_profile("two_graph_tail_drain", std::move(transitions.tail_drain));
        print_profile("max_graph_13_stage_crossfade",
                      std::move(maximum_transitions.crossfade));
        print_profile("max_graph_13_stage_tail_drain",
                      std::move(maximum_transitions.tail_drain));
        std::cout << "wasapi_route_memory_bytes stereo="
                  << wasapi_stereo.memory_bytes
                  << " mono_input_to_stereo=" << wasapi_mono_input.memory_bytes
                  << " stereo_input_to_mono=" << wasapi_mono_output.memory_bytes
                  << " endpoint_buffers_and_allocator_metadata=excluded\n";
        print_profile("wasapi_route_stereo_to_stereo", wasapi_stereo);
        print_profile("wasapi_route_mono_to_stereo", wasapi_mono_input);
        print_profile("wasapi_route_stereo_to_mono", wasapi_mono_output);
        std::cout << "wasapi_route_transition_peak_overlap_bytes="
                  << wasapi_switches.peak_overlap_bytes << '\n';
        print_profile("wasapi_route_256_frame_effect_crossfade",
                      wasapi_switches.crossfade);
    } catch (const std::exception& error) {
        std::cerr << "preset graph runtime benchmark failed: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
