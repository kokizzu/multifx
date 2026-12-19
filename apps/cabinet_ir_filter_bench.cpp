#include "tabletfx/effects/cabinet_ir.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 10000U;
constexpr double kDeadlineNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;

using Block = std::array<float, kFramesPerCallback * kChannels>;

struct Profile {
    const char* name;
    tabletfx::CabinetIrFilterParameters filters;
};

struct ImpulseShape {
    const char* name;
    std::vector<float> samples;
    std::uint16_t channels;
    std::uint32_t sample_rate;
    bool library_format;
};

struct Result {
    const char* shape;
    const char* profile;
    std::size_t state_bytes;
    std::array<double, 5> percentiles{};
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
};

ImpulseShape make_impulse_shape(const char* name, std::size_t frames,
                                std::uint16_t channels,
                                std::uint32_t sample_rate,
                                bool library_format) {
    std::vector<float> impulse(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) * 0.173F;
        const float decay = std::exp(-static_cast<float>(frame) /
                                     (0.12F * static_cast<float>(sample_rate)));
        const float mono = frame == 0U
            ? 0.72F
            : 0.018F * decay * std::sin(phase);
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            const float channel_gain = channel == 0U ? 1.0F : 0.87F;
            impulse[frame * channels + channel] = mono * channel_gain;
        }
    }
    return ImpulseShape{name, std::move(impulse), channels, sample_rate,
                        library_format};
}

void prepare_guitar(Block& block, std::size_t callback) {
    constexpr double two_pi = 2.0 * std::numbers::pi;
    const double start = static_cast<double>(callback * kFramesPerCallback);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double time = (start + static_cast<double>(frame)) / kSampleRate;
        const float left = static_cast<float>(
            0.18 * std::sin(two_pi * 110.0 * time) +
            0.09 * std::sin(two_pi * 659.0 * time) +
            0.04 * std::sin(two_pi * 2637.0 * time));
        block[frame * 2U] = left;
        block[frame * 2U + 1U] = left * 0.87F;
    }
}

double percentile(const std::vector<double>& sorted, double fraction) {
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

double callback_percent(double nanoseconds) {
    return 100.0 * nanoseconds / kDeadlineNs;
}

Result run_profile(const Profile& profile, const ImpulseShape& shape) {
    tabletfx::CabinetIr effect(kSampleRate, kChannels);
    const bool loaded = shape.library_format
        ? effect.load_library_impulse_response(shape.samples, shape.channels,
                                              shape.sample_rate)
        : effect.load_impulse_response(
              shape.samples, shape.channels, shape.sample_rate,
              tabletfx::CabinetIr::kRequiredIrBitsPerSample);
    if (!loaded) {
        std::cerr << "failed to prepare the benchmark cabinet IR\n";
        std::exit(2);
    }
    effect.configure_filters(profile.filters);

    Block block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_guitar(block, callback);
        effect.process(block, kChannels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare_guitar(block, callback + kWarmupCallbacks);
        const auto begin = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        timings.push_back(
            std::chrono::duration<double, std::nano>(end - begin).count());
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    std::sort(timings.begin(), timings.end());
    Result result{shape.name, profile.name, effect.memory_bytes()};
    result.percentiles = {
        callback_percent(percentile(timings, 0.50)),
        callback_percent(percentile(timings, 0.95)),
        callback_percent(percentile(timings, 0.99)),
        callback_percent(percentile(timings, 0.999)),
        callback_percent(timings.back()),
    };
    result.deadline_misses = static_cast<std::size_t>(std::count_if(
        timings.begin(), timings.end(), [](double duration) {
            return duration > kDeadlineNs;
        }));
    result.checksum = checksum;
    return result;
}

} // namespace

int main() {
    const std::array<ImpulseShape, 2U> shapes{{
        make_impulse_shape("xr1-mono-2048", 2048U, 1U, 48000U, false),
        make_impulse_shape("library-stereo-2s", 192000U, 2U, 96000U, true),
    }};
    const std::array<Profile, 4U> profiles{{
        {"filters-off", {}},
        {"hpf-only", {true, 80.0F, false, 12000.0F}},
        {"lpf-only", {false, 80.0F, true, 12000.0F}},
        {"hpf-plus-lpf", {true, 80.0F, true, 12000.0F}},
    }};

    std::array<Result, shapes.size() * profiles.size()> results{};
    std::size_t result_index = 0U;
    for (const ImpulseShape& shape : shapes) {
        for (const Profile& profile : profiles) {
            results[result_index++] = run_profile(profile, shape);
        }
    }

    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Cabinet IR filter benchmark; 48 kHz stereo, "
              << kFramesPerCallback << " frames/callback; "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. Callback deadline is 2.6667 ms; CPU is "
              << "processor-call time as a percentage of that budget. This "
              << "desktop benchmark is not XR1 DSP or target-device timing.\n"
              << "Profiles cover the legacy mono 2,048-frame shape and a "
              << "two-second stereo library IR resampled from 96 kHz. State "
              << "includes the convolution kernel/history. The shared "
              << "nonuniform convolver adds zero algorithmic latency; HPF/LPF "
              << "filters add 48 bytes of fixed object state and no dynamic "
              << "storage.\n";

    for (const Result& result : results) {
        std::cout << result.shape << '/' << result.profile
                  << " total_state_bytes=" << result.state_bytes
                  << " added_filter_state_bytes=48"
                  << " algorithmic_latency_frames="
                  << tabletfx::CabinetIr::kLatencyFrames
                  << " p50=" << result.percentiles[0] << "% p95="
                  << result.percentiles[1] << "% p99="
                  << result.percentiles[2] << "% p99.9="
                  << result.percentiles[3] << "% max="
                  << result.percentiles[4] << "% deadline_misses="
                  << result.deadline_misses << '/' << kMeasuredCallbacks
                  << " checksum=" << result.checksum << '\n';
    }
    return 0;
}
