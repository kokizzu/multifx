#include "tabletfx/effects/greer_lightspeed.hpp"
#include "greer_lightspeed_goose.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <vector>

extern "C" void tfx_greer_lightspeed_goose_init(int argc, char** argv);
extern "C" void tfx_greer_lightspeed_goose_exit();

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr std::size_t kBenchmarkRounds = 5U;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);
constexpr float kPi = 3.14159265358979323846F;

struct ProfileStats {
    double p50_pct = 0.0;
    double p95_pct = 0.0;
    double p99_pct = 0.0;
    double p99_9_pct = 0.0;
    double max_pct = 0.0;
    double output_energy = 0.0;
    std::size_t deadline_misses = 0U;
    std::size_t state_bytes = 0U;
};

struct GooseInstanceState {
    std::array<float, 4U> controls{};
    std::array<float, 4U> target{};
    std::array<float, 2U> lowpass{};
    float smoothing_alpha = 1.0F;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

std::array<float, 4U> controls_for(
    const tabletfx::GreerLightspeedParameters& parameters) {
    return {
        1.0F + 11.0F * parameters.drive,
        std::pow(10.0F, ((parameters.freq - 0.5F) * 12.0F) / 20.0F),
        std::pow(10.0F, parameters.loudness_db / 20.0F),
        1.0F - std::exp(-2.0F * kPi * 1000.0F / kSampleRate),
    };
}

float smoothing_alpha(float smoothing_ms) {
    const double samples = static_cast<double>(kSampleRate) *
                           static_cast<double>(smoothing_ms) / 1000.0;
    return samples <= 0.0
               ? 1.0F
               : static_cast<float>(1.0 - std::exp(-1.0 / samples));
}

std::array<float, kFrames * kChannels> make_input() {
    std::array<float, kFrames * kChannels> result{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float sample = 0.6F * std::sin(
            2.0F * kPi * 110.0F * static_cast<float>(frame) / kSampleRate);
        result[frame * kChannels] = sample;
        result[frame * kChannels + 1U] = -sample * 0.83F;
    }
    return result;
}

template <typename Process>
ProfileStats measure(std::size_t round, std::string_view name,
                     std::size_t state_bytes,
                     Process&& process) {
    const auto input = make_input();
    std::array<float, kFrames * kChannels> block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = input;
        process(block);
    }

    std::vector<double> elapsed_ns;
    elapsed_ns.reserve(kMeasuredCallbacks);
    std::size_t misses = 0U;
    double energy = 0.0;
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = Clock::now();
        process(block);
        const double elapsed = std::chrono::duration<double, std::nano>(
                                   Clock::now() - start)
                                   .count();
        elapsed_ns.push_back(elapsed);
        if (elapsed > kCallbackBudgetNs) ++misses;
        for (const float sample : block) {
            energy += static_cast<double>(sample) * static_cast<double>(sample);
        }
    }
    std::sort(elapsed_ns.begin(), elapsed_ns.end());
    ProfileStats result;
    result.p50_pct = percentile(elapsed_ns, 0.50) / kCallbackBudgetNs * 100.0;
    result.p95_pct = percentile(elapsed_ns, 0.95) / kCallbackBudgetNs * 100.0;
    result.p99_pct = percentile(elapsed_ns, 0.99) / kCallbackBudgetNs * 100.0;
    result.p99_9_pct = percentile(elapsed_ns, 0.999) /
                       kCallbackBudgetNs * 100.0;
    result.max_pct = elapsed_ns.back() / kCallbackBudgetNs * 100.0;
    result.output_energy = energy;
    result.deadline_misses = misses;
    result.state_bytes = state_bytes;
    std::cout << "  round=" << round << ' ' << name
              << " state_bytes=" << result.state_bytes
              << " p50/p95/p99/p99.9/max_pct=" << result.p50_pct << '/'
              << result.p95_pct << '/' << result.p99_pct << '/'
              << result.p99_9_pct << '/' << result.max_pct
              << " misses=" << result.deadline_misses << '/'
              << kMeasuredCallbacks
              << " output_energy=" << result.output_energy << '\n';
    return result;
}

ProfileStats run_cpp(
    std::size_t round,
    const tabletfx::GreerLightspeedParameters& parameters) {
    tabletfx::GreerLightspeed effect(kSampleRate, parameters);
    return measure(round, "C++ production path", effect.memory_bytes(),
                   [&effect](std::array<float, kFrames * kChannels>& block) {
                       effect.process(block, static_cast<std::uint16_t>(kChannels));
                   });
}

ProfileStats run_goose(
    std::size_t round,
    const tabletfx::GreerLightspeedParameters& parameters) {
    GooseInstanceState state;
    state.controls = controls_for(parameters);
    state.target = controls_for(parameters);
    state.smoothing_alpha = smoothing_alpha(parameters.smoothing_ms);
    return measure(round, "Goose C kernel", sizeof(state),
                   [&state](
                       std::array<float, kFrames * kChannels>& block) {
                       const gs_i32 status = tfx_lightspeed_process(
                           sl_f32{block.data(), static_cast<std::int64_t>(block.size())},
                           static_cast<gs_i32>(kChannels), state.target[0U],
                           state.target[3U], state.target[1U], state.target[2U],
                           state.smoothing_alpha,
                           sl_f32{state.controls.data(),
                                  static_cast<std::int64_t>(state.controls.size())},
                           sl_f32{state.lowpass.data(),
                                  static_cast<std::int64_t>(state.lowpass.size())});
                       if (status != 0) std::abort();
                   });
}

bool equivalent(const ProfileStats& cpp, const ProfileStats& goose) {
    const double tolerance = std::max(1.0e-6, cpp.output_energy * 1.0e-6);
    return std::abs(cpp.output_energy - goose.output_energy) <= tolerance;
}

double median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    return values[values.size() / 2U];
}

void add_stats(std::array<std::vector<double>, 5U>& values,
               const ProfileStats& stats) {
    values[0U].push_back(stats.p50_pct);
    values[1U].push_back(stats.p95_pct);
    values[2U].push_back(stats.p99_pct);
    values[3U].push_back(stats.p99_9_pct);
    values[4U].push_back(stats.max_pct);
}

void print_medians(std::string_view label,
                   const std::array<std::vector<double>, 5U>& values) {
    std::cout << "  five-round median " << label
              << " p50/p95/p99/p99.9/max_pct="
              << median(values[0U]) << '/' << median(values[1U]) << '/'
              << median(values[2U]) << '/' << median(values[3U]) << '/'
              << median(values[4U]) << '\n';
}

} // namespace

int main() {
    tfx_greer_lightspeed_goose_init(0, nullptr);
    std::cout << "Project-authored Lightspeed control-role kernel comparison; "
                 "48 kHz stereo, 128-frame callbacks, budget_ns="
              << kCallbackBudgetNs << ", warmup=" << kWarmupCallbacks
              << ", measured=" << kMeasuredCallbacks
              << ", memory counts per-instance processing state; shared Goose runtime memory is excluded\n";

    tabletfx::GreerLightspeedParameters defaults;
    std::cout << "Profile: default\n";
    std::array<std::vector<double>, 5U> cpp_default_percentiles;
    std::array<std::vector<double>, 5U> goose_default_percentiles;
    bool default_outputs_match = true;
    for (std::size_t round = 0U; round < kBenchmarkRounds; ++round) {
        ProfileStats cpp;
        ProfileStats goose;
        if (round % 2U == 0U) {
            cpp = run_cpp(round + 1U, defaults);
            goose = run_goose(round + 1U, defaults);
        } else {
            goose = run_goose(round + 1U, defaults);
            cpp = run_cpp(round + 1U, defaults);
        }
        add_stats(cpp_default_percentiles, cpp);
        add_stats(goose_default_percentiles, goose);
        default_outputs_match = default_outputs_match && equivalent(cpp, goose);
    }
    print_medians("C++", cpp_default_percentiles);
    print_medians("Goose", goose_default_percentiles);

    tabletfx::GreerLightspeedParameters high_drive = defaults;
    high_drive.drive = 1.0F;
    high_drive.freq = 1.0F;
    high_drive.loudness_db = -2.0F;
    std::cout << "Profile: high Drive / bright Freq / -2 dB Loudness\n";
    std::array<std::vector<double>, 5U> cpp_high_percentiles;
    std::array<std::vector<double>, 5U> goose_high_percentiles;
    bool high_outputs_match = true;
    for (std::size_t round = 0U; round < kBenchmarkRounds; ++round) {
        ProfileStats cpp;
        ProfileStats goose;
        if (round % 2U == 0U) {
            cpp = run_cpp(round + 1U, high_drive);
            goose = run_goose(round + 1U, high_drive);
        } else {
            goose = run_goose(round + 1U, high_drive);
            cpp = run_cpp(round + 1U, high_drive);
        }
        add_stats(cpp_high_percentiles, cpp);
        add_stats(goose_high_percentiles, goose);
        high_outputs_match = high_outputs_match && equivalent(cpp, goose);
    }
    print_medians("C++", cpp_high_percentiles);
    print_medians("Goose", goose_high_percentiles);

    const bool pass = default_outputs_match && high_outputs_match;
    std::cout << "Output comparison: "
              << (pass ? "PASS" : "FAIL")
              << "; review p95/p99 plus recorded scheduling misses before "
                 "choosing the production language.\n";
    tfx_greer_lightspeed_goose_exit();
    return pass ? 0 : 1;
}
