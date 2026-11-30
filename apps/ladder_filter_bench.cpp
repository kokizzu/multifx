#include "tabletfx/effects/ladder_filter.hpp"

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

using Clock = std::chrono::steady_clock;

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNanoseconds =
    1.0e9 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

struct Profile {
    std::string_view name;
    tabletfx::LadderFilterParameters parameters;
};

void print_percentile(std::string_view label, const std::vector<double>& sorted,
                      double percentile) {
    const auto index = static_cast<std::size_t>(
        percentile * static_cast<double>(sorted.size() - 1U));
    const double nanoseconds = sorted[index];
    std::cout << ' ' << label << '=' << nanoseconds / 1000.0 << "us/"
              << (100.0 * nanoseconds / kCallbackBudgetNanoseconds) << '%';
}

void benchmark(const Profile& profile) {
    tabletfx::LadderFilter effect(kSampleRate, profile.parameters);
    std::array<float, kSamplesPerCallback> source{};
    std::array<float, kSamplesPerCallback> block{};
    constexpr float pi = 3.14159265358979323846F;
    for (std::size_t frame = 0; frame < kFramesPerCallback; ++frame) {
        const float t = static_cast<float>(frame) / kSampleRate;
        const float sample = 0.28F * std::sin(2.0F * pi * 110.0F * t) +
            0.16F * std::sin(2.0F * pi * 440.0F * t) +
            0.08F * std::sin(2.0F * pi * 2300.0F * t);
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -0.83F * sample;
    }

    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block = source;
        effect.process(block, kChannels);
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block = source;
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto end = Clock::now();
        durations.push_back(std::chrono::duration<double, std::nano>(end - start)
                                .count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    std::sort(durations.begin(), durations.end());
    std::cout << profile.name << " callbacks=" << kMeasuredCallbacks
              << " frames=" << kFramesPerCallback
              << " budget=" << kCallbackBudgetNanoseconds / 1000.0 << "us";
    print_percentile("p50", durations, 0.50);
    print_percentile("p95", durations, 0.95);
    print_percentile("p99", durations, 0.99);
    print_percentile("p99.9", durations, 0.999);
    print_percentile("max", durations, 1.0);
    std::cout << " memory=" << effect.memory_bytes() << "B"
              << " checksum=" << checksum << '\n';
}

} // namespace

int main() {
    tabletfx::LadderFilterParameters defaults;
    benchmark({"defaults", defaults});

    tabletfx::LadderFilterParameters worst;
    worst.mode = tabletfx::LadderFilterMode::LowPass;
    worst.order = tabletfx::LadderFilterOrder::FourPole;
    worst.cutoff_control = tabletfx::LadderCutoffControl::Lfo;
    worst.lfo_waveform = tabletfx::LadderLfoWaveform::Sine;
    worst.start_frequency_hz = 100.0F;
    worst.stop_frequency_hz = 10000.0F;
    worst.lfo_rate_hz = 20.0F;
    worst.resonance = 0.96F;
    worst.drive_db = 24.0F;
    worst.bass_compensation = 1.0F;
    worst.sweep_shape = 10.0F;
    benchmark({"worst-lfo-controls", worst});

    auto worst_touch = worst;
    worst_touch.cutoff_control = tabletfx::LadderCutoffControl::Touch;
    worst_touch.touch_sensitivity = 1.0F;
    worst_touch.touch_attack_ms = 0.1F;
    worst_touch.touch_release_ms = 1.0F;
    worst_touch.touch_emphasis = 1.0F;
    benchmark({"worst-touch-controls", worst_touch});
    return 0;
}
