#include "tabletfx/effects/poly_sustain.hpp"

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

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kCallbackFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kSteadyCallbacks = 12000U;
constexpr std::size_t kTransitionSamples = 200U;
constexpr std::size_t kReleaseCallbacks = 4000U;
constexpr double kDeadlineMs =
    1000.0 * static_cast<double>(kCallbackFrames) / kSampleRate;

using Block = std::array<float, kCallbackFrames * kChannels>;

double percentile(const std::vector<double>& values, const double p) {
    const auto index = static_cast<std::size_t>(
        std::ceil(p * static_cast<double>(values.size() - 1U)));
    return values[std::min(index, values.size() - 1U)];
}

void fill_chord(std::span<float> samples, const std::size_t first_frame) {
    const std::size_t frames = samples.size() / kChannels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float time = static_cast<float>(first_frame + frame) / kSampleRate;
        const float value = 0.18F * std::sin(2.0F * 3.14159265358979323846F * 110.0F * time) +
                            0.12F * std::sin(2.0F * 3.14159265358979323846F * 164.81F * time) +
                            0.08F * std::sin(2.0F * 3.14159265358979323846F * 220.0F * time);
        samples[frame * kChannels] = value;
        samples[frame * kChannels + 1U] = value;
    }
}

Block chord_block(const std::size_t first_frame) {
    Block block{};
    fill_chord(block, first_frame);
    return block;
}

void prime_history(tabletfx::effects::PolySustain& effect) {
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        auto input = chord_block(callback * kCallbackFrames);
        effect.process_bypassed(input, kChannels);
    }
}

void prepare_held_effect(tabletfx::effects::PolySustain& effect) {
    prime_history(effect);
    auto capture = chord_block(40U * kCallbackFrames);
    effect.process(capture, kChannels);
}

void settle_attack(tabletfx::effects::PolySustain& effect,
                   const tabletfx::effects::PolySustainParameters& parameters) {
    const double attack_frames = std::ceil(
        static_cast<double>(parameters.attack_ms) * kSampleRate / 1000.0);
    const auto callbacks = static_cast<std::size_t>(std::ceil(
        attack_frames / static_cast<double>(kCallbackFrames)));
    Block silence{};
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        effect.process(silence, kChannels);
    }
}

void report(const std::string_view profile,
            const std::string_view event,
            tabletfx::effects::PolySustain& effect,
            const std::vector<double>& timings) {
    const auto sorted = timings;
    const auto values = [&]() {
        auto ordered = sorted;
        std::sort(ordered.begin(), ordered.end());
        return ordered;
    }();
    const std::size_t deadline_misses = static_cast<std::size_t>(std::count_if(
        values.begin(), values.end(), [](const double percent) {
            return percent > 100.0;
        }));
    std::cout << profile << '_' << event
              << " sample_rate=" << static_cast<unsigned>(kSampleRate)
              << " channels=" << kChannels
              << " callback_frames=" << kCallbackFrames
              << " timing=individual_callback"
              << " deadline_ms=" << kDeadlineMs
              << " callbacks=" << timings.size()
              << " memory_bytes=" << effect.memory_bytes()
              << " p50=" << percentile(values, 0.50)
              << "% p95=" << percentile(values, 0.95)
              << "% p99=" << percentile(values, 0.99)
              << "% p99.9=" << percentile(values, 0.999)
              << "% max=" << values.back()
              << "% deadline_misses=" << deadline_misses << '\n';
}

void report_wet_impulse_response() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 1U);
    std::vector<float> impulse(1024U, 0.0F);
    impulse[0] = 1.0F;
    shifter.process(impulse, 1U);
    const auto first = std::find_if(
        impulse.begin(), impulse.end(), [](const float sample) {
            return std::abs(sample) > 1.0e-7F;
        });
    const auto peak = std::max_element(
        impulse.begin(), impulse.end(), [](const float left,
                                            const float right) {
            return std::abs(left) < std::abs(right);
        });
    const auto reported_frames = static_cast<std::size_t>(std::lround(
        shifter.algorithmic_latency_ms() * kSampleRate / 1000.0F));
    std::cout << "latency dry_active_vs_bypass=0_frames (native regression);"
              << " wet_shifter_reported=" << reported_frames
              << "_frames/" << shifter.algorithmic_latency_ms() << "_ms"
              << " impulse_first_nonzero="
              << std::distance(impulse.begin(), first)
              << "_frames impulse_peak="
              << std::distance(impulse.begin(), peak)
              << "_frames peak_value=" << *peak
              << " (unshifted mono impulse; onset/peak are not a single fixed wet delay)\n";
}

std::vector<double> measure_transition(
    const tabletfx::effects::PolySustainParameters& parameters,
    const bool release_transition) {
    std::vector<double> timings;
    timings.reserve(kTransitionSamples);
    for (std::size_t sample = 0U; sample < kTransitionSamples; ++sample) {
        tabletfx::effects::PolySustain effect(kSampleRate, kChannels, parameters);
        prime_history(effect);
        if (release_transition) {
            auto capture = chord_block(40U * kCallbackFrames);
            effect.process(capture, kChannels);
            settle_attack(effect, parameters);
        }
        Block block{};
        const auto start = std::chrono::steady_clock::now();
        if (release_transition) effect.process_bypassed(block, kChannels);
        else effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(end - start).count();
        timings.push_back(elapsed_ms / kDeadlineMs * 100.0);
    }
    return timings;
}

void run_profile(const std::string_view name,
                 const tabletfx::effects::PolySustainParameters& parameters) {
    tabletfx::effects::PolySustain capture(kSampleRate, kChannels, parameters);
    auto capture_timings = measure_transition(parameters, false);
    report(name, "capture_start", capture, capture_timings);

    tabletfx::effects::PolySustain active(kSampleRate, kChannels, parameters);
    prepare_held_effect(active);
    Block silence{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        active.process(silence, kChannels);
    }
    std::vector<double> active_timings;
    active_timings.reserve(kSteadyCallbacks);
    for (std::size_t callback = 0U; callback < kSteadyCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        active.process(silence, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(end - start).count();
        active_timings.push_back(elapsed_ms / kDeadlineMs * 100.0);
    }
    report(name, "silent_hold", active, active_timings);

    auto release_transition_timings = measure_transition(parameters, true);
    tabletfx::effects::PolySustain release_transition(
        kSampleRate, kChannels, parameters);
    prepare_held_effect(release_transition);
    report(name, "release_transition", release_transition,
           release_transition_timings);

    tabletfx::effects::PolySustain release(kSampleRate, kChannels, parameters);
    prepare_held_effect(release);
    settle_attack(release, parameters);
    std::vector<double> release_timings;
    release_timings.reserve(kReleaseCallbacks);
    for (std::size_t callback = 0U; callback < kReleaseCallbacks; ++callback) {
        auto block = Block{};
        const auto start = std::chrono::steady_clock::now();
        release.process_bypassed(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ms =
            std::chrono::duration<double, std::milli>(end - start).count();
        release_timings.push_back(elapsed_ms / kDeadlineMs * 100.0);
    }
    report(name, "release_tail", release, release_timings);
}

}  // namespace

int main() {
    std::cout << std::fixed << std::setprecision(5);
    tabletfx::effects::PolySustainParameters defaults{};
    tabletfx::effects::PolySustainParameters maximum{};
    maximum.interval_semitones = 12.0F;
    maximum.attack_ms = 2000.0F;
    maximum.decay_ms = 10000.0F;
    maximum.fx_level = 1.0F;
    maximum.level_db = 12.0F;

    std::cout << "project_default attack_ms=" << defaults.attack_ms
              << " decay_ms=" << defaults.decay_ms
              << " interval_semitones=" << defaults.interval_semitones
              << " fx_level=" << defaults.fx_level
              << " level_db=" << defaults.level_db << '\n';
    std::cout << "project_maximum_bounds attack_ms=" << maximum.attack_ms
              << " decay_ms=" << maximum.decay_ms
              << " interval_semitones=" << maximum.interval_semitones
              << " fx_level=" << maximum.fx_level
              << " level_db=" << maximum.level_db << '\n';
    report_wet_impulse_response();
    run_profile("default", defaults);
    run_profile("maximum", maximum);
}
