#include "tabletfx/effects/plex_verb.hpp"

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
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;

using Block = std::array<float, kFramesPerCallback * kChannels>;

struct Profile {
    const char* name;
    tabletfx::PlexVerbParameters parameters;
};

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

void prepare_input(Block& block, std::size_t callback) {
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double absolute_frame =
            static_cast<double>(callback) * kFramesPerCallback + frame;
        const double time = absolute_frame / kSampleRate;
        const float guitar = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.09 * std::sin(kTwoPi * 659.0 * time) +
            0.04 * std::sin(kTwoPi * 2637.0 * time));
        block[frame * 2U] = guitar;
        block[frame * 2U + 1U] = guitar * 0.87F;
    }
}

std::size_t wet_onset_samples(tabletfx::PlexVerbParameters parameters) {
    parameters.mix = 1.0F;
    tabletfx::PlexVerb effect(kSampleRate, 1U, parameters);
    std::array<float, 8192U> impulse{};
    impulse[0U] = 1.0F;
    effect.process(impulse, 1U);
    for (std::size_t index = 0U; index < impulse.size(); ++index) {
        if (std::abs(impulse[index]) > 1.0e-7F) return index;
    }
    return impulse.size();
}

void run_profile(const Profile& profile, bool bypassed = false) {
    tabletfx::PlexVerb effect(kSampleRate, kChannels, profile.parameters);
    Block block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_input(block, callback);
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
        for (std::size_t callback = 0U; callback + 1U < kWarmupCallbacks;
             ++callback) {
            block.fill(0.0F);
            effect.process_bypassed(block, kChannels);
        }
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        if (bypassed) {
            block.fill(0.0F);
        } else {
            prepare_input(block, callback + kWarmupCallbacks);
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

    std::cout << profile.name
              << " memory_bytes=" << effect.memory_bytes()
              << " algorithmic_dry_path_latency_samples=0"
              << " project_wet_onset_samples="
              << wet_onset_samples(profile.parameters)
              << " p50=" << percent_of_deadline(percentile(timings, 0.50))
              << "% p95=" << percent_of_deadline(percentile(timings, 0.95))
              << "% p99=" << percent_of_deadline(percentile(timings, 0.99))
              << "% p99.9=" << percent_of_deadline(percentile(timings, 0.999))
              << "% max=" << percent_of_deadline(timings.back())
              << "% deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << " of 2.6667 ms; checksum="
              << checksum;
    if (bypassed) {
        std::cout << " first_bypass_callback="
                  << first_bypass_callback_percent << "% budget";
    }
    std::cout << '\n';
}

} // namespace

int main() {
    tabletfx::PlexVerbParameters project_default;
    tabletfx::PlexVerbParameters large_slow_tail;
    large_slow_tail.reverb_size = 1.0F;
    large_slow_tail.decay_seconds = 12.0F;
    large_slow_tail.mix = 0.75F;
    auto bypass_tail = large_slow_tail;
    bypass_tail.spillover = true;

    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Plex Verb benchmark; 48 kHz stereo, "
              << kFramesPerCallback << " frames per callback, "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. The 2.6667 ms deadline is a desktop "
              << "callback budget, not a target-device guarantee. "
              << "The zero-sample dry-path value is processor algorithmic "
              << "latency, not end-to-end audio-route latency.\n";
    run_profile({"project-default", project_default});
    run_profile({"maximum-project-size-long-decay", large_slow_tail});
    run_profile({"maximum-project-size-long-decay-tail-on-bypass",
                 bypass_tail}, true);
    run_profile({"default-off-bypass-steady-state", project_default}, true);
    return 0;
}
