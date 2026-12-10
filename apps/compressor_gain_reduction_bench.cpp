#include "tabletfx/effect.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <memory>
#include <span>
#include <vector>

namespace {

constexpr std::uint32_t kSampleRate = 48000U;
constexpr std::size_t kFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 100000U;
constexpr std::size_t kRuns = 5U;
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);

using Effects = std::array<std::unique_ptr<tabletfx::Effect>, 5U>;

Effects make_effects() {
    tabletfx::CompressorParameters compressor_parameters;
    compressor_parameters.threshold_db = -30.0F;
    compressor_parameters.ratio = 4.0F;
    compressor_parameters.knee_db = 0.0F;

    tabletfx::PedalCompressorParameters pedal_parameters;
    pedal_parameters.sensitivity = 0.9F;
    pedal_parameters.sustain = 0.9F;

    tabletfx::OpticalCompressorParameters optical_parameters;
    optical_parameters.threshold_db = -30.0F;
    optical_parameters.ratio = 4.0F;
    optical_parameters.knee_db = 0.0F;

    tabletfx::FetCompressorParameters fet_parameters;
    fet_parameters.threshold_db = -30.0F;
    fet_parameters.ratio = 4.0F;
    fet_parameters.knee_db = 0.0F;

    tabletfx::MultibandCompressorParameters multiband_parameters;
    for (auto& band : multiband_parameters.bands) {
        band.threshold_db = -30.0F;
        band.ratio = 4.0F;
        band.knee_db = 0.0F;
    }

    Effects effects;
    effects[0] = std::make_unique<tabletfx::PedalCompressor>(
        static_cast<float>(kSampleRate), pedal_parameters);
    effects[1] = std::make_unique<tabletfx::Compressor>(
        static_cast<float>(kSampleRate), compressor_parameters);
    effects[2] = std::make_unique<tabletfx::OpticalCompressor>(
        static_cast<float>(kSampleRate), optical_parameters);
    effects[3] = std::make_unique<tabletfx::FetCompressor>(
        static_cast<float>(kSampleRate), fet_parameters);
    effects[4] = std::make_unique<tabletfx::MultibandCompressor>(
        static_cast<float>(kSampleRate), kChannels, multiband_parameters);
    return effects;
}

double measure_callbacks(Effects& effects, bool read_meters, double& checksum) {
    std::array<float, kSamples> audio{};
    audio.fill(0.5F);
    const auto process_callback = [&] {
        audio.fill(0.5F);
        for (const auto& effect : effects) {
            effect->process(audio, kChannels);
        }
        checksum += static_cast<double>(audio[0]);
        if (read_meters) {
            for (const auto& effect : effects) {
                checksum += static_cast<double>(effect->gain_reduction_db());
            }
        }
    };

    for (const auto& effect : effects) effect->reset();
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        process_callback();
    }
    for (const auto& effect : effects) effect->reset();

    const auto start = std::chrono::steady_clock::now();
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        process_callback();
    }
    const auto stop = std::chrono::steady_clock::now();
    return std::chrono::duration<double, std::nano>(stop - start).count() /
           static_cast<double>(kMeasuredCallbacks);
}

} // namespace

int main() {
    std::vector<double> baseline;
    std::vector<double> with_meter;
    std::vector<double> incremental;
    baseline.reserve(kRuns);
    with_meter.reserve(kRuns);
    incremental.reserve(kRuns);

    std::size_t compressor_state_bytes = 0U;
    double checksum = 0.0;
    for (std::size_t run = 0U; run < kRuns; ++run) {
        Effects effects = make_effects();
        if (run == 0U) {
            for (const auto& effect : effects) {
                compressor_state_bytes += effect->memory_bytes();
            }
        }
        const bool meter_first = (run % 2U) != 0U;
        double first_ns = 0.0;
        double second_ns = 0.0;
        if (meter_first) {
            first_ns = measure_callbacks(effects, true, checksum);
            second_ns = measure_callbacks(effects, false, checksum);
        } else {
            first_ns = measure_callbacks(effects, false, checksum);
            second_ns = measure_callbacks(effects, true, checksum);
        }
        const double no_meter_ns = meter_first ? second_ns : first_ns;
        const double meter_ns = meter_first ? first_ns : second_ns;
        baseline.push_back(no_meter_ns / kCallbackDeadlineNs * 100.0);
        with_meter.push_back(meter_ns / kCallbackDeadlineNs * 100.0);
        incremental.push_back((meter_ns - no_meter_ns) /
                              kCallbackDeadlineNs * 100.0);
    }

    const auto median = [](std::vector<double>& values) {
        std::sort(values.begin(), values.end());
        return values[values.size() / 2U];
    };

    std::cout << std::fixed << std::setprecision(6)
              << "Compressor gain-reduction accessor cost; 48 kHz stereo, 128 frames; "
              << kWarmupCallbacks << " warm-up + " << kMeasuredCallbacks
              << " measured callbacks per profile, " << kRuns << " paired runs.\n"
              << "five compressor process calls + meter reads: p50 "
              << median(with_meter) << "% of 2.666667 ms callback\n"
              << "five compressor process calls without reads: p50 "
              << median(baseline) << "% of callback\n"
              << "increment for five meter reads: p50 " << median(incremental)
              << "% of callback (negative values are timer variance)\n"
              << "compressor effect state total=" << compressor_state_bytes
              << " B; accessor-added state=0 B; checksum=" << checksum << '\n';
    return 0;
}
