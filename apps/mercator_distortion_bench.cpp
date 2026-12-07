#include "tabletfx/effects/mercator_distortion.hpp"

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

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineNs =
    1'000'000'000.0 * static_cast<double>(kFramesPerCallback) / kSampleRate;

using Block = std::array<float, kFramesPerCallback * kChannels>;

struct Profile {
    const char* label;
    tabletfx::MercatorDistParameters parameters;
};

double percentile(std::vector<double> values, double fraction) {
    std::sort(values.begin(), values.end());
    const std::size_t index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size() - 1U)));
    return values[std::min(index, values.size() - 1U)];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kCallbackDeadlineNs;
}

void run_profile(const Profile& profile, const Block& input) {
    tabletfx::MercatorDistortion effect(kSampleRate, profile.parameters);
    Block block{};
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block = input;
        effect.process(block, kChannels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        timings.push_back(
            std::chrono::duration<double, std::nano>(end - start).count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(timings.begin(), timings.end(), [](double duration) {
            return duration > kCallbackDeadlineNs;
        }));

    std::cout << profile.label
              << " memory_bytes=" << effect.memory_bytes()
              << " fixed_latency_samples=0"
              << " p50=" << percent_of_deadline(percentile(timings, 0.50))
              << "% p95=" << percent_of_deadline(percentile(timings, 0.95))
              << "% p99=" << percent_of_deadline(percentile(timings, 0.99))
              << "% p99.9=" << percent_of_deadline(percentile(timings, 0.999))
              << "% max=" << percent_of_deadline(
                     *std::max_element(timings.begin(), timings.end()))
              << "% of 2.6667 ms callback; deadline_misses="
              << deadline_misses << '/' << kMeasuredCallbacks
              << "; checksum=" << checksum << '\n';
}

} // namespace

int main() {
    Block input{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0; frame < kFramesPerCallback; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float guitar = 0.18F * std::sin(two_pi * 110.0F * time) +
                             0.11F * std::sin(two_pi * 660.0F * time) +
                             0.06F * std::sin(two_pi * 2'640.0F * time);
        input[frame * kChannels] = guitar;
        input[frame * kChannels + 1U] = guitar * 0.91F;
    }

    tabletfx::MercatorDistParameters default_parameters;
    tabletfx::MercatorDistParameters high_activity_parameters;
    high_activity_parameters.drive = 1.0F;
    high_activity_parameters.drive_2 = 1.0F;
    high_activity_parameters.bright_1 = true;
    high_activity_parameters.bright_2 = true;
    high_activity_parameters.bass_db = 6.0F;
    high_activity_parameters.mid_db = -3.0F;
    high_activity_parameters.treble_db = 6.0F;

    std::cout << std::fixed << std::setprecision(4)
              << "Mercator-inspired project DSP benchmark; 48 kHz stereo, "
              << kFramesPerCallback << " frames (2.6667 ms callback), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. Percentages are isolated callback cost, "
              << "not total-chain or device latency.\n";
    run_profile({"project-default", default_parameters}, input);
    run_profile({"high-drive-bright", high_activity_parameters}, input);
    return 0;
}
