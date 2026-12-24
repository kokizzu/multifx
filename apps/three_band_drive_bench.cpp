#include "tabletfx/effects/three_band_drive.hpp"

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

constexpr float kSampleRateHz = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNanoseconds =
    static_cast<double>(kFramesPerCallback) * 1'000'000'000.0 /
    static_cast<double>(kSampleRateHz);

std::atomic<bool> g_count_allocations{false};
std::atomic<std::size_t> g_process_allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kDeadlineNanoseconds;
}

float alias_amplitude(bool oversampling_4x) {
    constexpr std::size_t frame_count = 48000U;
    constexpr float input_frequency_hz = 7000.0F;
    tabletfx::ThreeBandDrive effect(kSampleRateHz, 1U);
    auto parameters = effect.parameters();
    parameters.high_drive = 4.0F;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    parameters.oversampling_4x = oversampling_4x;
    effect.set_parameters(parameters);
    effect.reset();

    std::vector<float> samples(frame_count);
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        samples[frame] = 0.65F * static_cast<float>(std::sin(
            kTwoPi * static_cast<double>(input_frequency_hz) *
            static_cast<double>(frame) / kSampleRateHz));
    }
    effect.process(samples, 1U);

    constexpr float probe_frequency_hz = 13000.0F;
    double real = 0.0;
    double imaginary = 0.0;
    std::size_t count = 0U;
    for (std::size_t frame = 6000U; frame < samples.size(); ++frame) {
        const double phase = kTwoPi * static_cast<double>(probe_frequency_hz) *
                             static_cast<double>(frame) / kSampleRateHz;
        real += static_cast<double>(samples[frame]) * std::cos(phase);
        imaginary -= static_cast<double>(samples[frame]) * std::sin(phase);
        ++count;
    }
    return static_cast<float>(2.0 * std::sqrt(real * real + imaginary * imaginary) /
                              static_cast<double>(count));
}

bool run_benchmark(const std::string_view scenario,
                   const tabletfx::ThreeBandDriveCharacter mid_character,
                   const tabletfx::ThreeBandDriveCharacter high_character,
                   const bool alternate_mid_mode = false,
                   const bool oversampling_4x = false,
                   const bool alternate_oversampling = false,
                   const bool custom_cabinet_ir_512 = false,
                   const bool post_eq_all_bands = false,
                   const bool custom_cabinet_ir_enabled = true,
                   const bool process_bypassed = false) {
    tabletfx::ThreeBandDrive effect(kSampleRateHz, kChannels);
    if (custom_cabinet_ir_512) {
        std::array<float,
                   tabletfx::ThreeBandDrive::kMaximumCustomCabinetIrTaps>
            cabinet_ir{};
        for (std::size_t tap = 0U; tap < cabinet_ir.size(); ++tap) {
            const float position = static_cast<float>(tap);
            cabinet_ir[tap] = tap == 0U
                ? 0.7F
                : 0.03F * std::exp(-position / 80.0F);
        }
        if (!effect.set_custom_cabinet_ir(cabinet_ir)) return false;
    }
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.8F;
    parameters.high_drive = 2.2F;
    parameters.mid_character = mid_character;
    parameters.high_character = high_character;
    parameters.oversampling_4x = oversampling_4x;
    parameters.custom_cabinet_ir_enabled =
        custom_cabinet_ir_512 && custom_cabinet_ir_enabled;
    if (post_eq_all_bands) {
        parameters.post_eq_gain_db = {{-12.0F, -8.0F, -4.0F, 4.0F,
                                       8.0F, 12.0F, -6.0F}};
    }
    effect.set_parameters(parameters);

    std::array<float, kSamplesPerCallback> input{};
    std::array<float, kSamplesPerCallback> block{};
    constexpr float kTwoPi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float phase = static_cast<float>(frame) * kTwoPi * 110.0F /
                            kSampleRateHz;
        const float sample = 0.22F * std::sin(phase) +
                             0.08F * std::sin(phase * 3.0F);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = sample * 0.93F;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;
    bool mid_mode_is_tube = mid_character == tabletfx::ThreeBandDriveCharacter::Tube;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        if (alternate_mid_mode && callback % 5U == 0U) {
            mid_mode_is_tube = !mid_mode_is_tube;
            parameters.mid_character = mid_mode_is_tube
                                           ? tabletfx::ThreeBandDriveCharacter::Tube
                                           : tabletfx::ThreeBandDriveCharacter::Grind;
            effect.set_parameters(parameters);
        }
        if (alternate_oversampling && callback % 5U == 0U) {
            parameters.oversampling_4x = !parameters.oversampling_4x;
            effect.set_parameters(parameters);
        }
        block = input;
        const auto start = std::chrono::steady_clock::now();
        g_count_allocations.store(true, std::memory_order_relaxed);
        if (process_bypassed) {
            effect.process_bypassed(block, kChannels);
        } else {
            effect.process(block, kChannels);
        }
        g_count_allocations.store(false, std::memory_order_relaxed);
        const auto finish = std::chrono::steady_clock::now();

        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed = std::chrono::duration<double, std::nano>(
                finish - start).count();
            durations.push_back(elapsed);
            allocations += g_process_allocations.load(std::memory_order_relaxed);
            deadline_misses += elapsed > kDeadlineNanoseconds ? 1U : 0U;
        }
        g_process_allocations.store(0U, std::memory_order_relaxed);
    }

    std::sort(durations.begin(), durations.end());
    const double p50_ns = percentile(durations, 0.50);
    const double p95_ns = percentile(durations, 0.95);
    const double p99_ns = percentile(durations, 0.99);
    const double p999_ns = percentile(durations, 0.999);
    const double maximum_ns = durations.back();
    const double p99_percent = percent_of_deadline(p99_ns);
    std::cout << std::fixed << std::setprecision(4)
              << "scenario=" << scenario
              << " state_bytes=" << effect.memory_bytes()
              << " fixed_audio_path_latency_frames="
              << effect.fixed_latency_frames()
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_allocations=" << allocations
              << " deadline_misses=" << deadline_misses
              << " callback_p50_us=" << p50_ns / 1000.0
              << " p50_deadline_percent=" << percent_of_deadline(p50_ns)
              << " callback_p95_us=" << p95_ns / 1000.0
              << " p95_deadline_percent=" << percent_of_deadline(p95_ns)
              << " callback_p99_us=" << p99_ns / 1000.0
              << " p99_deadline_percent=" << p99_percent
              << " callback_p99_9_us=" << p999_ns / 1000.0
              << " p99_9_deadline_percent=" << percent_of_deadline(p999_ns)
              << " callback_max_us=" << maximum_ns / 1000.0
              << " max_deadline_percent=" << percent_of_deadline(maximum_ns)
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return allocations == 0U && deadline_misses == 0U && finite_output;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_process_allocations.fetch_add(1U, std::memory_order_relaxed);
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
    using Character = tabletfx::ThreeBandDriveCharacter;
    std::cout << "ThreeBandDrive isolated native benchmark; 48 kHz stereo, "
              << "128 frames; callback deadline="
              << kDeadlineNanoseconds / 1'000'000.0
              << " ms; 20,000 measured callbacks per scenario\n"
              << "1x remains the neutral default; 4x uses prepared linear-phase FIRs.\n";
    bool passed = true;
    passed = run_benchmark("Soft/Soft", Character::Soft, Character::Soft) && passed;
    passed = run_benchmark("Tube/Soft", Character::Tube, Character::Soft) && passed;
    passed = run_benchmark("Grind/Soft", Character::Grind, Character::Soft) && passed;
    passed = run_benchmark("Fuzz/Soft", Character::Fuzz, Character::Soft) && passed;
    passed = run_benchmark("Soft/Tube", Character::Soft, Character::Tube) && passed;
    passed = run_benchmark("Soft/Fizz", Character::Soft, Character::Fizz) && passed;
    passed = run_benchmark("Grind/Fizz", Character::Grind, Character::Fizz) && passed;
    passed = run_benchmark("switching-Tube-Grind/Fizz", Character::Tube,
                           Character::Fizz, true) && passed;
    passed = run_benchmark("4x-Fuzz/Fizz", Character::Fuzz,
                           Character::Fizz, false, true) && passed;
    passed = run_benchmark("switching-1x-4x", Character::Fuzz,
                           Character::Fizz, false, false, true) && passed;
    passed = run_benchmark("custom-512tap-MidHigh", Character::Soft,
                           Character::Fizz, false, false, false, true) && passed;
    passed = run_benchmark("loaded-disabled-512tap-aligned",
                           Character::Soft, Character::Soft, false, false,
                           false, true, false, false) && passed;
    passed = run_benchmark("4x-Fuzz/Fizz+custom-512tap-MidHigh",
                           Character::Fuzz, Character::Fizz, false, true,
                           false, true) && passed;
    passed = run_benchmark("seven-band-post-EQ",
                           Character::Soft, Character::Soft, false, false,
                           false, false, true) && passed;
    passed = run_benchmark("4x-Fuzz/Fizz+custom-512tap+seven-band-post-EQ",
                           Character::Fuzz, Character::Fizz, false, true,
                           false, true, true) && passed;
    passed = run_benchmark("bypassed-4x+custom-512tap",
                           Character::Fuzz, Character::Fizz, false, true,
                           false, true, false, true, true) && passed;
    const float alias_1x = alias_amplitude(false);
    const float alias_4x = alias_amplitude(true);
    const double alias_reduction_db = 20.0 * std::log10(
        static_cast<double>(alias_4x) / std::max(1.0e-12F, alias_1x));
    std::cout << std::fixed << std::setprecision(6)
              << "alias_probe=13kHz input=7kHz high_drive=4 character=Fizz"
              << " alias_1x_amplitude=" << alias_1x
              << " alias_4x_amplitude=" << alias_4x
              << " reduction_db=" << alias_reduction_db << '\n';
    passed = passed && alias_1x > 1.0e-4F && alias_4x < alias_1x * 0.5F;
    return passed ? 0 : 1;
}
