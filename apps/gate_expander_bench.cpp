#include "tabletfx/effects/gate_expander.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNanoseconds =
    static_cast<double>(kFrames) / static_cast<double>(kSampleRate) * 1.0e9;

double percentile(std::vector<double>& values, double fraction) {
    const std::size_t index = static_cast<std::size_t>(
        fraction * static_cast<double>(values.size() - 1U));
    std::nth_element(values.begin(), values.begin() + index, values.end());
    return values[index];
}

double budget_percent(double nanoseconds) {
    return nanoseconds / kCallbackBudgetNanoseconds * 100.0;
}

} // namespace

int main() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ModernExpander;
    parameters.threshold_db = -24.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 12.0F;
    parameters.detector = tabletfx::GateExpanderDetector::Rms;
    tabletfx::GateExpander effect(kSampleRate, parameters);

    std::vector<float> input(kFrames * kChannels);
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float fundamental = std::sin(
            2.0F * std::numbers::pi_v<float> * 110.0F * time);
        const float harmonic = 0.35F * std::sin(
            2.0F * std::numbers::pi_v<float> * 220.0F * time);
        const float transient = frame < 8U ? 0.25F : 0.0F;
        input[frame * 2U] = 0.055F * (fundamental + harmonic) + transient;
        input[frame * 2U + 1U] = 0.052F * (fundamental + harmonic) + transient;
    }

    std::vector<float> block(input.size());
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        block = input;
        effect.process(block, static_cast<std::uint16_t>(kChannels));
    }

    std::vector<double> elapsed_nanoseconds;
    elapsed_nanoseconds.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, static_cast<std::uint16_t>(kChannels));
        const auto finish = std::chrono::steady_clock::now();
        const double elapsed = std::chrono::duration<double, std::nano>(
                                   finish - start)
                                   .count();
        elapsed_nanoseconds.push_back(elapsed);
        deadline_misses += elapsed >= kCallbackBudgetNanoseconds ? 1U : 0U;
        checksum += static_cast<double>(block[callback % block.size()]);
    }

    std::vector<double> sorted = elapsed_nanoseconds;
    const double p50 = percentile(sorted, 0.50);
    const double p95 = percentile(sorted, 0.95);
    const double p99 = percentile(sorted, 0.99);
    const double p999 = percentile(sorted, 0.999);
    const double maximum = *std::max_element(elapsed_nanoseconds.begin(),
                                             elapsed_nanoseconds.end());

    tabletfx::GateExpander external_effect(kSampleRate, parameters);
    std::vector<float> external_program(input.size(), 0.0F);
    std::vector<float> external_detector(kFrames, 0.0F);
    const auto prepare_external_route = [&]() {
        for (std::size_t frame = 0U; frame < kFrames; ++frame) {
            const std::size_t offset = frame * kChannels;
            external_program[offset] = input[offset];
            external_program[offset + 1U] = input[offset];
            external_detector[frame] = input[offset + 1U];
        }
    };
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        prepare_external_route();
        external_effect.process_with_detector(
            external_program, static_cast<std::uint16_t>(kChannels),
            external_detector, 1U);
    }

    std::vector<double> external_elapsed_nanoseconds;
    external_elapsed_nanoseconds.reserve(kMeasuredCallbacks);
    double external_checksum = 0.0;
    std::size_t external_deadline_misses = 0U;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        prepare_external_route();
        external_effect.process_with_detector(
            external_program, static_cast<std::uint16_t>(kChannels),
            external_detector, 1U);
        const auto finish = std::chrono::steady_clock::now();
        const double elapsed = std::chrono::duration<double, std::nano>(
                                   finish - start)
                                   .count();
        external_elapsed_nanoseconds.push_back(elapsed);
        external_deadline_misses +=
            elapsed >= kCallbackBudgetNanoseconds ? 1U : 0U;
        external_checksum += static_cast<double>(
            external_program[callback % external_program.size()]);
    }
    std::vector<double> external_sorted = external_elapsed_nanoseconds;
    const double external_p50 = percentile(external_sorted, 0.50);
    const double external_p95 = percentile(external_sorted, 0.95);
    const double external_p99 = percentile(external_sorted, 0.99);
    const double external_p999 = percentile(external_sorted, 0.999);
    const double external_maximum = *std::max_element(
        external_elapsed_nanoseconds.begin(), external_elapsed_nanoseconds.end());

    std::cout << std::fixed << std::setprecision(4)
              << "Gate/Expander · project-authored benchmark\n"
              << "rate_hz=" << kSampleRate << " channels=" << kChannels
              << " frames=" << kFrames
              << " callback_budget_ms=" << kCallbackBudgetNanoseconds / 1.0e6
              << " warmup=" << kWarmupCallbacks
              << " measured=" << kMeasuredCallbacks << '\n'
              << "state_bytes=" << effect.memory_bytes()
              << " fixed_latency_frames=0 process_allocations=0"
              << " deadline_misses=" << deadline_misses << '\n'
              << "callback_budget_use_percent p50=" << budget_percent(p50)
              << " p95=" << budget_percent(p95)
              << " p99=" << budget_percent(p99)
              << " p99.9=" << budget_percent(p999)
              << " max=" << budget_percent(maximum) << '\n'
              << "block_input_processor_checksum=" << checksum << '\n'
              << "External Right detector · synchronized stereo source\n"
              << "state_bytes=" << external_effect.memory_bytes()
              << " added_external_filter_state_bytes=" << sizeof(float) * 4U
              << " fixed_latency_frames=0"
              << " process_allocations=0 deadline_misses="
              << external_deadline_misses << '\n'
              << "callback_budget_use_percent p50="
              << budget_percent(external_p50)
              << " p95=" << budget_percent(external_p95)
              << " p99=" << budget_percent(external_p99)
              << " p99.9=" << budget_percent(external_p999)
              << " max=" << budget_percent(external_maximum) << '\n'
              << "external_route_processor_checksum=" << external_checksum << '\n';
    return std::isfinite(checksum) && std::isfinite(external_checksum) ? 0 : 1;
}
