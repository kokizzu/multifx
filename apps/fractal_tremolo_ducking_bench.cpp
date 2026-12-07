#include "tabletfx/effects/tremolo.hpp"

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
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNanoseconds =
    static_cast<double>(kFrames) * 1'000'000'000.0 / kSampleRate;

using Block = std::array<float, kFrames * kChannels>;

void fill_block(Block& block, std::size_t callback) {
    constexpr float pi = 3.14159265358979323846F;
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float phase = static_cast<float>(frame + callback % 97U) * 0.071F;
        block[frame * 2U] = 0.7F * std::sin(phase);
        block[frame * 2U + 1U] = 0.55F * std::sin(phase + 0.3F * pi);
    }
}

std::uint64_t percentile(const std::vector<std::uint64_t>& sorted,
                         double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size())) - 1.0);
    return sorted[std::min(index, sorted.size() - 1U)];
}

void run_profile(std::string_view name, float ducking_amount,
                 bool start_phase_on_engage = false,
                 tabletfx::TremoloWaveform waveform =
                     tabletfx::TremoloWaveform::Sine,
                 float lfo_clip_percent = 0.0F,
                 float duty_cycle_percent = 50.0F,
                 float shape_percent = 50.0F) {
    tabletfx::TremoloParameters parameters;
    parameters.rate_hz = 5.0F;
    parameters.depth = 0.8F;
    parameters.ducking_amount = ducking_amount;
    parameters.depth_smoothing_ms = 0.0F;
    parameters.waveform = waveform;
    parameters.lfo_clip_percent = lfo_clip_percent;
    parameters.duty_cycle_percent = duty_cycle_percent;
    parameters.shape_percent = shape_percent;
    parameters.start_phase_degrees = 180.0F;
    parameters.start_phase_on_engage = start_phase_on_engage;
    tabletfx::Tremolo tremolo(kSampleRate, parameters);
    tremolo.engage();
    Block block{};

    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        fill_block(block, callback);
        tremolo.process(block, static_cast<std::uint16_t>(kChannels));
    }

    std::vector<std::uint64_t> durations;
    durations.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        fill_block(block, callback + kWarmupCallbacks);
        const auto start = std::chrono::steady_clock::now();
        tremolo.process(block, static_cast<std::uint16_t>(kChannels));
        const auto finish = std::chrono::steady_clock::now();
        durations.push_back(static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start)
                .count()));
    }
    std::sort(durations.begin(), durations.end());

    const auto report = [&](std::string_view label, double fraction) {
        const double nanoseconds = static_cast<double>(percentile(durations, fraction));
        std::cout << ' ' << label << '=' << std::fixed << std::setprecision(4)
                  << nanoseconds * 100.0 / kCallbackBudgetNanoseconds << '%';
    };
    std::cout << name << " ducking=" << ducking_amount
              << " reset_on_engage=" << (start_phase_on_engage ? "on" : "off");
    report("p50", 0.50);
    report("p95", 0.95);
    report("p99", 0.99);
    report("p99.9", 0.999);
    std::cout << " max=" << std::fixed << std::setprecision(4)
              << static_cast<double>(durations.back()) * 100.0 /
                     kCallbackBudgetNanoseconds
              << "% callback\n";
}

} // namespace

int main() {
    tabletfx::Tremolo tremolo;
    std::cout << "Fractal-family Tremolo Ducking benchmark; 48 kHz stereo, 128-frame block; "
                 "callback budget="
              << std::fixed << std::setprecision(4)
              << kCallbackBudgetNanoseconds / 1000.0 << " us; object="
              << sizeof(tremolo) << " B; memory_bytes=" << tremolo.memory_bytes()
              << " B; caller block=" << sizeof(Block)
              << " B; fixed path latency=0 frames\n";
    run_profile("Off", 0.0F);
    run_profile("Full", 1.0F);
    run_profile("Start Phase", 0.0F, true);
    run_profile("Sine LFO Clip 0%", 0.0F, false,
                tabletfx::TremoloWaveform::Sine, 0.0F);
    run_profile("LFO Clip 100%", 0.0F, false,
                 tabletfx::TremoloWaveform::Sine, 100.0F);
    run_profile("Square Duty Cycle 50%", 0.0F, false,
                tabletfx::TremoloWaveform::Square, 0.0F, 50.0F);
    run_profile("Square Duty Cycle 95%", 0.0F, false,
                 tabletfx::TremoloWaveform::Square, 0.0F, 95.0F);
    run_profile("Sine Shape 50%", 0.0F, false,
                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 50.0F);
    run_profile("Sine Shape 0%", 0.0F, false,
                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 0.0F);
    run_profile("Sine Shape 100%", 0.0F, false,
                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 100.0F);
    return 0;
}
