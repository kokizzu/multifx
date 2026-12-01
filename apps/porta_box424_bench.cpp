#include "tabletfx/effects/porta_box424.hpp"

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

using Clock = std::chrono::steady_clock;
constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kCallbacks = 20000U;
constexpr std::size_t kCallbacksPerBatch = 50U;
constexpr double kCallbackBudgetMs =
    1000.0 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);

struct Profile {
    std::string_view name;
    tabletfx::PortaBox424Parameters parameters;
};

double percentile(std::vector<double> values, double fraction) {
    std::sort(values.begin(), values.end());
    const std::size_t index = static_cast<std::size_t>(
        fraction * static_cast<double>(values.size() - 1U));
    return values[index];
}

void run_profile(const Profile& profile) {
    tabletfx::PortaBox424 effect(kSampleRate, profile.parameters);
    std::array<float, kFrames * kChannels> input{};
    std::array<float, kFrames * kChannels> block{};
    std::size_t callbacks_certified_under_budget = 0U;
    constexpr float two_pi = 6.2831853071795864769F;
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float sample = 0.25F * std::sin(
            two_pi * 220.0F * static_cast<float>(frame) / kSampleRate);
        input[frame * 2U] = sample;
        input[frame * 2U + 1U] = sample * 0.8F;
    }

    std::vector<double> elapsed_ms;
    elapsed_ms.reserve(kCallbacks / kCallbacksPerBatch);
    double checksum = 0.0;
    for (std::size_t batch = 0; batch < kCallbacks / kCallbacksPerBatch; ++batch) {
        double copy_checksum = 0.0;
        const auto copy_start = Clock::now();
        for (std::size_t callback = 0; callback < kCallbacksPerBatch; ++callback) {
            std::copy(input.begin(), input.end(), block.begin());
            copy_checksum += block[(callback * 17U) % block.size()];
        }
        const auto copy_end = Clock::now();

        const auto process_start = Clock::now();
        for (std::size_t callback = 0; callback < kCallbacksPerBatch; ++callback) {
            std::copy(input.begin(), input.end(), block.begin());
            effect.process(block, kChannels);
            checksum += block[(callback * 17U) % block.size()];
        }
        const auto process_end = Clock::now();

        const double copy_only_ms =
            std::chrono::duration<double, std::milli>(copy_end - copy_start).count();
        const double copy_and_process_ms =
            std::chrono::duration<double, std::milli>(process_end - process_start).count();
        const double net_callback_ms = std::max(
            0.0, (copy_and_process_ms - copy_only_ms) /
                     static_cast<double>(kCallbacksPerBatch));
        // This deliberately avoids per-callback timer overhead. If the complete
        // raw batch takes less time than one callback budget, every process call
        // in that batch is necessarily below budget. Otherwise the individual
        // callback deadline result is unknown from batched timing alone.
        if (copy_and_process_ms < kCallbackBudgetMs) {
            callbacks_certified_under_budget += kCallbacksPerBatch;
        }
        elapsed_ms.push_back(net_callback_ms);
        checksum += copy_checksum;
    }

    const auto cpu_percent = [](double milliseconds) {
        return milliseconds / kCallbackBudgetMs * 100.0;
    };
    const double p50 = percentile(elapsed_ms, 0.50);
    const double p95 = percentile(elapsed_ms, 0.95);
    const double p99 = percentile(elapsed_ms, 0.99);
    const double maximum = *std::max_element(elapsed_ms.begin(), elapsed_ms.end());
    // Nearest-rank p99.9 over 400 batch samples is the maximum sample.
    const double p99_9 = maximum;
    const bool all_callbacks_certified =
        callbacks_certified_under_budget == kCallbacks;
    const std::size_t unresolved_callbacks =
        kCallbacks - callbacks_certified_under_budget;

    std::cout << std::fixed << std::setprecision(5)
              << profile.name
              << " sample_rate_hz=" << kSampleRate
              << " channels=" << kChannels
              << " frames=" << kFrames
              << " callback_budget_ms=" << kCallbackBudgetMs
              << " callbacks=" << kCallbacks
              << " callbacks_per_timing_batch=" << kCallbacksPerBatch
              << " timing_batches=" << elapsed_ms.size()
              << " memory_bytes=" << effect.memory_bytes()
              << " explicit_delay_samples=0_by_design"
              << " process_allocation_measurement=not_in_benchmark"
              << " process_allocation_check_source=tests/test_porta_box424.cpp_global_new_guard"
              << " local_cpu_estimate_percent_of_callback_budget_p50=" << cpu_percent(p50)
              << " local_cpu_estimate_percent_of_callback_budget_p95=" << cpu_percent(p95)
              << " local_cpu_estimate_percent_of_callback_budget_p99=" << cpu_percent(p99)
              << " local_cpu_estimate_percent_of_callback_budget_p99_9=" << cpu_percent(p99_9)
              << " local_cpu_estimate_percent_of_callback_budget_max=" << cpu_percent(maximum)
              << " per_callback_deadline_misses="
              << (all_callbacks_certified ? "0" : "unknown")
              << " callbacks_certified_under_budget=" << callbacks_certified_under_budget
              << " callbacks_with_unresolved_individual_deadline=" << unresolved_callbacks
              << " deadline_method=raw_50_callback_batch_under_one_callback_budget"
              << " checksum=" << checksum << '\n';
}

} // namespace

int main() {
    const std::array profiles{
        Profile{"clean", {0.0F, 0.0F, 0.0F, 0.0F, 0.0F}},
        Profile{"default", {}},
        Profile{"high_gain_tone", {24.0F, 18.0F, 6.0F, -6.0F, 0.0F}},
        Profile{"maximum_bounds", {36.0F, 36.0F, 12.0F, 12.0F, 12.0F}},
    };
    std::cout << "PortaBox-inspired two-stage distortion local benchmark; each "
                 "timed batch restores a deterministic guitar input and subtracts "
                 "a matched copy-only batch. CPU estimates are percentages of the "
                 "48 kHz / 128-frame callback budget on this machine; they are "
                 "not device CPU predictions.\n";
    for (const auto& profile : profiles) {
        run_profile(profile);
    }
    return 0;
}
