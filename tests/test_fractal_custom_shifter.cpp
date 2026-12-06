#include "tabletfx/effects/fractal_custom_shifter.hpp"

#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <algorithm>
#include <chrono>
#include <cstddef>
#include <cstdlib>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <new>
#include <numeric>
#include <span>
#include <array>

namespace {

bool g_count_allocations = false;
std::size_t g_allocation_count = 0U;

}  // namespace

void* operator new(std::size_t size) {
    if (g_count_allocations) ++g_allocation_count;
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (g_count_allocations) ++g_allocation_count;
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

using tabletfx::effects::FractalCustomShifter;
using tabletfx::effects::FractalCustomShifterConfig;

void test_control_ranges_and_map_semantics() {
    auto config = FractalCustomShifterConfig{};
    config.key = -10;
    config.glide_ms = 999.0F;
    config.mix = -0.5F;
    config.master_level_db = 30.0F;
    config.voices[0].note_shift_semitones[0] = 127;
    config.voices[0].note_shift_semitones[1] = -128;
    config.voices[0].detune_cents = 100.0F;
    config.voices[0].delay_ms = 3000.0F;
    config.voices[0].level_db = -100.0F;
    config.voices[0].pan_percent = 150.0F;
    config.voices[1].detune_cents = std::numeric_limits<float>::quiet_NaN();
    config.voices[1].delay_ms = std::numeric_limits<float>::infinity();

    const auto sanitized = FractalCustomShifter::sanitize(config);
    assert(sanitized.key == 0);
    assert(sanitized.glide_ms == 500.0F);
    assert(sanitized.mix == 0.0F);
    assert(sanitized.master_level_db == 12.0F);
    assert(sanitized.voices[0].note_shift_semitones[0] == 24);
    assert(sanitized.voices[0].note_shift_semitones[1] == -24);
    assert(sanitized.voices[0].detune_cents == 50.0F);
    assert(sanitized.voices[0].delay_ms == 2000.0F);
    assert(sanitized.voices[0].level_db == -60.0F);
    assert(sanitized.voices[0].pan_percent == 100.0F);
    assert(sanitized.voices[1].detune_cents == 0.0F);
    assert(sanitized.voices[1].delay_ms == 0.0F);

    config = FractalCustomShifterConfig{};
    for (std::size_t note = 0; note < 12U; ++note) {
        config.voices[0].note_shift_semitones[note] =
            static_cast<std::int8_t>(static_cast<int>(note) - 6);
        config.voices[1].note_shift_semitones[note] =
            static_cast<std::int8_t>(12 - static_cast<int>(note));
    }
    config.key = 9;  // A is the documented custom-scale reference.
    assert(FractalCustomShifter::shift_for_note(config, 0U, 60) == -6);
    assert(FractalCustomShifter::shift_for_note(config, 0U, 69) == 3);
    assert(FractalCustomShifter::shift_for_note(config, 1U, 69) == 3);
    config.key = 0;  // C uses the map's A-relative entry at index 9.
    assert(FractalCustomShifter::shift_for_note(config, 0U, 60) == 3);
    assert(FractalCustomShifter::shift_for_note(config, 0U, -3) == 0);
    assert(FractalCustomShifter::shift_for_note(config, 2U, 60) == 0);
}

void test_dry_path_latency_allocation_and_pitch_response() {
    FractalCustomShifter effect(48000.0F, 2U);
    const std::size_t default_state_bytes = effect.memory_bytes();
    assert(effect.id() == "fractal-custom-shifter");
    assert(effect.latency_samples() == 0U);

    auto config = effect.config();
    config.mix = 0.0F;
    config.voices[0].delay_ms = 2000.0F;
    config.voices[1].delay_ms = 2000.0F;
    assert(effect.configure(config));
    assert(effect.config().voices[0].delay_ms == 2000.0F);
    assert(effect.config().voices[1].delay_ms == 2000.0F);
    const std::size_t allocated_state_bytes = effect.memory_bytes();
    constexpr std::size_t kExpectedTwoSecondRings = 2U * 96002U * sizeof(float);
    assert(default_state_bytes >= sizeof(effect) + kExpectedTwoSecondRings);
    assert(allocated_state_bytes == default_state_bytes);

    std::array<float, 512> dry_block{};
    for (std::size_t index = 0; index < dry_block.size(); ++index) {
        dry_block[index] = static_cast<float>(static_cast<int>(index % 101U) - 50) /
                           100.0F;
    }
    const auto original = dry_block;
    effect.process(std::span<float>(dry_block), 2U);
    assert(dry_block == original);

    config.mix = 0.35F;
    config.glide_ms = 0.0F;
    assert(effect.configure(config));
    effect.reset();

    std::array<float, 2> sample_pair{};
    double phase = 0.0;
    constexpr double kFrequencyHz = 220.0;
    constexpr double kTwoPi = 6.28318530717958647692;
    constexpr std::size_t kMaximumFrames = 12000U;
    std::size_t first_note_sample = 0U;

    g_allocation_count = 0U;
    g_count_allocations = true;
    for (std::size_t sample_index = 0; sample_index < kMaximumFrames;
         ++sample_index) {
        const float sample = static_cast<float>(0.6 * std::sin(phase));
        phase += kTwoPi * kFrequencyHz / 48000.0;
        if (phase >= kTwoPi) phase -= kTwoPi;
        sample_pair[0] = sample;
        sample_pair[1] = sample;
        effect.process(std::span<float>(sample_pair), 2U);
        if (effect.has_valid_pitch() && first_note_sample == 0U) {
            first_note_sample = sample_index + 1U;
        }
    }
    g_count_allocations = false;
    assert(g_allocation_count == 0U);
    assert(effect.has_valid_pitch());
    assert(effect.detected_input_midi_note() == 57);
    assert(first_note_sample > 0U);
    assert(effect.detected_input_frequency_hz() > 210.0F);
    assert(effect.detected_input_frequency_hz() < 230.0F);

    FractalCustomShifter benchmark_effect(48000.0F, 2U);
    auto benchmark_config = benchmark_effect.config();
    benchmark_config.mix = 0.35F;
    assert(benchmark_effect.configure(benchmark_config));
    const std::size_t benchmark_default_memory_bytes =
        benchmark_effect.memory_bytes();
    constexpr std::size_t kBlockFrames = 128U;
    constexpr std::size_t kBlockSamples = kBlockFrames * 2U;
    constexpr std::size_t kWarmupCallbacks = 1024U;
    constexpr std::size_t kMeasuredCallbacks = 4096U;
    std::array<float, kBlockSamples> benchmark_input{};
    std::array<float, kBlockSamples> benchmark_block{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float sample = static_cast<float>(0.1 * std::sin(
            kTwoPi * kFrequencyHz * static_cast<double>(frame) / 48000.0));
        benchmark_input[frame * 2U] = sample;
        benchmark_input[frame * 2U + 1U] = sample;
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        benchmark_block = benchmark_input;
        benchmark_effect.process(std::span<float>(benchmark_block), 2U);
    }
    std::array<double, kMeasuredCallbacks> callback_time_ns{};
    g_allocation_count = 0U;
    g_count_allocations = true;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        benchmark_block = benchmark_input;
        const auto start = std::chrono::steady_clock::now();
        benchmark_effect.process(std::span<float>(benchmark_block), 2U);
        const auto end = std::chrono::steady_clock::now();
        callback_time_ns[callback] =
            std::chrono::duration<double, std::nano>(end - start).count();
    }
    g_count_allocations = false;
    assert(g_allocation_count == 0U);
    std::sort(callback_time_ns.begin(), callback_time_ns.end());
    const double mean_callback_ns = std::accumulate(
        callback_time_ns.begin(), callback_time_ns.end(), 0.0) /
        static_cast<double>(kMeasuredCallbacks);
    constexpr double kCallbackBudgetNs =
        static_cast<double>(kBlockFrames) / 48000.0 * 1.0e9;
    const double p95_callback_ns = callback_time_ns[
        static_cast<std::size_t>(0.95 * static_cast<double>(kMeasuredCallbacks - 1U))];
    const double p99_callback_ns = callback_time_ns[
        static_cast<std::size_t>(0.99 * static_cast<double>(kMeasuredCallbacks - 1U))];

    std::cout << "dry_fixed_latency_samples=" << effect.latency_samples()
              << " wet_pitch_window_samples=1..960 first_note_response_samples="
              << first_note_sample << " native_default_memory_bytes="
              << default_state_bytes << " native_two_second_delay_memory_bytes="
              << allocated_state_bytes << " process_allocations_at_max_delay=0\n"
              << "local_benchmark_build=Release compiler=\"" << __VERSION__
              << "\" sample_rate_hz=48000 block_frames="
              << kBlockFrames << " callback_budget_ns=" << kCallbackBudgetNs
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " mean_callback_ns=" << mean_callback_ns
              << " mean_budget_percent="
              << mean_callback_ns / kCallbackBudgetNs * 100.0
              << " p95_callback_ns=" << p95_callback_ns
              << " p95_budget_percent="
              << p95_callback_ns / kCallbackBudgetNs * 100.0
              << " p99_callback_ns=" << p99_callback_ns
              << " p99_budget_percent="
              << p99_callback_ns / kCallbackBudgetNs * 100.0
              << " process_allocations=0 benchmark_default_memory_bytes="
              << benchmark_default_memory_bytes << '\n';
}

void test_disable_and_mismatched_channels() {
    FractalCustomShifter effect(48000.0F, 2U);
    effect.set_enabled(false);
    assert(!effect.enabled());
    std::array<float, 4> input{0.1F, -0.1F, 0.25F, -0.25F};
    const auto original = input;
    effect.process(std::span<float>(input), 2U);
    assert(input == original);
    effect.set_enabled(true);
    assert(effect.enabled());
    effect.process(std::span<float>(input), 1U);
    assert(input == original);
}

}  // namespace

int main() {
    test_control_ranges_and_map_semantics();
    test_dry_path_latency_allocation_and_pitch_response();
    test_disable_and_mismatched_channels();
    return 0;
}
