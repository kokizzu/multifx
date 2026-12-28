#include "tabletfx/effects/mono_guitar_synth.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <ctime>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>

namespace {

using tabletfx::effects::MonoGuitarSynth;
using tabletfx::effects::MonoGuitarSynthConfig;
using tabletfx::effects::MonoGuitarSynthDivision;
using tabletfx::effects::MonoGuitarSynthWaveform;

constexpr double kSampleRate = 48000.0;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kPi = 3.14159265358979323846;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;

std::atomic<std::size_t> process_allocations{0U};

double percentile(const std::array<double, kMeasuredCallbacks>& sorted,
                  const double fraction) noexcept {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

void fill_block(std::array<float, kSamplesPerCallback>& block,
                const std::size_t callback) noexcept {
    const std::size_t first_frame = callback * kFramesPerCallback;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double sample_index =
            static_cast<double>(first_frame + frame);
        const float sample = static_cast<float>(
            0.25 * std::sin(2.0 * kPi * 220.0 * sample_index / kSampleRate));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample;
    }
}

bool measure(const char* label, MonoGuitarSynthConfig config,
             const MonoGuitarSynthConfig* alternate = nullptr) {
    MonoGuitarSynth effect(static_cast<float>(kSampleRate), config);
    std::array<float, kSamplesPerCallback> block{};
    std::array<double, kMeasuredCallbacks> elapsed_ns{};
    std::array<double, kMeasuredCallbacks> cpu_elapsed_ns{};
    std::size_t deadline_misses = 0U;
    std::size_t cpu_deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_block(block, callback);
        effect.process(block, kChannels);
    }

    process_allocations.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U;
         callback < kMeasuredCallbacks; ++callback) {
        if (alternate != nullptr && callback % 2U == 0U) {
            const bool select_alternate = (callback / 2U) % 2U == 0U;
            effect.configure(select_alternate ? *alternate : config);
        }
        fill_block(block, callback + kWarmupCallbacks);
        const auto start = std::chrono::steady_clock::now();
        const std::clock_t cpu_start = std::clock();
        effect.process(block, kChannels);
        const std::clock_t cpu_stop = std::clock();
        const auto stop = std::chrono::steady_clock::now();
        const double elapsed = std::chrono::duration<double, std::nano>(
                                   stop - start).count();
        const double cpu_elapsed =
            static_cast<double>(cpu_stop - cpu_start) * 1.0e9 /
            static_cast<double>(CLOCKS_PER_SEC);
        elapsed_ns[callback] = elapsed;
        cpu_elapsed_ns[callback] = cpu_elapsed;
        deadline_misses += elapsed > kCallbackBudgetNs ? 1U : 0U;
        cpu_deadline_misses += cpu_elapsed > kCallbackBudgetNs ? 1U : 0U;
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }
    const std::size_t allocations =
        process_allocations.load(std::memory_order_relaxed);
    double wall_total_ns = 0.0;
    double cpu_total_ns = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        wall_total_ns += elapsed_ns[callback];
        cpu_total_ns += cpu_elapsed_ns[callback];
    }
    std::sort(elapsed_ns.begin(), elapsed_ns.end());
    std::sort(cpu_elapsed_ns.begin(), cpu_elapsed_ns.end());
    const auto dsp_percent = [](const double ns) noexcept {
        return ns * 100.0 / kCallbackBudgetNs;
    };
    const double wall_mean_percent = dsp_percent(
        wall_total_ns / static_cast<double>(kMeasuredCallbacks));
    const double cpu_mean_percent = dsp_percent(
        cpu_total_ns / static_cast<double>(kMeasuredCallbacks));

    std::cout << std::fixed << std::setprecision(4)
              << label
              << " state_bytes=" << effect.memory_bytes()
              << " object_bytes=" << sizeof(effect)
              << " fixed_latency_frames=0"
              << " pitch_control_latency_frames="
              << effect.pitch_response_latency_samples()
              << " pitch_control_latency_ms="
              << effect.pitch_response_latency_ms()
              << " callback_budget_ms=" << kCallbackBudgetNs / 1.0e6
              << " mean_pct=" << wall_mean_percent
              << " p50_pct=" << dsp_percent(percentile(elapsed_ns, 0.50))
              << " p95_pct=" << dsp_percent(percentile(elapsed_ns, 0.95))
              << " p99_pct=" << dsp_percent(percentile(elapsed_ns, 0.99))
              << " p99_9_pct=" << dsp_percent(percentile(elapsed_ns, 0.999))
              << " max_pct=" << dsp_percent(elapsed_ns.back())
              << " wall_deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " cpu_mean_pct=" << cpu_mean_percent
              << " cpu_p50_pct=" << dsp_percent(percentile(cpu_elapsed_ns, 0.50))
              << " cpu_p95_pct=" << dsp_percent(percentile(cpu_elapsed_ns, 0.95))
              << " cpu_p99_pct=" << dsp_percent(percentile(cpu_elapsed_ns, 0.99))
              << " cpu_p99_9_pct=" << dsp_percent(percentile(cpu_elapsed_ns, 0.999))
              << " cpu_max_pct=" << dsp_percent(cpu_elapsed_ns.back())
              << " cpu_deadline_misses=" << cpu_deadline_misses << '/'
              << kMeasuredCallbacks
              << " process_allocations=" << allocations
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';
    // Wall-clock misses include OS preemption/scheduling. Keep all misses
    // visible, but fail the benchmark only when more than one in a thousand
    // processor calls exceeds the budget on the process CPU clock.
    return dsp_percent(percentile(cpu_elapsed_ns, 0.999)) < 100.0 &&
           allocations == 0U && finite_output;
}

}  // namespace

void* operator new(const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << "Project-authored Mono Guitar Synth; Linux desktop CPU only; "
                 "48 kHz stereo, 128 frames (2.667 ms deadline)\n";

    MonoGuitarSynthConfig base;
    base.waveform = MonoGuitarSynthWaveform::Sawtooth;
    base.mix = 1.0F;
    base.attack_ms = 0.0F;
    base.portamento_ms = 0.0F;
    bool passed = measure("default-sawtooth", base);

    auto pwm = base;
    pwm.waveform = MonoGuitarSynthWaveform::PulseWidthModulated;
    passed = measure("pwm-waveform-0.5hz-30-70-duty", pwm) && passed;

    auto additive_organ = base;
    additive_organ.waveform = MonoGuitarSynthWaveform::AdditiveOrgan;
    passed = measure("additive-organ-6-partial-nyquist-guarded",
                     additive_organ) && passed;

    auto four_op_fm = base;
    four_op_fm.waveform = MonoGuitarSynthWaveform::FmFourOperator;
    four_op_fm.fm_algorithm = 11U;
    four_op_fm.fm_index = 1.7F;
    four_op_fm.fm_operator_ratios = {1.0F, 1.5F, 2.0F, 3.0F};
    four_op_fm.fm_operator_levels = {0.9F, 0.7F, 0.5F, 0.3F};
    four_op_fm.fm_operator_feedback = {0.1F, 0.2F, 0.3F, 0.4F};
    passed = measure("four-op-fm-routing-12", four_op_fm) && passed;

    auto alternate_four_op_fm = four_op_fm;
    alternate_four_op_fm.fm_algorithm = 4U;
    alternate_four_op_fm.fm_index = 2.4F;
    alternate_four_op_fm.fm_operator_ratios = {0.5F, 1.0F, 2.5F, 4.0F};
    alternate_four_op_fm.fm_operator_feedback = {0.0F, 0.1F, 0.2F, 0.3F};
    passed = measure("four-op-fm-256frame-routing-transition", four_op_fm,
                     &alternate_four_op_fm) && passed;

    auto arp = base;
    arp.arpeggiator_enabled = true;
    passed = measure("four-step-120bpm-eighth", arp) && passed;

    auto stress = arp;
    stress.waveform = MonoGuitarSynthWaveform::Square;
    stress.arpeggiator_steps = 16U;
    stress.arpeggiator_division = MonoGuitarSynthDivision::ThirtySecond;
    stress.arpeggiator_tempo_bpm = 300.0F;
    stress.arpeggiator_gate_percent = 50.0F;
    for (std::size_t step = 0U;
         step < stress.arpeggiator_semitone_steps.size(); ++step) {
        stress.arpeggiator_semitone_steps[step] =
            (step % 2U == 0U) ? -24 : 24;
    }
    passed = measure("stress-16step-300bpm-32nd-square", stress) && passed;

    auto scene_base = base;
    scene_base.waveform = MonoGuitarSynthWaveform::PulseWidthModulated;
    scene_base.mix = 0.4F;
    scene_base.level = 0.85F;
    scene_base.gate_threshold_db = -36.0F;
    scene_base.attack_ms = 12.0F;
    scene_base.release_ms = 300.0F;
    scene_base.portamento_ms = 24.0F;
    scene_base.arpeggiator_enabled = true;
    scene_base.arpeggiator_steps = 5U;
    scene_base.arpeggiator_division = MonoGuitarSynthDivision::Free;
    scene_base.arpeggiator_tempo_bpm = 300.0F;
    scene_base.arpeggiator_gate_percent = 55.0F;
    scene_base.arpeggiator_release_ms = 12.0F;
    scene_base.arpeggiator_free_step_ms = 700.0F;
    scene_base.arpeggiator_semitone_steps = {
        -3, 5, 11, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24};
    auto scene_square = scene_base;
    scene_square.waveform = MonoGuitarSynthWaveform::Square;
    scene_square.arpeggiator_enabled = false;
    scene_square.arpeggiator_semitone_steps[15] = -24;
    passed = measure("preset-base-pwm-arpeggiator", scene_base) && passed;
    passed = measure("preset-scene-square", scene_square) && passed;
    passed = measure("preset-config-256frame-crossfade", scene_base,
                     &scene_square) && passed;
    return passed ? 0 : 1;
}
