#include "tabletfx/effects/rock_box_boost.hpp"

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
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineUs =
    static_cast<double>(kFramesPerCallback) * 1'000'000.0 / kSampleRate;

bool g_track_process_allocations = false;
std::size_t g_process_allocations = 0U;

using Block = std::array<float, kSamplesPerCallback>;

struct Profile {
    const char* name;
    tabletfx::RockBoxBoostParameters parameters;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double percent_of_deadline(double microseconds) {
    return 100.0 * microseconds / kCallbackDeadlineUs;
}

Block make_input() {
    Block input{};
    constexpr float kTwoPi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float guitar = 0.18F * std::sin(kTwoPi * 110.0F * time) +
                             0.11F * std::sin(kTwoPi * 330.0F * time) +
                             0.07F * std::sin(kTwoPi * 660.0F * time) +
                             0.035F * std::sin(kTwoPi * 1'320.0F * time);
        input[frame * kChannels] = guitar;
        input[frame * kChannels + 1U] = guitar * 0.91F;
    }
    return input;
}

bool run_profile(const Profile& profile, const Block& input) {
    tabletfx::RockBoxBoost effect(kSampleRate, profile.parameters);
    Block block{};
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = input;
        g_process_allocations = 0U;
        const auto start = std::chrono::steady_clock::now();
        g_track_process_allocations = true;
        effect.process(block, kChannels);
        g_track_process_allocations = false;
        const auto finish = std::chrono::steady_clock::now();
        process_allocations += g_process_allocations;

        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations.push_back(elapsed);
            deadline_misses += elapsed > kCallbackDeadlineUs ? 1U : 0U;
        }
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
              << kCallbackDeadlineUs
              << " native_state_bytes=" << effect.memory_bytes()
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " p50_percent=" << percent_of_deadline(p50)
              << " p95_percent=" << percent_of_deadline(p95)
              << " p99_percent=" << percent_of_deadline(p99)
              << " p99_9_percent=" << percent_of_deadline(p999)
              << " max_percent=" << percent_of_deadline(maximum)
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && process_allocations == 0U;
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
    tabletfx::RockBoxBoostParameters defaults;
    tabletfx::RockBoxBoostParameters medium;
    medium.boost_db = 8.4F;
    medium.level_db = -4.5F;
    medium.smoothing_ms = 73.0F;
    tabletfx::RockBoxBoostParameters maximum;
    maximum.boost_db = 24.0F;
    maximum.level_db = 12.0F;
    maximum.smoothing_ms = 1000.0F;

    const Block input = make_input();
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Rock Box Boost isolated DSP benchmark; "
              << "48 kHz stereo, 128-frame callbacks (2.6667 ms budget), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks per profile. CPU values are processor "
              << "time as a percentage of one callback deadline, not total-chain "
              << "or device latency.\n";

    const bool defaults_ok = run_profile({"project-default", defaults}, input);
    const bool medium_ok = run_profile({"representative-edit", medium}, input);
    const bool maximum_ok = run_profile({"maximum-controls", maximum}, input);
    return defaults_ok && medium_ok && maximum_ok ? 0 : 1;
}
