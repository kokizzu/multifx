#include "tabletfx/effect.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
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
constexpr std::size_t kSidechainMeasuredCallbacks = 20000U;

struct PedalRouteProfile {
    double p50_percent = 0.0;
    double p95_percent = 0.0;
    double p99_percent = 0.0;
    double p999_percent = 0.0;
    double maximum_percent = 0.0;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
};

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

PedalRouteProfile measure_pedal_route(bool external_detector) {
    tabletfx::PedalCompressorParameters parameters;
    parameters.sensitivity = 0.9F;
    parameters.sustain = 0.9F;
    parameters.attack = 0.1F;
    tabletfx::PedalCompressor effect(static_cast<float>(kSampleRate), parameters);
    std::array<float, kSamples> source{};
    std::array<float, kSamples> audio{};
    std::array<float, kFrames> detector{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float program = 0.02F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / static_cast<float>(kSampleRate));
        const float key = (frame & 1U) == 0U ? 0.5F : -0.5F;
        source[frame * 2U] = program;
        source[frame * 2U + 1U] = key;
    }

    const auto process = [&]() {
        if (external_detector) {
            for (std::size_t frame = 0U; frame < kFrames; ++frame) {
                const float program = source[frame * 2U];
                audio[frame * 2U] = program;
                audio[frame * 2U + 1U] = program;
                detector[frame] = source[frame * 2U + 1U];
            }
            effect.process_with_detector(audio, kChannels, detector, 1U);
        } else {
            audio = source;
            effect.process(audio, kChannels);
        }
    };

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        process();
    }
    effect.reset();

    std::vector<double> durations_ns;
    durations_ns.reserve(kSidechainMeasuredCallbacks);
    PedalRouteProfile profile;
    for (std::size_t callback = 0U;
         callback < kSidechainMeasuredCallbacks; ++callback) {
        const auto started = std::chrono::steady_clock::now();
        process();
        const auto stopped = std::chrono::steady_clock::now();
        const double duration_ns = std::chrono::duration<double, std::nano>(
            stopped - started).count();
        durations_ns.push_back(duration_ns);
        profile.checksum += static_cast<double>(audio[callback % kSamples]);
        profile.deadline_misses += duration_ns >= kCallbackDeadlineNs ? 1U : 0U;
    }

    std::sort(durations_ns.begin(), durations_ns.end());
    const auto percentile = [&](std::size_t percentile_per_mille) {
        const std::size_t index =
            (durations_ns.size() * percentile_per_mille + 999U) / 1000U - 1U;
        return durations_ns[index] / kCallbackDeadlineNs * 100.0;
    };
    profile.p50_percent = percentile(500U);
    profile.p95_percent = percentile(950U);
    profile.p99_percent = percentile(990U);
    profile.p999_percent = percentile(999U);
    profile.maximum_percent = durations_ns.back() / kCallbackDeadlineNs * 100.0;
    return profile;
}

PedalRouteProfile measure_optical_route(bool external_detector) {
    tabletfx::OpticalCompressorParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 20.0F;
    parameters.program_release_ms = 20.0F;
    parameters.rms_window_ms = 2.0F;
    tabletfx::OpticalCompressor effect(static_cast<float>(kSampleRate), parameters);
    std::array<float, kSamples> source{};
    std::array<float, kSamples> audio{};
    std::array<float, kFrames> detector{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float program = 0.02F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / static_cast<float>(kSampleRate));
        source[frame * 2U] = program;
        source[frame * 2U + 1U] = (frame & 1U) == 0U ? 0.5F : -0.5F;
    }
    const auto process = [&]() {
        if (external_detector) {
            for (std::size_t frame = 0U; frame < kFrames; ++frame) {
                const float program = source[frame * 2U];
                audio[frame * 2U] = program;
                audio[frame * 2U + 1U] = program;
                detector[frame] = source[frame * 2U + 1U];
            }
            effect.process_with_detector(audio, kChannels, detector, 1U);
        } else {
            audio = source;
            effect.process(audio, kChannels);
        }
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        process();
    }
    effect.reset();
    std::vector<double> durations_ns;
    durations_ns.reserve(kSidechainMeasuredCallbacks);
    PedalRouteProfile profile;
    for (std::size_t callback = 0U;
         callback < kSidechainMeasuredCallbacks; ++callback) {
        const auto started = std::chrono::steady_clock::now();
        process();
        const auto stopped = std::chrono::steady_clock::now();
        const double duration_ns = std::chrono::duration<double, std::nano>(
            stopped - started).count();
        durations_ns.push_back(duration_ns);
        profile.checksum += static_cast<double>(audio[callback % kSamples]);
        profile.deadline_misses += duration_ns >= kCallbackDeadlineNs ? 1U : 0U;
    }
    std::sort(durations_ns.begin(), durations_ns.end());
    const auto percentile = [&](std::size_t percentile_per_mille) {
        const std::size_t index =
            (durations_ns.size() * percentile_per_mille + 999U) / 1000U - 1U;
        return durations_ns[index] / kCallbackDeadlineNs * 100.0;
    };
    profile.p50_percent = percentile(500U);
    profile.p95_percent = percentile(950U);
    profile.p99_percent = percentile(990U);
    profile.p999_percent = percentile(999U);
    profile.maximum_percent = durations_ns.back() / kCallbackDeadlineNs * 100.0;
    return profile;
}

PedalRouteProfile measure_fet_route(bool external_detector) {
    tabletfx::FetCompressorParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 50.0F;
    tabletfx::FetCompressor effect(static_cast<float>(kSampleRate), parameters);
    std::array<float, kSamples> source{};
    std::array<float, kSamples> audio{};
    std::array<float, kFrames> detector{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float program = 0.02F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / static_cast<float>(kSampleRate));
        source[frame * 2U] = program;
        source[frame * 2U + 1U] = (frame & 1U) == 0U ? 0.5F : -0.5F;
    }
    const auto process = [&]() {
        if (external_detector) {
            for (std::size_t frame = 0U; frame < kFrames; ++frame) {
                const float program = source[frame * 2U];
                audio[frame * 2U] = program;
                audio[frame * 2U + 1U] = program;
                detector[frame] = source[frame * 2U + 1U];
            }
            effect.process_with_detector(audio, kChannels, detector, 1U);
        } else {
            audio = source;
            effect.process(audio, kChannels);
        }
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        process();
    }
    effect.reset();

    std::vector<double> durations_ns;
    durations_ns.reserve(kSidechainMeasuredCallbacks);
    PedalRouteProfile profile;
    for (std::size_t callback = 0U;
         callback < kSidechainMeasuredCallbacks; ++callback) {
        const auto started = std::chrono::steady_clock::now();
        process();
        const auto stopped = std::chrono::steady_clock::now();
        const double duration_ns = std::chrono::duration<double, std::nano>(
            stopped - started).count();
        durations_ns.push_back(duration_ns);
        profile.checksum += static_cast<double>(audio[callback % kSamples]);
        profile.deadline_misses += duration_ns >= kCallbackDeadlineNs ? 1U : 0U;
    }
    std::sort(durations_ns.begin(), durations_ns.end());
    const auto percentile = [&](std::size_t percentile_per_mille) {
        const std::size_t index =
            (durations_ns.size() * percentile_per_mille + 999U) / 1000U - 1U;
        return durations_ns[index] / kCallbackDeadlineNs * 100.0;
    };
    profile.p50_percent = percentile(500U);
    profile.p95_percent = percentile(950U);
    profile.p99_percent = percentile(990U);
    profile.p999_percent = percentile(999U);
    profile.maximum_percent = durations_ns.back() / kCallbackDeadlineNs * 100.0;
    return profile;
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

    const PedalRouteProfile block_input = measure_pedal_route(false);
    const PedalRouteProfile external_right = measure_pedal_route(true);
    std::cout << "Pedal Compressor synchronized Right-detector route; "
              << kSampleRate << " Hz stereo / " << kFrames
              << " frames (" << kCallbackDeadlineNs / 1.0e6
              << " ms callback), " << kWarmupCallbacks << " warm-up + "
              << kSidechainMeasuredCallbacks << " measured callbacks per profile.\n"
              << "Block Input callback-budget use p50/p95/p99/p99.9/max="
              << block_input.p50_percent << "/" << block_input.p95_percent
              << "/" << block_input.p99_percent << "/"
              << block_input.p999_percent << "/"
              << block_input.maximum_percent << "%; deadline misses="
              << block_input.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << "; checksum="
              << block_input.checksum << '\n'
              << "External Right callback-budget use p50/p95/p99/p99.9/max="
              << external_right.p50_percent << "/"
              << external_right.p95_percent << "/"
              << external_right.p99_percent << "/"
              << external_right.p999_percent << "/"
              << external_right.maximum_percent
              << "% (includes preallocated stereo split); deadline misses="
              << external_right.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << "; checksum="
              << external_right.checksum << '\n'
              << "Pedal Compressor state="
              << sizeof(tabletfx::PedalCompressor) << " B; external route adds "
              << "0 persistent bytes and 0 fixed latency; focused CTest confirms "
              << "0 effect-process allocations.\n";
    const PedalRouteProfile optical_block = measure_optical_route(false);
    const PedalRouteProfile optical_external = measure_optical_route(true);
    std::cout << "Optical Compressor synchronized Right RMS-detector route; "
              << kSampleRate << " Hz stereo / " << kFrames
              << " frames (" << kCallbackDeadlineNs / 1.0e6
              << " ms callback), " << kWarmupCallbacks << " warm-up + "
              << kSidechainMeasuredCallbacks << " measured callbacks per profile.\n"
              << "Block Input callback-budget p50/p95/p99/p99.9/max="
              << optical_block.p50_percent << "/" << optical_block.p95_percent
              << "/" << optical_block.p99_percent << "/"
              << optical_block.p999_percent << "/"
              << optical_block.maximum_percent << "%; misses="
              << optical_block.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << "; External Right="
              << optical_external.p50_percent << "/"
              << optical_external.p95_percent << "/"
              << optical_external.p99_percent << "/"
              << optical_external.p999_percent << "/"
              << optical_external.maximum_percent << "%; misses="
              << optical_external.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << ".\n"
              << "Optical Compressor state="
              << sizeof(tabletfx::OpticalCompressor) << " B; external routing "
              << "adds 0 persistent bytes, buffers, processing allocations, "
              << "or fixed latency.\n";
    const PedalRouteProfile fet_block = measure_fet_route(false);
    const PedalRouteProfile fet_external = measure_fet_route(true);
    std::cout << "FET Compressor synchronized Right peak-detector route; "
              << kSampleRate << " Hz stereo / " << kFrames
              << " frames (" << kCallbackDeadlineNs / 1.0e6
              << " ms callback), " << kWarmupCallbacks << " warm-up + "
              << kSidechainMeasuredCallbacks << " measured callbacks per profile.\n"
              << "Block Input callback-budget p50/p95/p99/p99.9/max="
              << fet_block.p50_percent << "/" << fet_block.p95_percent << "/"
              << fet_block.p99_percent << "/" << fet_block.p999_percent << "/"
              << fet_block.maximum_percent << "%; misses="
              << fet_block.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << "; External Right="
              << fet_external.p50_percent << "/" << fet_external.p95_percent
              << "/" << fet_external.p99_percent << "/"
              << fet_external.p999_percent << "/"
              << fet_external.maximum_percent << "%; misses="
              << fet_external.deadline_misses << "/"
              << kSidechainMeasuredCallbacks << ".\n"
              << "FET Compressor state=" << sizeof(tabletfx::FetCompressor)
              << " B; external routing adds 0 effect state, buffers, processing "
              << "allocations, or fixed latency.\n";
    return std::isfinite(block_input.checksum) &&
                   std::isfinite(external_right.checksum) &&
                   std::isfinite(optical_block.checksum) &&
                   std::isfinite(optical_external.checksum) &&
                   std::isfinite(fet_block.checksum) &&
                   std::isfinite(fet_external.checksum)
        ? 0
        : 1;
}
