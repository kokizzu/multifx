#include "tabletfx/audio/preset_graph_runtime.hpp"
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

void require(bool condition, std::string_view message) {
    if (!condition) throw std::runtime_error(std::string(message));
}

CallbackProfile measure_steady(const tabletfx::AudioBuffer& audio,
                               const PresetDocument& preset) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(preset, {}, error), error);

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::size_t cursor = 0U;
    CallbackProfile profile;
    profile.memory_bytes = runtime.memory_bytes();
    profile.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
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
                                       const PresetDocument& second) {
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(kSampleRateHz, kChannels, kFrames, error), error);
    require(runtime.load_initial(first, {}, error), error);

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
                        replacement, {}, GraphTailPolicy::drain(144000U, 128U), error),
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
        auto transitions = measure_transitions(audio, first, second);

        std::cout << "cpu_profile=48kHz_stereo_128_frames callback_budget_ms="
                  << kCallbackBudgetNs / 1'000'000.0
                  << " audio=" << audio_path.string()
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks
                  << " effects_per_graph=CleanBoost+Delay"
                  << " graph-switches=" << transitions.completed_switches << '\n';
        std::cout << "memory_bytes one_graph_total=" << steady.memory_bytes
                  << " peak_overlap_total=" << transitions.peak_overlap_bytes
                  << " peak_pair_current_graph="
                  << transitions.active_graph_bytes_at_peak
                  << " peak_pair_retained_graph="
                  << transitions.retained_graph_bytes_at_peak
                  << " workspace=" << (kSamples * 3U * sizeof(float))
                  << " allocator_metadata_and_fixture_buffer=excluded\n";
        print_profile("steady_single_graph", steady);
        print_profile("two_graph_crossfade", std::move(transitions.crossfade));
        print_profile("two_graph_tail_drain", std::move(transitions.tail_drain));
    } catch (const std::exception& error) {
        std::cerr << "preset graph runtime benchmark failed: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
