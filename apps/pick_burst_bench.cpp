#include "tabletfx/effects/pick_burst.hpp"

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
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kBudgetUs = static_cast<double>(kBlockFrames) * 1.0e6 /
                             static_cast<double>(kSampleRate);
std::atomic<std::size_t> allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(std::ceil(fraction * sorted.size())) - 1U,
        0U, sorted.size() - 1U);
    return sorted[index];
}

bool run_profile(const char* name,
                 tabletfx::PickBurstParameters parameters) {
    tabletfx::PickBurst effect(kSampleRate, parameters);
    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        if (callback % 16U == 0U) {
            source.fill(0.0F);
            source[0] = 0.32F;
            source[1] = -0.27F;
        } else {
            source.fill(0.0F);
        }
        block = source;
        const auto before = allocations.load(std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        process_allocations += allocations.load(std::memory_order_relaxed) - before;
        for (float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed = std::chrono::duration<double, std::micro>(
                finish - start).count();
            durations.push_back(elapsed);
            deadline_misses += elapsed > kBudgetUs ? 1U : 0U;
        }
    }
    std::sort(durations.begin(), durations.end());
    const auto budget_percent = [](double microseconds) {
        return microseconds * 100.0 / kBudgetUs;
    };
    std::cout << name << " callbacks=" << kMeasuredCallbacks
              << " warmup_callbacks=" << kWarmupCallbacks
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kBudgetUs
              << " threshold_db=" << parameters.threshold_db
              << " decay_ms=" << parameters.decay_ms
              << " power=" << parameters.power
              << " tone_hz=" << parameters.tone_hz
              << " mix=" << parameters.mix
              << " level_db=" << parameters.level_db
              << " memory_bytes=" << effect.memory_bytes()
              << " fixed_added_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_percent=" << budget_percent(percentile(durations, 0.50))
              << " p95_percent=" << budget_percent(percentile(durations, 0.95))
              << " p99_percent=" << budget_percent(percentile(durations, 0.99))
              << " p99_9_percent=" << budget_percent(percentile(durations, 0.999))
              << " max_percent=" << budget_percent(durations.back())
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && process_allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    const bool default_ok = run_profile("pick_burst_default", {});
    tabletfx::PickBurstParameters maximum;
    maximum.decay_ms = 1200.0F;
    maximum.power = 1.0F;
    maximum.tone_hz = 12000.0F;
    maximum.mix = 1.0F;
    maximum.level_db = 12.0F;
    const bool maximum_ok = run_profile("pick_burst_maximum", maximum);
    return default_ok && maximum_ok ? 0 : 1;
}
