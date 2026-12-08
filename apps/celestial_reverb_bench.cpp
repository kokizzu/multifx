#include "tabletfx/effects/celestial_reverb.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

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
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;
constexpr double kTwoPi = 6.28318530717958647692;

using Block = std::array<float, kFramesPerCallback * kChannels>;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    std::string_view name;
    tabletfx::CelestialReverbParameters parameters;
    bool bypassed = false;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kCallbackDeadlineNs;
}

void prepare_guitar(Block& block, std::size_t callback) {
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double absolute_frame = static_cast<double>(
            callback * kFramesPerCallback + frame);
        const double time = absolute_frame / kSampleRate;
        const float sample = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.07 * std::sin(kTwoPi * 659.0 * time) +
            0.025 * std::sin(kTwoPi * 2637.0 * time));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample * 0.87F;
    }
}

void process_profile_block(tabletfx::CelestialReverb& effect,
                            const Profile& profile, Block& block) {
    if (profile.bypassed) {
        effect.process_bypassed(block, kChannels);
    } else {
        effect.process(block, kChannels);
    }
}

bool run_profile(const Profile& profile) {
    tabletfx::CelestialReverb effect(
        kSampleRate, kChannels, profile.parameters);
    Block block{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_guitar(block, callback);
        effect.process(block, kChannels);
    }

    double first_bypass_callback_percent = 0.0;
    if (profile.bypassed) {
        block.fill(0.0F);
        const auto begin = std::chrono::steady_clock::now();
        effect.process_bypassed(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        first_bypass_callback_percent = percent_of_deadline(
            std::chrono::duration<double, std::nano>(end - begin).count());
        for (std::size_t callback = 1U; callback < kWarmupCallbacks; ++callback) {
            block.fill(0.0F);
            effect.process_bypassed(block, kChannels);
        }
    }

    std::vector<double> timings_ns;
    timings_ns.reserve(kMeasuredCallbacks);
    std::size_t allocation_count = 0U;
    double checksum = 0.0;
    bool finite_output = true;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        if (profile.bypassed) {
            block.fill(0.0F);
        } else {
            prepare_guitar(block, callback + kWarmupCallbacks);
        }
        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto begin = std::chrono::steady_clock::now();
        process_profile_block(effect, profile, block);
        const auto end = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        allocation_count += process_allocations.exchange(
            0U, std::memory_order_relaxed);
        timings_ns.push_back(
            std::chrono::duration<double, std::nano>(end - begin).count());
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }

    std::sort(timings_ns.begin(), timings_ns.end());
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(timings_ns.begin(), timings_ns.end(), [](double duration) {
            return duration > kCallbackDeadlineNs;
        }));
    double total_ns = 0.0;
    for (const double duration : timings_ns) total_ns += duration;
    const double average_ns = total_ns / static_cast<double>(timings_ns.size());

    std::cout << "profile=" << profile.name
              << " processor_state_bytes=" << effect.memory_bytes()
              << " additional_spillover_state_bytes=0"
              << " fixed_dry_latency_samples=0"
              << " first_bypass_callback_budget_share="
              << (profile.bypassed
                      ? std::to_string(first_bypass_callback_percent) + "%"
                      : "not-measured")
              << " process_operator_new_allocations=" << allocation_count
              << " measured_callbacks=" << kMeasuredCallbacks
              << std::fixed << std::setprecision(4)
              << " average=" << percent_of_deadline(average_ns) << '%'
              << " p50=" << percent_of_deadline(percentile(timings_ns, 0.50)) << '%'
              << " p95=" << percent_of_deadline(percentile(timings_ns, 0.95)) << '%'
              << " p99=" << percent_of_deadline(percentile(timings_ns, 0.99)) << '%'
              << " p99.9=" << percent_of_deadline(percentile(timings_ns, 0.999)) << '%'
              << " max=" << percent_of_deadline(timings_ns.back()) << '%'
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << " of 2.6667 ms"
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && allocation_count == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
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
    tabletfx::CelestialReverbParameters defaults;
    tabletfx::CelestialReverbParameters maximum;
    maximum.mix = 1.0F;
    maximum.decay_seconds = 12.0F;
    maximum.pitch_1_semitones = -12.0F;
    maximum.pitch_2_semitones = 12.0F;
    maximum.pitch_decay_seconds = 12.0F;
    maximum.high_cut_hz = 200.0F;
    maximum.blend = 1.0F;
    maximum.spillover = true;

    tabletfx::PolyPitchShifter pitch_latency(kSampleRate, kChannels);
    std::cout << "Project-authored Celestial-style Reverb benchmark; CPU="
              << "reported by the Make runner; sample_rate_hz=48000"
              << " channels=2 frames_per_callback=128"
              << " deadline_us=" << std::fixed << std::setprecision(4)
              << kCallbackDeadlineNs
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks_per_profile=" << kMeasuredCallbacks
              << " wet_pitch_shifter_algorithmic_latency_ms="
              << pitch_latency.algorithmic_latency_ms()
              << ". Percentages are isolated desktop processor time divided by "
                 "the 2.6667 ms callback budget, not target-device DSP or Fender parity.\n";

    const bool default_active = run_profile(
        {"project-default-active", defaults, false});
    const bool maximum_active = run_profile(
        {"maximum-decay-pitch-active", maximum, false});
    const bool maximum_tail = run_profile(
        {"maximum-tail-on-bypass", maximum, true});
    defaults.spillover = false;
    const bool default_off_bypass = run_profile(
        {"default-off-bypass-steady-state", defaults, true});
    return default_active && maximum_active && maximum_tail && default_off_bypass
        ? EXIT_SUCCESS
        : EXIT_FAILURE;
}
