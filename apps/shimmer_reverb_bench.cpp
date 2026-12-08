#include "tabletfx/effects/shimmer_reverb.hpp"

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
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;

using Block = std::array<float, kFramesPerCallback * kChannels>;

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kCallbackDeadlineNs;
}

void prepare_guitar(Block& block, std::size_t callback) {
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double time =
            static_cast<double>(callback * kFramesPerCallback + frame) /
            kSampleRate;
        const float sample = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.07 * std::sin(kTwoPi * 659.0 * time) +
            0.025 * std::sin(kTwoPi * 2637.0 * time));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample * 0.87F;
    }
}

void run_profile(const char* name,
                 tabletfx::ShimmerReverbParameters parameters,
                 bool bypassed) {
    tabletfx::ShimmerReverb effect(kSampleRate, kChannels, parameters);
    Block block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_guitar(block, callback);
        effect.process(block, kChannels);
    }

    double first_bypass_callback_percent = 0.0;
    if (bypassed) {
        block.fill(0.0F);
        const auto begin = std::chrono::steady_clock::now();
        effect.process_bypassed(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        first_bypass_callback_percent = percent_of_deadline(
            std::chrono::duration<double, std::nano>(end - begin).count());
    }
    const std::size_t bypass_warmup_callbacks =
        bypassed ? kWarmupCallbacks - 1U : 0U;
    for (std::size_t callback = 0U; callback < bypass_warmup_callbacks; ++callback) {
        block.fill(0.0F);
        effect.process_bypassed(block, kChannels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block.fill(0.0F);
        if (!bypassed) {
            prepare_guitar(block, callback + kWarmupCallbacks);
        }
        const auto begin = std::chrono::steady_clock::now();
        if (bypassed) {
            effect.process_bypassed(block, kChannels);
        } else {
            effect.process(block, kChannels);
        }
        const auto end = std::chrono::steady_clock::now();
        timings.push_back(
            std::chrono::duration<double, std::nano>(end - begin).count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    std::sort(timings.begin(), timings.end());
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(timings.begin(), timings.end(), [](double duration) {
            return duration > kCallbackDeadlineNs;
        }));

    std::cout << "profile=" << name
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " additional_spillover_state_bytes=0 fixed_dry_latency_samples=0"
              << " first_bypass_callback_budget_share="
              << (bypassed ? std::to_string(first_bypass_callback_percent) + "%"
                           : "not-measured")
              << " measured_callbacks=" << kMeasuredCallbacks
              << std::fixed << std::setprecision(4)
              << " p50=" << percent_of_deadline(percentile(timings, 0.50)) << '%'
              << " p95=" << percent_of_deadline(percentile(timings, 0.95)) << '%'
              << " p99=" << percent_of_deadline(percentile(timings, 0.99)) << '%'
              << " p99.9=" << percent_of_deadline(percentile(timings, 0.999)) << '%'
              << " max=" << percent_of_deadline(timings.back()) << '%'
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << " of 2.6667 ms; checksum="
              << checksum << '\n';
}

} // namespace

int main() {
    tabletfx::ShimmerReverbParameters default_parameters;
    tabletfx::ShimmerReverbParameters maximum_parameters;
    maximum_parameters.decay_seconds = 12.0F;
    maximum_parameters.feedback = 0.65F;
    maximum_parameters.mix = 0.75F;
    maximum_parameters.spillover = true;

    std::cout << "Project-authored Shimmer Reverb benchmark; 48 kHz stereo, "
              << kFramesPerCallback << " frames per callback, "
              << kWarmupCallbacks << " active warm-up and "
              << kMeasuredCallbacks
              << " measured callbacks. Percentages are of the desktop "
                 "2.6667 ms callback budget, not a target-device guarantee.\n";
    run_profile("default-active", default_parameters, false);
    run_profile("maximum-decay-feedback-tail-on-bypass", maximum_parameters,
                true);
    maximum_parameters.spillover = false;
    run_profile("default-off-bypass-steady-state", maximum_parameters, true);
    return 0;
}
