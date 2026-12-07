#include "tabletfx/effects/prime_drum_machine.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <span>
#include <utility>

namespace {

using tabletfx::effects::DrumMachine;
using tabletfx::effects::DrumMachineParameters;

std::atomic<std::size_t> allocation_count{0U};

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 10000U;
constexpr std::size_t kCountInBarCallbacks = 750U;
constexpr double kDeadlineNanoseconds =
    static_cast<double>(kFramesPerCallback) / kSampleRate * 1.0e9;

template <std::size_t N>
double percentile(const std::array<double, N>& sorted,
                  const double fraction) {
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(fraction * sorted.size()) - 1.0));
    return sorted[index];
}

void render_callback(DrumMachine& effect,
                     std::array<float, kFramesPerCallback * kChannels>& block) {
    effect.process(block, kChannels);
}

double deadline_percent(const double duration_ns) {
    return duration_ns / kDeadlineNanoseconds * 100.0;
}

struct FirstBarProfile {
    std::array<double, kCountInBarCallbacks> durations_ns{};
    std::size_t memory_bytes = 0U;
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
};

struct ContinuousProfile {
    std::array<double, kMeasuredCallbacks> durations_ns{};
    std::size_t memory_bytes = 0U;
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
};

FirstBarProfile measure_first_bar(
    const DrumMachineParameters& parameters,
    const std::array<float, kFramesPerCallback * kChannels>& input,
    const bool count_in) {
    DrumMachine effect(kSampleRate, kChannels, parameters);
    effect.set_running(true);
    std::array<float, kFramesPerCallback * kChannels> block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = input;
        render_callback(effect, block);
    }

    effect.reset();
    if (count_in) {
        effect.start_with_count_in();
    } else {
        effect.set_running(true);
    }

    FirstBarProfile profile;
    profile.memory_bytes = effect.memory_bytes();
    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U;
         callback < kCountInBarCallbacks; ++callback) {
        block = input;
        const auto begin = std::chrono::steady_clock::now();
        render_callback(effect, block);
        const auto end = std::chrono::steady_clock::now();
        profile.durations_ns[callback] =
            std::chrono::duration<double, std::nano>(end - begin).count();
        if (profile.durations_ns[callback] >= kDeadlineNanoseconds) {
            ++profile.deadline_misses;
        }
    }
    profile.process_allocations =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(profile.durations_ns.begin(), profile.durations_ns.end());
    return profile;
}

ContinuousProfile measure_continuous(
    const DrumMachineParameters& parameters,
    const std::array<float, kFramesPerCallback * kChannels>& input) {
    DrumMachine effect(kSampleRate, kChannels, parameters);
    effect.set_running(true);
    std::array<float, kFramesPerCallback * kChannels> block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        block = input;
        render_callback(effect, block);
    }

    ContinuousProfile profile;
    profile.memory_bytes = effect.memory_bytes();
    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        block = input;
        const auto begin = std::chrono::steady_clock::now();
        render_callback(effect, block);
        const auto end = std::chrono::steady_clock::now();
        const double duration =
            std::chrono::duration<double, std::nano>(end - begin).count();
        profile.durations_ns[callback] = duration;
        if (duration >= kDeadlineNanoseconds) {
            ++profile.deadline_misses;
        }
    }
    profile.process_allocations =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(profile.durations_ns.begin(), profile.durations_ns.end());
    return profile;
}

}  // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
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
    DrumMachineParameters parameters;
    parameters.mix = 0.6F;
    parameters.groove = 0.5F;
    parameters.reverb = 0.2F;
    parameters.drive = 0.15F;
    std::array<float, kFramesPerCallback * kChannels> input{};
    input.fill(0.1F);
    const ContinuousProfile continuous = measure_continuous(parameters, input);
    auto auto_fill_parameters = parameters;
    auto_fill_parameters.auto_fill = true;
    auto_fill_parameters.auto_fill_rate_bars = 4U;
    const ContinuousProfile auto_fill =
        measure_continuous(auto_fill_parameters, input);
    const FirstBarProfile immediate_first_bar =
        measure_first_bar(parameters, input, false);
    const FirstBarProfile count_in_first_bar =
        measure_first_bar(parameters, input, true);

    std::printf("HeadRush Prime project-authored drum machine benchmark\n");
    std::printf("sample_rate=%.0f channels=%u block_frames=%zu callbacks=%zu "
                "input_restore=outside_timed_region\n",
                kSampleRate, static_cast<unsigned>(kChannels),
                kFramesPerCallback, kMeasuredCallbacks);
    for (const auto& [name, profile] : {
             std::pair{"default", &continuous},
             std::pair{"auto_fill_every_4_bars", &auto_fill}}) {
        std::printf("%s_callbacks=%zu owned_memory_bytes=%zu "
                    "process_allocations=%zu callback_deadline_us=%.2f "
                    "deadline_misses=%zu/%zu\n",
                    name, kMeasuredCallbacks, profile->memory_bytes,
                    profile->process_allocations,
                    kDeadlineNanoseconds / 1000.0,
                    profile->deadline_misses, kMeasuredCallbacks);
        std::printf("%s_callback_time_percent_of_deadline p50=%.3f "
                    "p95=%.3f p99=%.3f p99.9=%.3f max=%.3f\n",
                    name,
                    deadline_percent(percentile(profile->durations_ns, 0.50)),
                    deadline_percent(percentile(profile->durations_ns, 0.95)),
                    deadline_percent(percentile(profile->durations_ns, 0.99)),
                    deadline_percent(percentile(profile->durations_ns, 0.999)),
                    deadline_percent(profile->durations_ns.back()));
    }
    for (const auto& [name, profile] : {
             std::pair{"immediate_first_bar", &immediate_first_bar},
             std::pair{"count_in_first_bar", &count_in_first_bar}}) {
        std::printf("%s_callbacks=%zu owned_memory_bytes=%zu "
                    "process_allocations=%zu callback_deadline_us=%.2f "
                    "deadline_misses=%zu/%zu\n",
                    name, kCountInBarCallbacks, profile->memory_bytes,
                    profile->process_allocations,
                    kDeadlineNanoseconds / 1000.0,
                    profile->deadline_misses, kCountInBarCallbacks);
        std::printf("%s_callback_time_percent_of_deadline p50=%.3f "
                    "p95=%.3f p99=%.3f p99.9=%.3f max=%.3f\n",
                    name,
                    deadline_percent(percentile(profile->durations_ns, 0.50)),
                    deadline_percent(percentile(profile->durations_ns, 0.95)),
                    deadline_percent(percentile(profile->durations_ns, 0.99)),
                    deadline_percent(percentile(profile->durations_ns, 0.999)),
                    deadline_percent(profile->durations_ns.back()));
    }
    return continuous.process_allocations == 0U &&
                   auto_fill.process_allocations == 0U
               ? 0
               : 1;
}
