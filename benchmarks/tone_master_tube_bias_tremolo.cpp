#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetUs =
    static_cast<double>(kBlockFrames) * 1000000.0 / kSampleRate;

bool track_process_allocations = false;
std::size_t process_allocations = 0U;

struct Percentiles {
    double p50_us = 0.0;
    double p95_us = 0.0;
    double p99_us = 0.0;
    double p999_us = 0.0;
    double maximum_us = 0.0;
};

double percentile(const std::vector<double>& sorted, double p) {
    const double rank = std::ceil(p * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

Percentiles summarize(const std::vector<double>& sorted) {
    return {percentile(sorted, 0.50), percentile(sorted, 0.95),
            percentile(sorted, 0.99), percentile(sorted, 0.999), sorted.back()};
}

double budget_percent(double microseconds) {
    return microseconds * 100.0 / kCallbackBudgetUs;
}

bool run_profile(std::string_view name,
                 tabletfx::ToneMasterTubeBiasTremoloParameters parameters) {
    tabletfx::ToneMasterTubeBiasTremolo effect(kSampleRate, parameters);
    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    constexpr float kPi = 3.14159265358979323846F;
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F * kPi * 220.0F /
                            kSampleRate;
        const float guitar = 0.35F * std::sin(phase) +
                             0.10F * std::sin(3.0F * phase);
        source[frame * kChannels] = guitar;
        source[frame * kChannels + 1U] = guitar;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t callback_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        std::copy(source.begin(), source.end(), block.begin());
        const auto start = std::chrono::steady_clock::now();
        track_process_allocations = true;
        effect.process(block, kChannels);
        track_process_allocations = false;
        const auto finish = std::chrono::steady_clock::now();

        for (const float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations.push_back(elapsed);
            callback_allocations += process_allocations;
            deadline_misses += elapsed > kCallbackBudgetUs ? 1U : 0U;
        }
        process_allocations = 0U;
    }

    std::sort(durations.begin(), durations.end());
    const Percentiles values = summarize(durations);
    std::cout << "profile=" << name
              << " sample_rate_hz=48000 block_frames=128 channels=2"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kCallbackBudgetUs
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " fixed_latency_frames="
              << tabletfx::ToneMasterTubeBiasTremolo::kFixedLatencyFrames
              << " process_allocations=" << callback_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_us=" << values.p50_us
              << " p50_percent=" << budget_percent(values.p50_us)
              << " p95_us=" << values.p95_us
              << " p95_percent=" << budget_percent(values.p95_us)
              << " p99_us=" << values.p99_us
              << " p99_percent=" << budget_percent(values.p99_us)
              << " p99_9_us=" << values.p999_us
              << " p99_9_percent=" << budget_percent(values.p999_us)
              << " max_us=" << values.maximum_us
              << " max_percent=" << budget_percent(values.maximum_us)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && callback_allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_process_allocations) {
            ++process_allocations;
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_process_allocations) {
            ++process_allocations;
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::ToneMasterTubeBiasTremoloParameters free_parameters;
    tabletfx::ToneMasterTubeBiasTremoloParameters tempo_parameters;
    tempo_parameters.tempo_sync = true;
    tempo_parameters.tap_division = tabletfx::DelayDivision::eighth;
    tempo_parameters.tempo_bpm = 120.0F;
    tempo_parameters.intensity = 0.85F;

    const bool free_ok = run_profile("default-free", free_parameters);
    const bool tempo_ok = run_profile("tempo-eighth", tempo_parameters);
    return free_ok && tempo_ok ? 0 : 1;
}
