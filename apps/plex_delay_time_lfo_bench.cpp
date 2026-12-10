#include "tabletfx/effects/plex_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr std::size_t kRuns = 3U;
constexpr double kDeadlineNs = 1'000'000'000.0 * kFramesPerCallback /
                               static_cast<double>(kSampleRate);
constexpr double kPi = 3.14159265358979323846;

double percentile(std::vector<double> samples, double fraction) {
    std::sort(samples.begin(), samples.end());
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(samples.size() - 1U)));
    return samples[std::min(index, samples.size() - 1U)];
}

double deadline_percent(double nanoseconds) {
    return 100.0 * nanoseconds / kDeadlineNs;
}

void fill_block(std::array<float, kFramesPerCallback * kChannels>& block,
                std::size_t first_frame) {
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double time = static_cast<double>(first_frame + frame) /
                            static_cast<double>(kSampleRate);
        block[frame * 2U] = static_cast<float>(
            0.20 * std::sin(2.0 * kPi * 110.0 * time));
        block[frame * 2U + 1U] = static_cast<float>(
            0.16 * std::sin(2.0 * kPi * 165.0 * time));
    }
}

void run_profile(std::string_view name, std::uint8_t active_lines,
                 bool lfo_enabled, std::size_t run) {
    tabletfx::PlexDelayParameters parameters{};
    parameters.active_lines = active_lines;
    parameters.mix = 0.65F;
    parameters.delay_lfo_enabled = lfo_enabled;
    parameters.delay_lfo_rate_hz = 1.0F;
    parameters.delay_lfo_depth_ms = lfo_enabled ? 4.0F : 0.0F;
    tabletfx::PlexDelay delay(kSampleRate, 2000.0F, parameters);
    std::array<float, kFramesPerCallback * kChannels> block{};
    std::size_t first_frame = 0U;
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_block(block, first_frame);
        delay.process(block, static_cast<std::uint16_t>(kChannels));
        first_frame += kFramesPerCallback;
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_block(block, first_frame);
        first_frame += kFramesPerCallback;
        const auto start = std::chrono::steady_clock::now();
        delay.process(block, static_cast<std::uint16_t>(kChannels));
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ns =
            std::chrono::duration<double, std::nano>(end - start).count();
        timings.push_back(elapsed_ns);
        if (elapsed_ns > kDeadlineNs) ++deadline_misses;
    }

    std::cout << "profile=" << name << " active_lines="
              << static_cast<unsigned>(active_lines)
              << " lfo_enabled=" << lfo_enabled
              << " lfo_rate_hz=1.0 lfo_depth_ms="
              << (lfo_enabled ? 4.0 : 0.0)
              << " run=" << run
              << " state_bytes=" << delay.memory_bytes()
              << " p50=" << deadline_percent(percentile(timings, 0.50))
              << "% p95=" << deadline_percent(percentile(timings, 0.95))
              << "% p99=" << deadline_percent(percentile(timings, 0.99))
              << "% p99.9=" << deadline_percent(percentile(timings, 0.999))
              << "% max=" << deadline_percent(*std::max_element(
                     timings.begin(), timings.end()))
              << "% deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << '\n';
}

} // namespace

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Plex Delay time-LFO isolated processor benchmark; "
              << "48 kHz stereo, 128 frames (2.6667 ms deadline), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks per run, " << kRuns << " runs. Percentages "
              << "are process-call time divided by the callback deadline, not total "
              << "chain CPU or device-wide DSP utilization.\n";
    for (std::size_t run = 1U; run <= kRuns; ++run) {
        for (const std::uint8_t lines : {std::uint8_t{1U}, std::uint8_t{8U}}) {
            run_profile("off", lines, false, run);
            run_profile("on", lines, true, run);
        }
    }
}
