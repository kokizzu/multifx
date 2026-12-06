#include "tabletfx/effects/audio_driven_synth.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kBudgetNs = 1.0e9 * static_cast<double>(kFrames) /
                             static_cast<double>(kSampleRate);

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

std::size_t measure(const char* label,
                    tabletfx::AudioDrivenSynthParameters parameters) {
    tabletfx::AudioDrivenSynth effect(kSampleRate, parameters);
    std::array<float, kFrames * kChannels> input{};
    std::array<float, kFrames * kChannels> block{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float envelope = frame < 48U ? 0.75F : 0.18F;
        const float signal = envelope * std::sin(
            6.28318530717958647692F * 110.0F *
            static_cast<float>(frame) / kSampleRate);
        input[frame * 2U] = signal;
        input[frame * 2U + 1U] = -signal * 0.82F;
    }

    std::vector<double> elapsed_ns;
    elapsed_ns.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = input;
        effect.process(block, kChannels);
    }

    using Clock = std::chrono::steady_clock;
    std::size_t misses = 0U;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const double duration = std::chrono::duration<double, std::nano>(
                                    Clock::now() - start)
                                    .count();
        elapsed_ns.push_back(duration);
        if (duration > kBudgetNs) ++misses;
    }
    std::sort(elapsed_ns.begin(), elapsed_ns.end());

    std::cout << label << " state_bytes=" << effect.memory_bytes()
              << " fixed_latency_samples=0 callback_budget_ns=" << kBudgetNs
              << " misses=" << misses << '/' << kMeasuredCallbacks
              << " p50_pct=" << percentile(elapsed_ns, 0.50) / kBudgetNs * 100.0
              << " p95_pct=" << percentile(elapsed_ns, 0.95) / kBudgetNs * 100.0
              << " p99_pct=" << percentile(elapsed_ns, 0.99) / kBudgetNs * 100.0
              << " p99_9_pct=" << percentile(elapsed_ns, 0.999) / kBudgetNs * 100.0
              << " max_pct=" << elapsed_ns.back() / kBudgetNs * 100.0
              << '\n';
    return misses;
}

} // namespace

int main() {
    std::cout << "Project-authored audio-driven synth, Linux desktop CPU only; "
                 "48 kHz stereo, 128-frame callback (2.667 ms deadline)\n";
    tabletfx::AudioDrivenSynthParameters defaults;
    const std::size_t default_misses = measure("default", defaults);

    auto dense = defaults;
    dense.sensitivity = 20.0F;
    dense.attack_ms = 0.1F;
    dense.release_ms = 40.0F;
    dense.cutoff_min_hz = 40.0F;
    dense.cutoff_max_hz = 18000.0F;
    dense.resonance_q = 8.0F;
    dense.drive_db = 18.0F;
    dense.mix = 1.0F;
    const std::size_t maximum_misses = measure("high-resonance-drive", dense);
    return default_misses == 0U && maximum_misses == 0U ? 0 : 1;
}
