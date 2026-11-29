#include "tabletfx/effects/studio_pan_delay.hpp"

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
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackNanoseconds =
    static_cast<double>(kFramesPerCallback) * 1.0e9 / kSampleRate;

const char* mode_name(tabletfx::StudioDelayPanMode mode) noexcept {
    switch (mode) {
    case tabletfx::StudioDelayPanMode::Sine: return "Sine";
    case tabletfx::StudioDelayPanMode::Triangle: return "Triangle";
    case tabletfx::StudioDelayPanMode::Envelope: return "Envelope";
    }
    return "Unknown";
}

const char* mod_mode_name(tabletfx::StudioDelayModMode mode) noexcept {
    switch (mode) {
    case tabletfx::StudioDelayModMode::Sine: return "Sine";
    case tabletfx::StudioDelayModMode::Triangle: return "Triangle";
    case tabletfx::StudioDelayModMode::Random: return "Random";
    case tabletfx::StudioDelayModMode::Triggered: return "Triggered";
    }
    return "Unknown";
}

double percentile(const std::vector<double>& sorted, double percentile_value) {
    const double scaled = percentile_value *
                          static_cast<double>(sorted.size() - 1U);
    const std::size_t index = static_cast<std::size_t>(std::ceil(scaled));
    return sorted[std::min(index, sorted.size() - 1U)];
}

void fill_input(std::array<float, kFramesPerCallback * kChannels>& audio,
                std::size_t callback_index) noexcept {
    const float offset = static_cast<float>(callback_index * kFramesPerCallback);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float phase = (offset + static_cast<float>(frame)) * 0.013F;
        audio[frame * 2U] = 0.45F * std::sin(phase);
        audio[frame * 2U + 1U] = 0.35F * std::sin(phase + 0.4F);
    }
}

void benchmark_mode(tabletfx::StudioDelayPanMode mode,
                    bool repeat_filters_enabled, bool tempo_sync) {
    tabletfx::StudioPanDelayParameters parameters;
    parameters.delay_time_ms = 350.0F;
    parameters.tempo_sync = tempo_sync;
    parameters.tempo_bpm = 120.0F;
    parameters.tap_division = tabletfx::StudioDelayTapDivision::Quarter;
    parameters.feedback = 0.35F;
    parameters.mix = 0.3F;
    parameters.pan_rate_hz = 1.7F;
    parameters.pan_depth = 1.0F;
    parameters.pan_mode = mode;
    parameters.low_cut_hz = repeat_filters_enabled ? 250.0F : 0.0F;
    parameters.high_cut_hz = repeat_filters_enabled ? 8000.0F : 0.0F;
    tabletfx::StudioPanDelay effect(kSampleRate, parameters);
    std::array<float, kFramesPerCallback * kChannels> audio{};
    std::vector<double> elapsed_nanoseconds;
    elapsed_nanoseconds.reserve(kMeasuredCallbacks);

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(audio, callback);
        effect.process(audio, kChannels);
    }
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_input(audio, callback + kWarmupCallbacks);
        const auto start = Clock::now();
        effect.process(audio, kChannels);
        const auto stop = Clock::now();
        elapsed_nanoseconds.push_back(
            std::chrono::duration<double, std::nano>(stop - start).count());
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    const std::size_t deadline_misses = static_cast<std::size_t>(std::count_if(
        elapsed_nanoseconds.begin(), elapsed_nanoseconds.end(),
        [](double nanoseconds) { return nanoseconds >= kCallbackNanoseconds; }));
    const auto as_callback_percent = [](double nanoseconds) {
        return 100.0 * nanoseconds / kCallbackNanoseconds;
    };
    std::cout << mode_name(mode)
              << (repeat_filters_enabled ? " with Low/High Cut" : " default")
              << (tempo_sync ? " tempo-sync" : " free-time")
              << ": object+fixed-delay-state="
              << effect.memory_bytes()
              << " B, fixed-latency=" << effect.fixed_latency_frames()
              << " frames, effective-delay=" << effect.effective_delay_ms()
              << " ms, feedback=" << effect.parameters().feedback
              << ", Mix=" << effect.parameters().mix
              << ", Low Cut=" << effect.parameters().low_cut_hz
              << " Hz, High Cut=" << effect.parameters().high_cut_hz << " Hz"
              << ", sync=";
    if (tempo_sync) {
        std::cout << effect.parameters().tempo_bpm
                  << " BPM Quarter division";
    } else {
        std::cout << "off (manual " << effect.parameters().delay_time_ms
                  << " ms retained)";
    }
    std::cout << "; deadline-misses=" << deadline_misses << "/"
              << kMeasuredCallbacks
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

void benchmark_modulation(tabletfx::StudioDelayModMode mode,
                         bool modulation_enabled, bool bypass,
                         bool spillover) {
    tabletfx::StudioPanDelayParameters parameters;
    parameters.delay_time_ms = 350.0F;
    parameters.feedback = 0.35F;
    parameters.mix = 0.3F;
    parameters.pan_rate_hz = 1.7F;
    parameters.pan_depth = 0.75F;
    parameters.pan_mode = tabletfx::StudioDelayPanMode::Sine;
    parameters.mod_rate_hz = 3.0F;
    parameters.mod_depth_ms = modulation_enabled ? 10.0F : 0.0F;
    parameters.mod_mode = mode;
    parameters.spillover = spillover;
    tabletfx::StudioPanDelay effect(kSampleRate, parameters);
    std::array<float, kFramesPerCallback * kChannels> audio{};
    std::vector<double> elapsed_nanoseconds;
    elapsed_nanoseconds.reserve(kMeasuredCallbacks);

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(audio, callback);
        effect.process(audio, kChannels);
    }
    if (bypass) effect.set_bypass(true);

    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        if (bypass) {
            audio.fill(0.0F);
        } else {
            fill_input(audio, callback + kWarmupCallbacks);
        }
        const auto start = Clock::now();
        effect.process(audio, kChannels);
        const auto stop = Clock::now();
        elapsed_nanoseconds.push_back(
            std::chrono::duration<double, std::nano>(stop - start).count());
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    const std::size_t deadline_misses = static_cast<std::size_t>(std::count_if(
        elapsed_nanoseconds.begin(), elapsed_nanoseconds.end(),
        [](double nanoseconds) { return nanoseconds >= kCallbackNanoseconds; }));
    const auto as_callback_percent = [](double nanoseconds) {
        return 100.0 * nanoseconds / kCallbackNanoseconds;
    };
    std::cout << "Mod " << mod_mode_name(mode)
              << (modulation_enabled ? " depth=10 ms/rate=3 Hz" : " depth=0")
              << (bypass ? (spillover ? " bypass-spillover-on" :
                                         " bypass-spillover-off")
                         : " active")
              << ": object+fixed-delay-state=" << effect.memory_bytes()
              << " B, fixed-latency=" << effect.fixed_latency_frames()
              << " frames, deadline-misses=" << deadline_misses << "/"
              << kMeasuredCallbacks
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
              << "Project-authored Studio Delay processor-call benchmark: host "
                 "timing is not device DSP or Fender sound parity; 48 kHz, stereo, "
              << kFramesPerCallback << " frames, "
              << (kCallbackNanoseconds / 1.0e6) << " ms deadline, "
              << kWarmupCallbacks << " warmup, " << kMeasuredCallbacks
              << " measured callbacks\n";
    for (const auto mode : {tabletfx::StudioDelayPanMode::Sine,
                            tabletfx::StudioDelayPanMode::Triangle,
                            tabletfx::StudioDelayPanMode::Envelope}) {
        benchmark_mode(mode, false, false);
        benchmark_mode(mode, true, false);
        benchmark_mode(mode, false, true);
        benchmark_mode(mode, true, true);
    }
    std::cout << "Modulation profiles compare the same active-delay path at a "
                 "project-authored 10 ms depth/3 Hz rate; bypass profiles drain "
                 "a primed tail and do not include incoming signal.\n";
    benchmark_modulation(tabletfx::StudioDelayModMode::Sine, false, false,
                         false);
    for (const auto mode : {tabletfx::StudioDelayModMode::Sine,
                            tabletfx::StudioDelayModMode::Triangle,
                            tabletfx::StudioDelayModMode::Random,
                            tabletfx::StudioDelayModMode::Triggered}) {
        benchmark_modulation(mode, true, false, false);
    }
    benchmark_modulation(tabletfx::StudioDelayModMode::Random, true, true,
                         false);
    benchmark_modulation(tabletfx::StudioDelayModMode::Random, true, true,
                         true);
}
