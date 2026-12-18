#include "tabletfx/effects/three_band_drive.hpp"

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

constexpr float kSampleRateHz = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNanoseconds =
    static_cast<double>(kFramesPerCallback) * 1'000'000'000.0 /
    static_cast<double>(kSampleRateHz);

std::atomic<bool> g_count_allocations{false};
std::atomic<std::size_t> g_process_allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kDeadlineNanoseconds;
}

bool run_benchmark() {
    tabletfx::ThreeBandDrive effect(kSampleRateHz, kChannels);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.8F;
    parameters.high_drive = 2.2F;
    effect.set_parameters(parameters);

    std::array<float, kSamplesPerCallback> input{};
    std::array<float, kSamplesPerCallback> block{};
    constexpr float kTwoPi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float phase = static_cast<float>(frame) * kTwoPi * 110.0F /
                            kSampleRateHz;
        const float sample = 0.22F * std::sin(phase) +
                             0.08F * std::sin(phase * 3.0F);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = sample * 0.93F;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        g_count_allocations.store(true, std::memory_order_relaxed);
        effect.process(block, kChannels);
        g_count_allocations.store(false, std::memory_order_relaxed);
        const auto finish = std::chrono::steady_clock::now();

        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed = std::chrono::duration<double, std::nano>(
                finish - start).count();
            durations.push_back(elapsed);
            allocations += g_process_allocations.load(std::memory_order_relaxed);
            deadline_misses += elapsed > kDeadlineNanoseconds ? 1U : 0U;
        }
        g_process_allocations.store(0U, std::memory_order_relaxed);
    }

    std::sort(durations.begin(), durations.end());
    const double p50_ns = percentile(durations, 0.50);
    const double p95_ns = percentile(durations, 0.95);
    const double p99_ns = percentile(durations, 0.99);
    const double p999_ns = percentile(durations, 0.999);
    const double maximum_ns = durations.back();
    const double p99_percent = percent_of_deadline(p99_ns);
    std::cout << std::fixed << std::setprecision(4)
              << "ThreeBandDrive isolated native benchmark; 48 kHz stereo, "
              << "128 frames; callback deadline="
              << kDeadlineNanoseconds / 1'000'000.0 << " ms\n"
              << "object_state_bytes=" << effect.memory_bytes()
              << " fixed_audio_path_latency_frames=0"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_allocations=" << allocations
              << " deadline_misses=" << deadline_misses
              << " callback_p50_us=" << p50_ns / 1000.0
              << " p50_deadline_percent=" << percent_of_deadline(p50_ns)
              << " callback_p95_us=" << p95_ns / 1000.0
              << " p95_deadline_percent=" << percent_of_deadline(p95_ns)
              << " callback_p99_us=" << p99_ns / 1000.0
              << " p99_deadline_percent=" << p99_percent
              << " callback_p99_9_us=" << p999_ns / 1000.0
              << " p99_9_deadline_percent=" << percent_of_deadline(p999_ns)
              << " callback_max_us=" << maximum_ns / 1000.0
              << " max_deadline_percent=" << percent_of_deadline(maximum_ns)
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n'
              << "aliasing_note=nonlinear shaping is not oversampled; alias "
              << "products are possible\n";
    return allocations == 0U && deadline_misses == 0U && finite_output;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    return run_benchmark() ? 0 : 1;
}
