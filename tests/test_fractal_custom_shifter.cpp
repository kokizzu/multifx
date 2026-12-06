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
#include <vector>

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

double tone_amplitude_near(const std::vector<float>& samples,
                           double sample_rate, double target_hz,
                           std::size_t first_frame,
                           std::size_t end_frame) {
    constexpr double kTwoPi = 6.28318530717958647692;
    double best = 0.0;
    for (int offset_hz = -3; offset_hz <= 3; ++offset_hz) {
        const double frequency = target_hz + static_cast<double>(offset_hz);
        double real = 0.0;
        double imaginary = 0.0;
        for (std::size_t frame = first_frame; frame < end_frame; ++frame) {
            const double angle = kTwoPi * frequency *
                static_cast<double>(frame) / sample_rate;
            real += static_cast<double>(samples[frame]) * std::cos(angle);
            imaginary -= static_cast<double>(samples[frame]) * std::sin(angle);
        }
        const double count = static_cast<double>(end_frame - first_frame);
        best = std::max(best, 2.0 * std::hypot(real, imaginary) / count);
    }
    return best;
}

std::vector<float> render_formant_test_signal(bool correction_enabled,
                                              float formant_shift_semitones) {
    constexpr float kSampleRate = 48000.0F;
    constexpr std::size_t kFrames = 48000U;
    constexpr double kFundamentalHz = 220.0;
    constexpr double kTwoPi = 6.28318530717958647692;
    FractalCustomShifter effect(kSampleRate, 1U);
    auto config = effect.config();
    config.mix = 1.0F;
    config.formant_correction_enabled = correction_enabled;
    config.formant_shift_semitones = formant_shift_semitones;
    for (std::size_t voice = 0U; voice < config.voices.size(); ++voice) {
        config.voices[voice].note_shift_semitones.fill(12);
        config.voices[voice].detune_cents = 0.0F;
        config.voices[voice].delay_ms = 0.0F;
        config.voices[voice].level_db = voice == 0U ? 0.0F : -60.0F;
    }
    const std::size_t memory_before = effect.memory_bytes();
    assert(effect.configure(config));
    assert(effect.memory_bytes() == memory_before);

    std::vector<float> output(kFrames, 0.0F);
    std::array<float, 1> sample{};
    g_allocation_count = 0U;
    g_count_allocations = true;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double phase = kTwoPi * kFundamentalHz *
            static_cast<double>(frame) / static_cast<double>(kSampleRate);
        double input = 0.0;
        for (int harmonic = 1; harmonic <= 20; ++harmonic) {
            const double frequency = kFundamentalHz * harmonic;
            const double distance = (frequency - 850.0) / 180.0;
            const double amplitude = 0.03 / harmonic +
                0.20 * std::exp(-0.5 * distance * distance);
            input += amplitude * std::sin(phase * harmonic);
        }
        sample[0] = static_cast<float>(input);
        effect.process(sample, 1U);
        output[frame] = sample[0];
    }
    g_count_allocations = false;
    assert(g_allocation_count == 0U);
    assert(effect.has_valid_pitch());
    assert(effect.detected_input_midi_note() == 57);
    return output;
}

void test_formant_controls_default_off_and_sanitize() {
    FractalCustomShifter effect(48000.0F, 2U);
    const auto defaults = effect.config();
    assert(!defaults.formant_correction_enabled);
    assert(defaults.formant_shift_semitones == 0.0F);
    const auto memory_before = effect.memory_bytes();
    const auto latency_before = effect.latency_samples();

    auto config = defaults;
    config.formant_correction_enabled = true;
    config.formant_shift_semitones = 99.0F;
    auto sanitized = FractalCustomShifter::sanitize(config);
    assert(sanitized.formant_correction_enabled);
    assert(sanitized.formant_shift_semitones == 12.0F);
    config.formant_shift_semitones = -99.0F;
    sanitized = FractalCustomShifter::sanitize(config);
    assert(sanitized.formant_shift_semitones == -12.0F);
    config.formant_shift_semitones = std::numeric_limits<float>::quiet_NaN();
    sanitized = FractalCustomShifter::sanitize(config);
    assert(sanitized.formant_shift_semitones == 0.0F);

    assert(effect.configure(sanitized));
    assert(effect.memory_bytes() == memory_before);
    assert(effect.latency_samples() == latency_before);
}

void test_formant_correction_and_independent_shift() {
    const auto pitch_shifted = render_formant_test_signal(false, 0.0F);
    const auto corrected = render_formant_test_signal(true, 0.0F);
    const auto corrected_and_shifted = render_formant_test_signal(true, 12.0F);
    constexpr double kSampleRate = 48000.0;
    constexpr std::size_t kFirstFrame = 24000U;
    constexpr std::size_t kEndFrame = 48000U;
    const auto amplitude = [](const std::vector<float>& signal, double hz) {
        return tone_amplitude_near(signal, kSampleRate, hz,
                                   kFirstFrame, kEndFrame);
    };

    const double shifted_original_formant = amplitude(pitch_shifted, 880.0);
    const double shifted_up_formant = amplitude(pitch_shifted, 1760.0);
    const double corrected_original_formant = amplitude(corrected, 880.0);
    const double corrected_up_formant = amplitude(corrected, 1760.0);
    const double moved_original_formant = amplitude(corrected_and_shifted, 880.0);
    const double moved_up_formant = amplitude(corrected_and_shifted, 1760.0);

    assert(shifted_up_formant > shifted_original_formant * 1.25);
    assert(corrected_original_formant > corrected_up_formant * 1.25);
    assert(moved_up_formant > moved_original_formant * 1.25);
    assert(amplitude(corrected, 440.0) > 0.001);
    assert(amplitude(corrected_and_shifted, 440.0) > 0.001);
    std::cout << "formant_envelope_amplitude_880_over_1760="
              << shifted_original_formant / shifted_up_formant << ","
              << corrected_original_formant / corrected_up_formant << ","
              << moved_original_formant / moved_up_formant
              << " pitch_hz=440 correction_profile=off,on,on_shift_12\n";
}

void test_formant_callback_cost() {
    constexpr float kSampleRate = 48000.0F;
    constexpr std::uint16_t kChannels = 2U;
    constexpr std::size_t kBlockFrames = 128U;
    constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
    constexpr std::size_t kWarmupCallbacks = 1024U;
    constexpr std::size_t kMeasuredCallbacks = 4096U;
    constexpr double kTwoPi = 6.28318530717958647692;
    constexpr double kCallbackBudgetNs =
        static_cast<double>(kBlockFrames) / kSampleRate * 1.0e9;

    FractalCustomShifter uncorrected(kSampleRate, kChannels);
    FractalCustomShifter corrected(kSampleRate, kChannels);
    auto corrected_config = corrected.config();
    corrected_config.formant_correction_enabled = true;
    corrected_config.formant_shift_semitones = 0.0F;
    assert(corrected.configure(corrected_config));
    const std::size_t uncorrected_memory = uncorrected.memory_bytes();
    const std::size_t corrected_memory = corrected.memory_bytes();
    assert(uncorrected_memory == corrected_memory);

    std::array<float, kBlockSamples> input{};
    std::array<float, kBlockSamples> block{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float sample = static_cast<float>(0.1 * std::sin(
            kTwoPi * 220.0 * static_cast<double>(frame) / kSampleRate));
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = sample;
    }

    const auto measure = [&](FractalCustomShifter& effect,
                             const char* profile) {
        for (std::size_t callback = 0U; callback < kWarmupCallbacks;
             ++callback) {
            block = input;
            effect.process(std::span<float>(block), kChannels);
        }
        std::array<double, kMeasuredCallbacks> callback_time_ns{};
        g_allocation_count = 0U;
        g_count_allocations = true;
        for (std::size_t callback = 0U; callback < kMeasuredCallbacks;
             ++callback) {
            block = input;
            const auto start = std::chrono::steady_clock::now();
            effect.process(std::span<float>(block), kChannels);
            const auto end = std::chrono::steady_clock::now();
            callback_time_ns[callback] =
                std::chrono::duration<double, std::nano>(end - start).count();
        }
        g_count_allocations = false;
        const std::size_t process_allocations = g_allocation_count;
        assert(process_allocations == 0U);
        std::sort(callback_time_ns.begin(), callback_time_ns.end());
        const auto percentile = [&](double value) {
            const std::size_t index = static_cast<std::size_t>(
                value * static_cast<double>(kMeasuredCallbacks - 1U));
            return callback_time_ns[index];
        };
        const double p50 = percentile(0.50);
        const double p95 = percentile(0.95);
        const double p99 = percentile(0.99);
        const double p999 = percentile(0.999);
        const double maximum = callback_time_ns.back();
        std::size_t callback_misses = 0U;
        for (const double callback_ns : callback_time_ns) {
            if (callback_ns > kCallbackBudgetNs) ++callback_misses;
        }
        const auto percent = [&](double ns) {
            return ns / kCallbackBudgetNs * 100.0;
        };
        std::cout << "formant_callback_profile=" << profile
                  << " sample_rate_hz=" << kSampleRate
                  << " channels=" << kChannels
                  << " block_frames=" << kBlockFrames
                  << " callback_budget_ns=" << kCallbackBudgetNs
                  << " memory_bytes=" << effect.memory_bytes()
                  << " process_allocations=" << process_allocations
                  << " p50_ns=" << p50 << " p50_budget_percent=" << percent(p50)
                  << " p95_ns=" << p95 << " p95_budget_percent=" << percent(p95)
                  << " p99_ns=" << p99 << " p99_budget_percent=" << percent(p99)
                  << " p99_9_ns=" << p999 << " p99_9_budget_percent="
                  << percent(p999) << " max_ns=" << maximum
                  << " max_budget_percent=" << percent(maximum)
                  << " callback_misses=" << callback_misses << '\n';
    };

    measure(uncorrected, "off");
    measure(corrected, "on_shift_0");
}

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
    assert(default_state_bytes < 1000000U);
    assert(allocated_state_bytes == default_state_bytes + kExpectedTwoSecondRings);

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
    test_formant_controls_default_off_and_sanitize();
    test_formant_correction_and_independent_shift();
    test_dry_path_latency_allocation_and_pitch_response();
    test_formant_callback_cost();
    test_disable_and_mismatched_channels();
    return 0;
}
