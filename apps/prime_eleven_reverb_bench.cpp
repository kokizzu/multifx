#include "tabletfx/effects/prime_eleven_reverb.hpp"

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
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kCallbackFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineMs =
    1000.0 * static_cast<double>(kCallbackFrames) / kSampleRate;

double percentile(const std::vector<double>& values, double p) {
    const auto index = static_cast<std::size_t>(
        std::ceil(p * static_cast<double>(values.size() - 1U)));
    return values[std::min(index, values.size() - 1U)];
}

void report(std::string_view profile, tabletfx::PrimeElevenReverb& effect) {
    std::array<float, kCallbackFrames * kChannels> input{};
    std::array<float, kCallbackFrames * kChannels> block{};
    for (std::size_t i = 0U; i < input.size(); ++i) {
        input[i] = 0.12F * std::sin(0.013F * static_cast<float>(i));
    }
    for (std::size_t i = 0U; i < kWarmupCallbacks; ++i) {
        block = input;
        effect.process(block, kChannels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    std::size_t deadline_misses = 0U;
    for (std::size_t i = 0U; i < kMeasuredCallbacks; ++i) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(end - start).count();
        deadline_misses += elapsed_ms > kDeadlineMs ? 1U : 0U;
        timings.push_back(elapsed_ms / kDeadlineMs * 100.0);
    }
    std::sort(timings.begin(), timings.end());
    std::cout << profile << " memory_bytes=" << effect.memory_bytes()
              << " p50=" << percentile(timings, 0.50)
              << "% p95=" << percentile(timings, 0.95)
              << "% p99=" << percentile(timings, 0.99)
              << "% p99.9=" << percentile(timings, 0.999)
              << "% max=" << timings.back() << "% deadline_misses="
              << deadline_misses << "/" << kMeasuredCallbacks
              << " deadline=2.667ms\n";
}

} // namespace

int main() {
    tabletfx::PrimeElevenReverb effect(kSampleRate, kChannels);
    report("default", effect);

    auto maximum = effect.parameters();
    maximum.decay_seconds = 12.0F;
    maximum.tone = 1.0F;
    maximum.pre_delay_ms = 120.0F;
    maximum.mix = 1.0F;
    effect.configure(maximum);
    effect.reset();
    report("maximum", effect);
}
