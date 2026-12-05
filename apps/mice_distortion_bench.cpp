#include "tabletfx/effects/mice_distortion.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);

struct ProfileResult {
    std::vector<double> elapsed_ns;
    std::size_t deadline_misses = 0U;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

ProfileResult measure(tabletfx::MiceDistortionParameters parameters) {
    tabletfx::MiceDistortion effect(kSampleRate, parameters);
    std::array<float, kFrames * kChannels> input{};
    std::array<float, kFrames * kChannels> block{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float sample = 0.6F * std::sin(
            two_pi * 110.0F * static_cast<float>(frame) / kSampleRate);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = -sample;
    }

    ProfileResult result;
    result.elapsed_ns.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block = input;
        effect.process(block, static_cast<std::uint16_t>(kChannels));
    }

    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = Clock::now();
        effect.process(block, static_cast<std::uint16_t>(kChannels));
        const auto elapsed = std::chrono::duration<double, std::nano>(
                                 Clock::now() - start)
                                 .count();
        result.elapsed_ns.push_back(elapsed);
        if (elapsed > kCallbackBudgetNs) ++result.deadline_misses;
    }
    std::sort(result.elapsed_ns.begin(), result.elapsed_ns.end());

    std::cout << "state_bytes=" << effect.memory_bytes()
              << " callback_budget_ns=" << kCallbackBudgetNs
              << " misses=" << result.deadline_misses << '/'
              << kMeasuredCallbacks
              << " p50_pct=" << percentile(result.elapsed_ns, 0.50) /
                                     kCallbackBudgetNs * 100.0
              << " p95_pct=" << percentile(result.elapsed_ns, 0.95) /
                                     kCallbackBudgetNs * 100.0
              << " p99_pct=" << percentile(result.elapsed_ns, 0.99) /
                                     kCallbackBudgetNs * 100.0
              << " p99_9_pct=" << percentile(result.elapsed_ns, 0.999) /
                                       kCallbackBudgetNs * 100.0
              << " max_pct=" << result.elapsed_ns.back() /
                                   kCallbackBudgetNs * 100.0
              << '\n';
    return result;
}

} // namespace

int main() {
    std::cout << "Project-authored Mice Distortion, Linux/CPU dependent; "
                 "48 kHz stereo, 128-frame callbacks\n";

    tabletfx::MiceDistortionParameters defaults;
    std::cout << "Default profile ";
    const auto default_result = measure(defaults);

    tabletfx::MiceDistortionParameters high_drive = defaults;
    high_drive.distortion = 1.0F;
    high_drive.filter = 0.7F;
    std::cout << "Maximum drive/dark-filter profile ";
    const auto high_result = measure(high_drive);

    return default_result.deadline_misses == 0U &&
                   high_result.deadline_misses == 0U
               ? 0
               : 1;
}
