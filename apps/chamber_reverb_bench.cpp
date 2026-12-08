#include "tabletfx/effects/chamber_reverb.hpp"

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
constexpr double kDeadlineUs =
    static_cast<double>(kBlockFrames) * 1'000'000.0 / kSampleRate;
constexpr double kTwoPi = 6.28318530717958647692;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    std::string_view name;
    tabletfx::ChamberReverbParameters parameters;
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

bool run_profile(const Profile& profile) {
    tabletfx::ChamberReverb effect(kSampleRate, kChannels, profile.parameters);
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
    const double p99 = percentile(durations_us, 0.99);
    const double p999 = percentile(durations_us, 0.999);
    const double maximum = durations_us.back();

    std::cout << "profile=" << profile.name
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " deadline_us=" << std::fixed << std::setprecision(3)
              << kDeadlineUs
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " process_operator_new_allocations=" << allocation_count
              << " p50_us=" << p50
              << " p50_deadline_percent=" << budget_percent(p50)
              << " p95_us=" << p95
              << " p95_deadline_percent=" << budget_percent(p95)
              << " p99_us=" << p99
              << " p99_deadline_percent=" << budget_percent(p99)
              << " p99_9_us=" << p999
              << " p99_9_deadline_percent=" << budget_percent(p999)
              << " max_us=" << maximum
              << " max_deadline_percent=" << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && allocation_count == 0U &&
           deadline_misses < kMeasuredCallbacks;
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
    tabletfx::ChamberReverbParameters defaults;
    tabletfx::ChamberReverbParameters maximum;
    maximum.decay_seconds = 6.0F;
    maximum.pre_delay_ms = 80.0F;
    maximum.size = 1.5F;
    maximum.diffusion = 1.0F;
    maximum.early_level = 1.0F;
    maximum.late_level = 1.0F;
    maximum.early_decay = 1.0F;
    maximum.early_diffusion = 1.0F;
    maximum.early_diffusion_time_ms = 10.0F;
    maximum.late_input_mix = 1.0F;
    maximum.stereo_spacing_ms = 4.0F;
    maximum.damping_hz = 16000.0F;
    maximum.low_cut_hz = 800.0F;
    maximum.mix = 0.35F;

    std::cout << "Project-authored Chamber Reverb benchmark; 48 kHz stereo, "
              << kBlockFrames << "-frame callbacks (2.6667 ms budget), "
              << kWarmupCallbacks << " warmup and " << kMeasuredCallbacks
              << " measured callbacks per profile. Results are isolated desktop "
                 "processor-call time, not device DSP or vendor parity.\n";
    const bool default_ok = run_profile({"default", defaults});
    const bool maximum_ok = run_profile({"large-dense", maximum});
    return default_ok && maximum_ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
