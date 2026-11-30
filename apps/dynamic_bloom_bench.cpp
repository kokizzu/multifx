#include "tabletfx/effects/dynamic_bloom.hpp"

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
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kCallbackFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineMs =
    1000.0 * static_cast<double>(kCallbackFrames) / kSampleRate;

double percentile(const std::vector<double>& values, double p) {
    const std::size_t index = static_cast<std::size_t>(
        std::ceil(p * static_cast<double>(values.size() - 1U)));
    return values[std::min(index, values.size() - 1U)];
}

void report(const char* label,
            tabletfx::effects::DynamicBloomReverb& effect) {
    std::array<float, kCallbackFrames * kChannels> block{};
    for (std::size_t i = 0U; i < block.size(); ++i) {
        block[i] = 0.12F * std::sin(0.013F * static_cast<float>(i));
    }
    for (std::size_t i = 0U; i < kWarmupCallbacks; ++i) {
        effect.process(block, kChannels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    for (std::size_t i = 0U; i < kMeasuredCallbacks; ++i) {
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        timings.push_back(std::chrono::duration<double, std::milli>(
                              end - start).count() /
                          kDeadlineMs * 100.0);
    }
    std::sort(timings.begin(), timings.end());
    std::cout << label << " memory_bytes=" << effect.memory_bytes()
              << " p50=" << percentile(timings, 0.50)
              << "% p95=" << percentile(timings, 0.95)
              << "% p99=" << percentile(timings, 0.99)
              << "% p99.9=" << percentile(timings, 0.999)
              << "% max=" << timings.back()
              << "% of 2.667 ms deadline\n";
}

} // namespace

int main() {
    tabletfx::effects::DynamicBloomReverb effect(kSampleRate, kChannels);
    report("default", effect);

    auto maximum = effect.parameters();
    maximum.decay_seconds =
        tabletfx::effects::DynamicBloomReverb::kMaximumDecaySeconds;
    maximum.infinite_decay = true;
    maximum.rise_time = tabletfx::effects::DynamicBloomRiseTime::Long;
    maximum.duck_amount = 1.0F;
    maximum.mot_rate_hz =
        tabletfx::effects::DynamicBloomReverb::kMaximumMotionRateHz;
    maximum.low_freq_hz =
        tabletfx::effects::DynamicBloomReverb::kMinimumLowFrequencyHz;
    maximum.low_gain_db =
        tabletfx::effects::DynamicBloomReverb::kMaximumLowGainDb;
    maximum.low_cut_hz =
        tabletfx::effects::DynamicBloomReverb::kMinimumCutHz;
    maximum.high_cut_hz =
        tabletfx::effects::DynamicBloomReverb::kMaximumCutHz;
    maximum.level_db = 12.0F;
    effect.configure(maximum);
    effect.reset();
    report("maximum-dynamics", effect);
}
