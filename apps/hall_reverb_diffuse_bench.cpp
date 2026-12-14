#include "tabletfx/effects/hall_reverb.hpp"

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
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 2'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineUs =
    static_cast<double>(kBlockFrames) * 1'000'000.0 / kSampleRate;
std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    std::string_view name;
    float diffuse_percent;
    float hall_size_percent;
    float low_eq_db;
    float high_eq_db;
    bool dispersion_enabled;
    float modulation_depth_percent;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const auto index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

std::array<float, kBlockSamples> guitar_input() {
    std::array<float, kBlockSamples> audio{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double phase = 6.28318530717958647692 *
            110.0 * static_cast<double>(frame) / kSampleRate;
        audio[frame * 2U] = static_cast<float>(
            0.18 * std::sin(phase) + 0.035 * std::sin(2.0 * phase));
        audio[frame * 2U + 1U] = static_cast<float>(
            0.16 * std::sin(phase * 1.013) + 0.025 * std::sin(2.0 * phase));
    }
    return audio;
}

bool run_profile(const Profile& profile,
                 const std::array<float, kBlockSamples>& source) {
    tabletfx::HallReverbParameters parameters;
    parameters.diffuse_percent = profile.diffuse_percent;
    parameters.hall_size_percent = profile.hall_size_percent;
    parameters.low_eq_db = profile.low_eq_db;
    parameters.high_eq_db = profile.high_eq_db;
    parameters.dispersion_enabled = profile.dispersion_enabled;
    parameters.modulation_depth_percent = profile.modulation_depth_percent;
    tabletfx::HallReverb effect(kSampleRate, kChannels, parameters);
    std::array<float, kBlockSamples> block{};
    std::vector<double> durations_us;
    durations_us.reserve(kMeasuredCallbacks);
    std::size_t allocation_count = 0U;
    bool finite_output = true;
    double checksum = 0.0;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = source;
        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const std::size_t callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);
        if (callback >= kWarmupCallbacks) {
            durations_us.push_back(
                std::chrono::duration<double, std::micro>(finish - start).count());
            allocation_count += callback_allocations;
        }
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }

    std::sort(durations_us.begin(), durations_us.end());
    const auto deadline_percent = [](double duration_us) {
        return 100.0 * duration_us / kCallbackDeadlineUs;
    };
    const double p50_us = percentile(durations_us, 0.50);
    const double p95_us = percentile(durations_us, 0.95);
    const double p99_us = percentile(durations_us, 0.99);
    const double p999_us = percentile(durations_us, 0.999);
    const double maximum_us = durations_us.back();
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations_us.begin(), durations_us.end(),
                      [](double duration_us) {
                          return duration_us > kCallbackDeadlineUs;
                      }));

    std::cout << "profile=" << profile.name
              << " diffuse_percent=" << profile.diffuse_percent
              << " hall_size_percent=" << profile.hall_size_percent
              << " low_eq_db=" << profile.low_eq_db
              << " high_eq_db=" << profile.high_eq_db
              << " dispersion_enabled="
              << (profile.dispersion_enabled ? "true" : "false")
              << " modulation_depth_percent="
              << profile.modulation_depth_percent
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " deadline_us=" << std::fixed << std::setprecision(3)
              << kCallbackDeadlineUs
              << " native_effect_state_bytes=" << effect.memory_bytes()
              << " added_fixed_dry_latency_samples=0"
              << " process_operator_new_allocations=" << allocation_count
              << " p50_us=" << p50_us
              << " p50_deadline_percent=" << deadline_percent(p50_us)
              << " p95_us=" << p95_us
              << " p95_deadline_percent=" << deadline_percent(p95_us)
              << " p99_us=" << p99_us
              << " p99_deadline_percent=" << deadline_percent(p99_us)
              << " p999_us=" << p999_us
              << " p999_deadline_percent=" << deadline_percent(p999_us)
              << " max_us=" << maximum_us
              << " max_deadline_percent=" << deadline_percent(maximum_us)
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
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
    std::cout << "Project-authored complete Hall Reverb measurement; 48 kHz stereo, "
                 "128-frame callbacks (2.667 ms deadline), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks per profile. Timings are Linux processor-call "
                 "measurements, not Windows device or Fender DSP measurements.\n";
    const auto source = guitar_input();
    constexpr std::array<Profile, 12U> profiles{{
        {"default", 72.0F, 100.0F, 0.0F, 0.0F, false, 0.0F},
        {"dispersion-on", 72.0F, 100.0F, 0.0F, 0.0F, true, 0.0F},
        {"size-minimum", 72.0F, 50.0F, 0.0F, 0.0F, false, 0.0F},
        {"size-maximum", 72.0F, 150.0F, 0.0F, 0.0F, false, 0.0F},
        {"diffuse-minimum", 0.0F, 100.0F, 0.0F, 0.0F, false, 0.0F},
        {"diffuse-maximum", 90.0F, 100.0F, 0.0F, 0.0F, false, 0.0F},
        {"low-eq-minimum", 72.0F, 100.0F, -12.0F, 0.0F, false, 0.0F},
        {"low-eq-maximum", 72.0F, 100.0F, 12.0F, 0.0F, false, 0.0F},
        {"high-eq-minimum", 72.0F, 100.0F, 0.0F, -12.0F, false, 0.0F},
        {"high-eq-maximum", 72.0F, 100.0F, 0.0F, 12.0F, false, 0.0F},
        {"both-eq-maximum", 72.0F, 100.0F, 12.0F, 12.0F, false, 0.0F},
        {"modulation-maximum", 72.0F, 100.0F, 0.0F, 0.0F, false, 100.0F},
    }};
    bool okay = true;
    for (const auto& profile : profiles) {
        okay = run_profile(profile, source) && okay;
    }
    return okay ? EXIT_SUCCESS : EXIT_FAILURE;
}
