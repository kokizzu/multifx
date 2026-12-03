#include "tabletfx/effects/manual_thru_zero_flanger.hpp"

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

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineMicroseconds = 1'000'000.0 * kFrames / kSampleRate;

using Clock = std::chrono::steady_clock;

double percentile(std::vector<double>& values, double fraction) {
    std::sort(values.begin(), values.end());
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size()))) - 1U;
    return values[std::min(index, values.size() - 1U)];
}

void fill_input(std::array<float, kFrames * kChannels>& buffer,
                std::size_t callback_index) {
    constexpr double kTwoPi = 6.28318530717958647692;
    constexpr double kFrequency = 220.0;
    const auto first_frame = callback_index * kFrames;
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const double phase = kTwoPi * kFrequency *
                             static_cast<double>(first_frame + frame) /
                             static_cast<double>(kSampleRate);
        const float sample = static_cast<float>(0.2 * std::sin(phase));
        buffer[frame * kChannels] = sample;
        buffer[frame * kChannels + 1U] = sample * 0.91F;
    }
}

bool run_profile(std::string_view name, float amount, float mix) {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 1.0F;
    parameters.maximum_time_ms = 1.01F;
    parameters.manual = 0.0F;
    parameters.dry_delay_position = 0.0F;
    parameters.lfo_depth = 0.0F;
    parameters.smoothing_ms = 0.0F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
    parameters.mix = mix;
    parameters.bass_focus_amount = amount;

    tabletfx::ManualThruZeroFlanger effect(kSampleRate, kChannels, parameters);
    std::array<float, kFrames * kChannels> buffer{};
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        fill_input(buffer, callback);
        effect.process(buffer, kChannels);
    }

    std::vector<double> callback_microseconds;
    callback_microseconds.reserve(kMeasuredCallbacks);
    double peak = 0.0;
    double squares = 0.0;
    std::size_t misses = 0U;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        fill_input(buffer, callback + kWarmupCallbacks);
        const auto start = Clock::now();
        effect.process(buffer, kChannels);
        const auto finish = Clock::now();
        const double elapsed =
            std::chrono::duration<double, std::micro>(finish - start).count();
        callback_microseconds.push_back(elapsed);
        if (elapsed > kDeadlineMicroseconds) {
            ++misses;
        }
        for (float sample : buffer) {
            peak = std::max(peak, std::abs(static_cast<double>(sample)));
            squares += static_cast<double>(sample) * sample;
        }
    }

    const double rms = std::sqrt(squares /
        static_cast<double>(kMeasuredCallbacks * kFrames * kChannels));
    const double state_bytes = static_cast<double>(effect.memory_bytes());
    const double p50 = percentile(callback_microseconds, 0.50) /
                       kDeadlineMicroseconds * 100.0;
    const double p95 = percentile(callback_microseconds, 0.95) /
                       kDeadlineMicroseconds * 100.0;
    const double p99 = percentile(callback_microseconds, 0.99) /
                       kDeadlineMicroseconds * 100.0;
    const double p999 = percentile(callback_microseconds, 0.999) /
                        kDeadlineMicroseconds * 100.0;
    const double maximum = callback_microseconds.back() /
                           kDeadlineMicroseconds * 100.0;
    const bool finite = std::isfinite(peak) && std::isfinite(rms) &&
                        std::isfinite(p50) && std::isfinite(p95) &&
                        std::isfinite(p99) && std::isfinite(p999) &&
                        std::isfinite(maximum);

    std::cout << std::fixed << std::setprecision(3)
              << "profile=" << name
              << " amount=" << amount
              << " mix=" << mix
              << " state_bytes=" << state_bytes
              << " deadline_us=" << kDeadlineMicroseconds
              << " callbacks=" << kMeasuredCallbacks
              << " p50/p95/p99/p99.9/max_percent="
              << p50 << '/' << p95 << '/' << p99 << '/' << p999 << '/'
              << maximum
              << " peak=" << peak
              << " rms=" << rms
              << " finite=" << (finite ? "yes" : "no")
              << " misses=" << misses << '\n';
    return finite && peak < 1.0 && misses == 0U;
}

}  // namespace

int main() {
    const bool passed =
        run_profile("bass_focus_off_mix_50", 0.0F, 0.5F) &&
        run_profile("bass_focus_100_mix_50", 1.0F, 0.5F) &&
        run_profile("bass_focus_off_mix_100", 0.0F, 1.0F) &&
        run_profile("bass_focus_100_mix_100", 1.0F, 1.0F);
    return passed ? 0 : 1;
}
