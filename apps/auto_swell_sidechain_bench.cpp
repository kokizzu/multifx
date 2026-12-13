#include "tabletfx/effects/auto_swell.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <span>
#include <vector>

namespace {

constexpr std::uint32_t kSampleRate = 48000U;
constexpr std::size_t kFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNs = 1.0e9 * static_cast<double>(kFrames) /
                               static_cast<double>(kSampleRate);

std::atomic<std::size_t> allocation_count{0U};

struct Profile {
    double p50_percent = 0.0;
    double p95_percent = 0.0;
    double p99_percent = 0.0;
    double p999_percent = 0.0;
    double maximum_percent = 0.0;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
};

double percentile(const std::vector<double>& sorted, std::size_t percentile_value) {
    const std::size_t index = std::min(
        sorted.size() - 1U,
        (sorted.size() * percentile_value + 999U) / 1000U - 1U);
    return sorted[index];
}

template <typename Process>
Profile measure(tabletfx::AutoSwell& effect,
                const std::array<float, kSamples>& source,
                Process&& process) {
    std::array<float, kSamples> audio{};
    std::vector<double> callback_percent;
    callback_percent.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    const auto run_callback = [&](bool timed) {
        std::copy(source.begin(), source.end(), audio.begin());
        const auto start = std::chrono::steady_clock::now();
        process(effect, audio);
        const auto elapsed = std::chrono::steady_clock::now() - start;
        checksum += static_cast<double>(audio[0]) + audio[17] + audio[255];
        if (timed) {
            const double elapsed_ns =
                std::chrono::duration<double, std::nano>(elapsed).count();
            callback_percent.push_back(100.0 * elapsed_ns / kDeadlineNs);
        }
    };

    effect.reset();
    for (std::size_t index = 0U; index < kWarmupCallbacks; ++index) {
        run_callback(false);
    }
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t index = 0U; index < kMeasuredCallbacks; ++index) {
        run_callback(true);
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_percent.begin(), callback_percent.end());

    Profile result;
    result.p50_percent = percentile(callback_percent, 500U);
    result.p95_percent = percentile(callback_percent, 950U);
    result.p99_percent = percentile(callback_percent, 990U);
    result.p999_percent = percentile(callback_percent, 999U);
    result.maximum_percent = callback_percent.back();
    result.deadline_misses = static_cast<std::size_t>(std::count_if(
        callback_percent.begin(), callback_percent.end(),
        [](double percent) { return percent > 100.0; }));
    result.checksum = checksum;
    if (allocations_before != allocations_after) {
        std::cerr << "Auto Swell allocated during the measured process path.\n";
        std::exit(1);
    }
    return result;
}

void print_profile(const char* name, const Profile& profile) {
    std::cout << name << "_p50_p95_p99_p99_9_max_pct="
              << profile.p50_percent << '/' << profile.p95_percent << '/'
              << profile.p99_percent << '/' << profile.p999_percent << '/'
              << profile.maximum_percent << " deadline_misses="
              << profile.deadline_misses << '/' << kMeasuredCallbacks
              << " callback_allocations=0 checksum=" << profile.checksum << '\n';
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::AutoSwellParameters parameters;
    parameters.threshold_db = -36.0F;
    parameters.attack_ms = 250.0F;
    parameters.release_ms = 250.0F;

    std::array<float, kSamples> program{};
    std::array<float, kSamples> external{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double time = static_cast<double>(frame) / kSampleRate;
        const float guitar = static_cast<float>(
            0.16 * std::sin(2.0 * 3.141592653589793 * 110.0 * time) +
            0.07 * std::sin(2.0 * 3.141592653589793 * 220.0 * time) +
            0.025 * std::sin(2.0 * 3.141592653589793 * 440.0 * time));
        const float key = static_cast<float>(
            0.32 * std::sin(2.0 * 3.141592653589793 * 73.0 * time) +
            0.12 * std::sin(2.0 * 3.141592653589793 * 146.0 * time));
        program[frame * 2U] = guitar;
        program[frame * 2U + 1U] = guitar;
        external[frame * 2U] = guitar;
        external[frame * 2U + 1U] = key;
    }

    tabletfx::AutoSwell block_input(static_cast<float>(kSampleRate), parameters);
    tabletfx::AutoSwell external_right(static_cast<float>(kSampleRate), parameters);
    std::array<float, kFrames> detector_scratch{};
    const Profile block_profile = measure(
        block_input, program,
        [](tabletfx::AutoSwell& effect, std::span<float> audio) {
            effect.process(audio, kChannels);
        });
    const Profile external_profile = measure(
        external_right, external,
        [&detector_scratch](tabletfx::AutoSwell& effect,
                            std::span<float> audio) {
            for (std::size_t frame = 0U; frame < kFrames; ++frame) {
                const std::size_t offset = frame * 2U;
                detector_scratch[frame] = audio[offset + 1U];
                audio[offset + 1U] = audio[offset];
            }
            effect.process_with_detector(audio, kChannels, detector_scratch, 1U);
        });

    std::cout << std::fixed << std::setprecision(5)
              << "AUTO_SWELL_SIDECHAIN sample_rate_hz=" << kSampleRate
              << " frames=" << kFrames << " channels=" << kChannels
              << " callback_deadline_us=" << (kDeadlineNs / 1000.0)
              << " measured_callbacks=" << kMeasuredCallbacks
              << " warmup_callbacks=" << kWarmupCallbacks
              << " auto_swell_state_bytes=" << sizeof(tabletfx::AutoSwell)
              << " added_processor_state_bytes=0"
              << " simulated_detector_scratch_bytes="
              << sizeof(float) * detector_scratch.size()
              << " additional_chain_scratch_bytes=0\n";
    print_profile("block_input", block_profile);
    print_profile("external_right", external_profile);
    return 0;
}
