#include "tabletfx/effects/hall_reverb.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"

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
#include <span>
#include <string_view>

namespace {

using Clock = std::chrono::steady_clock;

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * static_cast<std::size_t>(kChannels);
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

std::atomic<std::size_t> process_allocations{0U};

double percentile(const std::array<double, kMeasuredCallbacks>& sorted,
                  double fraction) {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

void fill_input(std::array<float, kSamplesPerCallback>& block,
                std::size_t callback) noexcept {
    const float start_sample =
        static_cast<float>(callback * kFramesPerCallback);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float sample_index = start_sample + static_cast<float>(frame);
        const float left_phase =
            2.0F * 3.14159265358979323846F * 110.0F * sample_index / kSampleRate;
        const float right_phase =
            2.0F * 3.14159265358979323846F * 165.0F * sample_index / kSampleRate;
        block[frame * 2U] = 0.25F * std::sin(left_phase);
        block[frame * 2U + 1U] = 0.2F * std::sin(right_phase);
    }
}

template <typename Factory>
bool run_profile(std::string_view effect_name, std::string_view profile,
                 bool enabled, float offset_points, Factory&& make_effect) {
    auto effect = make_effect(enabled, offset_points);
    std::array<float, kSamplesPerCallback> block{};
    std::array<double, kMeasuredCallbacks> elapsed_nanoseconds{};
    std::size_t allocation_count = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(block, callback);
        effect.process(block, kChannels);
    }

    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        fill_input(block, callback + kWarmupCallbacks);
        const auto allocations_before =
            process_allocations.load(std::memory_order_relaxed);
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const auto stop = Clock::now();
        allocation_count += process_allocations.load(std::memory_order_relaxed) -
                            allocations_before;
        const double duration_ns =
            std::chrono::duration<double, std::nano>(stop - start).count();
        elapsed_nanoseconds[callback] = duration_ns;
        deadline_misses += duration_ns > kCallbackDeadlineNs ? 1U : 0U;
        for (float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    const auto percent = [](double nanoseconds) {
        return 100.0 * nanoseconds / kCallbackDeadlineNs;
    };
    std::cout << effect_name << " / " << profile
              << " global_mix_enabled=" << (enabled ? "true" : "false")
              << " offset_pp=" << offset_points
              << " callbacks=" << kMeasuredCallbacks
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " channels=" << kChannels
              << " block_frames=" << kFramesPerCallback
              << " callback_budget_us=" << kCallbackDeadlineNs / 1.0e3
              << " state_bytes=" << effect.memory_bytes()
              << " process_allocations=" << allocation_count
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " p50_percent=" << percent(percentile(elapsed_nanoseconds, 0.50))
              << " p95_percent=" << percent(percentile(elapsed_nanoseconds, 0.95))
              << " p99_percent=" << percent(percentile(elapsed_nanoseconds, 0.99))
              << " p99_9_percent=" << percent(percentile(elapsed_nanoseconds, 0.999))
              << " max_percent=" << percent(elapsed_nanoseconds.back())
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && allocation_count == 0U;
}

template <typename Factory>
bool run_effect(std::string_view name, Factory&& make_effect) {
    bool passed = true;
    passed = run_profile(name, "default", false, 0.0F, make_effect) && passed;
    passed = run_profile(name, "+20pp-stored-disabled", false, 20.0F,
                         make_effect) && passed;
    passed = run_profile(name, "+20pp-enabled", true, 20.0F, make_effect) && passed;
    passed = run_profile(name, "-20pp-enabled", true, -20.0F, make_effect) && passed;
    return passed;
}

}  // namespace

void* operator new(std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Fractal-family Global Mix configuration benchmark; "
                 "isolated effect-call cost, not Fractal DSP or device timing.\n";

    const bool plex_ok = run_effect(
        "Plex Matrix Delay", [](bool enabled, float offset) {
            tabletfx::PlexDelayParameters parameters;
            parameters.global_mix_enabled = enabled;
            parameters.global_mix_offset_percentage_points = offset;
            return tabletfx::PlexDelay(kSampleRate, 2000.0F, parameters);
        });
    const bool ten_tap_ok = run_effect(
        "Ten-Tap Delay", [](bool enabled, float offset) {
            tabletfx::TenTapDelayParameters parameters;
            parameters.global_mix_enabled = enabled;
            parameters.global_mix_offset = offset;
            return tabletfx::TenTapDelay(kSampleRate, kChannels, 2000.0F,
                                         parameters);
        });
    const bool hall_ok = run_effect(
        "Hall Reverb", [](bool enabled, float offset) {
            tabletfx::HallReverbParameters parameters;
            parameters.global_mix_enabled = enabled;
            parameters.global_mix_offset = offset;
            return tabletfx::HallReverb(kSampleRate, kChannels, parameters);
        });

    return plex_ok && ten_tap_ok && hall_ok ? 0 : 1;
}
