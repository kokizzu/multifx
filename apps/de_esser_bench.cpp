#include "tabletfx/effects/de_esser.hpp"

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
#include <numeric>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kPi = 3.14159265358979323846;
constexpr double kDeadlineUs =
    static_cast<double>(kFrames) * 1'000'000.0 / kSampleRate;
constexpr std::array<double, 8U> kFricativeFrequencies{
    5100.0, 5400.0, 6000.0, 6300.0,
    6600.0, 6900.0, 7200.0, 7500.0,
};

bool g_track_process_allocations = false;
std::size_t g_process_allocations = 0U;

struct Profile {
    const char* name;
    tabletfx::effects::DeEsserParameters parameters;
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

std::array<float, kSamples> make_input(std::size_t first_frame) {
    std::array<float, kSamples> input{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double absolute_frame = static_cast<double>(first_frame + frame);
        const double phase = 2.0 * kPi * 150.0 * absolute_frame / kSampleRate;
        double sample = 0.16 * std::sin(phase);
        for (std::size_t harmonic = 2U; harmonic <= 16U; ++harmonic) {
            sample += 0.16 / static_cast<double>(harmonic) *
                      std::sin(phase * static_cast<double>(harmonic));
        }
        for (const double frequency_hz : kFricativeFrequencies) {
            sample += 0.045 * std::sin(
                2.0 * kPi * frequency_hz * absolute_frame / kSampleRate);
        }
        input[frame * kChannels] = static_cast<float>(sample);
        input[frame * kChannels + 1U] = static_cast<float>(sample * 0.83);
    }
    return input;
}

bool run_profile(const Profile& profile) {
    tabletfx::effects::DeEsser effect(kSampleRate, kChannels,
                                      profile.parameters);
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        auto block = make_input(callback * kFrames);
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
    const double average = std::accumulate(
        durations.begin(), durations.end(), 0.0) /
        static_cast<double>(durations.size());
    const double p50 = percentile(durations, 0.50);
    const double p95 = percentile(durations, 0.95);
    const double p99 = percentile(durations, 0.99);
    const double p999 = percentile(durations, 0.999);
    const double maximum = durations.back();

    std::cout << "profile=" << profile.name
              << " source=synthetic_voiced_fricative"
              << " sample_rate_hz=48000 block_frames=128 channels=2"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_us=" << std::fixed << std::setprecision(4)
              << kDeadlineUs
              << " processor_state_bytes=" << effect.memory_bytes()
              << " fixed_audio_path_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " average_percent=" << percent_of_deadline(average)
              << " p50_percent=" << percent_of_deadline(p50)
              << " p95_percent=" << percent_of_deadline(p95)
              << " p99_percent=" << percent_of_deadline(p99)
              << " p99_9_percent=" << percent_of_deadline(p999)
              << " max_percent=" << percent_of_deadline(maximum)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && process_allocations == 0U && deadline_misses == 0U;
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
    tabletfx::effects::DeEsserParameters defaults;
    tabletfx::effects::DeEsserParameters maximum_reduction;
    maximum_reduction.detector_frequency_hz = 6500.0F;
    maximum_reduction.detector_q = 1.5F;
    maximum_reduction.threshold_dbfs =
        tabletfx::effects::DeEsser::kMinimumThresholdDbfs;
    maximum_reduction.max_reduction_db =
        tabletfx::effects::DeEsser::kMaximumReductionDb;
    maximum_reduction.attack_ms =
        tabletfx::effects::DeEsser::kMinimumAttackMs;
    maximum_reduction.release_ms =
        tabletfx::effects::DeEsser::kMinimumReleaseMs;

    std::cout << "Project-authored De-Esser isolated DSP benchmark; "
              << "48 kHz stereo, 128-frame (2.6667 ms) callbacks; "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. Percentages are processor time divided "
              << "by one callback deadline, not total-device CPU.\n";
    const bool defaults_ok = run_profile({"project-default", defaults});
    const bool maximum_ok = run_profile({"maximum-reduction", maximum_reduction});
    return defaults_ok && maximum_ok ? 0 : 1;
}
