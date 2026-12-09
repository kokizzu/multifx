#include "tabletfx/effects/adaptive_noise_reducer.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <numbers>
#include <span>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

float rms(std::span<const float> samples) {
    double sum = 0.0;
    for (float sample : samples) sum += static_cast<double>(sample) * sample;
    return samples.empty() ? 0.0F : static_cast<float>(std::sqrt(
        sum / static_cast<double>(samples.size())));
}

std::vector<float> make_tone(float frequency_hz, float amplitude,
                             std::size_t frames, float sample_rate,
                             std::uint16_t channels = 1U) {
    std::vector<float> result(frames * channels);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float sample = amplitude * std::sin(
            2.0F * std::numbers::pi_v<float> * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            result[frame * channels + channel] = sample;
        }
    }
    return result;
}

void test_defaults_and_descriptor() {
    tabletfx::AdaptiveNoiseReducer effect;
    const auto parameters = effect.parameters();
    require(effect.id() == "adaptive-noise-reducer",
            "stable adaptive noise reducer id changed");
    require(effect.memory_bytes() == sizeof(effect),
            "owned state bytes must match the fixed-size processor object");
    require(parameters.line_frequency == tabletfx::ACLineFrequency::Hz50 &&
                parameters.strength_percent == 75.0F &&
                parameters.learn_below_dbfs == -36.0F &&
                parameters.quiet_hold_ms == 250.0F,
            "project defaults changed unexpectedly");
    require(tabletfx::kAdaptiveNoiseReducerDescriptor.fixed_latency_frames == 0U &&
                !tabletfx::kAdaptiveNoiseReducerDescriptor.process_allocates &&
                !tabletfx::kAdaptiveNoiseReducerDescriptor.process_uses_locks,
            "descriptor must report zero fixed latency, allocations, and locks");
}

void test_50_and_60_hz_hum_are_learned_and_reduced() {
    for (const auto [frequency, mains] : {
             std::pair{50.0F, tabletfx::ACLineFrequency::Hz50},
             std::pair{60.0F, tabletfx::ACLineFrequency::Hz60}}) {
        tabletfx::AdaptiveNoiseReducerParameters parameters;
        parameters.line_frequency = mains;
        parameters.strength_percent = 100.0F;
        parameters.learn_below_dbfs = -30.0F;
        parameters.quiet_hold_ms = 50.0F;
        tabletfx::AdaptiveNoiseReducer effect(48000.0F, parameters);
        auto hum = make_tone(frequency, 0.01F, 96000U, 48000.0F);
        const float before = rms(std::span<const float>(hum).subspan(0U, 12000U));
        effect.process(hum, 1U);
        const float after = rms(std::span<const float>(hum).subspan(60000U));
        require(after < before * 0.12F,
                std::to_string(static_cast<int>(frequency)) +
                    " Hz coherent hum was not reduced after the learning interval; ratio=" +
                    std::to_string(after / before));
    }
}

void test_guitar_tone_and_decaying_tail_survive() {
    tabletfx::AdaptiveNoiseReducerParameters parameters;
    parameters.line_frequency = tabletfx::ACLineFrequency::Hz50;
    parameters.strength_percent = 100.0F;
    parameters.learn_below_dbfs = -30.0F;
    parameters.quiet_hold_ms = 50.0F;
    tabletfx::AdaptiveNoiseReducer effect(48000.0F, parameters);

    auto background = make_tone(50.0F, 0.01F, 48000U, 48000.0F);
    effect.process(background, 1U);

    constexpr std::size_t frames = 144000U;
    std::vector<float> tail(frames);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float time = static_cast<float>(frame) / 48000.0F;
        tail[frame] = 0.2F * std::exp(-time / 1.1F) * std::sin(
            2.0F * std::numbers::pi_v<float> * 440.0F * time);
    }
    const float input_rms = rms(std::span<const float>(tail).subspan(48000U));
    effect.process(tail, 1U);
    const float output_rms = rms(std::span<const float>(tail).subspan(48000U));
    require(output_rms > input_rms * 0.98F && output_rms < input_rms * 1.02F,
            "a decaying 440 Hz guitar-like tone was materially changed");
}

void test_bounds_stereo_reset_and_no_allocations() {
    tabletfx::AdaptiveNoiseReducerParameters parameters;
    parameters.line_frequency = static_cast<tabletfx::ACLineFrequency>(255U);
    parameters.strength_percent = 200.0F;
    parameters.learn_below_dbfs = -100.0F;
    parameters.quiet_hold_ms = -1.0F;
    tabletfx::AdaptiveNoiseReducer effect(48000.0F, parameters);
    const auto bounded = effect.parameters();
    require(bounded.line_frequency == tabletfx::ACLineFrequency::Hz50 &&
                bounded.strength_percent == 100.0F &&
                bounded.learn_below_dbfs == -72.0F &&
                bounded.quiet_hold_ms == 50.0F,
            "invalid or out-of-range controls were not bounded");

    parameters.line_frequency = tabletfx::ACLineFrequency::Hz60;
    parameters.strength_percent = 100.0F;
    parameters.learn_below_dbfs = -30.0F;
    parameters.quiet_hold_ms = 50.0F;
    effect.configure(48000.0F, parameters);
    auto stereo = make_tone(60.0F, 0.01F, 48000U, 48000.0F, 2U);
    effect.process(stereo, 2U);
    require(std::all_of(stereo.begin(), stereo.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "stereo processing generated non-finite output");

    effect.reset();
    auto fresh = make_tone(60.0F, 0.01F, 1024U, 48000.0F, 2U);
    const auto original = fresh;
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    effect.process(fresh, 2U);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(before == after,
            "audio processing allocated memory");
    require(fresh == original,
            "reset should clear learned coefficients before a new quiet-hold interval");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_and_descriptor();
        test_50_and_60_hz_hum_are_learned_and_reduced();
        test_guitar_tone_and_decaying_tail_survive();
        test_bounds_stereo_reset_and_no_allocations();
        std::cout << "Adaptive noise reducer tests passed\n";
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << "Adaptive noise reducer test failure: "
                  << exception.what() << '\n';
        return 1;
    }
}
