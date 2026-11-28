#include "tabletfx/effects.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetMicroseconds =
    static_cast<double>(kBlockFrames) * 1.0e6 / kSampleRate;
constexpr double kPi = 3.14159265358979323846;

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double deadline_percent(double microseconds) noexcept {
    return microseconds * 100.0 / kCallbackBudgetMicroseconds;
}

void fill_source(std::array<float, kBlockSamples>& source) noexcept {
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F *
                            static_cast<float>(kPi) * 220.0F / kSampleRate;
        const float sample = 0.35F * std::sin(phase);
        source[frame * kChannels] = sample;
        source[frame * kChannels + 1U] = 0.35F * std::sin(phase + 0.4F);
    }
}

bool benchmark_mode(bool mod) {
    constexpr float delay_ms = 250.0F;
    tabletfx::Delay delay(kSampleRate, kChannels, 1000.0F, delay_ms, 0.35F, 0.5F);
    delay.configure_bbd_style(true);
    delay.configure_bbd_mode(mod);
    delay.reset();

    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    fill_source(source);
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    bool finite_output = true;
    double checksum = 0.0;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = source;
        const auto start = std::chrono::steady_clock::now();
        delay.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        for (float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            durations.push_back(std::chrono::duration<double, std::micro>(
                finish - start).count());
        }
    }

    std::sort(durations.begin(), durations.end());
    std::size_t deadline_misses = 0U;
    for (double elapsed : durations) {
        deadline_misses += elapsed > kCallbackBudgetMicroseconds ? 1U : 0U;
    }

    std::cout << (mod ? "MOD" : "Classic")
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " delay_ms=" << delay_ms
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kCallbackBudgetMicroseconds
              << " memory_bytes=" << delay.memory_bytes()
              << " fixed_added_latency_frames=0"
              << " deadline_misses=" << deadline_misses << "/"
              << kMeasuredCallbacks
              << " p50_percent=" << deadline_percent(percentile(durations, 0.50))
              << " p95_percent=" << deadline_percent(percentile(durations, 0.95))
              << " p99_percent=" << deadline_percent(percentile(durations, 0.99))
              << " p99_9_percent=" << deadline_percent(percentile(durations, 0.999))
              << " max_percent=" << deadline_percent(durations.back())
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output;
}

} // namespace

int main() {
    std::cout << "Project-authored BBD Delay processor-call benchmark: host timing "
                 "is not HeadRush DSP or sound parity; 48 kHz stereo, 128-frame "
                 "callbacks, 3000 warmup and 20000 measured callbacks\n";
    const bool classic_ok = benchmark_mode(false);
    const bool mod_ok = benchmark_mode(true);
    return classic_ok && mod_ok ? 0 : 1;
}
