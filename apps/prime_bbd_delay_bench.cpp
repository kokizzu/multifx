#include "tabletfx/effects/prime_bbd_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;
constexpr std::size_t frames_per_callback = 128U;
constexpr std::size_t channels = 2U;
constexpr std::size_t warmup_callbacks = 2048U;
constexpr std::size_t measured_callbacks = 30000U;
constexpr double sample_rate = 48000.0;

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

} // namespace

int main() {
    tabletfx::PrimeBbdDelay effect(static_cast<float>(sample_rate));
    std::array<float, frames_per_callback * channels> audio{};
    for (std::size_t index = 0; index < audio.size(); ++index) {
        const double phase = 6.2831853071795864769 *
                             static_cast<double>(index / channels) / 97.0;
        audio[index] = static_cast<float>(0.2 * std::sin(phase));
    }

    for (std::size_t callback = 0; callback < warmup_callbacks; ++callback) {
        effect.process(audio, static_cast<std::uint16_t>(channels));
    }

    std::vector<double> durations_us;
    durations_us.reserve(measured_callbacks);
    for (std::size_t callback = 0; callback < measured_callbacks; ++callback) {
        const auto begin = Clock::now();
        effect.process(audio, static_cast<std::uint16_t>(channels));
        const auto end = Clock::now();
        durations_us.push_back(
            std::chrono::duration<double, std::micro>(end - begin).count());
    }
    std::sort(durations_us.begin(), durations_us.end());

    const double callback_deadline_us =
        static_cast<double>(frames_per_callback) * 1000000.0 / sample_rate;
    const auto percent_of_deadline = [callback_deadline_us](double us) {
        return 100.0 * us / callback_deadline_us;
    };
    const auto deadline_misses = std::count_if(
        durations_us.begin(), durations_us.end(), [callback_deadline_us](double us) {
            return us > callback_deadline_us;
        });

    std::cout << "Prime BBD Delay callback benchmark\n"
              << "sample_rate_hz=" << sample_rate << '\n'
              << "channels=" << channels << '\n'
              << "frames_per_callback=" << frames_per_callback << '\n'
              << "callbacks_measured=" << measured_callbacks << '\n'
              << "callback_deadline_us=" << callback_deadline_us << '\n'
              << "effect_memory_bytes=" << effect.memory_bytes() << '\n'
              << "p50_us=" << percentile(durations_us, 0.50) << '\n'
              << "p95_us=" << percentile(durations_us, 0.95) << '\n'
              << "p99_us=" << percentile(durations_us, 0.99) << '\n'
              << "p99_9_us=" << percentile(durations_us, 0.999) << '\n'
              << "max_us=" << durations_us.back() << '\n'
              << "p50_callback_percent="
              << percent_of_deadline(percentile(durations_us, 0.50)) << '\n'
              << "p95_callback_percent="
              << percent_of_deadline(percentile(durations_us, 0.95)) << '\n'
              << "p99_callback_percent="
              << percent_of_deadline(percentile(durations_us, 0.99)) << '\n'
              << "p99_9_callback_percent="
              << percent_of_deadline(percentile(durations_us, 0.999)) << '\n'
              << "max_callback_percent="
              << percent_of_deadline(durations_us.back()) << '\n'
              << "deadline_misses=" << deadline_misses << '\n';
    return 0;
}
