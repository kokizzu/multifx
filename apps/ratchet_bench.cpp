#include "tabletfx/effects/ratchet.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2;
constexpr std::size_t kCallbackFrames = 128;
constexpr std::size_t kIterations = 20000;
constexpr double kDeadlineMilliseconds =
    static_cast<double>(kCallbackFrames) * 1000.0 / kSampleRate;

double percentile(const std::vector<double>& sorted, double value) {
    if (sorted.empty()) return 0.0;
    const auto index = static_cast<std::size_t>(
        std::ceil(value * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

} // namespace

int main() {
    tabletfx::effects::Ratchet effect(kSampleRate, kChannels);
    tabletfx::effects::Ratchet maximum_effect(kSampleRate, kChannels);
    if (!maximum_effect.set_time_seconds(
            tabletfx::effects::Ratchet::kMaximumTimeSeconds)) {
        return 1;
    }
    effect.set_enabled(true);

    std::array<float, kCallbackFrames * kChannels> callback{};
    for (std::size_t frame = 0; frame < kCallbackFrames; ++frame) {
        callback[frame * kChannels] =
            0.2F * std::sin(static_cast<float>(frame) * 0.07F);
        callback[frame * kChannels + 1U] =
            0.2F * std::sin(static_cast<float>(frame) * 0.11F);
    }

    for (int warmup = 0; warmup < 2000; ++warmup) {
        effect.process(callback, kChannels);
    }

    std::vector<double> percentages;
    percentages.reserve(kIterations);
    for (std::size_t iteration = 0; iteration < kIterations; ++iteration) {
        const auto start = std::chrono::steady_clock::now();
        effect.process(callback, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const std::chrono::duration<double, std::milli> elapsed = end - start;
        percentages.push_back(elapsed.count() * 100.0 / kDeadlineMilliseconds);
    }
    std::sort(percentages.begin(), percentages.end());

    std::cout << std::fixed << std::setprecision(4)
              << "Ratchet callback profile (single effect, desktop dependent)\n"
              << "sample_rate_hz=" << kSampleRate
              << " channels=" << kChannels
              << " callback_frames=" << kCallbackFrames
              << " callback_deadline_ms=" << kDeadlineMilliseconds
              << " iterations=" << kIterations << '\n'
              << "state_memory_bytes=" << effect.memory_bytes() << '\n'
              << "maximum_capture_seconds="
              << tabletfx::effects::Ratchet::kMaximumTimeSeconds << '\n'
              << "maximum_stereo_capture_frames=" << maximum_effect.target_frames() << '\n'
              << "maximum_stereo_state_memory_bytes=" << maximum_effect.memory_bytes() << '\n'
              << "p50_percent_of_deadline=" << percentile(percentages, 0.50)
              << '\n'
              << "p95_percent_of_deadline=" << percentile(percentages, 0.95)
              << '\n'
              << "p99_percent_of_deadline=" << percentile(percentages, 0.99)
              << '\n'
              << "p99_9_percent_of_deadline="
              << percentile(percentages, 0.999) << '\n'
              << "max_percent_of_deadline=" << percentages.back() << '\n';
    return 0;
}
