#include "tabletfx/effects/pre_pedal_pitch_engine.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <span>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;
constexpr std::uint32_t kSampleRate = 48000U;
constexpr std::uint32_t kFrames = 128U;
constexpr std::uint32_t kWarmupCallbacks = 2048U;
constexpr std::uint32_t kMeasuredCallbacks = 20000U;
constexpr double kPi = 3.14159265358979323846;

double percentile(std::vector<double>& sorted, double fraction) {
    std::sort(sorted.begin(), sorted.end());
    const std::size_t index = static_cast<std::size_t>(std::ceil(
        fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

void run_profile(std::string_view label,
                 tabletfx::PrePedalPitchParameters parameters,
                 bool cycle_modes = false) {
    tabletfx::PrePedalPitchEngine engine(
        static_cast<float>(kSampleRate), kFrames);
    if (!engine.set_parameters(parameters)) {
        throw std::runtime_error("could not set benchmark profile");
    }

    std::array<float, kFrames> input{};
    std::array<float, kFrames> block{};
    for (std::size_t frame = 0U; frame < input.size(); ++frame) {
        input[frame] = 0.2F * static_cast<float>(std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(frame) /
            static_cast<double>(kSampleRate)));
    }
    for (std::uint32_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        std::copy(input.begin(), input.end(), block.begin());
        engine.process(block);
    }

    const double deadline_ms =
        1000.0 * static_cast<double>(kFrames) / kSampleRate;
    std::vector<double> elapsed_ms;
    elapsed_ms.reserve(kMeasuredCallbacks);
    std::uint32_t misses = 0U;
    double checksum = 0.0;
    for (std::uint32_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        if (cycle_modes) {
            switch (callback % 512U) {
                case 0U:
                    parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
                    parameters.semitones = 12;
                    parameters.up_percent = 0.0F;
                    break;
                case 128U:
                    parameters.mode = tabletfx::PrePedalPitchMode::Off;
                    break;
                case 256U:
                    parameters.mode = tabletfx::PrePedalPitchMode::Octaver;
                    parameters.down_percent = 50.0F;
                    parameters.up_percent = 0.0F;
                    break;
                case 384U:
                    parameters.mode = tabletfx::PrePedalPitchMode::Off;
                    break;
                default:
                    break;
            }
            if (callback % 128U == 0U &&
                !engine.set_parameters(parameters)) {
                throw std::runtime_error("could not change benchmark mode");
            }
        }
        std::copy(input.begin(), input.end(), block.begin());
        const auto start = Clock::now();
        engine.process(block);
        const auto stop = Clock::now();
        const double duration_ms =
            std::chrono::duration<double, std::milli>(stop - start).count();
        elapsed_ms.push_back(duration_ms);
        misses += duration_ms > deadline_ms ? 1U : 0U;
        checksum += block[callback % block.size()];
    }

    const double p50 = percentile(elapsed_ms, 0.50);
    const double p95 = percentile(elapsed_ms, 0.95);
    const double p99 = percentile(elapsed_ms, 0.99);
    const double p999 = percentile(elapsed_ms, 0.999);
    const double maximum = *std::max_element(elapsed_ms.begin(), elapsed_ms.end());
    const auto budget_percent = [deadline_ms](double value) {
        return 100.0 * value / deadline_ms;
    };
    std::cout << "profile=" << label
              << " sample_rate_hz=" << kSampleRate
              << " frames=" << kFrames
              << " deadline_ms=" << deadline_ms
              << " p50_pct=" << budget_percent(p50)
              << " p95_pct=" << budget_percent(p95)
              << " p99_pct=" << budget_percent(p99)
              << " p99_9_pct=" << budget_percent(p999)
              << " max_pct=" << budget_percent(maximum)
              << " deadline_misses=" << misses << '/' << kMeasuredCallbacks
              << " memory_bytes=" << engine.memory_bytes()
              << " fixed_latency_samples=" << engine.latency_samples()
              << " checksum=" << checksum << '\n';
}

} // namespace

int main() {
    try {
        std::cout << "Pre-pedal PitchEngine callback benchmark; active processor call only; "
                     "48 kHz, 128-frame callback budget, 2,048 warm-up and "
                  << kMeasuredCallbacks << " measured callbacks/profile\n";
        tabletfx::PrePedalPitchParameters parameters;
        run_profile("Off", parameters);
        parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
        parameters.semitones = 12;
        run_profile("Transpose+12", parameters);
        parameters.mode = tabletfx::PrePedalPitchMode::Octaver;
        run_profile("Octaver-down-only", parameters);
        parameters.up_percent = 50.0F;
        run_profile("Octaver-up-50", parameters);
        parameters = {};
        run_profile("Mode-cycling", parameters, true);
    } catch (const std::exception& error) {
        std::cerr << "pre-pedal pitch benchmark failed: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
