#include "tabletfx/effects/treble_booster.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);

struct Profile {
    std::vector<double> elapsed_ns;
    std::size_t deadline_misses = 0U;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

Profile measure(std::string_view label,
                tabletfx::TrebleBoosterParameters parameters) {
    tabletfx::TrebleBooster effect(kSampleRate, parameters);
    std::array<float, kFrames * kChannels> input{};
    std::array<float, kFrames * kChannels> block{};
    constexpr float kTwoPi = 6.2831853071795864769F;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float sample = 0.2F * std::sin(
            kTwoPi * 110.0F * static_cast<float>(frame) / kSampleRate);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = -sample;
    }

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = input;
        effect.process(block, static_cast<std::uint16_t>(kChannels));
    }

    Profile profile;
    profile.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = Clock::now();
        effect.process(block, static_cast<std::uint16_t>(kChannels));
        const double elapsed_ns = std::chrono::duration<double, std::nano>(
                                     Clock::now() - start)
                                     .count();
        profile.elapsed_ns.push_back(elapsed_ns);
        if (elapsed_ns > kCallbackBudgetNs) ++profile.deadline_misses;
    }
    std::sort(profile.elapsed_ns.begin(), profile.elapsed_ns.end());

    const auto percent = [](double elapsed_ns) {
        return 100.0 * elapsed_ns / kCallbackBudgetNs;
    };
    std::cout << label << " state_bytes=" << effect.memory_bytes()
              << " callback_budget_ns=" << kCallbackBudgetNs
              << " callbacks=" << kMeasuredCallbacks
              << " deadline_misses=" << profile.deadline_misses
              << " p50_pct=" << percent(percentile(profile.elapsed_ns, 0.50))
              << " p95_pct=" << percent(percentile(profile.elapsed_ns, 0.95))
              << " p99_pct=" << percent(percentile(profile.elapsed_ns, 0.99))
              << " p99_9_pct=" << percent(percentile(profile.elapsed_ns, 0.999))
              << " max_pct=" << percent(profile.elapsed_ns.back()) << '\n';
    return profile;
}

} // namespace

int main() {
    std::cout << "Project-authored Treble Booster; Linux/CPU dependent; "
                 "48 kHz stereo, 128-frame callbacks (2.666667 ms budget)\n";

    tabletfx::TrebleBoosterParameters defaults;
    const Profile default_profile = measure("defaults", defaults);

    tabletfx::TrebleBoosterParameters high_boost = defaults;
    high_boost.cutoff_hz = 1800.0F;
    high_boost.boost_db = 18.0F;
    high_boost.level_db = 12.0F;
    const Profile high_profile = measure("maximum_project_gain", high_boost);

    return default_profile.deadline_misses == 0U &&
                   high_profile.deadline_misses == 0U
               ? 0
               : 1;
}
