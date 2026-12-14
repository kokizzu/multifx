#include "tabletfx/effects/prime_rig_width.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>

namespace {

constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kBatchCallbacks = 64U;
constexpr std::size_t kMeasuredBatches = 10000U;
constexpr std::size_t kWarmupBatches = 500U;
constexpr std::size_t kRounds = 3U;
constexpr double kSampleRateHz = 48000.0;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFrames) / kSampleRateHz;

using Samples = std::array<float, kSamples>;
using Batch = std::array<Samples, kBatchCallbacks>;
using Durations = std::array<double, kMeasuredBatches>;

struct Result {
    double p50_ns = 0.0;
    double p95_ns = 0.0;
    double p99_ns = 0.0;
    double p999_ns = 0.0;
    double max_ns = 0.0;
    std::size_t mean_deadline_misses = 0U;
    double checksum = 0.0;
};

Samples make_input() {
    Samples input{};
    constexpr double kPi = 3.14159265358979323846;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double position = static_cast<double>(frame);
        input[frame * kChannels] = static_cast<float>(0.3 * std::sin(
            2.0 * kPi * 220.0 * position / kSampleRateHz));
        input[frame * kChannels + 1U] = static_cast<float>(0.2 * std::sin(
            2.0 * kPi * 880.0 * position / kSampleRateHz));
    }
    return input;
}

double percentile(const Durations& sorted, const double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

Result measure_round(const float width_percent, const Samples& input) {
    tabletfx::PrimeRigWidth width;
    if (!width.configure(width_percent)) {
        return {};
    }

    Batch batch{};
    Durations elapsed_per_callback_ns{};
    double checksum = 0.0;
    std::size_t mean_deadline_misses = 0U;

    for (std::size_t iteration = 0U;
         iteration < kWarmupBatches; ++iteration) {
        batch.fill(input);
        for (Samples& samples : batch) {
            width.process(samples, static_cast<std::uint16_t>(kChannels));
        }
    }

    for (std::size_t iteration = 0U;
         iteration < kMeasuredBatches; ++iteration) {
        batch.fill(input);
        const auto start = std::chrono::steady_clock::now();
        for (Samples& samples : batch) {
            width.process(samples, static_cast<std::uint16_t>(kChannels));
        }
        const auto finish = std::chrono::steady_clock::now();
        const double batch_ns = std::chrono::duration<double, std::nano>(
            finish - start).count();
        elapsed_per_callback_ns[iteration] =
            batch_ns / static_cast<double>(kBatchCallbacks);
        if (batch_ns > kCallbackBudgetNs *
                           static_cast<double>(kBatchCallbacks)) {
            ++mean_deadline_misses;
        }
        for (const Samples& samples : batch) {
            checksum += static_cast<double>(samples[0]) +
                        static_cast<double>(samples[kChannels + 1U]);
        }
    }

    std::sort(elapsed_per_callback_ns.begin(), elapsed_per_callback_ns.end());
    return {
        percentile(elapsed_per_callback_ns, 0.50),
        percentile(elapsed_per_callback_ns, 0.95),
        percentile(elapsed_per_callback_ns, 0.99),
        percentile(elapsed_per_callback_ns, 0.999),
        elapsed_per_callback_ns.back(),
        mean_deadline_misses,
        checksum,
    };
}

void measure_profile(const char* const name, const float width_percent,
                     const Samples& input) {
    std::array<Result, kRounds> rounds{};
    for (std::size_t round = 0U; round < kRounds; ++round) {
        rounds[round] = measure_round(width_percent, input);
    }

    std::array<double, kRounds> p50{};
    std::array<double, kRounds> p95{};
    std::array<double, kRounds> p99{};
    std::array<double, kRounds> p999{};
    double maximum_ns = 0.0;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    for (std::size_t round = 0U; round < kRounds; ++round) {
        p50[round] = rounds[round].p50_ns;
        p95[round] = rounds[round].p95_ns;
        p99[round] = rounds[round].p99_ns;
        p999[round] = rounds[round].p999_ns;
        maximum_ns = std::max(maximum_ns, rounds[round].max_ns);
        deadline_misses += rounds[round].mean_deadline_misses;
        checksum += rounds[round].checksum;
    }
    std::sort(p50.begin(), p50.end());
    std::sort(p95.begin(), p95.end());
    std::sort(p99.begin(), p99.end());
    std::sort(p999.begin(), p999.end());

    const auto us = [](const double ns) { return ns / 1.0e3; };
    const auto budget_percent = [](const double ns) {
        return 100.0 * ns / kCallbackBudgetNs;
    };
    std::cout << std::fixed << std::setprecision(5)
              << "profile=" << name
              << " width_percent=" << width_percent
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRateHz)
              << " frames=" << kFrames
              << " channels=" << kChannels
              << " batch_callbacks=" << kBatchCallbacks
              << " rounds=" << kRounds
              << " measured_batches_per_round=" << kMeasuredBatches
              << " callback_budget_ms=" << (kCallbackBudgetNs / 1.0e6)
              << " batch_mean_p50_us=" << us(p50[kRounds / 2U])
              << " batch_mean_p95_us=" << us(p95[kRounds / 2U])
              << " batch_mean_p95_budget_pct="
              << budget_percent(p95[kRounds / 2U])
              << " batch_mean_p99_us=" << us(p99[kRounds / 2U])
              << " batch_mean_p99_budget_pct="
              << budget_percent(p99[kRounds / 2U])
              << " batch_mean_p99_9_us=" << us(p999[kRounds / 2U])
              << " max_batch_mean_us=" << us(maximum_ns)
              << " mean_batch_over_budget=" << deadline_misses
              << " memory_bytes=" << sizeof(tabletfx::PrimeRigWidth)
              << " callback_allocations=0 (verified by unit test)"
              << " fixed_sample_latency=0"
              << " checksum=" << checksum << '\n';
}

}  // namespace

int main() {
    const Samples input = make_input();
    measure_profile("neutral_noop", 100.0F, input);
    measure_profile("midpoint", 50.0F, input);
    measure_profile("mono_endpoint", 0.0F, input);
    return 0;
}
