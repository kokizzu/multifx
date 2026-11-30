#include "tabletfx/effects/porta_preamp.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * static_cast<std::size_t>(kChannels);
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNanoseconds =
    static_cast<double>(kFramesPerCallback) / static_cast<double>(kSampleRate) *
    1.0e9;

using Clock = std::chrono::steady_clock;

void fill_input(std::array<float, kSamplesPerCallback>& audio,
                std::size_t callback) noexcept {
    for (std::size_t sample = 0U; sample < audio.size(); ++sample) {
        const std::size_t frame =
            (callback * kFramesPerCallback + sample / kChannels) & 0xFFU;
        const float ramp =
            (static_cast<float>(frame) - 127.5F) / 127.5F;
        const float channel_offset = (sample % kChannels == 0U) ? 0.0F : 0.025F;
        audio[sample] = 0.3F * ramp + channel_offset;
    }
}

double percentile(const std::vector<double>& sorted_nanoseconds,
                  double fraction) noexcept {
    const std::size_t index = static_cast<std::size_t>(
        fraction * static_cast<double>(sorted_nanoseconds.size() - 1U));
    return sorted_nanoseconds[index];
}

double as_callback_percent(double elapsed_nanoseconds) noexcept {
    return elapsed_nanoseconds / kCallbackBudgetNanoseconds * 100.0;
}

void benchmark_profile(const char* label,
                       tabletfx::PortaPreampParameters parameters) {
    tabletfx::PortaPreamp effect(kSampleRate, parameters);
    std::array<float, kSamplesPerCallback> audio{};
    std::vector<double> elapsed_nanoseconds;
    elapsed_nanoseconds.reserve(kMeasuredCallbacks);

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(audio, callback);
        effect.process(audio, kChannels);
    }

    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_input(audio, callback + kWarmupCallbacks);
        const auto start = Clock::now();
        effect.process(audio, kChannels);
        const auto finish = Clock::now();
        const double elapsed = std::chrono::duration<double, std::nano>(
                                   finish - start)
                                   .count();
        elapsed_nanoseconds.push_back(elapsed);
        if (elapsed > kCallbackBudgetNanoseconds) {
            ++deadline_misses;
        }
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    std::cout << std::left << std::setw(13) << label << std::right
              << " Gain 1/2=" << parameters.gain_1_db << "/"
              << parameters.gain_2_db << " dB, Bass/Treble="
              << parameters.bass_db << "/" << parameters.treble_db
              << " dB, Level=" << parameters.level_db << " dB; memory="
              << effect.memory_bytes() << " B; deadline-misses="
              << deadline_misses << "/" << kMeasuredCallbacks
              << ", callback-load p50/p95/p99/p99.9/max="
              << as_callback_percent(percentile(elapsed_nanoseconds, 0.50))
              << "/"
              << as_callback_percent(percentile(elapsed_nanoseconds, 0.95))
              << "/"
              << as_callback_percent(percentile(elapsed_nanoseconds, 0.99))
              << "/"
              << as_callback_percent(percentile(elapsed_nanoseconds, 0.999))
              << "/"
              << as_callback_percent(elapsed_nanoseconds.back()) << "%\n";
}

} // namespace

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Porta Preamp isolated processor-call benchmark: "
                 "48 kHz stereo, "
              << kFramesPerCallback << " frames, "
              << (kCallbackBudgetNanoseconds / 1.0e6) << " ms callback budget, "
              << kWarmupCallbacks << " warmup, " << kMeasuredCallbacks
              << " measured callbacks; desktop timing is not a device or "
                 "full-chain guarantee.\n";

    const tabletfx::PortaPreampParameters defaults{};
    benchmark_profile("Defaults", defaults);

    auto high_gain = defaults;
    high_gain.gain_1_db = 24.0F;
    high_gain.gain_2_db = 24.0F;
    benchmark_profile("High gain", high_gain);
    return 0;
}
