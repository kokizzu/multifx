#include "tabletfx/effects.hpp"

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
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kDeadlineNs =
    1.0e9 * static_cast<double>(kBlockFrames) / kSampleRate;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct Profile {
    const char* name;
    tabletfx::RoomReverbTailMode mode;
    float diffuse_percent;
    float low_eq_db = 0.0F;
    float high_eq_db = 0.0F;
    bool frequency_dependent_decay = false;
    float crossover_hz = 500.0F;
    float low_freq_time_seconds = 0.8F;
    float high_freq_time_seconds = 0.8F;
    bool dispersion_enabled = false;
    float room_size_percent = 100.0F;
};

using Block = std::array<float, kBlockSamples>;

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

void prepare_guitar(Block& block, std::size_t callback) {
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double absolute_frame =
            static_cast<double>(callback) * kBlockFrames + frame;
        const double time = absolute_frame / kSampleRate;
        const float sample = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.07 * std::sin(kTwoPi * 659.0 * time) +
            0.025 * std::sin(kTwoPi * 2637.0 * time));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample * 0.87F;
    }
}

bool run_profile(const Profile& profile) {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.decay_seconds = 1.8F;
    parameters.mix = 0.5F;
    parameters.diffuse_percent = profile.diffuse_percent;
    parameters.low_eq_db = profile.low_eq_db;
    parameters.high_eq_db = profile.high_eq_db;
    parameters.frequency_dependent_decay = profile.frequency_dependent_decay;
    parameters.crossover_hz = profile.crossover_hz;
    parameters.low_freq_time_seconds = profile.low_freq_time_seconds;
    parameters.high_freq_time_seconds = profile.high_freq_time_seconds;
    parameters.dispersion_enabled = profile.dispersion_enabled;
    parameters.room_size_percent = profile.room_size_percent;
    tabletfx::RoomReverb effect(kSampleRate, kChannels, parameters);

    Block excitation{};
    excitation[0] = 0.75F;
    excitation[1] = 0.65F;
    effect.process(excitation, kChannels);
    parameters.tail_mode = profile.mode;
    effect.configure(parameters);

    std::vector<double> durations_ns;
    durations_ns.reserve(kMeasuredCallbacks);
    std::array<float, kBlockSamples> block{};
    std::size_t allocations = 0U;
    std::size_t deadline_misses = 0U;
    bool finite_output = true;
    bool stack_bounded = true;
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
        const std::size_t callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);
        if (callback >= kWarmupCallbacks) {
            const double elapsed_ns =
                std::chrono::duration<double, std::nano>(finish - start).count();
            durations_ns.push_back(elapsed_ns);
            allocations += callback_allocations;
            deadline_misses += elapsed_ns > kDeadlineNs ? 1U : 0U;
        }
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            if (profile.mode == tabletfx::RoomReverbTailMode::stack) {
                stack_bounded = stack_bounded && std::abs(sample) <= 8.00001F;
            }
            checksum += static_cast<double>(sample);
        }
    }

    std::sort(durations_ns.begin(), durations_ns.end());
    const auto percent_of_deadline = [](double ns) {
        return 100.0 * ns / kDeadlineNs;
    };
    std::cout << "profile=" << profile.name
              << " diffuse_percent=" << profile.diffuse_percent
              << " low_eq_db=" << profile.low_eq_db
              << " high_eq_db=" << profile.high_eq_db
              << " frequency_dependent_decay="
              << (profile.frequency_dependent_decay ? "on" : "off")
              << " crossover_hz=" << profile.crossover_hz
              << " low_freq_time_seconds=" << profile.low_freq_time_seconds
              << " high_freq_time_seconds=" << profile.high_freq_time_seconds
              << " dispersion_enabled="
              << (profile.dispersion_enabled ? "on" : "off")
              << " room_size_percent=" << profile.room_size_percent
              << " processor_memory_bytes=" << effect.memory_bytes()
              << " profile_state_delta_bytes=0 fixed_latency_samples=0"
              << " process_allocations=" << allocations
              << std::fixed << std::setprecision(4)
              << " p50=" << percent_of_deadline(percentile(durations_ns, 0.50)) << '%'
              << " p95=" << percent_of_deadline(percentile(durations_ns, 0.95)) << '%'
              << " p99=" << percent_of_deadline(percentile(durations_ns, 0.99)) << '%'
              << " p99.9=" << percent_of_deadline(percentile(durations_ns, 0.999)) << '%'
              << " max=" << percent_of_deadline(durations_ns.back()) << '%'
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << " finite_output=" << (finite_output ? "true" : "false")
              << " stack_bounded=" << (stack_bounded ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && stack_bounded && allocations == 0U;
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
    std::cout << "Project-authored Room Reverb tail-mode, Diffuse, EQ, "
                 "frequency-dependent decay, dispersion, and Room Size benchmark; "
              << "48 kHz stereo, "
              << kBlockFrames << "-frame callbacks (2.6667 ms deadline), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks/profile. Off/Hold/Stack/Gated are project-authored. "
                 "Diffuse is project-authored (0–90%, default 68%); Low/High EQ "
                 "are project-authored (±12 dB, neutral default); frequency-"
                 "dependent decay, 250 Hz / 4 ms low-frequency dispersion, and "
                 "50–100% comb-delay Room Size (default 100%) "
                 "are project-authored, both with Off defaults; CPU is "
                 "isolated desktop callback cost, not device DSP or "
                 "Fender/Fractal parity.\n";
    bool okay = true;
    okay = run_profile({"off", tabletfx::RoomReverbTailMode::off, 68.0F}) && okay;
    okay = run_profile({"hold", tabletfx::RoomReverbTailMode::hold, 68.0F}) && okay;
    okay = run_profile({"stack", tabletfx::RoomReverbTailMode::stack, 68.0F}) && okay;
    okay = run_profile({"gated", tabletfx::RoomReverbTailMode::gated, 68.0F}) && okay;
    okay = run_profile({"diffuse_0", tabletfx::RoomReverbTailMode::off, 0.0F}) && okay;
    okay = run_profile({"diffuse_90", tabletfx::RoomReverbTailMode::off, 90.0F}) && okay;
    okay = run_profile({"low_eq_plus_12", tabletfx::RoomReverbTailMode::off,
                        68.0F, 12.0F, 0.0F}) && okay;
    okay = run_profile({"high_eq_plus_12", tabletfx::RoomReverbTailMode::off,
                        68.0F, 0.0F, 12.0F}) && okay;
    okay = run_profile({"both_eq_plus_12", tabletfx::RoomReverbTailMode::off,
                        68.0F, 12.0F, 12.0F}) && okay;
    okay = run_profile({"frequency_decay_off", tabletfx::RoomReverbTailMode::off,
                        68.0F}) && okay;
    okay = run_profile({"frequency_decay_equal_1_8s",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        true, 500.0F, 1.8F, 1.8F}) && okay;
    okay = run_profile({"frequency_decay_low_3s_high_0_3s",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        true, 500.0F, 3.0F, 0.3F}) && okay;
    okay = run_profile({"frequency_decay_low_0_3s_high_3s",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        true, 500.0F, 0.3F, 3.0F}) && okay;
    okay = run_profile({"dispersion_off",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        false, 500.0F, 0.8F, 0.8F, false}) && okay;
    okay = run_profile({"dispersion_on",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        false, 500.0F, 0.8F, 0.8F, true}) && okay;
    okay = run_profile({"room_size_50",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        false, 500.0F, 0.8F, 0.8F, false, 50.0F}) && okay;
    okay = run_profile({"room_size_75",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        false, 500.0F, 0.8F, 0.8F, false, 75.0F}) && okay;
    okay = run_profile({"room_size_100",
                        tabletfx::RoomReverbTailMode::off, 68.0F, 0.0F, 0.0F,
                        false, 500.0F, 0.8F, 0.8F, false, 100.0F}) && okay;
    return okay ? EXIT_SUCCESS : EXIT_FAILURE;
}
