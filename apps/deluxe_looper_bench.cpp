#include "tabletfx/effects/deluxe_looper.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

using tabletfx::DeluxeLooper;

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kLoopFrames = 48'000U;
constexpr std::size_t kWarmupCallbacks = 1'000U;
constexpr std::size_t kMeasuredCallbacks = 5'000U;
constexpr double kPi = 3.14159265358979323846;
constexpr double kCallbackDeadlineNs =
    static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate) * 1.0e9;

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double fraction) {
    if (sorted.empty()) return 0.0;
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(sorted.size())) - 1.0));
    return sorted[index];
}

void fill_input(std::array<float, kFramesPerCallback * kChannels>& block,
                double& phase) {
    const double increment =
        2.0 * kPi * 110.0 / static_cast<double>(kSampleRate);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float left = static_cast<float>(
            0.2 * std::sin(phase) + 0.04 * std::sin(2.0 * phase));
        phase += increment;
        if (phase >= 2.0 * kPi) phase -= 2.0 * kPi;
        block[frame * kChannels] = left;
        block[frame * kChannels + 1U] = -0.8F * left;
    }
}

void run_profile(const float decay_db) {
    DeluxeLooper effect(kChannels, kSampleRate);
    std::array<float, kFramesPerCallback * kChannels> block{};
    double phase = 0.0;

    if (effect.overdub_decay_db() != 0.0F) {
        throw std::runtime_error("Deluxe Looper default decay is not 0 dB");
    }
    effect.set_overdub_decay_db(decay_db);
    if (!effect.record()) {
        throw std::runtime_error("could not start benchmark loop recording");
    }
    constexpr std::size_t record_callbacks =
        (kLoopFrames + kFramesPerCallback - 1U) / kFramesPerCallback;
    for (std::size_t callback = 0U; callback < record_callbacks; ++callback) {
        fill_input(block, phase);
        effect.process(block, kChannels);
    }
    if (effect.state() == DeluxeLooper::State::Recording) effect.stop();
    if (effect.state() != DeluxeLooper::State::Playing ||
        effect.loop_frames() != kLoopFrames) {
        throw std::runtime_error("benchmark loop was not captured as expected");
    }
    if (!effect.overdub()) {
        throw std::runtime_error("could not start benchmark overdub");
    }

    const auto render_callback = [&] {
        fill_input(block, phase);
        const auto begin = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        return std::chrono::duration<double, std::nano>(end - begin).count();
    };

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        (void)render_callback();
    }

    std::vector<double> durations_ns;
    durations_ns.reserve(kMeasuredCallbacks);
    double output_checksum = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        durations_ns.push_back(render_callback());
        for (const float sample : block) {
            if (!std::isfinite(sample)) {
                throw std::runtime_error("benchmark output became non-finite");
            }
            output_checksum += sample;
        }
    }
    std::sort(durations_ns.begin(), durations_ns.end());

    const auto percent_of_deadline = [](const double duration_ns) {
        return 100.0 * duration_ns / kCallbackDeadlineNs;
    };
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations_ns.begin(), durations_ns.end(),
                      [](const double duration_ns) {
                          return duration_ns > kCallbackDeadlineNs;
                      }));
    const std::size_t sample_storage_bytes =
        2U * effect.capacity_frames() * effect.channels() * sizeof(float);

    std::cout << "overdub_decay_db=" << std::fixed << std::setprecision(1)
              << decay_db
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " channels=" << kChannels
              << " loop_seconds=" << std::setprecision(3)
              << static_cast<double>(effect.loop_frames()) / kSampleRate
              << " capacity_seconds="
              << static_cast<double>(effect.capacity_frames()) / kSampleRate
              << " effect_memory_bytes=" << effect.memory_bytes()
              << " sample_storage_bytes=" << sample_storage_bytes
              << " fixed_state_memory_bytes="
              << effect.memory_bytes() - sample_storage_bytes
              << " callback_frames=" << kFramesPerCallback
              << " callback_deadline_ms=" << std::setprecision(4)
              << kCallbackDeadlineNs / 1.0e6
              << " p50=" << percent_of_deadline(percentile(durations_ns, 0.50)) << "%"
              << " p95=" << percent_of_deadline(percentile(durations_ns, 0.95)) << "%"
              << " p99=" << percent_of_deadline(percentile(durations_ns, 0.99)) << "%"
              << " p99.9="
              << percent_of_deadline(percentile(durations_ns, 0.999)) << "%"
              << " max=" << percent_of_deadline(durations_ns.back()) << "%"
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " output_checksum=" << output_checksum << '\n';
}

} // namespace

int main() {
    try {
        std::cout << "Deluxe Looper overdub benchmark; desktop process() timing "
                     "only; 48 kHz stereo; 128-frame callbacks; warmup="
                  << kWarmupCallbacks << " measured=" << kMeasuredCallbacks
                  << " callbacks per profile\n";
        run_profile(0.0F);
        run_profile(-50.0F);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Deluxe Looper benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
