#include "tabletfx/effects/xr1_wow_flutter.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdio>
#include <vector>

namespace {

constexpr std::size_t kChannels = 2U;
constexpr std::size_t kCallbacks = 20000U;
constexpr double kSampleRate = 48000.0;

double percentile(std::vector<double>& sorted, double fraction) {
    const auto index = static_cast<std::size_t>(fraction * static_cast<double>(sorted.size() - 1U));
    return sorted[index];
}

template <std::size_t Frames>
void run_profile() {
    constexpr double deadline_nanoseconds =
        static_cast<double>(Frames) / kSampleRate * 1'000'000'000.0;
    const auto cpu_percent = [](double nanoseconds) {
        return nanoseconds / deadline_nanoseconds * 100.0;
    };

    tabletfx::Xr1WowFlutter effect(
        static_cast<float>(kSampleRate), static_cast<std::uint16_t>(kChannels));
    std::array<float, Frames * kChannels> input{};
    std::array<float, Frames * kChannels> block{};
    for (std::size_t frame = 0; frame < Frames; ++frame) {
        const float sample = static_cast<float>(0.25 * (frame % 17U) / 16.0);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = -sample;
    }

    for (std::size_t i = 0; i < 512U; ++i) {
        block = input;
        effect.process(block, static_cast<std::uint16_t>(kChannels));
    }

    std::vector<double> elapsed_nanoseconds;
    elapsed_nanoseconds.reserve(kCallbacks);
    for (std::size_t i = 0; i < kCallbacks; ++i) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, static_cast<std::uint16_t>(kChannels));
        const auto stop = std::chrono::steady_clock::now();
        elapsed_nanoseconds.push_back(static_cast<double>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                .count()));
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    const double maximum = elapsed_nanoseconds.back();
    const auto deadline_misses = std::count_if(
        elapsed_nanoseconds.begin(), elapsed_nanoseconds.end(),
        [deadline_nanoseconds](double elapsed) {
            return elapsed > deadline_nanoseconds;
        });
    std::printf(
        "48 kHz stereo / %zu frames (%.3f ms deadline): state %zu B "
        "(object %zu B); p50/p95/p99/p99.9/max %.5f/%.5f/%.5f/%.5f/%.5f%%; "
        "deadline misses %zu/%zu\n",
        Frames, deadline_nanoseconds / 1'000'000.0, effect.memory_bytes(),
        sizeof(effect), cpu_percent(percentile(elapsed_nanoseconds, 0.50)),
        cpu_percent(percentile(elapsed_nanoseconds, 0.95)),
        cpu_percent(percentile(elapsed_nanoseconds, 0.99)),
        cpu_percent(percentile(elapsed_nanoseconds, 0.999)),
        cpu_percent(maximum), deadline_misses, elapsed_nanoseconds.size());
}

}  // namespace

int main() {
    std::printf("XR1 Wow Flutter isolated processor-call benchmark; %zu callbacks per profile\n",
                kCallbacks);
    run_profile<64U>();
    run_profile<128U>();
    return 0;
}
