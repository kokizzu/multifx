#include "tabletfx/effects/fast_hard_gate.hpp"

#include <algorithm>
#include <array>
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

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kDeadlineUs =
    static_cast<double>(kFrames) * 1'000'000.0 / kSampleRate;

bool g_track_process_allocations = false;
std::size_t g_process_allocations = 0U;

struct Profile {
    const char* name;
    tabletfx::FastHardGateParameters parameters;
    bool alternating_gate_activity;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double percent_of_deadline(double microseconds) {
    return 100.0 * microseconds / kDeadlineUs;
}

std::array<float, kSamples> make_input(bool alternating_gate_activity) {
    std::array<float, kSamples> input{};
    constexpr float kTwoPi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float phase = static_cast<float>(frame) * kTwoPi * 110.0F /
                            kSampleRate;
        float sample = 0.20F * std::sin(phase) +
                       0.07F * std::sin(3.0F * phase);
        if (alternating_gate_activity && (frame % 64U) >= 32U) {
            sample *= 0.025F;
        }
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = sample * 0.91F;
    }
    return input;
}

bool run_profile(const Profile& profile) {
    tabletfx::FastHardGate effect(kSampleRate, profile.parameters);
    const auto input = make_input(profile.alternating_gate_activity);
    std::array<float, kSamples> block{};
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        g_track_process_allocations = true;
        effect.process(block, kChannels);
        g_track_process_allocations = false;
        const auto finish = std::chrono::steady_clock::now();

        for (const float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations.push_back(elapsed);
            process_allocations += g_process_allocations;
            deadline_misses += elapsed > kDeadlineUs ? 1U : 0U;
        }
        g_process_allocations = 0U;
    }

    std::sort(durations.begin(), durations.end());
    const double p50 = percentile(durations, 0.50);
    const double p95 = percentile(durations, 0.95);
    const double p99 = percentile(durations, 0.99);
    const double p999 = percentile(durations, 0.999);
    const double maximum = durations.back();

    std::cout << "profile=" << profile.name
              << " sample_rate_hz=48000 block_frames=128 channels=2"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_us=" << std::fixed << std::setprecision(4)
              << kDeadlineUs
              << " processor_state_bytes=" << effect.memory_bytes()
              << " fixed_audio_path_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_percent=" << percent_of_deadline(p50)
              << " p95_percent=" << percent_of_deadline(p95)
              << " p99_percent=" << percent_of_deadline(p99)
              << " p99_9_percent=" << percent_of_deadline(p999)
              << " max_percent=" << percent_of_deadline(maximum)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && process_allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_track_process_allocations) ++g_process_allocations;
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_track_process_allocations) ++g_process_allocations;
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::FastHardGateParameters defaults;

    tabletfx::FastHardGateParameters transition_stress;
    transition_stress.threshold_db = -35.0F;
    transition_stress.floor_db = -72.0F;
    transition_stress.hysteresis_db = 2.0F;
    transition_stress.attack_ms = 0.05F;
    transition_stress.hold_ms = 0.0F;
    transition_stress.release_ms = 1.0F;

    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Fast Hard Gate isolated DSP benchmark; "
              << "48 kHz stereo, 128 frames (2.6667 ms callback), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. CPU values are percent of one callback "
              << "deadline, not total-chain or device latency.\n";

    const bool defaults_ok = run_profile(
        {"project-default", defaults, false});
    const bool stress_ok = run_profile(
        {"transition-stress", transition_stress, true});
    return defaults_ok && stress_ok ? 0 : 1;
}
