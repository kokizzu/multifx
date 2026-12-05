#include "tabletfx/effects/twelve_string_doubler.hpp"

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

using Clock = std::chrono::steady_clock;
constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNs = 1.0e9 * static_cast<double>(kFrames) /
                               static_cast<double>(kSampleRate);

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(std::ceil(
        fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)] * 100.0 / kDeadlineNs;
}

void run_profile(std::string_view name,
                 tabletfx::TwelveStringDoublerParameters parameters) {
    tabletfx::TwelveStringDoubler effect(kSampleRate, kChannels, parameters);
    std::array<float, kFrames * kChannels> block{};
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block.fill(0.2F);
        effect.process(block, kChannels);
    }

    std::vector<double> elapsed(kMeasuredCallbacks, 0.0);
    std::size_t misses = 0U;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block.fill(0.2F);
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto stop = Clock::now();
        elapsed[callback] = std::chrono::duration<double, std::nano>(
            stop - start).count();
        if (elapsed[callback] > kDeadlineNs) ++misses;
    }
    std::sort(elapsed.begin(), elapsed.end());
    std::cout << name << " state_bytes=" << effect.memory_bytes()
              << " dry_latency_samples=0"
              << " p50/p95/p99/p99.9/max_percent="
              << percentile(elapsed, 0.50) << '/'
              << percentile(elapsed, 0.95) << '/'
              << percentile(elapsed, 0.99) << '/'
              << percentile(elapsed, 0.999) << '/'
              << percentile(elapsed, 1.00)
              << " deadline_misses=" << misses << '/'
              << kMeasuredCallbacks << '\n';
}

} // namespace

int main() {
    tabletfx::TwelveStringDoublerParameters off;
    run_profile("default_off", off);

    tabletfx::TwelveStringDoublerParameters active;
    active.wet_level = 0.35F;
    active.delay_ms = 13.0F;
    active.detune_depth_ms = 2.0F;
    active.rate_hz = 2.0F;
    run_profile("maximum_wet_modulation", active);
}
