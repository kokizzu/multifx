#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/audio/realtime_effect_chain.hpp"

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

constexpr std::uint32_t kSampleRate = 48000;
constexpr std::size_t kFrames = 128;
constexpr std::uint16_t kChannels = 2;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000;
constexpr std::size_t kMeasuredCallbacks = 20000;
constexpr double kDeadlineNanoseconds =
    1.0e9 * static_cast<double>(kFrames) / static_cast<double>(kSampleRate);

struct Profile {
    const char* name;
    enum class Detector { block_input, pre_effect_dry, external_mono } detector;
};

void run_profile(Profile profile, const std::array<float, kSamples>& input,
                 const std::array<float, kSamples>& detector,
                 std::uint64_t& deadline_misses) {
    tabletfx::Compressor compressor(static_cast<float>(kSampleRate));
    tabletfx::audio::RealtimeEffectChain chain;
    if (!chain.add(compressor, true)) return;
    std::array<float, kSamples> audio{};
    std::array<float, kFrames> external_detector{};
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;

    const auto process = [&]() noexcept {
        switch (profile.detector) {
        case Profile::Detector::block_input:
            (void)chain.process(audio, kChannels);
            break;
        case Profile::Detector::pre_effect_dry:
            (void)chain.process_with_detector(audio, kChannels, detector, kChannels);
            break;
        case Profile::Detector::external_mono:
            for (std::size_t frame = 0; frame < kFrames; ++frame) {
                const std::size_t offset = frame * kChannels;
                external_detector[frame] = audio[offset + 1U];
                audio[offset + 1U] = audio[offset];
            }
            (void)chain.process_with_detector(audio, kChannels,
                                              external_detector, 1U);
            break;
        }
    };

    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        audio = input;
        process();
    }
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        audio = input;
        const auto start = std::chrono::steady_clock::now();
        process();
        const auto stop = std::chrono::steady_clock::now();
        const double elapsed = std::chrono::duration<double, std::nano>(stop - start).count();
        durations.push_back(elapsed);
        if (elapsed > kDeadlineNanoseconds) ++deadline_misses;
        checksum += static_cast<double>(audio[callback % kSamples]);
    }

    std::sort(durations.begin(), durations.end());
    const auto percentile_ns = [&durations](double percentile) {
        const std::size_t index = static_cast<std::size_t>(
            percentile * static_cast<double>(durations.size() - 1));
        return durations[index];
    };
    const auto percent_of_deadline = [](double nanoseconds) {
        return nanoseconds / kDeadlineNanoseconds * 100.0;
    };

    std::cout << profile.name
              << " p50/p95/p99/p99.9/max="
              << percent_of_deadline(percentile_ns(0.50)) << "/"
              << percent_of_deadline(percentile_ns(0.95)) << "/"
              << percent_of_deadline(percentile_ns(0.99)) << "/"
              << percent_of_deadline(percentile_ns(0.999)) << "/"
              << percent_of_deadline(durations.back())
              << "% of 2.6667 ms callback"
              << "; compressor_state=" << compressor.memory_bytes() << " B"
              << "; processor_object=" << sizeof(chain) << " B"
              << "; deadline_misses=" << deadline_misses << "/"
              << durations.size()
              << "; checksum=" << checksum << '\n';
}

} // namespace

int main() {
    std::array<float, kSamples> input{};
    std::array<float, kSamples> detector{};
    std::uint64_t block_misses = 0;
    std::uint64_t dry_misses = 0;
    std::uint64_t external_misses = 0;
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float sample = 0.35F * std::sin(static_cast<float>(frame) * 0.071F);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1] = sample * 0.8F;
        detector[frame * kChannels] = sample * 1.4F;
        detector[frame * kChannels + 1] = sample * 1.2F;
    }

    std::cout << std::fixed << std::setprecision(4)
              << "Stadium Dynamics sidechain project mode benchmark; "
              << "48 kHz stereo, 128 frames, " << kWarmupCallbacks << " warm-up and "
              << kMeasuredCallbacks << " measured callbacks; processing allocates no memory.\n";
    run_profile({"Block input (default)", Profile::Detector::block_input},
                input, detector, block_misses);
    run_profile({"Pre-effect dry-chain detector", Profile::Detector::pre_effect_dry},
                input, detector, dry_misses);
    run_profile({"External synchronized mono detector (L program/R detector)",
                 Profile::Detector::external_mono},
                input, detector, external_misses);
    std::cout << "Runtime scratch: Windows 512 B fixed per processor; browser/WASM "
              << 8192U * sizeof(float) << " B per chain (reported by chain memory).\n";
    return 0;
}
