#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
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
    require(downmix_route.memory_bytes() == matched_layout.memory_bytes() +
                128U * 2U * sizeof(float),
            "route allocates only the output channel-map scratch it needs");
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

void test_gapless_scene_switch_has_no_callback_allocations() {
    WasapiPresetGraphProcessor processor;
    PresetDocument document = boost_preset("preset.scene", 0.0F);
    Scene scene;
    scene.id = "scene.lift";
    scene.name = "Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true,
        {Parameter{"gain_db", ParameterType::number, 6.0}}});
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
        test_gapless_live_preset_switch_has_no_callback_allocations();
        test_gapless_scene_switch_has_no_callback_allocations();
        test_concurrent_callback_and_graph_reclamation();
        test_effect_on_off_switches_keep_audio_continuous();
        test_oversized_callback_falls_back_to_audible_dry_audio();
        std::cout << "WASAPI preset graph processor tests passed\n";
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
