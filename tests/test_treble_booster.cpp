#include "tabletfx/effects/treble_booster.hpp"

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
    constexpr double kTwoPi = 6.2831853071795864769;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double phase = kTwoPi * static_cast<double>(frequency_hz) *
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

double rendered_rms(float frequency_hz,
                    tabletfx::TrebleBoosterParameters parameters) {
    parameters.smoothing_ms = 0.0F;
    tabletfx::TrebleBooster booster(48000.0F, parameters);
    auto samples = sine(frequency_hz, 48000U);
    booster.process(samples, 1U);
    return rms(samples, 12000U);
}

void test_defaults_bounds_and_memory() {
    tabletfx::TrebleBooster booster;
    const auto defaults = booster.parameters();
    require(booster.id() == "treble-booster",
            "treble booster stable ID changed");
    require(defaults.cutoff_hz == 500.0F && defaults.boost_db == 6.0F &&
                defaults.level_db == 0.0F && defaults.mix == 1.0F &&
                defaults.smoothing_ms == 10.0F,
            "treble booster sane defaults changed");
    require(booster.memory_bytes() == sizeof(booster),
            "memory report differs from fixed processor state");

    booster.set_cutoff_hz(-1.0F);
    require(booster.cutoff_hz() == 200.0F, "cutoff lower bound failed");
    booster.set_cutoff_hz(10000.0F);
    require(booster.cutoff_hz() == 1800.0F, "cutoff upper bound failed");
    booster.set_boost_db(-1.0F);
    require(booster.boost_db() == 0.0F, "boost lower bound failed");
    booster.set_boost_db(30.0F);
    require(booster.boost_db() == 18.0F, "boost upper bound failed");
    booster.set_level_db(-100.0F);
    require(booster.level_db() == -24.0F, "level lower bound failed");
    booster.set_level_db(100.0F);
    require(booster.level_db() == 12.0F, "level upper bound failed");
    booster.set_mix(-1.0F);
    require(booster.mix() == 0.0F, "mix lower bound failed");
    booster.set_mix(2.0F);
    require(booster.mix() == 1.0F, "mix upper bound failed");
    booster.set_smoothing_ms(-1.0F);
    require(booster.smoothing_ms() == 0.0F, "smoothing lower bound failed");
    booster.set_smoothing_ms(200.0F);
    require(booster.smoothing_ms() == 100.0F,
            "smoothing upper bound failed");
}

void test_nonfinite_parameters_use_safe_defaults() {
    tabletfx::TrebleBoosterParameters parameters{};
    parameters.cutoff_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.boost_db = std::numeric_limits<float>::infinity();
    parameters.level_db = -std::numeric_limits<float>::infinity();
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    tabletfx::TrebleBooster booster(48000.0F, parameters);
    const auto actual = booster.parameters();
    require(actual.cutoff_hz == 500.0F && actual.boost_db == 6.0F &&
                actual.level_db == 0.0F && actual.mix == 1.0F &&
                actual.smoothing_ms == 10.0F,
            "non-finite parameter did not fall back to its sane default");

    booster.set_cutoff_hz(std::numeric_limits<float>::infinity());
    booster.set_boost_db(std::numeric_limits<float>::quiet_NaN());
    booster.set_level_db(std::numeric_limits<float>::quiet_NaN());
    booster.set_mix(std::numeric_limits<float>::infinity());
    booster.set_smoothing_ms(std::numeric_limits<float>::quiet_NaN());
    require(booster.cutoff_hz() == 500.0F && booster.boost_db() == 6.0F &&
                booster.level_db() == 0.0F && booster.mix() == 1.0F &&
                booster.smoothing_ms() == 10.0F,
            "non-finite setter did not restore its default");
}

void test_high_pass_and_linear_boost_response() {
    tabletfx::TrebleBoosterParameters parameters{};
    const double low = rendered_rms(100.0F, parameters);
    const double high = rendered_rms(10000.0F, parameters);
    require(low < high * 0.35,
            "one-pole high-pass did not attenuate low frequencies");

    parameters.cutoff_hz = 500.0F;
    parameters.boost_db = 0.0F;
    const double zero_boost = rendered_rms(10000.0F, parameters);
    parameters.boost_db = 6.0F;
    const double six_db = rendered_rms(10000.0F, parameters);
    require(six_db > zero_boost * 1.98 && six_db < zero_boost * 2.02,
            "6 dB boost must be a linear 2x gain at high frequencies");

    parameters.mix = 0.0F;
    parameters.level_db = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::TrebleBooster dry(48000.0F, parameters);
    std::array<float, 5> dry_samples{0.25F, -0.5F, 0.75F, -1.0F, 0.125F};
    const auto original = dry_samples;
    dry.process(dry_samples, 1U);
    require(dry_samples == original,
            "zero mix and unity level must be exact dry passthrough");
}

void test_mono_stereo_independence_and_unsupported_layout() {
    tabletfx::TrebleBoosterParameters parameters{};
    parameters.smoothing_ms = 0.0F;
    tabletfx::TrebleBooster mono(48000.0F, parameters);
    tabletfx::TrebleBooster stereo(48000.0F, parameters);
    auto left = sine(440.0F, 1024U);
    auto right = sine(880.0F, 1024U);
    std::vector<float> interleaved(left.size() * 2U);
    for (std::size_t frame = 0U; frame < left.size(); ++frame) {
        interleaved[frame * 2U] = left[frame];
        interleaved[frame * 2U + 1U] = right[frame];
    }
    mono.process(left, 1U);
    mono.reset();
    mono.process(right, 1U);
    stereo.process(interleaved, 2U);
    for (std::size_t frame = 0U; frame < left.size(); ++frame) {
        require(std::abs(interleaved[frame * 2U] - left[frame]) < 1.0e-7F &&
                    std::abs(interleaved[frame * 2U + 1U] - right[frame]) < 1.0e-7F,
                "stereo channels coupled or differ from independent mono paths");
    }

    std::array<float, 4> unsupported{0.1F, -0.2F, 0.3F, -0.4F};
    const auto original = unsupported;
    stereo.process(unsupported, 3U);
    require(unsupported == original,
            "unsupported multichannel layout should be left unchanged");
    stereo.process(unsupported, 0U);
    require(unsupported == original, "zero-channel input should be left unchanged");
}

void test_smoothing_reset_finite_recovery_and_allocation_free_process() {
    tabletfx::TrebleBooster whole;
    tabletfx::TrebleBooster split;
    whole.set_boost_db(18.0F);
    split.set_boost_db(18.0F);
    auto whole_buffer = sine(4000.0F, 997U);
    auto split_buffer = whole_buffer;
    whole.process(whole_buffer, 1U);
    constexpr std::array<std::size_t, 5> blocks{1U, 127U, 53U, 300U, 17U};
    std::size_t offset = 0U;
    std::size_t block_index = 0U;
    while (offset < split_buffer.size()) {
        const std::size_t count = std::min(blocks[block_index % blocks.size()],
                                           split_buffer.size() - offset);
        split.process(std::span<float>(split_buffer).subspan(offset, count), 1U);
        offset += count;
        ++block_index;
    }
    for (std::size_t i = 0U; i < whole_buffer.size(); ++i) {
        require(std::abs(whole_buffer[i] - split_buffer[i]) < 1.0e-6F,
                "control smoothing depends on callback partitioning");
    }

    whole.reset();
    tabletfx::TrebleBooster fresh;
    fresh.set_boost_db(18.0F);
    fresh.reset();
    auto after_reset = sine(440.0F, 512U);
    auto fresh_output = after_reset;
    whole.process(after_reset, 1U);
    fresh.process(fresh_output, 1U);
    require(after_reset == fresh_output,
            "reset did not clear filter memory and settle configured controls");

    std::array<float, 6> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(),
        0.25F};
    whole.process(invalid, 1U);
    for (const float sample : invalid) {
        require(std::isfinite(sample), "non-finite output escaped processing");
    }
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "non-finite input must recover to silence");

    whole.reset();
    std::array<float, 1> subnormal{
        std::numeric_limits<float>::denorm_min()};
    whole.process(subnormal, 1U);
    require(subnormal[0] == 0.0F,
            "subnormal input should flush to silence without denormal state");

    std::array<float, 256> audio{};
    audio.fill(0.1F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (unsigned int iteration = 0U; iteration < 100U; ++iteration) {
        whole.process(audio, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process allocated memory");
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
        test_defaults_bounds_and_memory();
        test_nonfinite_parameters_use_safe_defaults();
        test_high_pass_and_linear_boost_response();
        test_mono_stereo_independence_and_unsupported_layout();
        test_smoothing_reset_finite_recovery_and_allocation_free_process();
        std::cout << "Treble Booster tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Treble Booster test failure: " << error.what() << '\n';
        return 1;
    }
}
