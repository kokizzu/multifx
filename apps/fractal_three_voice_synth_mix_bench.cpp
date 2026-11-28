#include "tabletfx/effects/fractal_three_voice_synth.hpp"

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

namespace {

using tabletfx::effects::FractalSynthTracking;
using tabletfx::effects::FractalSynthWaveform;
using tabletfx::effects::FractalThreeVoiceSynth;
using tabletfx::effects::FractalThreeVoiceSynthConfig;

constexpr double kSampleRate = 48'000.0;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * static_cast<std::size_t>(kChannels);
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;
constexpr double kPi = 3.14159265358979323846;
constexpr std::uint32_t kRandomSeed = 0x13579bdfU;

std::atomic<std::size_t> process_allocations{0U};

double percentile(const std::array<double, kMeasuredCallbacks>& sorted,
                  const double fraction) noexcept {
    const double rank = std::ceil(
        fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double callback_percent(const double duration_ns) noexcept {
    return duration_ns * 100.0 / kCallbackDeadlineNs;
}

void fill_input(std::array<float, kSamplesPerCallback>& block,
                const std::size_t callback) noexcept {
    const std::size_t first_frame = callback * kFramesPerCallback;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double sample_index =
            static_cast<double>(first_frame + frame);
        const double fundamental_phase =
            2.0 * kPi * 110.0 * sample_index / kSampleRate;
        const float sample = static_cast<float>(
            0.30 * std::sin(fundamental_phase) +
            0.10 * std::sin(2.0 * fundamental_phase) +
            0.04 * std::sin(3.0 * fundamental_phase));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample;
    }
}

bool run_profile(const std::string_view name,
                 const FractalThreeVoiceSynthConfig& config) {
    FractalThreeVoiceSynth synth(
        static_cast<float>(kSampleRate), config, kRandomSeed);
    std::array<float, kSamplesPerCallback> block{};
    std::array<double, kMeasuredCallbacks> elapsed_nanoseconds{};
    std::size_t warmup_allocations = 0U;
    std::size_t measured_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(block, callback);
        const std::size_t allocations_before =
            process_allocations.load(std::memory_order_relaxed);
        synth.process(block, kChannels);
        warmup_allocations += process_allocations.load(
            std::memory_order_relaxed) - allocations_before;
    }

    for (std::size_t callback = 0U;
         callback < kMeasuredCallbacks; ++callback) {
        fill_input(block, callback + kWarmupCallbacks);
        const std::size_t allocations_before =
            process_allocations.load(std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        synth.process(block, kChannels);
        const auto stop = std::chrono::steady_clock::now();
        measured_allocations += process_allocations.load(
            std::memory_order_relaxed) - allocations_before;

        const double elapsed_ns = std::chrono::duration<double, std::nano>(
            stop - start).count();
        elapsed_nanoseconds[callback] = elapsed_ns;
        deadline_misses += elapsed_ns > kCallbackDeadlineNs ? 1U : 0U;
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }

    std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
    const double effective_mix = std::clamp(
        config.mix + (config.global_mix_enabled
                          ? config.global_mix_offset_percentage_points * 0.01F
                          : 0.0F),
        0.0F, 1.0F);
    const std::size_t active_voices = static_cast<std::size_t>(std::count_if(
        config.voices.begin(), config.voices.end(), [](const auto& voice) {
            return voice.waveform != FractalSynthWaveform::Off;
        }));
    std::cout << name
              << " active_voices=" << active_voices
              << " mix=" << config.mix
              << " global_mix_enabled="
              << (config.global_mix_enabled ? "true" : "false")
              << " global_mix_offset_pp="
              << config.global_mix_offset_percentage_points
              << " effective_mix=" << effective_mix
              << " callbacks=" << kMeasuredCallbacks
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " channels=" << kChannels
              << " block_frames=" << kFramesPerCallback
              << " callback_budget_us=" << kCallbackDeadlineNs / 1.0e3
              << " algorithmic_latency=not_measured"
              << " state_bytes=" << synth.memory_bytes()
              << " warmup_process_allocations=" << warmup_allocations
              << " measured_process_allocations=" << measured_allocations
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " p50_percent=" << callback_percent(percentile(
                     elapsed_nanoseconds, 0.50))
              << " p95_percent=" << callback_percent(percentile(
                     elapsed_nanoseconds, 0.95))
              << " p99_percent=" << callback_percent(percentile(
                     elapsed_nanoseconds, 0.99))
              << " p99_9_percent=" << callback_percent(percentile(
                     elapsed_nanoseconds, 0.999))
              << " max_percent=" << callback_percent(
                     elapsed_nanoseconds.back())
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite_output && warmup_allocations == 0U &&
           measured_allocations == 0U;
}

}  // namespace

void* operator new(const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Fractal-family three-voice synth Mix "
                 "benchmark; isolated processor-call timing, not Fractal DSP "
                 "or device timing. Per-callback CPU percent is relative to a "
                 "2.667 ms 48 kHz/128-frame deadline. Algorithmic audio "
                 "latency is not measured. Input is a deterministic 110 Hz "
                 "harmonic signal.\n";

    FractalThreeVoiceSynthConfig default_mix;
    const bool default_ok = run_profile("default_mix", default_mix);

    FractalThreeVoiceSynthConfig balance_left;
    balance_left.balance = -100.0F;
    const bool balance_left_ok = run_profile("balance_left_hard", balance_left);

    FractalThreeVoiceSynthConfig balance_right;
    balance_right.balance = 100.0F;
    const bool balance_right_ok = run_profile("balance_right_hard", balance_right);

    FractalThreeVoiceSynthConfig mix_off;
    mix_off.mix = 0.0F;
    const bool mix_off_ok = run_profile("mix_off", mix_off);

    FractalThreeVoiceSynthConfig plus_twenty;
    plus_twenty.global_mix_enabled = true;
    plus_twenty.global_mix_offset_percentage_points = 20.0F;
    const bool plus_twenty_ok = run_profile("global_mix_plus_20pp", plus_twenty);

    FractalThreeVoiceSynthConfig minus_twenty;
    minus_twenty.global_mix_enabled = true;
    minus_twenty.global_mix_offset_percentage_points = -20.0F;
    const bool minus_twenty_ok = run_profile("global_mix_minus_20pp", minus_twenty);

    FractalThreeVoiceSynthConfig all_off;
    for (auto& voice : all_off.voices) {
        voice.waveform = FractalSynthWaveform::Off;
    }
    const bool all_off_ok = run_profile("all_voices_off", all_off);

    FractalThreeVoiceSynthConfig single_active;
    single_active.voices[0].waveform = FractalSynthWaveform::Sawtooth;
    single_active.voices[0].tracking = FractalSynthTracking::PitchAndEnvelope;
    single_active.voices[1].waveform = FractalSynthWaveform::Off;
    single_active.voices[2].waveform = FractalSynthWaveform::Off;
    const bool single_active_ok = run_profile("single_voice_active", single_active);

    return default_ok && balance_left_ok && balance_right_ok && mix_off_ok &&
                   plus_twenty_ok && minus_twenty_ok && all_off_ok &&
                   single_active_ok
               ? 0
               : 1;
}
