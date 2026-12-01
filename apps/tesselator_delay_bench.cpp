#include "tabletfx/effects/tesselator_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <vector>

int main() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t iterations = 20000U;
    constexpr double deadline_ms =
        1000.0 * static_cast<double>(frames_per_callback) /
        static_cast<double>(sample_rate);

    tabletfx::TesselatorParameters parameters{};
    parameters.first_ms = 200.0F;
    parameters.last_ms = 800.0F;
    parameters.steps = 50U;
    parameters.direction = tabletfx::TesselatorDirection::forward_reverse;
    parameters.boomerang = true;
    parameters.ramp = tabletfx::TesselatorRamp::pitch;
    parameters.pitch_semitones = 12.0F;
    parameters.hp_filter_hz = 1500.0F;
    parameters.lp_filter_hz = 6000.0F;
    parameters.operation = tabletfx::TesselatorOperation::normal;
    tabletfx::TesselatorDelay effect(sample_rate, parameters);

    std::array<float, frames_per_callback * channels> audio{};
    std::size_t history_frames = static_cast<std::size_t>(sample_rate);
    std::size_t absolute_frame = 0U;
    while (history_frames > 0U) {
        const std::size_t count = std::min(history_frames,
                                           frames_per_callback);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const float phase = 2.0F * 3.14159265358979323846F * 220.0F *
                static_cast<float>(absolute_frame + frame) / sample_rate;
            const float sample = 0.25F * std::sin(phase);
            audio[frame * 2U] = sample;
            audio[frame * 2U + 1U] = sample;
        }
        effect.process(std::span<float>(audio.data(), count * channels),
                       channels);
        absolute_frame += count;
        history_frames -= count;
    }

    effect.set_enabled(true);
    for (std::size_t iteration = 0U; iteration < 1000U; ++iteration) {
        effect.process(audio, channels);
    }

    std::vector<double> callback_percent;
    callback_percent.reserve(iterations);
    std::size_t deadline_misses = 0U;
    for (std::size_t iteration = 0U; iteration < iterations; ++iteration) {
        const auto started = std::chrono::steady_clock::now();
        effect.process(audio, channels);
        const auto finished = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(finished - started)
                .count();
        if (elapsed_ms >= deadline_ms) {
            ++deadline_misses;
        }
        callback_percent.push_back(elapsed_ms * 100.0 / deadline_ms);
    }
    std::sort(callback_percent.begin(), callback_percent.end());
    const auto percentile = [&callback_percent](double quantile) {
        const auto index = static_cast<std::size_t>(
            quantile * static_cast<double>(callback_percent.size() - 1U));
        return callback_percent[index];
    };

    std::cout << std::fixed << std::setprecision(4)
              << "Tesselator project-authored stress profile: "
              << iterations << " callbacks, 48 kHz stereo, "
              << frames_per_callback << " frames (" << deadline_ms
              << " ms callback deadline)\n"
              << "CPU percent of callback p50/p95/p99/p99.9/max: "
              << percentile(0.50) << "/" << percentile(0.95) << "/"
              << percentile(0.99) << "/" << percentile(0.999) << "/"
              << callback_percent.back() << "%; deadline misses: "
              << deadline_misses << "\n"
              << "Effect state: " << effect.memory_bytes()
              << " bytes; fixed dry latency: 0 frames; active steps: "
              << effect.parameters().steps << "\n";
    return 0;
}
