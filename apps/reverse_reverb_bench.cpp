#include "tabletfx/effects/reverse_reverb.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <vector>

namespace {

using tabletfx::effects::ReverseReverb;
using tabletfx::effects::ReverseReverbParameters;
using Clock = std::chrono::steady_clock;

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kTwoPi = 6.28318530717958647692;
constexpr double kCallbackDeadlineNanoseconds =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;

using Block = std::array<float, kFramesPerCallback * kChannels>;

std::atomic<bool> count_process_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    const char* name;
    ReverseReverbParameters parameters;
};

struct Measurements {
    std::vector<double> elapsed_nanoseconds;
    std::size_t deadline_misses = 0U;
    std::size_t allocations = 0U;
    std::size_t memory_bytes = 0U;
    std::size_t fixed_latency_samples = 0U;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double position = fraction *
                            static_cast<double>(sorted.size() - 1U);
    const auto index = static_cast<std::size_t>(std::ceil(position));
    return sorted[std::min(index, sorted.size() - 1U)];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kCallbackDeadlineNanoseconds;
}

void prepare_input(Block& block, std::size_t callback) noexcept {
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double absolute_frame = static_cast<double>(callback) *
                                      kFramesPerCallback + frame;
        const double seconds = absolute_frame / kSampleRate;
        const float guitar = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * seconds) +
            0.08 * std::sin(kTwoPi * 659.0 * seconds) +
            0.035 * std::sin(kTwoPi * 2637.0 * seconds));
        block[frame * 2U] = guitar;
        block[frame * 2U + 1U] = guitar * 0.83F;
    }
}

Measurements measure_profile(const Profile& profile) {
    ReverseReverb effect(kSampleRate, kChannels, profile.parameters);
    Block block{};
    Measurements measurements;
    measurements.memory_bytes = effect.memory_bytes();
    measurements.fixed_latency_samples = effect.fixed_latency_samples();

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_input(block, callback);
        effect.process(block, kChannels);
    }

    measurements.elapsed_nanoseconds.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare_input(block, callback + kWarmupCallbacks);
        process_allocations.store(0U, std::memory_order_relaxed);
        count_process_allocations.store(true, std::memory_order_release);
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto stop = Clock::now();
        count_process_allocations.store(false, std::memory_order_release);

        const double elapsed =
            std::chrono::duration<double, std::nano>(stop - start).count();
        measurements.elapsed_nanoseconds.push_back(elapsed);
        measurements.deadline_misses +=
            elapsed > kCallbackDeadlineNanoseconds ? 1U : 0U;
        measurements.allocations +=
            process_allocations.load(std::memory_order_relaxed);
    }
    std::sort(measurements.elapsed_nanoseconds.begin(),
              measurements.elapsed_nanoseconds.end());
    return measurements;
}

void report(const Profile& profile) {
    const Measurements measurements = measure_profile(profile);
    const auto& timings = measurements.elapsed_nanoseconds;

    std::cout << profile.name << " memory_bytes=" << measurements.memory_bytes
              << " fixed_latency_samples="
              << measurements.fixed_latency_samples
              << " p50=" << percent_of_deadline(percentile(timings, 0.50))
              << "% p95=" << percent_of_deadline(percentile(timings, 0.95))
              << "% p99=" << percent_of_deadline(percentile(timings, 0.99))
              << "% p99.9=" << percent_of_deadline(percentile(timings, 0.999))
              << "% max=" << percent_of_deadline(timings.back())
              << "% deadline_misses=" << measurements.deadline_misses << '/'
              << kMeasuredCallbacks << " process_allocations="
              << measurements.allocations << '\n';
}

} // namespace

void* operator new(std::size_t size) {
    if (count_process_allocations.load(std::memory_order_relaxed)) {
        process_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_process_allocations.load(std::memory_order_relaxed)) {
        process_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    ReverseReverbParameters default_parameters;
    ReverseReverbParameters stress_parameters;
    stress_parameters.mix = 0.82F;
    stress_parameters.size_seconds = 1.5F;
    stress_parameters.diffuse = 1.0F;
    stress_parameters.pitch_cents = 1200.0F;
    stress_parameters.pitch_decay = 0.95F;
    stress_parameters.response = 8U;
    stress_parameters.mod_rate_hz = 8.0F;
    stress_parameters.mod_depth = 1.0F;
    stress_parameters.high_cut_hz = 18000.0F;
    stress_parameters.low_cut_hz = 2000.0F;
    stress_parameters.spillover = true;

    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Reverse Reverb benchmark; 48 kHz stereo, "
              << kFramesPerCallback << " frames/callback, "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks per profile. Callback deadline="
              << kCallbackDeadlineNanoseconds / 1.0e6
              << " ms; load is host CPU time as a percent of that budget, not "
                 "target-device performance or Fender DSP parity.\n";
    report({"project-default", default_parameters});
    report({"stress-max-response-pitch-mod-feedback", stress_parameters});
    return 0;
}
