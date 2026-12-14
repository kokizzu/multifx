#include "tabletfx/effects/flanger.hpp"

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
constexpr double kBudgetUs = static_cast<double>(kBlockFrames) * 1.0e6 /
                             static_cast<double>(kSampleRate);
std::atomic<std::size_t> allocations{0U};

struct Percentiles {
    double p50 = 0.0;
    double p95 = 0.0;
    double p99 = 0.0;
    double p999 = 0.0;
    double maximum = 0.0;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

Percentiles summarize(const std::vector<double>& sorted) {
    return {percentile(sorted, 0.50), percentile(sorted, 0.95),
            percentile(sorted, 0.99), percentile(sorted, 0.999), sorted.back()};
}

double budget_percent(double microseconds) {
    return microseconds * 100.0 / kBudgetUs;
}

std::string_view auto_depth_name(tabletfx::FlangerAutoDepth value) {
    switch (value) {
    case tabletfx::FlangerAutoDepth::Off: return "off";
    case tabletfx::FlangerAutoDepth::Low: return "low";
    case tabletfx::FlangerAutoDepth::Medium: return "medium";
    case tabletfx::FlangerAutoDepth::High: return "high";
    }
    return "invalid";
}

std::string_view lfo_waveform_name(tabletfx::FlangerLfoWaveform value) {
    switch (value) {
    case tabletfx::FlangerLfoWaveform::Sine: return "sine";
    case tabletfx::FlangerLfoWaveform::Square: return "square";
    case tabletfx::FlangerLfoWaveform::Triangle: return "triangle";
    case tabletfx::FlangerLfoWaveform::SawUp: return "saw-up";
    case tabletfx::FlangerLfoWaveform::SawDown: return "saw-down";
    case tabletfx::FlangerLfoWaveform::Random: return "random";
    }
    return "invalid";
}

bool run_profile(std::string_view name, tabletfx::FlangerParameters parameters) {
    tabletfx::Flanger flanger(kSampleRate, kChannels, parameters);
    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    for (std::size_t frame = 0; frame < kBlockFrames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F *
                            3.14159265358979323846F * 220.0F / kSampleRate;
        const float sample = 0.4F * std::sin(phase);
        source[frame * kChannels] = sample;
        source[frame * kChannels + 1U] = sample;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        std::copy(source.begin(), source.end(), block.begin());
        const auto allocation_count_before = allocations.load(std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        flanger.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        process_allocations += allocations.load(std::memory_order_relaxed) -
                               allocation_count_before;
        for (float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed = std::chrono::duration<double, std::micro>(
                finish - start).count();
            durations.push_back(elapsed);
            deadline_misses += elapsed > kBudgetUs ? 1U : 0U;
        }
    }

    std::sort(durations.begin(), durations.end());
    const auto stats = summarize(durations);
    const float effective_mix = flanger.effective_mix();
    const float effective_depth_ms = flanger.effective_depth_ms();
    std::cout << name
              << " callbacks=" << kMeasuredCallbacks
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kBudgetUs
              << " base_mix=" << parameters.mix
              << " global_mix_enabled=" << (parameters.global_mix_enabled ? "true" : "false")
              << " global_mix_offset=" << parameters.global_mix_offset
              << " effective_mix=" << effective_mix
              << " auto_depth_profile=" << auto_depth_name(parameters.auto_depth)
              << " lfo_quantize_steps=" << static_cast<unsigned>(parameters.lfo_quantize_steps)
              << " lfo_high_cut_hz=" << parameters.lfo_high_cut_hz
              << " lfo_waveform=" << lfo_waveform_name(parameters.lfo_waveform)
              << " effective_depth_ms=" << effective_depth_ms
              << " memory_bytes=" << flanger.memory_bytes()
              << " fixed_added_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_us=" << stats.p50 << " p50_percent=" << budget_percent(stats.p50)
              << " p95_us=" << stats.p95 << " p95_percent=" << budget_percent(stats.p95)
              << " p99_us=" << stats.p99 << " p99_percent=" << budget_percent(stats.p99)
              << " p99_9_us=" << stats.p999 << " p99_9_percent=" << budget_percent(stats.p999)
              << " max_us=" << stats.maximum
              << " max_percent=" << budget_percent(stats.maximum)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && process_allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::FlangerParameters disabled;
    disabled.mix = 0.35F;
    disabled.global_mix_offset = 0.2F;
    const bool disabled_ok = run_profile("flanger_global_mix_disabled", disabled);
    disabled.global_mix_enabled = true;
    const bool enabled_ok = run_profile("flanger_global_mix_enabled_plus_20pp", disabled);
    constexpr std::array<tabletfx::FlangerAutoDepth, 4> profiles{
        tabletfx::FlangerAutoDepth::Off,
        tabletfx::FlangerAutoDepth::Low,
        tabletfx::FlangerAutoDepth::Medium,
        tabletfx::FlangerAutoDepth::High,
    };
    constexpr std::array<std::string_view, 4> names{
        "flanger_auto_depth_off",
        "flanger_auto_depth_low_project_profile",
        "flanger_auto_depth_medium_project_profile",
        "flanger_auto_depth_high_project_profile",
    };
    bool auto_depth_ok = true;
    for (std::size_t i = 0; i < profiles.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.auto_depth = profiles[i];
        auto_depth_ok = run_profile(names[i], parameters) && auto_depth_ok;
    }
    constexpr std::array<std::uint8_t, 4> quantize_steps{0U, 2U, 8U, 16U};
    constexpr std::array<std::string_view, 4> quantize_names{
        "flanger_lfo_quantize_off",
        "flanger_lfo_quantize_2_project_steps",
        "flanger_lfo_quantize_8_project_steps",
        "flanger_lfo_quantize_16_project_steps",
    };
    bool quantize_ok = true;
    for (std::size_t i = 0; i < quantize_steps.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.lfo_quantize_steps = quantize_steps[i];
        quantize_ok = run_profile(quantize_names[i], parameters) && quantize_ok;
    }
    constexpr std::array<float, 2> high_cut_hz{50.0F, 2.0F};
    constexpr std::array<std::string_view, 2> high_cut_names{
        "flanger_lfo_high_cut_50_hz_unfiltered",
        "flanger_lfo_high_cut_2_hz_project_smoothing",
    };
    bool high_cut_ok = true;
    for (std::size_t i = 0; i < high_cut_hz.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.lfo_high_cut_hz = high_cut_hz[i];
        high_cut_ok = run_profile(high_cut_names[i], parameters) && high_cut_ok;
    }
    constexpr std::array<float, 2> square_high_cut_hz{50.0F, 2.0F};
    constexpr std::array<std::string_view, 2> square_names{
        "flanger_square_lfo_50_hz_unfiltered",
        "flanger_square_lfo_2_hz_high_cut",
    };
    bool square_ok = true;
    for (std::size_t i = 0; i < square_high_cut_hz.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Square;
        parameters.lfo_high_cut_hz = square_high_cut_hz[i];
        square_ok = run_profile(square_names[i], parameters) && square_ok;
    }
    constexpr std::array<float, 2> triangle_high_cut_hz{50.0F, 2.0F};
    constexpr std::array<std::string_view, 2> triangle_names{
        "flanger_triangle_lfo_50_hz_unfiltered",
        "flanger_triangle_lfo_2_hz_high_cut",
    };
    bool triangle_ok = true;
    for (std::size_t i = 0; i < triangle_high_cut_hz.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Triangle;
        parameters.lfo_high_cut_hz = triangle_high_cut_hz[i];
        triangle_ok = run_profile(triangle_names[i], parameters) && triangle_ok;
    }
    tabletfx::FlangerParameters quantized_triangle;
    quantized_triangle.rate_hz = 4.0F;
    quantized_triangle.base_delay_ms = 3.0F;
    quantized_triangle.depth_ms = 1.2F;
    quantized_triangle.lfo_waveform = tabletfx::FlangerLfoWaveform::Triangle;
    quantized_triangle.lfo_quantize_steps = 8U;
    quantized_triangle.lfo_high_cut_hz = 2.0F;
    triangle_ok = run_profile("flanger_triangle_lfo_8_steps_2_hz_high_cut",
                              quantized_triangle) && triangle_ok;
    constexpr std::array<tabletfx::FlangerLfoWaveform, 2> saw_waveforms{
        tabletfx::FlangerLfoWaveform::SawUp,
        tabletfx::FlangerLfoWaveform::SawDown,
    };
    bool saw_ok = true;
    for (std::size_t i = 0U; i < saw_waveforms.size(); ++i) {
        for (const float high_cut : {50.0F, 2.0F}) {
            tabletfx::FlangerParameters parameters;
            parameters.rate_hz = 4.0F;
            parameters.base_delay_ms = 3.0F;
            parameters.depth_ms = 1.2F;
            parameters.lfo_waveform = saw_waveforms[i];
            parameters.lfo_high_cut_hz = high_cut;
            const std::string_view profile_name = high_cut == 50.0F
                ? (i == 0U ? "flanger_saw_up_50_hz_unfiltered"
                           : "flanger_saw_down_50_hz_unfiltered")
                : (i == 0U ? "flanger_saw_up_2_hz_high_cut"
                           : "flanger_saw_down_2_hz_high_cut");
            saw_ok = run_profile(profile_name, parameters) && saw_ok;
        }
        tabletfx::FlangerParameters quantized_saw;
        quantized_saw.rate_hz = 4.0F;
        quantized_saw.base_delay_ms = 3.0F;
        quantized_saw.depth_ms = 1.2F;
        quantized_saw.lfo_waveform = saw_waveforms[i];
        quantized_saw.lfo_quantize_steps = 8U;
        quantized_saw.lfo_high_cut_hz = 2.0F;
        const std::string_view quantized_profile = i == 0U
            ? "flanger_saw_up_8_steps_2_hz_high_cut"
            : "flanger_saw_down_8_steps_2_hz_high_cut";
        saw_ok = run_profile(quantized_profile, quantized_saw) && saw_ok;
    }
    constexpr std::array<float, 2> random_high_cut_hz{50.0F, 2.0F};
    constexpr std::array<std::string_view, 2> random_names{
        "flanger_random_lfo_50_hz_unfiltered",
        "flanger_random_lfo_2_hz_high_cut",
    };
    bool random_ok = true;
    for (std::size_t i = 0U; i < random_high_cut_hz.size(); ++i) {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = 4.0F;
        parameters.base_delay_ms = 3.0F;
        parameters.depth_ms = 1.2F;
        parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Random;
        parameters.lfo_high_cut_hz = random_high_cut_hz[i];
        random_ok = run_profile(random_names[i], parameters) && random_ok;
    }
    tabletfx::FlangerParameters random_quantize_ignored;
    random_quantize_ignored.rate_hz = 4.0F;
    random_quantize_ignored.base_delay_ms = 3.0F;
    random_quantize_ignored.depth_ms = 1.2F;
    random_quantize_ignored.lfo_waveform = tabletfx::FlangerLfoWaveform::Random;
    random_quantize_ignored.lfo_quantize_steps = 8U;
    random_quantize_ignored.lfo_high_cut_hz = 2.0F;
    random_ok = run_profile("flanger_random_lfo_8_steps_ignored_2_hz_high_cut",
                            random_quantize_ignored) && random_ok;
    return disabled_ok && enabled_ok && auto_depth_ok && quantize_ok && high_cut_ok &&
           square_ok && triangle_ok && saw_ok && random_ok
        ? 0
        : 1;
}
