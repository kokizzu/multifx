#include "tabletfx/audio/output_dsp.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

constexpr float kSampleRateHz = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNs = 1.0e9 * kFrames / kSampleRateHz;
constexpr const char* kDefaultGuitarPath =
    "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
    "directinput/directinput_01.wav";

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

struct Profile final {
    std::vector<double> elapsed_ns;
    std::size_t deadline_misses = 0U;
    std::size_t allocations = 0U;
    double checksum = 0.0;
};

double percentile(const std::vector<double>& sorted, const double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

tabletfx::audio::OutputDspSettings settings_for(
    const bool modulation_enabled,
    const tabletfx::audio::OutputModulationType type,
    const bool delay_enabled) {
    tabletfx::audio::OutputDspSettings settings;
    settings.modulation.enabled = modulation_enabled;
    settings.modulation.type = type;
    settings.delay.enabled = delay_enabled;
    return settings;
}

Profile measure(const tabletfx::AudioBuffer& guitar,
                tabletfx::audio::OutputDspProcessor& processor) {
    std::array<float, kSamples> block{};
    std::size_t cursor = 0U;
    const auto prepare_block = [&]() {
        if (cursor + kSamples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, kSamples, block.data());
        cursor += kSamples;
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_block();
        if (!processor.process(block, kChannels)) {
            throw std::runtime_error("output-DSP warmup rejected a guitar block");
        }
    }

    Profile profile;
    profile.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare_block();
        count_allocations.store(true, std::memory_order_release);
        const auto start = Clock::now();
        const bool succeeded = processor.process(block, kChannels);
        const auto finish = Clock::now();
        count_allocations.store(false, std::memory_order_release);
        const double elapsed = std::chrono::duration<double, std::nano>(
            finish - start).count();
        if (!succeeded) {
            throw std::runtime_error("output DSP rejected a measured guitar block");
        }
        profile.elapsed_ns.push_back(elapsed);
        if (elapsed > kDeadlineNs) ++profile.deadline_misses;
        profile.checksum += block[0U] + block[1U];
    }
    profile.allocations = allocation_count.load(std::memory_order_relaxed) -
                          allocations_before;
    std::sort(profile.elapsed_ns.begin(), profile.elapsed_ns.end());
    return profile;
}

void print_profile(const std::string_view name, Profile profile,
                   const std::size_t memory_bytes) {
    double total_ns = 0.0;
    for (const double elapsed_ns : profile.elapsed_ns) total_ns += elapsed_ns;
    std::cout << name << " callbacks=" << profile.elapsed_ns.size()
              << " memory_bytes=" << memory_bytes
              << " callback_budget_pct_avg/p50/p95/p99/p99_9/max="
              << total_ns / static_cast<double>(profile.elapsed_ns.size()) /
                     kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.50) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.95) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.99) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.999) / kDeadlineNs * 100.0
              << '/' << profile.elapsed_ns.back() / kDeadlineNs * 100.0
              << " deadline_misses=" << profile.deadline_misses
              << " process_allocations=" << profile.allocations
              << " checksum=" << profile.checksum << '\n';
}

void run_profile(const std::string_view name,
                 const tabletfx::audio::OutputDspSettings& settings,
                 const tabletfx::AudioBuffer& guitar) {
    tabletfx::audio::OutputDspProcessor processor;
    std::string error;
    if (!processor.configure(kSampleRateHz, kChannels, settings, error)) {
        throw std::runtime_error("could not configure " + std::string(name) +
                                 ": " + error);
    }
    auto profile = measure(guitar, processor);
    print_profile(name, std::move(profile), processor.memory_bytes());
}

std::size_t prepared_transition_memory(const bool enabled,
                                      const bool reverb_enabled,
                                      const bool spread_enabled,
                                      const tabletfx::audio::OutputReverbMode
                                          reverb_mode =
                                              tabletfx::audio::OutputReverbMode::Room) {
    using namespace tabletfx::audio;
    preset::PresetDocument document;
    document.id = "preset.output-dsp-memory";
    document.name = "Output DSP memory probe";
    document.output_dsp = settings_for(
        enabled, OutputModulationType::Chorus, enabled);
    document.output_dsp.reverb.enabled = reverb_enabled;
    document.output_dsp.reverb.mode = reverb_mode;
    document.output_dsp.spread.enabled = spread_enabled;
    preset::Scene scene;
    scene.id = "scene.output-dsp-memory";
    scene.name = "Prepared output scene";
    scene.output_dsp = settings_for(
        enabled, OutputModulationType::Phaser, enabled);
    scene.output_dsp->reverb.enabled = reverb_enabled;
    scene.output_dsp->reverb.mode = reverb_mode;
    scene.output_dsp->spread.enabled = spread_enabled;
    document.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    if (!runtime.configure(kSampleRateHz, kChannels, kFrames, error) ||
        !runtime.load_initial(document, "", error)) {
        throw std::runtime_error("could not prepare output-DSP memory probe: " +
                                 error);
    }
    const auto active_graph_bytes = runtime.active_graph_memory_bytes();
    if (!runtime.request(document, scene.id, GraphTailPolicy::cut(), error)) {
        throw std::runtime_error("could not queue output-DSP memory probe: " +
                                 error);
    }
    const auto pending_graph_bytes = runtime.pending_graph_memory_bytes();
    const auto transition_bytes = runtime.memory_bytes();
    const std::string_view profile_name = spread_enabled
        ? "prepared_transition_stereo_spread"
        : reverb_enabled
        ? reverb_mode == OutputReverbMode::Spring
            ? "prepared_transition_spring_reverb"
            : "prepared_transition_reverb"
        : enabled ? "prepared_transition_enabled"
                  : "prepared_transition_disabled";
    std::cout << profile_name
              << " active_graph_bytes=" << active_graph_bytes
              << " pending_graph_bytes=" << pending_graph_bytes
              << " runtime_transition_bytes=" << transition_bytes << '\n';
    return transition_bytes;
}

tabletfx::audio::OutputDspSettings reverb_settings(
    const tabletfx::audio::OutputReverbMode mode) {
    tabletfx::audio::OutputDspSettings settings;
    settings.reverb.enabled = true;
    settings.reverb.mode = mode;
    return settings;
}

tabletfx::audio::OutputDspSettings spread_settings() {
    tabletfx::audio::OutputDspSettings settings;
    settings.spread.enabled = true;
    return settings;
}

} // namespace

void* operator new(const std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* const memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](const std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main(int argc, char** argv) {
    try {
        if (argc > 2) {
            throw std::runtime_error(
                "usage: tabletfx_output_dsp_bench [guitar-di.wav]");
        }
        const std::string guitar_path = argc == 2 ? argv[1] : kDefaultGuitarPath;
        const auto guitar = tabletfx::read_wav(guitar_path);
        if (guitar.sample_rate != 48000U || guitar.channels != kChannels ||
            guitar.interleaved.size() < kSamples) {
            throw std::runtime_error(
                "expected a local 48 kHz stereo guitar DI fixture");
        }
        std::cout << std::fixed << std::setprecision(5)
                  << "workload=local_prerecorded_guitar_di sample_rate_hz=48000"
                  << " channels=2 block_frames=128 callback_budget_ms="
                  << (kDeadlineNs / 1.0e6)
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks
                  << " measurement=processor-only excludes host, graph-crossfade, "
                     "and device conversion\n";

        using tabletfx::audio::OutputModulationType;
        run_profile("disabled", settings_for(false, OutputModulationType::Chorus,
                                               false), guitar);
        run_profile("chorus", settings_for(true, OutputModulationType::Chorus,
                                             false), guitar);
        run_profile("tremolo", settings_for(true, OutputModulationType::Tremolo,
                                              false), guitar);
        run_profile("phaser", settings_for(true, OutputModulationType::Phaser,
                                             false), guitar);
        run_profile("flanger", settings_for(true, OutputModulationType::Flanger,
                                              false), guitar);
        run_profile("delay", settings_for(false, OutputModulationType::Chorus,
                                            true), guitar);
        run_profile("chorus+delay", settings_for(true, OutputModulationType::Chorus,
                                                   true), guitar);
        run_profile("tremolo+delay", settings_for(true, OutputModulationType::Tremolo,
                                                    true), guitar);
        run_profile("phaser+delay", settings_for(true, OutputModulationType::Phaser,
                                                   true), guitar);
        run_profile("flanger+delay", settings_for(true, OutputModulationType::Flanger,
                                                    true), guitar);
        using tabletfx::audio::OutputReverbMode;
        run_profile("dattorro-room", reverb_settings(OutputReverbMode::Room), guitar);
        run_profile("dattorro-plate", reverb_settings(OutputReverbMode::Plate), guitar);
        run_profile("dattorro-large", reverb_settings(OutputReverbMode::Large), guitar);
        run_profile("spring", reverb_settings(OutputReverbMode::Spring), guitar);
        run_profile("adt-spread", spread_settings(), guitar);
        const auto disabled_transition_bytes = prepared_transition_memory(false, false, false);
        const auto enabled_transition_bytes = prepared_transition_memory(true, false, false);
        const auto reverb_transition_bytes = prepared_transition_memory(false, true, false);
        const auto spring_transition_bytes = prepared_transition_memory(
            false, true, false, OutputReverbMode::Spring);
        const auto spread_transition_bytes = prepared_transition_memory(
            false, false, true);
        if (enabled_transition_bytes < disabled_transition_bytes) {
            throw std::runtime_error(
                "enabling output DSP unexpectedly reduced prepared transition memory");
        }
        std::cout << "output_dsp_added_during_two_graph_switch_bytes="
                  << enabled_transition_bytes - disabled_transition_bytes << '\n';
        std::cout << "dattorro_reverb_added_during_two_graph_switch_bytes="
                  << reverb_transition_bytes - disabled_transition_bytes << '\n';
        std::cout << "spring_reverb_added_during_two_graph_switch_bytes="
                  << spring_transition_bytes - disabled_transition_bytes << '\n';
        std::cout << "stereo_spread_added_during_two_graph_switch_bytes="
                  << spread_transition_bytes - disabled_transition_bytes << '\n';
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "Output DSP benchmark failed: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
