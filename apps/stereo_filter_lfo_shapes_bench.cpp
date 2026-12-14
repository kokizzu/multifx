#include "tabletfx/effects/stereo_filter.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <string_view>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

struct Profile {
    std::string_view name;
    tabletfx::StereoFilterLfoShape shape;
    float astable_beta = 0.0F;
};

void print_percentile(std::string_view label,
                      const std::vector<double>& sorted,
                      double percentile) {
    const auto index = static_cast<std::size_t>(
        percentile * static_cast<double>(sorted.size() - 1U));
    const double nanoseconds = sorted[index];
    std::cout << ' ' << label << "_us=" << nanoseconds / 1000.0
              << ' ' << label << "_budget_percent="
              << 100.0 * nanoseconds / kCallbackBudgetNs;
}

bool benchmark(const Profile& profile) {
    tabletfx::StereoFilterParameters parameters;
    parameters.type = tabletfx::StereoFilterType::Lowpass;
    parameters.frequency_hz = 180.0F;
    parameters.mod_frequency_hz = 14000.0F;
    parameters.q = 4.0F;
    parameters.lfo_enabled = true;
    parameters.lfo_shape = profile.shape;
    parameters.lfo_rate_hz = 4.0F;
    parameters.lfo_duty_percent = 50.0F;
    parameters.lfo_astable_beta = profile.astable_beta;
    tabletfx::StereoFilter effect(kSampleRate, parameters);

    std::array<float, kSamplesPerCallback> source{};
    std::array<float, kSamplesPerCallback> block{};
    constexpr float pi = 3.14159265358979323846F;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float sample =
            0.28F * std::sin(2.0F * pi * 110.0F * time) +
            0.16F * std::sin(2.0F * pi * 440.0F * time) +
            0.08F * std::sin(2.0F * pi * 2300.0F * time);
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -0.83F * sample;
    }

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = source;
        effect.process(block, kChannels);
    }

    const std::size_t memory_before = effect.memory_bytes();
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    allocation_count.store(0U, std::memory_order_relaxed);
    const auto profile_start = Clock::now();
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block = source;
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto end = Clock::now();
        durations.push_back(
            std::chrono::duration<double, std::nano>(end - start).count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    const auto profile_end = Clock::now();
    const std::size_t measured_allocations =
        allocation_count.load(std::memory_order_relaxed);
    const std::size_t memory_after = effect.memory_bytes();

    std::sort(durations.begin(), durations.end());
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations.begin(), durations.end(), [](double ns) {
            return ns > kCallbackBudgetNs;
        }));
    const double elapsed_seconds =
        std::chrono::duration<double>(profile_end - profile_start).count();

    std::cout << std::fixed << std::setprecision(4)
              << "profile=" << profile.name
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " channels=" << kChannels
              << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << kCallbackBudgetNs / 1000.0
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " elapsed_s=" << elapsed_seconds
              << " allocations=" << measured_allocations
              << " memory_bytes=" << memory_after
              << " memory_delta_bytes="
              << static_cast<std::int64_t>(memory_after) -
                     static_cast<std::int64_t>(memory_before)
              << " deadline_misses=" << deadline_misses;
    print_percentile("p50", durations, 0.50);
    print_percentile("p95", durations, 0.95);
    print_percentile("p99", durations, 0.99);
    print_percentile("p99_9", durations, 0.999);
    print_percentile("max", durations, 1.0);
    std::cout << " checksum=" << checksum << '\n';

    return measured_allocations == 0U && memory_after == memory_before;
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << "benchmark=stereo-filter-lfo-shapes"
              << " timing=whole-effect-per-callback"
              << " budget_percent=callback_time/callback_budget*100\n";

    constexpr std::array<Profile, 6U> profiles{{
        {"sine-baseline", tabletfx::StereoFilterLfoShape::Sine},
        {"log", tabletfx::StereoFilterLfoShape::Log},
        {"exponential", tabletfx::StereoFilterLfoShape::Exponential},
        {"trapezoid", tabletfx::StereoFilterLfoShape::Trapezoid},
        {"astable-beta-0", tabletfx::StereoFilterLfoShape::Astable, 0.0F},
        {"astable-beta-1", tabletfx::StereoFilterLfoShape::Astable, 1.0F},
    }};

    bool valid = true;
    for (const auto& profile : profiles) {
        valid = benchmark(profile) && valid;
    }
    if (!valid) {
        std::cerr << "benchmark assertion failed: measured allocations or "
                     "variable processor memory detected\n";
        return 1;
    }
    return 0;
}
