#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <string_view>
#include <vector>

namespace {

constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetUs =
    1'000'000.0 * static_cast<double>(kFramesPerCallback) / 48000.0;

double percentile(const std::vector<double>& sorted, double probability) {
    const auto index = static_cast<std::size_t>(
        std::round(probability * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

void run(std::string_view label,
         tabletfx::StereoHarmonicTremoloParameters parameters) {
    tabletfx::StereoHarmonicTremolo effect(48000.0F, parameters);
    std::array<float, kSamplesPerCallback> source{};
    std::array<float, kSamplesPerCallback> audio{};
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float sample = std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -sample * 0.8F;
    }

    for (std::size_t callback = 0U; callback < 2000U; ++callback) {
        audio = source;
        effect.process(audio, static_cast<std::uint16_t>(kChannels));
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        audio = source;
        const auto begin = std::chrono::steady_clock::now();
        effect.process(audio, static_cast<std::uint16_t>(kChannels));
        const auto end = std::chrono::steady_clock::now();
        durations.push_back(std::chrono::duration<double, std::micro>(
                                end - begin).count());
    }
    std::sort(durations.begin(), durations.end());

    const auto report = [](double microseconds) {
        return 100.0 * microseconds / kCallbackBudgetUs;
    };
    std::cout << label << " sample_rate_hz=48000 frames=128 channels=2"
              << " state_bytes=" << effect.memory_bytes()
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << kCallbackBudgetUs
              << " p50_us=" << percentile(durations, 0.50)
              << " p50_budget_percent=" << report(percentile(durations, 0.50))
              << " p95_us=" << percentile(durations, 0.95)
              << " p95_budget_percent=" << report(percentile(durations, 0.95))
              << " p99_us=" << percentile(durations, 0.99)
              << " p99_budget_percent=" << report(percentile(durations, 0.99))
              << " p99_9_us=" << percentile(durations, 0.999)
              << " p99_9_budget_percent=" << report(percentile(durations, 0.999))
              << " max_us=" << durations.back()
              << " max_budget_percent=" << report(durations.back()) << '\n';
}

} // namespace

int main() {
    tabletfx::StereoHarmonicTremoloParameters defaults;
    run("defaults", defaults);

    auto worst_case = defaults;
    worst_case.rate_hz = 15.0F;
    worst_case.depth = 1.0F;
    worst_case.crossover_hz = 2400.0F;
    worst_case.stereo_width = 1.0F;
    worst_case.mix = 1.0F;
    run("worst-lfo-and-stereo", worst_case);
    return 0;
}
