#include "tabletfx/effects/fractal_reverse_delay.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <cstdlib>
#include <new>
#include <span>
#include <vector>

namespace {
bool count_allocations = false;
std::size_t allocation_count = 0U;

double percentile(std::vector<double>& sorted, double p) {
    std::sort(sorted.begin(), sorted.end());
    const auto index = static_cast<std::size_t>(
        p * static_cast<double>(sorted.size() - 1U));
    return sorted[index];
}
} // namespace

void* operator new(std::size_t size) {
    if (count_allocations) {
        ++allocation_count;
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations) {
        ++allocation_count;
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
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t channels = 2U;
    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t measured_callbacks = 20000U;
    constexpr std::size_t warmup_callbacks = 2000U;
    constexpr auto callback_budget_ns =
        static_cast<double>(block_frames) * 1.0e9 / sample_rate;

    auto run_profile = [&](const char* name,
                           tabletfx::FractalReverseDelayParameters parameters) {
        tabletfx::FractalReverseDelay effect(sample_rate, parameters);
        std::vector<float> audio(block_frames * channels, 0.0F);
        for (std::size_t index = 0U; index < audio.size(); ++index) {
            audio[index] = 0.2F * std::sin(static_cast<float>(index) * 0.031F);
        }
        for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
            effect.process(audio, static_cast<std::uint16_t>(channels));
        }

        std::vector<double> callback_cpu_percent;
        callback_cpu_percent.reserve(measured_callbacks);
        allocation_count = 0U;
        count_allocations = true;
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            const auto start = std::chrono::steady_clock::now();
            effect.process(audio, static_cast<std::uint16_t>(channels));
            const auto end = std::chrono::steady_clock::now();
            const double elapsed_ns =
                std::chrono::duration<double, std::nano>(end - start).count();
            callback_cpu_percent.push_back(elapsed_ns / callback_budget_ns * 100.0);
        }
        count_allocations = false;

        auto sorted = callback_cpu_percent;
        const double p50 = percentile(sorted, 0.50);
        sorted = callback_cpu_percent;
        const double p95 = percentile(sorted, 0.95);
        sorted = callback_cpu_percent;
        const double p99 = percentile(sorted, 0.99);
        sorted = callback_cpu_percent;
        const double p999 = percentile(sorted, 0.999);
        const double maximum = *std::max_element(callback_cpu_percent.begin(),
                                                  callback_cpu_percent.end());
        const auto misses = std::count_if(
            callback_cpu_percent.begin(), callback_cpu_percent.end(),
            [](double value) { return value >= 100.0; });

        std::cout << "profile=" << name
                  << " time_ms=" << parameters.time_ms
                  << " crossfade_ms=" << effect.parameters().crossfade_ms
                  << " memory_bytes=" << effect.memory_bytes()
                  << " wet_latency_ms="
                  << static_cast<double>(effect.wet_latency_frames()) * 1000.0 /
                         sample_rate
                  << " process_allocations=" << allocation_count << '\n'
                  << "cpu_percent_p50=" << p50 << " p95=" << p95
                  << " p99=" << p99 << " p99.9=" << p999
                  << " max=" << maximum << " deadline_misses=" << misses << '/'
                  << measured_callbacks << '\n';
    };

    std::cout << "Fractal-inspired Reverse Delay benchmark\n"
              << "sample_rate_hz=" << sample_rate
              << " channels=" << channels
              << " block_frames=" << block_frames
              << " callback_budget_ms=" << callback_budget_ns / 1.0e6
              << " warmup_callbacks=" << warmup_callbacks << '\n';
    tabletfx::FractalReverseDelayParameters defaults;
    run_profile("default", defaults);
    auto worst_case = defaults;
    worst_case.time_ms = 2000.0F;
    worst_case.crossfade_ms = 1000.0F;
    worst_case.feedback = 0.85F;
    worst_case.mix = 1.0F;
    run_profile("max-window-max-overlap", worst_case);
    return 0;
}
