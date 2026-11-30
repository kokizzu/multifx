#include "tabletfx/effects/heliosphere_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackDeadlineMs =
    1000.0 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

struct Summary {
    double p50 = 0.0;
    double p95 = 0.0;
    double p99 = 0.0;
    double p999 = 0.0;
    double maximum = 0.0;
    std::size_t misses = 0U;
};

Summary summarize(std::vector<double>& percentages) {
    std::sort(percentages.begin(), percentages.end());
    const auto at = [&percentages](double percentile) {
        const auto index = static_cast<std::size_t>(
            percentile * static_cast<double>(percentages.size() - 1U));
        return percentages[index];
    };
    Summary result;
    result.p50 = at(0.50);
    result.p95 = at(0.95);
    result.p99 = at(0.99);
    result.p999 = at(0.999);
    result.maximum = percentages.back();
    result.misses = static_cast<std::size_t>(std::count_if(
        percentages.begin(), percentages.end(),
        [](double value) { return value >= 100.0; }));
    return result;
}

Summary measure(tabletfx::effects::HeliosphereDelay& effect,
                std::uint32_t seed) {
    std::array<float, kSamplesPerCallback> block{};
    std::uint32_t random_state = seed;
    auto fill_noise = [&block, &random_state]() {
        for (float& sample : block) {
            random_state ^= random_state << 13U;
            random_state ^= random_state >> 17U;
            random_state ^= random_state << 5U;
            sample = static_cast<float>(
                static_cast<std::int32_t>(random_state)) / 2147483648.0F * 0.2F;
        }
    };

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_noise();
        effect.process(block, kChannels);
    }

    std::vector<double> percentages;
    percentages.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_noise();
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(end - start).count();
        percentages.push_back(elapsed_ms / kCallbackDeadlineMs * 100.0);
    }
    return summarize(percentages);
}

void print_profile(std::string_view name,
                   tabletfx::effects::HeliosphereDelay& effect,
                   std::uint32_t seed) {
    const auto summary = measure(effect, seed);
    std::cout << name << "," << effect.memory_bytes() << ','
              << effect.fixed_latency_frames() << ','
              << std::fixed << std::setprecision(5)
              << summary.p50 << ',' << summary.p95 << ',' << summary.p99 << ','
              << summary.p999 << ',' << summary.maximum << ','
              << summary.misses << '\n';
}

} // namespace

int main() {
    std::cout << "Heliosphere-inspired Delay benchmark; project-authored DSP; "
              << "48 kHz stereo, 128-frame callback, deadline="
              << kCallbackDeadlineMs << " ms; " << kWarmupCallbacks
              << " warmups, " << kMeasuredCallbacks << " measured callbacks\n";
    std::cout << "profile,memory_bytes,fixed_latency_frames,p50_pct,p95_pct,"
                 "p99_pct,p99.9_pct,max_pct,deadline_misses\n";

    tabletfx::effects::HeliosphereDelay default_effect;
    print_profile("default", default_effect, 0x12345678U);

    tabletfx::effects::HeliosphereDelayParameters maximum;
    maximum.time_ms = 2000.0F;
    maximum.feedback = 0.95F;
    maximum.rate_hz = 8.0F;
    maximum.depth_ms = 5.0F;
    maximum.mix = 1.0F;
    maximum.level_db = 12.0F;
    maximum.scale = 1.0F;
    maximum.reverb_mix = 1.0F;
    maximum.reverb_decay_seconds = 8.0F;
    maximum.headroom_db = -12.0F;
    maximum.trails = true;
    tabletfx::effects::HeliosphereDelay maximum_effect(
        kSampleRate, kChannels, maximum);
    print_profile("maximum-controls", maximum_effect, 0x9abcdef0U);

    std::cout << "storage_limit: " << maximum_effect.maximum_delay_frames()
              << " frames per channel at " << kSampleRate
              << " Hz (2.0 seconds); controls change neither capacity nor allocation\n";
    std::cout << "Timing is isolated desktop host CPU, not a target-device estimate.\n";
    return 0;
}
