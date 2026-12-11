#include "tabletfx/effects/ten_tap_delay.hpp"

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
    static_cast<double>(kBlockFrames) * 1.0e6 / kSampleRate;
std::atomic<std::size_t> allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double budget_percent(double elapsed_us) {
    return elapsed_us * 100.0 / kCallbackBudgetUs;
}

bool run_profile(std::string_view name, float input_gain_db,
                 bool global_mix_enabled = false,
                 float global_mix_offset = 0.0F,
                 float balance_percent = 0.0F) {
    tabletfx::RhythmTapDelayParameters parameters;
    parameters.common.tap_count = 4U;
    parameters.common.mix = 0.35F;
    parameters.common.global_mix_enabled = global_mix_enabled;
    parameters.common.global_mix_offset = global_mix_offset;
    parameters.feedback_percent = 25.0F;
    parameters.input_gain_db = input_gain_db;
    parameters.balance_percent = balance_percent;
    parameters.tap_time_values = {70.0F, 110.0F, 150.0F, 210.0F,
                                  220.0F, 220.0F, 220.0F, 220.0F,
                                  220.0F, 220.0F};
    tabletfx::RhythmTapDelay delay(kSampleRate, kChannels, parameters);
    delay.reset();

    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F *
            3.14159265358979323846F * 220.0F / kSampleRate;
        const float sample = 0.3F * std::sin(phase);
        source[frame * kChannels] = sample;
        source[frame * kChannels + 1U] = sample;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        std::copy(source.begin(), source.end(), block.begin());
        const std::size_t before = allocations.load(std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        delay.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        process_allocations += allocations.load(std::memory_order_relaxed) - before;
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed_us = std::chrono::duration<double, std::micro>(
                finish - start).count();
            durations.push_back(elapsed_us);
            deadline_misses += elapsed_us > kCallbackBudgetUs ? 1U : 0U;
        }
    }

    std::sort(durations.begin(), durations.end());
    std::cout << name
              << " input_gain_db=" << input_gain_db
              << " global_mix_enabled=" << (global_mix_enabled ? "true" : "false")
              << " global_mix_offset_pp=" << global_mix_offset
              << " balance_percent=" << balance_percent
              << " callbacks=" << kMeasuredCallbacks
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kCallbackBudgetUs
              << " memory_bytes=" << delay.memory_bytes()
              << " fixed_added_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_percent=" << budget_percent(percentile(durations, 0.50))
              << " p95_percent=" << budget_percent(percentile(durations, 0.95))
              << " p99_percent=" << budget_percent(percentile(durations, 0.99))
              << " p99_9_percent=" << budget_percent(percentile(durations, 0.999))
              << " max_percent=" << budget_percent(durations.back())
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && process_allocations == 0U;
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
    const bool unity_ok = run_profile("rhythm_tap_input_gain_unity", 0.0F);
    const bool boosted_ok = run_profile("rhythm_tap_input_gain_plus_6db", 6.0206F);
    constexpr std::array<std::string_view, 3U> disabled_names{
        "rhythm_tap_global_mix_disabled_run_1",
        "rhythm_tap_global_mix_disabled_run_2",
        "rhythm_tap_global_mix_disabled_run_3"};
    constexpr std::array<std::string_view, 3U> enabled_names{
        "rhythm_tap_global_mix_enabled_run_1",
        "rhythm_tap_global_mix_enabled_run_2",
        "rhythm_tap_global_mix_enabled_run_3"};
    constexpr std::array<std::string_view, 3U> balance_center_names{
        "rhythm_tap_balance_center_run_1",
        "rhythm_tap_balance_center_run_2",
        "rhythm_tap_balance_center_run_3"};
    constexpr std::array<std::string_view, 3U> balance_offset_names{
        "rhythm_tap_balance_plus_25_run_1",
        "rhythm_tap_balance_plus_25_run_2",
        "rhythm_tap_balance_plus_25_run_3"};
    bool global_mix_ok = true;
    bool balance_ok = true;
    for (std::size_t run = 0U; run < disabled_names.size(); ++run) {
        global_mix_ok = run_profile(disabled_names[run], 0.0F, false, 20.0F) &&
                        global_mix_ok;
        global_mix_ok = run_profile(enabled_names[run], 0.0F, true, 20.0F) &&
                        global_mix_ok;
    }
    for (std::size_t run = 0U; run < balance_center_names.size(); ++run) {
        balance_ok = run_profile(balance_center_names[run], 0.0F, false, 0.0F,
                                 0.0F) && balance_ok;
        balance_ok = run_profile(balance_offset_names[run], 0.0F, false, 0.0F,
                                 25.0F) && balance_ok;
    }
    return unity_ok && boosted_ok && global_mix_ok && balance_ok ? 0 : 1;
}
