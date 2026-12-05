#include "tabletfx/effects/twelve_string_doubler.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0};
constexpr float kSampleRate = 48000.0F;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool same_bits(float left, float right) {
    return std::bit_cast<std::uint32_t>(left) ==
           std::bit_cast<std::uint32_t>(right);
}

std::vector<float> make_signal(std::size_t frames, std::uint16_t channels,
                               const std::vector<double>& frequencies) {
    std::vector<float> result(frames * channels, 0.0F);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            double value = 0.0;
            for (const double frequency : frequencies) {
                const double channel_scale = channel == 0U ? 1.0 : 0.6;
                value += channel_scale * 0.18 * std::sin(
                    2.0 * kPi * frequency * static_cast<double>(frame) /
                    static_cast<double>(kSampleRate));
            }
            result[frame * channels + channel] = static_cast<float>(value);
        }
    }
    return result;
}

double amplitude_near(const std::vector<float>& samples, double frequency,
                      std::uint16_t channels, std::uint16_t channel = 0U) {
    const std::size_t start_frame = 12000U;
    const std::size_t length = 24000U;
    double cosine = 0.0;
    double sine = 0.0;
    double window_sum = 0.0;
    for (std::size_t index = 0; index < length; ++index) {
        const double window = 0.5 - 0.5 * std::cos(
            2.0 * kPi * static_cast<double>(index) /
            static_cast<double>(length - 1U));
        const double phase = 2.0 * kPi * frequency *
                             static_cast<double>(index) /
                             static_cast<double>(kSampleRate);
        const double value = static_cast<double>(
            samples[(start_frame + index) * channels + channel]) * window;
        cosine += value * std::cos(phase);
        sine += value * std::sin(phase);
        window_sum += window;
    }
    return 2.0 * std::hypot(cosine, sine) / window_sum;
}

void test_sane_default_is_bit_exact_dry_and_low_memory() {
    tabletfx::TwelveStringDoubler effect(kSampleRate, 2U);
    require(effect.id() == "twelve-string-doubler",
            "effect ID must be stable");
    require(effect.parameters().wet_level == 0.0F,
            "wet partner must default off to preserve the existing tone");
    require(effect.memory_bytes() >= sizeof(effect) &&
                effect.memory_bytes() < 32U * 1024U,
            "48 kHz stereo state should remain below 32 KiB");

    auto signal = make_signal(4096U, 2U, {82.4069, 110.0, 164.8138, 220.0});
    const auto original = signal;
    effect.process(signal, 2U);
    require(signal.size() == original.size(), "dry process changed sample count");
    for (std::size_t index = 0; index < signal.size(); ++index) {
        require(same_bits(signal[index], original[index]),
                "default-off wet level must preserve dry samples bit-for-bit");
    }
}

void test_wet_voice_is_delayed_and_dry_path_is_immediate() {
    tabletfx::TwelveStringDoubler effect(kSampleRate, 1U);
    tabletfx::TwelveStringDoublerParameters parameters;
    parameters.wet_level = 0.25F;
    parameters.delay_ms = 12.0F;
    parameters.detune_depth_ms = 0.0F;
    parameters.rate_hz = 0.4F;
    effect.set_parameters(parameters);

    std::array<float, 2048U> impulse{};
    impulse[0] = 1.0F;
    effect.process(impulse, 1U);
    require(impulse[0] == 1.0F,
            "the direct impulse must pass without fixed latency or attenuation");
    for (std::size_t frame = 1U; frame < 575U; ++frame) {
        require(impulse[frame] == 0.0F,
                "the wet partner must not precede its selected delay time");
    }
    require(std::abs(impulse[576U] - 0.25F) < 1.0e-6F,
            "the wet partner should appear at the configured 12 ms delay");
}

void test_chord_components_stereo_isolation_and_audible_modulation() {
    tabletfx::TwelveStringDoubler effect(kSampleRate, 2U);
    tabletfx::TwelveStringDoublerParameters parameters;
    parameters.wet_level = 0.24F;
    parameters.delay_ms = 11.0F;
    parameters.detune_depth_ms = 1.5F;
    parameters.rate_hz = 0.7F;
    effect.set_parameters(parameters);

    auto chord = make_signal(48000U, 2U, {82.4069, 110.0, 164.8138, 220.0});
    const auto dry = chord;
    effect.process(chord, 2U);
    for (const double frequency : {82.4069, 110.0, 164.8138, 220.0}) {
        require(amplitude_near(chord, frequency, 2U) > 0.015,
                "the wet layer must preserve played chord fundamentals");
    }
    double difference_energy = 0.0;
    for (std::size_t index = 0; index < chord.size(); ++index) {
        const double difference = static_cast<double>(chord[index] - dry[index]);
        difference_energy += difference * difference;
    }
    const double rms_difference = std::sqrt(
        difference_energy / static_cast<double>(chord.size()));
    require(rms_difference > 0.015,
            "enabled delayed partner should measurably change the signal");

    tabletfx::TwelveStringDoubler mono(kSampleRate, 2U, parameters);
    std::array<float, 4096U> left_only{};
    for (std::size_t frame = 0; frame < left_only.size() / 2U; ++frame) {
        left_only[frame * 2U] = static_cast<float>(0.2 * std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(frame) /
            static_cast<double>(kSampleRate)));
    }
    mono.process(left_only, 2U);
    for (std::size_t frame = 0; frame < left_only.size() / 2U; ++frame) {
        require(left_only[frame * 2U + 1U] == 0.0F,
                "a mono left signal must not leak into the right channel");
    }
}

void test_parameter_bounds_non_finite_sanitization_and_partitioning() {
    tabletfx::TwelveStringDoubler effect(kSampleRate, 2U);
    tabletfx::TwelveStringDoublerParameters parameters;
    parameters.wet_level = 20.0F;
    parameters.delay_ms = -4.0F;
    parameters.detune_depth_ms = 40.0F;
    parameters.rate_hz = 20.0F;
    effect.set_parameters(parameters);
    const auto bounded = effect.parameters();
    require(bounded.wet_level == 0.5F && bounded.delay_ms == 6.0F &&
                bounded.detune_depth_ms == 2.0F && bounded.rate_hz == 2.0F,
            "project-authored controls must clamp to documented code bounds");

    const auto before_invalid = effect.parameters();
    parameters.wet_level = std::numeric_limits<float>::quiet_NaN();
    parameters.delay_ms = std::numeric_limits<float>::infinity();
    parameters.detune_depth_ms = -std::numeric_limits<float>::infinity();
    parameters.rate_hz = std::numeric_limits<float>::quiet_NaN();
    effect.set_parameters(parameters);
    const auto after_invalid = effect.parameters();
    require(after_invalid.wet_level == before_invalid.wet_level &&
                after_invalid.delay_ms == before_invalid.delay_ms &&
                after_invalid.detune_depth_ms == before_invalid.detune_depth_ms &&
                after_invalid.rate_hz == before_invalid.rate_hz,
            "non-finite control updates must retain the last valid values");

    parameters.wet_level = 0.2F;
    parameters.delay_ms = 14.0F;
    parameters.detune_depth_ms = 1.1F;
    parameters.rate_hz = 0.9F;
    tabletfx::TwelveStringDoubler one_call(kSampleRate, 2U, parameters);
    tabletfx::TwelveStringDoubler partitioned(kSampleRate, 2U, parameters);
    auto whole = make_signal(2048U, 2U, {110.0, 164.8138, 220.0});
    auto split = whole;
    one_call.process(whole, 2U);
    constexpr std::array<std::size_t, 8U> partitions{1U, 7U, 63U, 2U,
                                                    128U, 31U, 255U, 5U};
    std::size_t offset_frames = 0U;
    std::size_t part = 0U;
    while (offset_frames < 2048U) {
        const std::size_t frames = std::min(
            partitions[part % partitions.size()], 2048U - offset_frames);
        partitioned.process(std::span<float>(split).subspan(
                                offset_frames * 2U, frames * 2U), 2U);
        offset_frames += frames;
        ++part;
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(same_bits(whole[index], split[index]),
                "output must be independent of callback partitioning");
    }
}

void test_reset_repeats_and_process_does_not_allocate() {
    tabletfx::TwelveStringDoublerParameters parameters;
    parameters.wet_level = 0.2F;
    parameters.delay_ms = 10.0F;
    parameters.detune_depth_ms = 1.3F;
    parameters.rate_hz = 1.2F;
    tabletfx::TwelveStringDoubler effect(kSampleRate, 2U, parameters);

    std::array<float, 4096U> first{};
    std::array<float, 4096U> second{};
    for (std::size_t index = 0; index < first.size(); ++index) {
        first[index] = second[index] = static_cast<float>(0.2 * std::sin(
            0.071 * static_cast<double>(index)));
    }
    effect.process(first, 2U);
    effect.reset();
    effect.process(second, 2U);
    for (std::size_t index = 0; index < first.size(); ++index) {
        require(same_bits(first[index], second[index]),
                "reset and replay must be deterministic");
    }

    std::array<float, 256U> block{};
    count_allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0; callback < 10000U; ++callback) {
        block.fill(0.1F);
        effect.process(block, 2U);
    }
    effect.reset();
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() and reset path must not allocate");
}

void test_supported_sample_rate_and_maximum_delay_bounds() {
    tabletfx::TwelveStringDoublerParameters parameters;
    parameters.wet_level = 0.5F;
    parameters.delay_ms = 20.0F;
    parameters.detune_depth_ms = 2.0F;
    parameters.rate_hz = 2.0F;

    tabletfx::TwelveStringDoubler high_rate(384000.0F, 2U, parameters);
    require(high_rate.memory_bytes() < 70U * 1024U,
            "maximum-rate stereo memory must remain bounded below 70 KiB");
    std::array<float, 1024U> high_rate_block{};
    for (std::size_t callback = 0; callback < 1000U; ++callback) {
        high_rate_block.fill(0.125F);
        high_rate.process(high_rate_block, 2U);
        require(std::all_of(high_rate_block.begin(), high_rate_block.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "maximum-rate maximum-delay output must remain finite");
    }

    tabletfx::TwelveStringDoubler low_rate(8000.0F, 1U, parameters);
    std::array<float, 256U> low_rate_block{};
    low_rate_block[0] = 1.0F;
    for (std::size_t callback = 0; callback < 1000U; ++callback) {
        low_rate.process(low_rate_block, 1U);
        require(std::all_of(low_rate_block.begin(), low_rate_block.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "minimum-rate maximum-delay state must remain finite");
        low_rate_block.fill(0.0F);
    }
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_sane_default_is_bit_exact_dry_and_low_memory();
        test_wet_voice_is_delayed_and_dry_path_is_immediate();
        test_chord_components_stereo_isolation_and_audible_modulation();
        test_parameter_bounds_non_finite_sanitization_and_partitioning();
        test_reset_repeats_and_process_does_not_allocate();
        test_supported_sample_rate_and_maximum_delay_bounds();
        std::cout << "TwelveStringDoubler tests passed\n";
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
