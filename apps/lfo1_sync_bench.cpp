#include "tabletfx/audio/realtime_effect_chain.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/manual_thru_zero_flanger.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <ctime>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <string_view>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr float kSharedRateHz = 0.8F;
constexpr double kPi = 3.14159265358979323846;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kBlockFrames) / kSampleRate;

std::atomic<std::size_t> process_allocations{0U};

enum class ProfileMode : std::uint8_t {
    DirectLocal,
    ChainLocal,
    ChainLfo1,
};

double percentile(const std::array<double, kMeasuredCallbacks>& sorted,
                  const double fraction) noexcept {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

void fill_block(std::array<float, kBlockSamples>& samples,
                const std::size_t callback) noexcept {
    constexpr double left_phase = 0.0;
    constexpr double right_phase = 0.17;
    const double first_frame = static_cast<double>(callback * kBlockFrames);
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double sample_index = first_frame + static_cast<double>(frame);
        const double phase = 2.0 * kPi * 110.0 * sample_index / kSampleRate;
        samples[frame * 2U] = static_cast<float>(
            0.30 * std::sin(phase + left_phase) +
            0.08 * std::sin(3.0 * phase + left_phase));
        samples[frame * 2U + 1U] = static_cast<float>(
            0.28 * std::sin(phase + right_phase) +
            0.07 * std::sin(3.0 * phase + right_phase));
    }
}

bool measure(const std::string_view label, const ProfileMode mode,
             const std::size_t paired_run) {
    tabletfx::ChorusParameters chorus_parameters;
    chorus_parameters.smoothing_ms = 0.0F;
    chorus_parameters.lfo1_sync = mode == ProfileMode::ChainLfo1;
    tabletfx::Chorus chorus(kSampleRate, kChannels, chorus_parameters);

    tabletfx::ManualThruZeroFlangerParameters flanger_parameters;
    flanger_parameters.mode = tabletfx::ThruZeroMode::Auto;
    flanger_parameters.smoothing_ms = 0.0F;
    flanger_parameters.lfo_rate_hz = 0.25F;
    flanger_parameters.lfo_depth = 7.0F;
    flanger_parameters.auto_depth = tabletfx::FlangerAutoDepth::Off;
    flanger_parameters.lfo1_sync = mode == ProfileMode::ChainLfo1;
    tabletfx::ManualThruZeroFlanger flanger(
        kSampleRate, kChannels, flanger_parameters);

    tabletfx::audio::RealtimeEffectChain chain;
    const bool use_chain = mode != ProfileMode::DirectLocal;
    if (use_chain &&
        (!chain.configure_lfo1(kSampleRate, kSharedRateHz) ||
         !chain.add(chorus, true) || !chain.add(flanger, true))) {
        std::cerr << "benchmark chain configuration failed\n";
        return false;
    }

    std::array<float, kBlockSamples> samples{};
    std::array<double, kMeasuredCallbacks> wall_ns{};
    std::array<double, kMeasuredCallbacks> cpu_ns{};
    double checksum = 0.0;
    bool finite_output = true;
    std::size_t wall_deadline_misses = 0U;
    std::size_t cpu_deadline_misses = 0U;

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_block(samples, callback);
        if (use_chain) {
            if (!chain.process(samples, kChannels)) return false;
        } else {
            chorus.process(samples, kChannels);
            flanger.process(samples, kChannels);
        }
    }

    process_allocations.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_block(samples, callback + kWarmupCallbacks);
        const auto wall_start = std::chrono::steady_clock::now();
        const std::clock_t cpu_start = std::clock();
        if (use_chain) {
            if (!chain.process(samples, kChannels)) return false;
        } else {
            chorus.process(samples, kChannels);
            flanger.process(samples, kChannels);
        }
        const std::clock_t cpu_stop = std::clock();
        const auto wall_stop = std::chrono::steady_clock::now();
        wall_ns[callback] = std::chrono::duration<double, std::nano>(
                                wall_stop - wall_start).count();
        cpu_ns[callback] = static_cast<double>(cpu_stop - cpu_start) *
                           1.0e9 / static_cast<double>(CLOCKS_PER_SEC);
        wall_deadline_misses += wall_ns[callback] > kCallbackBudgetNs ? 1U : 0U;
        cpu_deadline_misses += cpu_ns[callback] > kCallbackBudgetNs ? 1U : 0U;
        for (const float sample : samples) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }
    const std::size_t allocations =
        process_allocations.load(std::memory_order_relaxed);
    std::sort(wall_ns.begin(), wall_ns.end());
    std::sort(cpu_ns.begin(), cpu_ns.end());

    const auto pct = [](const double ns) noexcept {
        return ns * 100.0 / kCallbackBudgetNs;
    };
    const std::size_t chorus_memory = chorus.memory_bytes();
    const std::size_t flanger_memory = flanger.memory_bytes();
    const std::size_t effect_memory = chorus_memory + flanger_memory;
    std::cout << std::fixed << std::setprecision(4)
              << "run=" << paired_run << " profile=" << label
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " channels=" << kChannels
              << " block_frames=" << kBlockFrames
              << " callback_budget_ms=" << kCallbackBudgetNs / 1.0e6
              << " measured_callbacks=" << kMeasuredCallbacks
              << " warmup_callbacks=" << kWarmupCallbacks
              << " shared_lfo1_rate_hz=" << kSharedRateHz
              << " chorus_state_bytes=" << chorus_memory
              << " manual_tzf_state_bytes=" << flanger_memory
              << " native_effect_state_bytes=" << effect_memory
              << " controller_bytes_in_chain="
              << (use_chain ? sizeof(tabletfx::audio::Lfo1Controller) : 0U)
              << " chain_object_bytes=" << (use_chain ? chain.storage_bytes() : 0U)
              << " added_fixed_latency_frames=0"
              << " p50_pct=" << pct(wall_ns[kMeasuredCallbacks / 2U])
              << " p95_pct=" << pct(percentile(wall_ns, 0.95))
              << " p99_pct=" << pct(percentile(wall_ns, 0.99))
              << " p99_9_pct=" << pct(percentile(wall_ns, 0.999))
              << " max_pct=" << pct(wall_ns.back())
              << " cpu_p95_pct=" << pct(percentile(cpu_ns, 0.95))
              << " cpu_p99_pct=" << pct(percentile(cpu_ns, 0.99))
              << " wall_deadline_misses=" << wall_deadline_misses
              << " cpu_deadline_misses=" << cpu_deadline_misses
              << " process_allocations=" << allocations
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && allocations == 0U &&
           pct(percentile(cpu_ns, 0.999)) < 100.0;
}

} // namespace

void* operator new(const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << "Chain-level LFO1 sync; Linux host callback microbenchmark; "
                 "percentages use one 2.667 ms deadline and are not a vendor DSP meter.\n";
    bool passed = true;
    for (std::size_t run = 1U; run <= 3U; ++run) {
        if (run == 2U) {
            passed = measure("chain-local-rate", ProfileMode::ChainLocal, run) && passed;
            passed = measure("chain-lfo1-sync", ProfileMode::ChainLfo1, run) && passed;
            passed = measure("direct-local-rate", ProfileMode::DirectLocal, run) && passed;
        } else if (run == 3U) {
            passed = measure("chain-lfo1-sync", ProfileMode::ChainLfo1, run) && passed;
            passed = measure("direct-local-rate", ProfileMode::DirectLocal, run) && passed;
            passed = measure("chain-local-rate", ProfileMode::ChainLocal, run) && passed;
        } else {
            passed = measure("direct-local-rate", ProfileMode::DirectLocal, run) && passed;
            passed = measure("chain-local-rate", ProfileMode::ChainLocal, run) && passed;
            passed = measure("chain-lfo1-sync", ProfileMode::ChainLfo1, run) && passed;
        }
    }
    return passed ? 0 : 1;
}
