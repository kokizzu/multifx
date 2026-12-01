#include "tabletfx/effects/crisscross_delay.hpp"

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

using Clock = std::chrono::steady_clock;
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kIterations = 20000U;
constexpr double kCallbackDeadlineMs =
    static_cast<double>(kFramesPerCallback) * 1000.0 /
    static_cast<double>(kSampleRate);

struct Profile {
    double p50_ms = 0.0;
    double p95_ms = 0.0;
    double p99_ms = 0.0;
    double p999_ms = 0.0;
    double maximum_ms = 0.0;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[index];
}

Profile run_profile(tabletfx::CrisscrossDelayParameters parameters) {
    tabletfx::CrisscrossDelay effect(kSampleRate, parameters);
    std::array<float, kFramesPerCallback * kChannels> source{};
    std::array<float, kFramesPerCallback * kChannels> callback{};
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float sample = 0.25F * std::sin(
            6.2831853071795864769F * 440.0F *
            static_cast<float>(frame) / kSampleRate);
        source[frame * kChannels] = sample;
        source[frame * kChannels + 1U] = sample * 0.8F;
    }

    std::vector<double> durations_ms;
    durations_ms.reserve(kIterations);
    for (std::size_t warmup = 0U; warmup < 1000U; ++warmup) {
        callback = source;
        effect.process(callback, static_cast<std::uint16_t>(kChannels));
    }
    for (std::size_t iteration = 0U; iteration < kIterations; ++iteration) {
        callback = source;
        const auto start = Clock::now();
        effect.process(callback, static_cast<std::uint16_t>(kChannels));
        const auto finish = Clock::now();
        durations_ms.push_back(
            std::chrono::duration<double, std::milli>(finish - start).count());
    }

    std::sort(durations_ms.begin(), durations_ms.end());
    Profile profile;
    profile.p50_ms = percentile(durations_ms, 0.50);
    profile.p95_ms = percentile(durations_ms, 0.95);
    profile.p99_ms = percentile(durations_ms, 0.99);
    profile.p999_ms = percentile(durations_ms, 0.999);
    profile.maximum_ms = durations_ms.back();

    std::cout << "  memory_bytes=" << effect.memory_bytes()
              << " ring_capacity_frames=" << effect.capacity_frames()
              << " callback_deadline_ms=" << kCallbackDeadlineMs << '\n';
    std::cout << std::fixed << std::setprecision(4)
              << "  callback_budget_percent p50="
              << 100.0 * profile.p50_ms / kCallbackDeadlineMs
              << " p95=" << 100.0 * profile.p95_ms / kCallbackDeadlineMs
              << " p99=" << 100.0 * profile.p99_ms / kCallbackDeadlineMs
              << " p99.9=" << 100.0 * profile.p999_ms / kCallbackDeadlineMs
              << " max=" << 100.0 * profile.maximum_ms / kCallbackDeadlineMs
              << '\n';
    return profile;
}

} // namespace

int main() {
    std::cout << "Crisscross Delay benchmark: 48 kHz stereo, 128-frame callbacks, "
              << kIterations << " measured callbacks; desktop timing only\n";

    tabletfx::CrisscrossDelayParameters defaults{};
    std::cout << "default project settings:\n";
    (void)run_profile(defaults);

    tabletfx::CrisscrossDelayParameters maximum{};
    maximum.time_a_ms = tabletfx::CrisscrossDelay::maximum_delay_ms;
    maximum.time_b_ms = tabletfx::CrisscrossDelay::maximum_delay_ms;
    maximum.feedback_a = 0.98F;
    maximum.feedback_b = 0.98F;
    maximum.crossfeed = 0.98F;
    maximum.headroom_db = -18.0F;
    maximum.mod_rate_hz = 20.0F;
    maximum.mod_depth_ms = 5.0F;
    maximum.shape = tabletfx::CrisscrossWaveform::Triangle;
    maximum.phase_degrees = 180.0F;
    maximum.bit_depth = 8U;
    maximum.sample_rate_hz = 1000.0F;
    maximum.low_cut_hz = 1000.0F;
    maximum.high_cut_hz = 1000.0F;
    maximum.mix_percent = 100.0F;
    std::cout << "maximum project controls:\n";
    (void)run_profile(maximum);
    return 0;
}
