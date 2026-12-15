#include "tabletfx/effects/spectral_reverb.hpp"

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
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNs = 1.0e9 * kFramesPerCallback / kSampleRate;
using Block = std::array<float, kFramesPerCallback * kChannels>;

struct Profile {
    const char* name;
    tabletfx::effects::SpectralReverbParameters parameters;
    bool bypassed = false;
    bool seed_tail = false;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

void prepare(Block& block, std::size_t callback) {
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double absolute = static_cast<double>(
            callback * kFramesPerCallback + frame);
        const double time = absolute / kSampleRate;
        const float guitar = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.09 * std::sin(kTwoPi * 659.0 * time) +
            0.04 * std::sin(kTwoPi * 2637.0 * time));
        block[frame * 2U] = guitar;
        block[frame * 2U + 1U] = guitar * 0.87F;
    }
}

void run_profile(const Profile& profile) {
    tabletfx::effects::SpectralReverb effect(
        kSampleRate, kChannels, profile.parameters);
    Block block{};
    if (profile.seed_tail) {
        for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
            prepare(block, callback);
            effect.process(block, kChannels);
        }
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare(block, callback);
        if (profile.bypassed) {
            effect.process_bypassed(block, kChannels);
        } else {
            effect.process(block, kChannels);
        }
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare(block, callback + kWarmupCallbacks);
        const auto begin = std::chrono::steady_clock::now();
        if (profile.bypassed) {
            effect.process_bypassed(block, kChannels);
        } else {
            effect.process(block, kChannels);
        }
        const auto end = std::chrono::steady_clock::now();
        timings.push_back(std::chrono::duration<double, std::nano>(end - begin).count());
        checksum += block[callback % block.size()];
    }
    std::sort(timings.begin(), timings.end());
    const auto misses = static_cast<std::size_t>(std::count_if(
        timings.begin(), timings.end(), [](double value) { return value > kDeadlineNs; }));
    const auto percent = [](double ns) { return 100.0 * ns / kDeadlineNs; };
    std::cout << profile.name
              << " memory_bytes=" << effect.memory_bytes()
              << " fixed_dry_latency_samples=" << effect.fixed_latency_samples()
              << " p50=" << percent(percentile(timings, 0.50))
              << "% p95=" << percent(percentile(timings, 0.95))
              << "% p99=" << percent(percentile(timings, 0.99))
              << "% p99.9=" << percent(percentile(timings, 0.999))
              << "% max=" << percent(timings.back())
              << "% deadline_misses=" << misses << '/' << kMeasuredCallbacks
              << " of 2.6667 ms; checksum=" << checksum << '\n';
}

}  // namespace

int main() {
    tabletfx::effects::SpectralReverbParameters default_parameters;
    tabletfx::effects::SpectralReverbParameters dense_parameters;
    dense_parameters.decay_seconds = 10.0F;
    dense_parameters.tone_hz = 2800.0F;
    dense_parameters.mix = 0.8F;
    dense_parameters.spectrum = 1.0F;
    dense_parameters.pitch_semitones = 7.0F;
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Spectral Reverb; 48 kHz stereo, 128-frame callbacks, "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. Percent is isolated desktop processor time "
              << "as a share of the 2.6667 ms callback budget, not target-device DSP.\n";
    run_profile({"project-default", default_parameters});
    run_profile({"dense-pitch-long-decay", dense_parameters});
    run_profile({"prepared-unused-bypass", default_parameters, true, false});
    run_profile({"spillover-tail-bypass", default_parameters, true, true});
    return 0;
}
