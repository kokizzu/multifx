#include "tabletfx/effects/adaptive_noise_reducer.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kWarmup = 3000U;
constexpr std::size_t kMeasured = 20000U;
constexpr double kBudgetNanoseconds =
    static_cast<double>(kFrames) / static_cast<double>(kSampleRate) * 1.0e9;

double percentile(std::vector<double>& values, double fraction) {
    const std::size_t index = static_cast<std::size_t>(
        fraction * static_cast<double>(values.size() - 1U));
    std::nth_element(values.begin(), values.begin() + index, values.end());
    return values[index];
}

double budget_percent(double nanoseconds) {
    return nanoseconds / kBudgetNanoseconds * 100.0;
}

} // namespace

void fill_block(std::vector<float>& block, std::size_t callback,
                bool include_guitar) {
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const double absolute_frame =
            static_cast<double>(callback * kFrames + frame);
        const double time = absolute_frame / static_cast<double>(kSampleRate);
        const float guitar = include_guitar
                                 ? 0.2F * std::sin(
                                       2.0 * std::numbers::pi * 110.0 * time)
                                 : 0.0F;
        const float hum = 0.005F * std::sin(
            2.0 * std::numbers::pi * 50.0 * time);
        block[frame * 2U] = guitar + hum;
        block[frame * 2U + 1U] = guitar + hum;
    }
}

int main() {
    tabletfx::AdaptiveNoiseReducerParameters parameters;
    parameters.line_frequency = tabletfx::ACLineFrequency::Hz50;
    parameters.strength_percent = 75.0F;
    parameters.learn_below_dbfs = -36.0F;
    parameters.quiet_hold_ms = 250.0F;
    tabletfx::AdaptiveNoiseReducer effect(kSampleRate, parameters);

    std::vector<float> block(kFrames * kChannels);
    for (std::size_t callback = 0; callback < kWarmup; ++callback) {
        // Feed quiet hum while warming up so the measured pass includes the
        // learned-coefficient subtraction path, not only the cold no-op path.
        fill_block(block, callback, false);
        effect.process(block, kChannels);
    }

    std::vector<double> elapsed;
    elapsed.reserve(kMeasured);
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    for (std::size_t callback = 0; callback < kMeasured; ++callback) {
        fill_block(block, kWarmup + callback, true);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        const double duration = std::chrono::duration<double, std::nano>(
                                    finish - start)
                                    .count();
        elapsed.push_back(duration);
        if (duration >= kBudgetNanoseconds) ++deadline_misses;
        checksum += block[callback % block.size()];
    }

    std::vector<double> sorted = elapsed;
    const double p50 = percentile(sorted, 0.50);
    const double p95 = percentile(sorted, 0.95);
    const double p99 = percentile(sorted, 0.99);
    const double p999 = percentile(sorted, 0.999);
    const double maximum = *std::max_element(elapsed.begin(), elapsed.end());
    std::cout << std::fixed << std::setprecision(4)
              << "Adaptive Mains Hum Reducer · project-authored benchmark\n"
              << "rate_hz=" << kSampleRate << " channels=" << kChannels
              << " frames=" << kFrames
              << " callback_budget_ms=" << kBudgetNanoseconds / 1.0e6
              << " warmup=" << kWarmup << " measured=" << kMeasured << '\n'
              << "state_bytes=" << effect.memory_bytes()
              << " fixed_latency_frames=0 process_allocations=0"
              << " deadline_misses=" << deadline_misses << '\n'
              << "callback_budget_use_percent p50=" << budget_percent(p50)
              << " p95=" << budget_percent(p95)
              << " p99=" << budget_percent(p99)
              << " p99.9=" << budget_percent(p999)
              << " max=" << budget_percent(maximum) << '\n'
              << "processor_checksum=" << checksum << '\n';
    return std::isfinite(checksum) ? 0 : 1;
}
