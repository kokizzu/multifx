#include "tabletfx/effects/dattorro_reverb.hpp"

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

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr std::size_t kBypassExcitationCallbacks = 750U;
constexpr std::size_t kBypassDecayCallbacks = 4500U;
constexpr std::size_t kBypassWarmupCallbacks = 500U;
constexpr std::size_t kBypassMeasuredCallbacks = 8000U;
constexpr std::size_t kTailObserveCallbacks = 480U;
constexpr float kDecayedTailPeakThreshold = 1.0e-5F;
constexpr double kDeadlineUs =
    static_cast<double>(kBlockFrames) * 1'000'000.0 / kSampleRate;
constexpr double kTwoPi = 6.28318530717958647692;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    std::string_view name;
    tabletfx::DattorroReverbParameters parameters;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

void prepare_guitar(std::array<float, kBlockSamples>& block,
                    std::size_t callback) {
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double absolute_frame =
            static_cast<double>(callback) * kBlockFrames + frame;
        const double time = absolute_frame / kSampleRate;
        const float left = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.06 * std::sin(kTwoPi * 329.63 * time) +
            0.025 * std::sin(kTwoPi * 659.25 * time));
        block[frame * 2U] = left;
        block[frame * 2U + 1U] = left * 0.87F;
    }
}

std::size_t measure_wet_onset(tabletfx::DattorroReverbParameters parameters) {
    parameters.mix_percent = 100.0F;
    tabletfx::DattorroReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> impulse(48000U, 0.0F);
    impulse[0] = 0.8F;
    effect.process(impulse, 1U);
    for (std::size_t index = 0U; index < impulse.size(); ++index) {
        if (std::abs(impulse[index]) > 1.0e-8F) return index;
    }
    return impulse.size();
}

bool measure_bypassed_after_tail(const Profile& profile) {
    tabletfx::DattorroReverb effect(kSampleRate, kChannels,
                                    profile.parameters);
    std::array<float, kBlockSamples> block{};

    // Excite the tank with a representative steady guitar signal, then let
    // the tail decay through the public bypass path before timing it.
    for (std::size_t callback = 0U;
         callback < kBypassExcitationCallbacks; ++callback) {
        prepare_guitar(block, callback);
        effect.process(block, kChannels);
    }
    float decayed_tail_peak = 0.0F;
    for (std::size_t callback = 0U;
         callback < kBypassDecayCallbacks; ++callback) {
        block.fill(0.0F);
        effect.process_bypassed(block, kChannels);
        if (callback + kTailObserveCallbacks >= kBypassDecayCallbacks) {
            for (const float sample : block) {
                decayed_tail_peak = std::max(decayed_tail_peak,
                                              std::abs(sample));
            }
        }
    }

    std::vector<double> durations_us;
    durations_us.reserve(kBypassMeasuredCallbacks);
    std::size_t allocation_count = 0U;
    std::size_t deadline_misses = 0U;
    bool finite_output = true;
    double checksum = 0.0;
    for (std::size_t callback = 0U;
         callback < kBypassWarmupCallbacks + kBypassMeasuredCallbacks;
         ++callback) {
        block.fill(0.0F);
        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        effect.process_bypassed(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const auto callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);
        if (callback >= kBypassWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations_us.push_back(elapsed);
            allocation_count += callback_allocations;
            if (elapsed > kDeadlineUs) ++deadline_misses;
        }
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += sample;
        }
    }
    std::sort(durations_us.begin(), durations_us.end());
    const double p50 = percentile(durations_us, 0.50);
    const double p95 = percentile(durations_us, 0.95);
    const double maximum = durations_us.back();
    const auto budget_percent = [](double duration_us) {
        return 100.0 * duration_us / kDeadlineUs;
    };
    const bool tail_decayed = decayed_tail_peak < kDecayedTailPeakThreshold;

    std::cout << "profile=" << profile.name
              << " path=process_bypassed_after_tail"
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " deadline_us=" << std::fixed << std::setprecision(3)
              << kDeadlineUs
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " excitation_seconds="
              << (static_cast<double>(kBypassExcitationCallbacks) *
                  static_cast<double>(kBlockFrames) / kSampleRate)
              << " decay_seconds="
              << (static_cast<double>(kBypassDecayCallbacks) *
                  static_cast<double>(kBlockFrames) / kSampleRate)
              << " tail_observed_peak=" << decayed_tail_peak
              << " tail_decayed=" << (tail_decayed ? "true" : "false")
              << " process_operator_new_allocations=" << allocation_count
              << " p50_us=" << p50
              << " p50_deadline_percent=" << budget_percent(p50)
              << " p95_us=" << p95
              << " p95_deadline_percent=" << budget_percent(p95)
              << " max_us=" << maximum
              << " max_deadline_percent=" << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << kBypassMeasuredCallbacks
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return tail_decayed && finite_output && allocation_count == 0U &&
           deadline_misses < kBypassMeasuredCallbacks;
}

bool run_profile(const Profile& profile) {
    tabletfx::DattorroReverb effect(kSampleRate, kChannels,
                                    profile.parameters);
    std::array<float, kBlockSamples> block{};
    std::vector<double> durations_us;
    durations_us.reserve(kMeasuredCallbacks);
    std::size_t allocation_count = 0U;
    std::size_t deadline_misses = 0U;
    bool finite_output = true;
    double checksum = 0.0;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        prepare_guitar(block, callback);
        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const auto callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);
        if (callback >= kWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations_us.push_back(elapsed);
            allocation_count += callback_allocations;
            if (elapsed > kDeadlineUs) ++deadline_misses;
        }
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += sample;
        }
    }

    std::sort(durations_us.begin(), durations_us.end());
    const auto budget_percent = [](double duration_us) {
        return 100.0 * duration_us / kDeadlineUs;
    };
    const double p50 = percentile(durations_us, 0.50);
    const double p95 = percentile(durations_us, 0.95);
    const double maximum = durations_us.back();
    const std::size_t wet_onset = measure_wet_onset(profile.parameters);

    std::cout << "profile=" << profile.name
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " deadline_us=" << std::fixed << std::setprecision(3)
              << kDeadlineUs
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " dry_latency_frames=0"
              << " wet_impulse_onset_frames=" << wet_onset
              << " wet_impulse_onset_threshold=1e-8"
              << " wet_impulse_onset_ms="
              << (1000.0 * static_cast<double>(wet_onset) / kSampleRate)
              << " process_operator_new_allocations=" << allocation_count
              << " p50_us=" << p50
              << " p50_deadline_percent=" << budget_percent(p50)
              << " p95_us=" << p95
              << " p95_deadline_percent=" << budget_percent(p95)
              << " max_us=" << maximum
              << " max_deadline_percent=" << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    const bool bypass_ok = measure_bypassed_after_tail(profile);
    return finite_output && allocation_count == 0U && wet_onset < 48000U &&
           deadline_misses < kMeasuredCallbacks && bypass_ok;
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
    tabletfx::DattorroReverbParameters room;
    tabletfx::DattorroReverbParameters plate = room;
    plate.mode = tabletfx::DattorroReverbMode::Plate;
    tabletfx::DattorroReverbParameters large = room;
    large.mode = tabletfx::DattorroReverbMode::Large;

    std::cout << "Project-authored Dattorro-style reverb benchmark; 48 kHz "
              << "stereo, " << kBlockFrames
              << "-frame callbacks (2.667 ms budget), "
              << kWarmupCallbacks << " warmup and " << kMeasuredCallbacks
              << " measured callbacks per mode. CPU time is isolated processor "
                 "call time; measurements are host-specific.\n";
    const bool room_ok = run_profile({"room", room});
    const bool plate_ok = run_profile({"plate", plate});
    const bool large_ok = run_profile({"large", large});
    return room_ok && plate_ok && large_ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
