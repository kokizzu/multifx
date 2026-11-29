#include "tabletfx/effects/prime_global_eq.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>

namespace {

using tabletfx::effects::PrimeGlobalEq;
using tabletfx::effects::PrimeGlobalEqConfig;

constexpr float kSampleRateHz = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kChannels = 2U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 1000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetNs =
    1'000'000'000.0 * static_cast<double>(kFrames) / kSampleRateHz;

using Samples = std::array<float, kSamples>;
using Durations = std::array<double, kMeasuredCallbacks>;

Samples make_input() {
    Samples input{};
    constexpr double kPi = 3.14159265358979323846;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double position = static_cast<double>(frame);
        input[frame * kChannels] = static_cast<float>(0.25 * std::sin(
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

void measure_profile(const char* const name, PrimeGlobalEqConfig config) {
    PrimeGlobalEq eq(kSampleRateHz, config);
    const Samples input = make_input();
    Samples work{};

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        work = input;
        eq.process_xlr(work, static_cast<std::uint16_t>(kChannels));
    }

    Durations elapsed_ns{};
    double checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        work = input;
        const auto start = std::chrono::steady_clock::now();
        eq.process_xlr(work, static_cast<std::uint16_t>(kChannels));
        const auto finish = std::chrono::steady_clock::now();
        elapsed_ns[callback] = std::chrono::duration<double, std::nano>(
            finish - start).count();
        checksum += static_cast<double>(work[0]) +
                    static_cast<double>(work[kChannels + 1U]);
    }
    std::sort(elapsed_ns.begin(), elapsed_ns.end());

    const double p95_ns = percentile(elapsed_ns, 0.95);
    const double p99_ns = percentile(elapsed_ns, 0.99);
    std::cout << std::fixed << std::setprecision(3)
              << "profile=" << name
              << " frames=" << kFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRateHz)
              << " callback_budget_ms=" << (kCallbackBudgetNs / 1.0e6)
              << " p95_us=" << (p95_ns / 1.0e3)
              << " p95_budget_pct=" << (100.0 * p95_ns / kCallbackBudgetNs)
              << " p99_us=" << (p99_ns / 1.0e3)
              << " p99_budget_pct=" << (100.0 * p99_ns / kCallbackBudgetNs)
              << " memory_bytes=" << eq.memory_bytes()
              << " fixed_sample_latency=0"
              << " checksum=" << checksum << '\n';
}

}  // namespace

int main() {
    PrimeGlobalEqConfig disabled{};
    measure_profile("disabled", disabled);

    // A non-flat four-band measurement profile authored for exercising the
    // filter path; it is not a HeadRush factory preset or numeric default.
    PrimeGlobalEqConfig enabled{};
    enabled.xlr.eq_on = true;
    enabled.xlr.bands[0].gain_db = 3.0F;
    enabled.xlr.bands[1].gain_db = -2.0F;
    enabled.xlr.bands[2].gain_db = 4.0F;
    enabled.xlr.bands[3].gain_db = -3.0F;
    measure_profile("enabled_four_band", enabled);
    return 0;
}
