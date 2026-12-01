#include "tabletfx/effects/porta_box424.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

std::atomic<bool> g_count_allocations{false};
std::atomic<std::size_t> g_allocation_count{0U};

void require(bool condition, std::string_view message) {
    if (!condition) {
        throw std::runtime_error(std::string(message));
    }
}

float rms(const std::span<const float> values) {
    double sum = 0.0;
    for (const float value : values) {
        sum += static_cast<double>(value) * static_cast<double>(value);
    }
    return values.empty()
        ? 0.0F
        : static_cast<float>(std::sqrt(sum / static_cast<double>(values.size())));
}

std::array<float, 512> sine(float frequency_hz, float amplitude = 0.35F) {
    std::array<float, 512> result{};
    constexpr float sample_rate = 48000.0F;
    constexpr float two_pi = 6.2831853071795864769F;
    for (std::size_t index = 0; index < result.size(); ++index) {
        result[index] = amplitude * std::sin(
            two_pi * frequency_hz * static_cast<float>(index) / sample_rate);
    }
    return result;
}

void test_identity_and_sane_defaults() {
    tabletfx::PortaBox424 effect;
    const auto parameters = effect.parameters();
    require(effect.id() == "porta-box424", "stable effect ID changed");
    require(parameters.gain1_db == 8.0F && parameters.gain2_db == 4.0F,
            "project defaults for the two gain stages changed");
    require(parameters.bass_db == 0.0F && parameters.treble_db == 0.0F &&
                parameters.level_db == 0.0F,
            "neutral tone/level defaults changed");
    require(effect.memory_bytes() >= sizeof(tabletfx::PortaBox424),
            "memory reporting must include the fixed processor object");
}

void test_parameter_sanitization() {
    tabletfx::PortaBox424Parameters parameters;
    parameters.gain1_db = -500.0F;
    parameters.gain2_db = 500.0F;
    parameters.bass_db = std::numeric_limits<float>::quiet_NaN();
    parameters.treble_db = std::numeric_limits<float>::infinity();
    parameters.level_db = -500.0F;
    const auto clean = tabletfx::PortaBox424::sanitize(parameters);
    require(clean.gain1_db == 0.0F, "Gain 1 lower bound was not applied");
    require(clean.gain2_db == 36.0F, "Gain 2 upper bound was not applied");
    require(clean.bass_db == 0.0F, "non-finite bass must use its default");
    require(clean.treble_db == 0.0F, "non-finite treble must use its default");
    require(clean.level_db == -24.0F, "Level lower bound was not applied");
}

void test_signal_and_individual_controls() {
    auto input = sine(440.0F);
    const auto source = input;
    tabletfx::PortaBox424 baseline;
    baseline.process(input, 1U);
    const float baseline_rms = rms(input);
    require(std::isfinite(baseline_rms) && baseline_rms > 0.01F,
            "default processing did not produce a finite, audible signal");
    bool changed = false;
    for (std::size_t i = 0; i < input.size(); ++i) {
        changed = changed || std::abs(input[i] - source[i]) > 1.0e-5F;
    }
    require(changed, "enabled processing did not change the signal");

    const auto render = [&](tabletfx::PortaBox424Parameters parameters) {
        tabletfx::PortaBox424 effect(48000.0F, parameters);
        auto signal = source;
        effect.process(signal, 1U);
        return signal;
    };
    const auto base = render({});
    for (int control = 0; control < 5; ++control) {
        auto parameters = tabletfx::PortaBox424Parameters{};
        switch (control) {
        case 0: parameters.gain1_db = 24.0F; break;
        case 1: parameters.gain2_db = 24.0F; break;
        case 2: parameters.bass_db = 9.0F; break;
        case 3: parameters.treble_db = -9.0F; break;
        case 4: parameters.level_db = -6.0F; break;
        }
        const auto altered = render(parameters);
        double difference = 0.0;
        for (std::size_t i = 0; i < base.size(); ++i) {
            difference += std::abs(static_cast<double>(base[i] - altered[i]));
        }
        require(difference > 0.05,
                "an individually documented control did not affect the output");
    }
}

void test_bounds_non_finite_and_silence() {
    tabletfx::PortaBox424Parameters maximum;
    maximum.gain1_db = 36.0F;
    maximum.gain2_db = 36.0F;
    maximum.bass_db = 12.0F;
    maximum.treble_db = 12.0F;
    maximum.level_db = 12.0F;
    tabletfx::PortaBox424 effect(48000.0F, maximum);
    std::array<float, 10> signal{
        0.0F, 0.25F, -0.25F, 1.0F, -1.0F,
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 1.0e30F, -1.0e30F};
    effect.process(signal, 1U);
    for (const float sample : signal) {
        require(std::isfinite(sample), "processing must contain non-finite input");
        require(std::abs(sample) <= 16.0F,
                "output exceeded the documented project safety bound");
    }

    tabletfx::PortaBox424 silence_effect;
    std::array<float, 16> silence{};
    silence_effect.process(silence, 2U);
    for (const float sample : silence) {
        require(sample == 0.0F, "silence should remain silent");
    }
}

void test_mono_stereo_independence() {
    auto left = sine(330.0F);
    auto right = sine(880.0F, 0.2F);
    auto stereo = std::array<float, 1024>{};
    for (std::size_t frame = 0; frame < left.size(); ++frame) {
        stereo[frame * 2U] = left[frame];
        stereo[frame * 2U + 1U] = right[frame];
    }

    tabletfx::PortaBox424 stereo_effect;
    tabletfx::PortaBox424 left_effect;
    tabletfx::PortaBox424 right_effect;
    stereo_effect.process(stereo, 2U);
    left_effect.process(left, 1U);
    right_effect.process(right, 1U);
    for (std::size_t frame = 0; frame < left.size(); ++frame) {
        require(std::abs(stereo[frame * 2U] - left[frame]) < 1.0e-6F,
                "left-channel filter state leaked from the right channel");
        require(std::abs(stereo[frame * 2U + 1U] - right[frame]) < 1.0e-6F,
                "right-channel filter state leaked from the left channel");
    }
}

void test_block_partition_and_reset() {
    auto source = sine(220.0F);
    auto one_block = source;
    auto partitioned = source;
    tabletfx::PortaBox424 a;
    tabletfx::PortaBox424 b;
    a.process(one_block, 1U);
    constexpr std::size_t chunk_frames = 37U;
    for (std::size_t offset = 0; offset < partitioned.size(); offset += chunk_frames) {
        const std::size_t count = std::min(chunk_frames, partitioned.size() - offset);
        b.process(std::span<float>(partitioned.data() + offset, count), 1U);
    }
    for (std::size_t i = 0; i < one_block.size(); ++i) {
        require(std::abs(one_block[i] - partitioned[i]) < 1.0e-6F,
                "audio changed when the block was partitioned");
    }

    tabletfx::PortaBox424 reset_effect;
    auto first = source;
    reset_effect.process(first, 1U);
    const tabletfx::PortaBox424Parameters reset_parameters{
        18.0F, 12.0F, 6.0F, -3.0F, -2.0F};
    reset_effect.set_parameters(reset_parameters);
    std::array<float, 64> ramp{};
    ramp.fill(0.1F);
    reset_effect.process(ramp, 1U);
    reset_effect.reset();
    tabletfx::PortaBox424 expected(48000.0F, reset_parameters);
    auto after_reset = source;
    reset_effect.process(after_reset, 1U);
    auto expected_output = source;
    expected.process(expected_output, 1U);
    for (std::size_t i = 0; i < first.size(); ++i) {
        require(std::abs(expected_output[i] - after_reset[i]) < 1.0e-6F,
                "reset did not restore deterministic filter state");
    }
}

void test_parameter_ramp_and_allocation_free_process() {
    tabletfx::PortaBox424 effect;
    std::array<float, 512> signal{};
    signal.fill(0.15F);
    effect.set_parameters({24.0F, 16.0F, 6.0F, -4.0F, 2.0F});

    const std::size_t before = g_allocation_count.load(std::memory_order_relaxed);
    g_count_allocations.store(true, std::memory_order_relaxed);
    effect.process(signal, 1U);
    g_count_allocations.store(false, std::memory_order_relaxed);
    const std::size_t after = g_allocation_count.load(std::memory_order_relaxed);
    require(after == before, "process allocated memory");
    for (const float sample : signal) {
        require(std::isfinite(sample), "smoothed parameter transition became non-finite");
    }
}

void test_unsupported_channel_count_is_unchanged() {
    tabletfx::PortaBox424 effect;
    std::array<float, 12> signal{};
    for (std::size_t i = 0; i < signal.size(); ++i) {
        signal[i] = static_cast<float>(i) * 0.01F;
    }
    const auto original = signal;
    effect.process(signal, 3U);
    require(signal == original, "unsupported channel count must pass through untouched");
}

} // namespace

void* operator new(std::size_t size) {
    if (g_count_allocations.load(std::memory_order_relaxed)) {
        g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (size == 0U) {
        size = 1U;
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (g_count_allocations.load(std::memory_order_relaxed)) {
        g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (size == 0U) {
        size = 1U;
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_identity_and_sane_defaults();
        test_parameter_sanitization();
        test_signal_and_individual_controls();
        test_bounds_non_finite_and_silence();
        test_mono_stereo_independence();
        test_block_partition_and_reset();
        test_parameter_ramp_and_allocation_free_process();
        test_unsupported_channel_count_is_unchanged();
        std::cout << "All PortaBox-inspired distortion tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "PortaBox-inspired distortion test failure: "
                  << error.what() << '\n';
        return 1;
    }
}
