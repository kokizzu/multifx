#include "tabletfx/effects/reel_distorted.hpp"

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
    for (std::size_t index = start; index < samples.size(); ++index) {
        const double sample = samples[index];
        sum += sample * sample;
    }
    return std::sqrt(sum / static_cast<double>(samples.size() - start));
}

double rendered_rms(float frequency_hz,
                    tabletfx::ReelDistortedParameters parameters,
                    float amplitude = 0.1F) {
    tabletfx::ReelDistorted effect(48000.0F, parameters);
    auto samples = sine(frequency_hz, 48000U, amplitude);
    effect.process(samples, 1U);
    return rms(samples, 12000U);
}

tabletfx::ReelDistortedParameters neutral_parameters() {
    tabletfx::ReelDistortedParameters parameters{};
    parameters.saturation = 0.0F;
    parameters.tape_speed = 1.0F;
    parameters.texture = 1.0F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut = 0.0F;
    parameters.level_db = 0.0F;
    return parameters;
}

void test_defaults_bounds_descriptor_and_memory() {
    tabletfx::ReelDistorted effect;
    const auto defaults = effect.parameters();
    require(effect.id() == "reel-distorted-project-authored",
            "stable project effect ID changed");
    require(defaults.saturation == 0.24F && defaults.tape_speed == 0.55F &&
                defaults.texture == 0.4F && defaults.low_cut_hz == 0.0F &&
                defaults.high_cut == 0.0F && defaults.level_db == 0.0F,
            "sane effect defaults changed");
    require(std::abs(rendered_rms(440.0F, defaults) -
                     rendered_rms(440.0F, neutral_parameters())) > 1e-4,
            "default controls should provide subtle, measurable drive coloration");
    require(effect.memory_bytes() == sizeof(effect),
            "memory report differs from fixed processor state");
    require(tabletfx::reel_distorted_descriptor().parameters.size() == 6U &&
                tabletfx::reel_distorted_descriptor().fixed_latency_frames == 0U &&
                !tabletfx::reel_distorted_descriptor().process_allocates &&
                !tabletfx::reel_distorted_descriptor().process_uses_locks,
            "descriptor must report six controls and zero added latency/allocations/locks");

    auto bounded = defaults;
    bounded.saturation = -1.0F;
    bounded.tape_speed = 2.0F;
    bounded.texture = -1.0F;
    bounded.low_cut_hz = 1000.0F;
    bounded.high_cut = 2.0F;
    bounded.level_db = 100.0F;
    effect.configure(bounded);
    const auto actual = effect.parameters();
    require(actual.saturation == 0.0F && actual.tape_speed == 1.0F &&
                actual.texture == 0.0F && actual.low_cut_hz == 300.0F &&
                actual.high_cut == 1.0F && actual.level_db == 12.0F,
            "parameter bounds were not applied");
}

void test_neutral_identity_and_texture_saturation_dependency() {
    const auto neutral = neutral_parameters();
    tabletfx::ReelDistorted identity(48000.0F, neutral);
    std::array<float, 8> dry{0.2F, -0.4F, 0.6F, -0.8F,
                             0.1F, -0.3F, 0.5F, -0.7F};
    const auto original = dry;
    identity.process(dry, 2U);
    require(dry == original,
            "neutral effect controls must produce exact passthrough");

    auto no_saturation = neutral;
    no_saturation.texture = 0.0F;
    auto full_texture = neutral;
    full_texture.texture = 1.0F;
    auto without_texture = sine(6200.0F, 4096U, 0.6F);
    auto with_texture = without_texture;
    tabletfx::ReelDistorted dry_texture(48000.0F, no_saturation);
    tabletfx::ReelDistorted wet_texture(48000.0F, full_texture);
    dry_texture.process(without_texture, 1U);
    wet_texture.process(with_texture, 1U);
    require(without_texture == with_texture,
            "texture must be inaudible when saturation is zero");

    auto driven_without = neutral;
    driven_without.saturation = 0.7F;
    driven_without.texture = 0.0F;
    auto driven_with = driven_without;
    driven_with.texture = 1.0F;
    auto dry_signal = sine(6200.0F, 4096U, 0.6F);
    auto textured_signal = dry_signal;
    tabletfx::ReelDistorted no_texture(48000.0F, driven_without);
    tabletfx::ReelDistorted texture(48000.0F, driven_with);
    no_texture.process(dry_signal, 1U);
    texture.process(textured_signal, 1U);
    double difference = 0.0;
    for (std::size_t index = 0U; index < dry_signal.size(); ++index) {
        difference += std::abs(dry_signal[index] - textured_signal[index]);
    }
    require(difference > 0.1,
            "texture should change driven high-frequency content");
}

void test_cut_filters_speed_and_level() {
    auto parameters = neutral_parameters();
    parameters.low_cut_hz = 250.0F;
    const double low_cut_low = rendered_rms(80.0F, parameters);
    const double low_cut_high = rendered_rms(1200.0F, parameters);
    require(low_cut_low < low_cut_high * 0.4,
            "low cut did not attenuate low frequencies");

    parameters = neutral_parameters();
    parameters.high_cut = 1.0F;
    const double high_cut_low = rendered_rms(500.0F, parameters);
    const double high_cut_high = rendered_rms(10000.0F, parameters);
    require(high_cut_high < high_cut_low * 0.55,
            "high cut did not attenuate high frequencies");

    parameters = neutral_parameters();
    parameters.tape_speed = 0.0F;
    const double slow_speed_high = rendered_rms(12000.0F, parameters);
    parameters.tape_speed = 1.0F;
    const double fast_speed_high = rendered_rms(12000.0F, parameters);
    require(slow_speed_high < fast_speed_high * 0.75,
            "lower tape speed should reduce high-frequency bandwidth");

    parameters = neutral_parameters();
    parameters.level_db = 6.0F;
    const double unity_level = rendered_rms(1000.0F, neutral_parameters());
    const double raised_level = rendered_rms(1000.0F, parameters);
    require(raised_level > unity_level * 1.98 &&
                raised_level < unity_level * 2.02,
            "6 dB output level should be approximately twice the amplitude");
}

void test_nonfinite_bounds_reset_and_partition_stable_smoothing() {
    tabletfx::ReelDistorted effect;
    auto invalid = effect.parameters();
    invalid.saturation = std::numeric_limits<float>::quiet_NaN();
    invalid.tape_speed = std::numeric_limits<float>::infinity();
    invalid.texture = -std::numeric_limits<float>::infinity();
    invalid.low_cut_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.high_cut = std::numeric_limits<float>::infinity();
    invalid.level_db = std::numeric_limits<float>::quiet_NaN();
    effect.configure(invalid);
    const auto safe = effect.parameters();
    const auto defaults = tabletfx::ReelDistortedParameters{};
    require(safe.saturation == defaults.saturation &&
                safe.tape_speed == defaults.tape_speed &&
                safe.texture == defaults.texture &&
                safe.low_cut_hz == defaults.low_cut_hz &&
                safe.high_cut == defaults.high_cut &&
                safe.level_db == defaults.level_db,
            "non-finite parameters must fall back to safe defaults");

    tabletfx::ReelDistorted whole;
    tabletfx::ReelDistorted split;
    auto target = whole.parameters();
    target.saturation = 0.9F;
    target.texture = 0.8F;
    target.level_db = 6.0F;
    whole.configure(target);
    split.configure(target);
    auto whole_buffer = sine(3000.0F, 997U, 0.4F);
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
    for (std::size_t index = 0U; index < whole_buffer.size(); ++index) {
        require(std::abs(whole_buffer[index] - split_buffer[index]) < 1.0e-6F,
                "control smoothing depends on callback partitioning");
    }

    whole.reset();
    tabletfx::ReelDistorted fresh;
    fresh.configure(target);
    fresh.reset();
    auto after_reset = sine(440.0F, 512U);
    auto fresh_output = after_reset;
    whole.process(after_reset, 1U);
    fresh.process(fresh_output, 1U);
    require(after_reset == fresh_output,
            "reset did not clear filter memory and settle controls");

    std::array<float, 8> bad{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(), 0.25F, -0.5F, 0.75F};
    whole.process(bad, 2U);
    require(std::all_of(bad.begin(), bad.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite output escaped processing");
    require(bad[0] == 0.0F && bad[1] == 0.0F && bad[2] == 0.0F,
            "non-finite input should recover to silence");

    std::array<float, 1> subnormal{std::numeric_limits<float>::denorm_min()};
    whole.reset();
    whole.process(subnormal, 1U);
    require(subnormal[0] == 0.0F,
            "subnormal input should flush to silence");

    std::array<float, 256> audio{};
    audio.fill(0.1F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (unsigned int iteration = 0U; iteration < 100U; ++iteration) {
        whole.process(audio, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "audio callback allocated memory");
}

void test_unsupported_channel_layout_is_unchanged() {
    tabletfx::ReelDistorted effect;
    std::array<float, 6> audio{0.1F, -0.2F, 0.3F, -0.4F, 0.5F, -0.6F};
    const auto original = audio;
    effect.process(audio, 3U);
    require(audio == original,
            "unsupported channel layouts should be left unchanged");
    effect.process(audio, 0U);
    require(audio == original, "zero channels should be left unchanged");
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
        test_defaults_bounds_descriptor_and_memory();
        test_neutral_identity_and_texture_saturation_dependency();
        test_cut_filters_speed_and_level();
        test_nonfinite_bounds_reset_and_partition_stable_smoothing();
        test_unsupported_channel_layout_is_unchanged();
        std::cout << "Reel Distorted tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Reel Distorted test failed: " << error.what() << '\n';
        return 1;
    }
}
