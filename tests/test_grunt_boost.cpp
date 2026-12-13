#include "tabletfx/effects/grunt_boost.hpp"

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
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> count_allocations{false};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> sine(float frequency_hz, std::size_t frames,
                        float amplitude = 0.1F) {
    std::vector<float> samples(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double phase = 6.2831853071795864769 * frequency_hz *
                             static_cast<double>(frame) / 48000.0;
        samples[frame] = amplitude * static_cast<float>(std::sin(phase));
    }
    return samples;
}

double rms(std::span<const float> samples, std::size_t start) {
    double sum = 0.0;
    for (std::size_t i = start; i < samples.size(); ++i) {
        const double sample = samples[i];
        sum += sample * sample;
    }
    return std::sqrt(sum / static_cast<double>(samples.size() - start));
}

void test_public_contract_and_exact_safe_default() {
    tabletfx::GruntBoost boost;
    require(boost.id() == "grunt-boost-project-authored",
            "project-authored stable ID changed");
    require(boost.parameters().gain_db == 0.0F,
            "safe default must be 0 dB");
    require(boost.memory_bytes() == sizeof(boost) &&
                tabletfx::grunt_boost_descriptor().state_bytes == sizeof(boost),
            "owned state report differs from object size");
    const auto& descriptor = tabletfx::grunt_boost_descriptor();
    require(descriptor.parameters.size() == 1U &&
                descriptor.parameters[0U].key == "gain_db" &&
                descriptor.parameters[0U].minimum == 0.0F &&
                descriptor.parameters[0U].maximum == 20.0F,
            "one-knob descriptor bounds changed");

    std::array<float, 8> samples{
        0.0F, 0.25F, -0.5F, 0.75F, -1.0F, 0.03125F, -0.125F, 0.875F};
    const auto original = samples;
    boost.process(samples, 2U);
    require(samples == original,
            "0 dB default must be bit-exact passthrough");
}

void test_project_filter_tightens_low_end_at_full_boost() {
    tabletfx::GruntBoost low_frequency(48000.0F, {20.0F});
    tabletfx::GruntBoost high_frequency(48000.0F, {20.0F});
    auto low = sine(100.0F, 48000U);
    auto high = sine(1000.0F, 48000U);
    const auto high_input = sine(1000.0F, 48000U);
    low_frequency.process(low, 1U);
    high_frequency.process(high, 1U);

    const double low_gain = rms(low, 5000U) / rms(sine(100.0F, 48000U), 5000U);
    const double high_gain = rms(high, 5000U) / rms(high_input, 5000U);
    require(high_gain > 9.7 && high_gain < 10.1,
            "20 dB must produce approximately 10x gain at 1 kHz");
    require(low_gain < high_gain * 0.75,
            "project-authored one-pole filter must attenuate low end more than 1 kHz");
}

void test_smoothing_bounds_reset_and_no_allocation() {
    tabletfx::GruntBoost boost;
    boost.set_parameters({100.0F});
    require(boost.parameters().gain_db == 20.0F,
            "boost setting exceeded its 20 dB maximum");
    boost.set_parameters({-5.0F});
    require(boost.parameters().gain_db == 0.0F,
            "boost setting fell below 0 dB");
    boost.set_parameters({std::numeric_limits<float>::quiet_NaN()});
    require(boost.parameters().gain_db == 0.0F,
            "non-finite boost setting did not fall back to 0 dB");

    boost.set_parameters({20.0F});
    auto samples = sine(1000.0F, 480U);
    const float first_input = samples[1U];
    boost.process(samples, 1U);
    const float first_ratio = samples[1U] / first_input;
    const double settled_ratio = rms(samples, 384U) /
                                 rms(sine(1000.0F, 480U), 384U);
    require(first_ratio > 1.0F && first_ratio < 2.0F &&
                settled_ratio > first_ratio * 2.0,
            "gain/filter changes must ramp over the fixed 10 ms control time");
    boost.reset();
    require(boost.parameters().gain_db == 20.0F,
            "reset changed the selected knob setting");

    std::array<float, 256> audio{};
    audio.fill(0.1F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    boost.process(audio, 2U);
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "audio processing allocated memory");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_public_contract_and_exact_safe_default();
        test_project_filter_tightens_low_end_at_full_boost();
        test_smoothing_bounds_reset_and_no_allocation();
        std::cout << "Grunt Boost tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Grunt Boost test failure: " << error.what() << '\n';
        return 1;
    }
}
