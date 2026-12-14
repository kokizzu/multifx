#include "tabletfx/effects/stereo_filter.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string_view>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNanoseconds =
    1.0e9 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

struct Profile {
    std::string_view name;
    tabletfx::StereoFilterType type;
    float delay_time_ms;
    float depth;
    std::uint8_t allpass_stages = 1U;
    bool lfo_enabled = false;
    float lfo_rate_hz = 0.5F;
    float frequency_hz = 1000.0F;
    float mod_frequency_hz = 4000.0F;
    float allpass_feedback = 0.0F;
    std::uint8_t lfo_quantize_steps = 0U;
    tabletfx::StereoFilterLfoShape lfo_shape =
        tabletfx::StereoFilterLfoShape::Sine;
};

std::string_view type_name(tabletfx::StereoFilterType type) {
    switch (type) {
    case tabletfx::StereoFilterType::Lowpass: return "Lowpass";
    case tabletfx::StereoFilterType::FeedForwardComb: return "FeedForwardComb";
    case tabletfx::StereoFilterType::FeedbackComb: return "FeedbackComb";
    case tabletfx::StereoFilterType::AllpassCascade: return "AllpassCascade";
    default: return "Other";
    }
}

std::string_view lfo_shape_name(tabletfx::StereoFilterLfoShape shape) {
    switch (shape) {
    case tabletfx::StereoFilterLfoShape::Sine: return "sine";
    case tabletfx::StereoFilterLfoShape::Triangle: return "triangle";
    case tabletfx::StereoFilterLfoShape::Square: return "square";
    case tabletfx::StereoFilterLfoShape::SawUp: return "saw-up";
    case tabletfx::StereoFilterLfoShape::SawDown: return "saw-down";
    case tabletfx::StereoFilterLfoShape::Random: return "random";
    }
    return "unknown";
}

void print_percentile(std::string_view label,
                      const std::vector<double>& sorted,
                      double percentile) {
    const auto index = static_cast<std::size_t>(
        percentile * static_cast<double>(sorted.size() - 1U));
    const double nanoseconds = sorted[index];
    std::cout << ' ' << label << '=' << nanoseconds / 1000.0 << "us/"
              << (100.0 * nanoseconds / kCallbackBudgetNanoseconds) << '%';
}

void benchmark(const Profile& profile) {
    tabletfx::StereoFilterParameters parameters;
    parameters.type = profile.type;
    parameters.delay_time_ms = profile.delay_time_ms;
    parameters.depth = profile.depth;
    parameters.allpass_stages = profile.allpass_stages;
    parameters.lfo_enabled = profile.lfo_enabled;
    parameters.lfo_shape = profile.lfo_shape;
    parameters.lfo_rate_hz = profile.lfo_rate_hz;
    parameters.frequency_hz = profile.frequency_hz;
    parameters.mod_frequency_hz = profile.mod_frequency_hz;
    parameters.allpass_feedback = profile.allpass_feedback;
    parameters.lfo_quantize_steps = profile.lfo_quantize_steps;
    tabletfx::StereoFilter effect(kSampleRate, parameters);

    std::array<float, kSamplesPerCallback> source{};
    std::array<float, kSamplesPerCallback> block{};
    constexpr float pi = 3.14159265358979323846F;
    for (std::size_t frame = 0; frame < kFramesPerCallback; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float sample = 0.28F * std::sin(2.0F * pi * 110.0F * time) +
            0.16F * std::sin(2.0F * pi * 440.0F * time) +
            0.08F * std::sin(2.0F * pi * 2300.0F * time);
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -0.83F * sample;
    }

    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block = source;
        effect.process(block, kChannels);
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block = source;
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto end = Clock::now();
        durations.push_back(std::chrono::duration<double, std::nano>(end - start)
                                .count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    std::sort(durations.begin(), durations.end());
    const auto deadline_misses = static_cast<std::size_t>(std::count_if(
        durations.begin(), durations.end(), [](double nanoseconds) {
            return nanoseconds > kCallbackBudgetNanoseconds;
        }));
    std::cout << std::fixed << std::setprecision(4)
              << profile.name << " type=" << type_name(profile.type)
              << " allpass_stages="
              << (profile.type == tabletfx::StereoFilterType::AllpassCascade
                      ? static_cast<unsigned>(profile.allpass_stages) : 0U)
              << " lfo_enabled=" << (profile.lfo_enabled ? "on" : "off")
              << " lfo_shape=" << lfo_shape_name(profile.lfo_shape)
              << " lfo_rate_hz=" << profile.lfo_rate_hz
              << " lfo_quantize_steps="
              << static_cast<unsigned>(profile.lfo_quantize_steps)
              << " frequency_hz=" << profile.frequency_hz
              << " mod_frequency_hz=" << profile.mod_frequency_hz
              << " allpass_feedback=" << profile.allpass_feedback
              << " delay_ms=" << profile.delay_time_ms
              << " depth=" << profile.depth
              << " callbacks=" << kMeasuredCallbacks
              << " deadline_misses=" << deadline_misses
              << " frames=" << kFramesPerCallback
              << " channels=" << kChannels
              << " budget=" << kCallbackBudgetNanoseconds / 1000.0 << "us";
    print_percentile("p50", durations, 0.50);
    print_percentile("p95", durations, 0.95);
    print_percentile("p99", durations, 0.99);
    print_percentile("p99.9", durations, 0.999);
    print_percentile("max", durations, 1.0);
    std::cout << " instance_memory=" << effect.memory_bytes() << "B"
              << " mode_extra_memory=0B"
              << " checksum=" << checksum << '\n';
}

} // namespace

int main() {
    benchmark({"existing-filter-baseline", tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F});
    benchmark({"project-default", tabletfx::StereoFilterType::FeedForwardComb,
               5.0F, 0.5F});
    benchmark({"max-delay-max-depth", tabletfx::StereoFilterType::FeedForwardComb,
               40.0F, 1.0F});
    benchmark({"zero-delay-max-depth", tabletfx::StereoFilterType::FeedForwardComb,
               0.0F, 1.0F});
    benchmark({"allpass-cascade-one-stage",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U});
    benchmark({"allpass-cascade-twelve-stages",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 12U});
    benchmark({"allpass-cascade-one-stage-lfo",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, true, 1.0F, 250.0F, 5000.0F});
    benchmark({"allpass-cascade-twelve-stages-lfo",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 12U, true, 1.0F, 250.0F, 5000.0F});
    benchmark({"allpass-cascade-one-stage-lfo-quantize-2",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, true, 1.0F, 250.0F, 5000.0F, 0.0F, 2U});
    benchmark({"allpass-cascade-one-stage-lfo-quantize-8",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, true, 1.0F, 250.0F, 5000.0F, 0.0F, 8U});
    benchmark({"allpass-cascade-one-stage-lfo-quantize-16",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, true, 1.0F, 250.0F, 5000.0F, 0.0F, 16U});
    benchmark({"allpass-cascade-one-stage-lfo-quantize-32",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, true, 1.0F, 250.0F, 5000.0F, 0.0F, 32U});
    benchmark({"allpass-cascade-one-stage-feedback-0.00-control",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, false, 0.5F, 250.0F, 5000.0F});
    benchmark({"allpass-cascade-twelve-stages-feedback-0.00-control",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 12U, false, 0.5F, 250.0F, 5000.0F});
    benchmark({"allpass-cascade-one-stage-feedback-0.65",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 1U, false, 0.5F, 250.0F, 5000.0F, 0.65F});
    benchmark({"allpass-cascade-twelve-stages-feedback-0.65",
               tabletfx::StereoFilterType::AllpassCascade,
               5.0F, 0.5F, 12U, false, 0.5F, 250.0F, 5000.0F, 0.65F});
    benchmark({"lowpass-static-reference",
               tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F, 1U, false, 10.0F, 180.0F, 14000.0F});
    benchmark({"lowpass-lfo-sine",
               tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F, 1U, true, 10.0F, 180.0F, 14000.0F,
               0.0F, 0U, tabletfx::StereoFilterLfoShape::Sine});
    benchmark({"lowpass-lfo-random",
               tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F, 1U, true, 10.0F, 180.0F, 14000.0F,
               0.0F, 0U, tabletfx::StereoFilterLfoShape::Random});
    benchmark({"lowpass-lfo-random-quantize-8",
               tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F, 1U, true, 10.0F, 180.0F, 14000.0F,
               0.0F, 8U, tabletfx::StereoFilterLfoShape::Random});
    benchmark({"lowpass-lfo-random-quantize-32",
               tabletfx::StereoFilterType::Lowpass,
               5.0F, 0.5F, 1U, true, 10.0F, 180.0F, 14000.0F,
               0.0F, 32U, tabletfx::StereoFilterLfoShape::Random});
    return 0;
}
