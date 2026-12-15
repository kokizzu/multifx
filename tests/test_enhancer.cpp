#include "tabletfx/effects/enhancer.hpp"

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

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool near(float actual, float expected, float tolerance = 2.0e-5F) {
    return std::abs(actual - expected) <= tolerance;
}

void test_defaults_and_bounded_controls() {
    tabletfx::Enhancer enhancer;
    const auto defaults = enhancer.parameters();
    require(enhancer.id() == "enhancer", "enhancer stable ID changed");
    require(defaults.mode == tabletfx::EnhancerMode::Modern &&
                defaults.width == 1.0F && defaults.depth == 0.25F &&
                defaults.low_cut_hz == 120.0F &&
                defaults.high_cut_hz == 12000.0F &&
                defaults.classic_delay_ms == 7.0F && defaults.mix == 1.0F &&
                defaults.adt_spread_offset_ms == 15.0F &&
                defaults.adt_spread_wobble_percent == 25.0F &&
                defaults.adt_spread_crossover_hz == 130.0F &&
                defaults.adt_spread_wobble_enabled &&
                defaults.adt_spread_crossover_enabled &&
                defaults.adt_spread_diffuse_enabled,
            "safe enhancer defaults changed");
    require(enhancer.memory_bytes() < 64U * 1024U,
            "default enhancer delay storage should remain modest");

    tabletfx::EnhancerParameters values;
    values.width = 20.0F;
    values.depth = -1.0F;
    values.low_cut_hz = 50000.0F;
    values.high_cut_hz = 100.0F;
    values.classic_delay_ms = 50.0F;
    values.pan_left = -2.0F;
    values.pan_right = 3.0F;
    values.balance = 4.0F;
    values.mix = -1.0F;
    values.adt_spread_offset_ms = 40.0F;
    values.adt_spread_wobble_percent = -2.0F;
    values.adt_spread_crossover_hz = 10000.0F;
    enhancer.set_parameters(values);
    const auto bounded = enhancer.parameters();
    require(bounded.width == 2.0F && bounded.depth == 0.0F &&
                bounded.low_cut_hz <= bounded.high_cut_hz - 20.0F &&
                bounded.high_cut_hz == 200.0F &&
                bounded.classic_delay_ms == 20.0F && bounded.pan_left == 0.0F &&
                bounded.pan_right == 1.0F && bounded.balance == 1.0F &&
                bounded.mix == 0.0F &&
                bounded.adt_spread_offset_ms == 24.0F &&
                bounded.adt_spread_wobble_percent == 0.0F &&
                bounded.adt_spread_crossover_hz == 520.0F,
            "project-authored enhancer bounds were not enforced");

    values.adt_spread_offset_ms = -30.0F;
    values.adt_spread_wobble_percent = 120.0F;
    values.adt_spread_crossover_hz = 1.0F;
    enhancer.set_parameters(values);
    const auto lower_bounded = enhancer.parameters();
    require(lower_bounded.adt_spread_offset_ms == -24.0F &&
                lower_bounded.adt_spread_wobble_percent == 100.0F &&
                lower_bounded.adt_spread_crossover_hz == 32.5F,
            "lower ADT bounds or maximum wobble range were not enforced");

    values.width = std::numeric_limits<float>::quiet_NaN();
    values.depth = std::numeric_limits<float>::infinity();
    values.low_cut_hz = std::numeric_limits<float>::quiet_NaN();
    values.high_cut_hz = std::numeric_limits<float>::infinity();
    values.classic_delay_ms = std::numeric_limits<float>::quiet_NaN();
    values.pan_left = std::numeric_limits<float>::infinity();
    values.mix = std::numeric_limits<float>::quiet_NaN();
    values.adt_spread_offset_ms = std::numeric_limits<float>::quiet_NaN();
    values.adt_spread_wobble_percent = std::numeric_limits<float>::infinity();
    values.adt_spread_crossover_hz = std::numeric_limits<float>::quiet_NaN();
    enhancer.configure(values);
    const auto finite = enhancer.parameters();
    require(std::isfinite(finite.width) && std::isfinite(finite.depth) &&
                std::isfinite(finite.low_cut_hz) &&
                std::isfinite(finite.high_cut_hz) &&
                std::isfinite(finite.classic_delay_ms) &&
                std::isfinite(finite.pan_left) && std::isfinite(finite.mix) &&
                finite.adt_spread_offset_ms == 15.0F &&
                finite.adt_spread_wobble_percent == 25.0F &&
                finite.adt_spread_crossover_hz == 130.0F,
            "non-finite enhancer controls were not replaced by safe defaults");
}

tabletfx::EnhancerParameters adt_parameters(float offset_ms) {
    tabletfx::EnhancerParameters parameters;
    parameters.mode = tabletfx::EnhancerMode::ADTSpread;
    parameters.mix = 1.0F;
    parameters.adt_spread_offset_ms = offset_ms;
    parameters.adt_spread_wobble_percent = 0.0F;
    parameters.adt_spread_wobble_enabled = false;
    parameters.adt_spread_crossover_enabled = false;
    parameters.adt_spread_diffuse_enabled = false;
    return parameters;
}

void test_adt_center_is_mono_safe_and_crossover_keeps_lows_centered() {
    auto parameters = adt_parameters(0.0F);
    parameters.adt_spread_crossover_enabled = true;
    parameters.adt_spread_diffuse_enabled = true;
    parameters.adt_spread_wobble_enabled = true;
    parameters.adt_spread_wobble_percent = 100.0F;
    tabletfx::Enhancer center(48000.0F, 2, parameters);
    std::array<float, 8192> dual_mono{};
    for (std::size_t frame = 0; frame < dual_mono.size() / 2U; ++frame) {
        const float sample = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        dual_mono[frame * 2U] = sample;
        dual_mono[frame * 2U + 1U] = sample;
    }
    center.process(dual_mono, 2);
    for (std::size_t frame = 0; frame < dual_mono.size() / 2U; ++frame) {
        require(dual_mono[frame * 2U] == dual_mono[frame * 2U + 1U],
                "ADT center must preserve exact dual-mono output");
    }

    auto measure_difference = [](float frequency_hz) {
        auto spread = adt_parameters(15.0F);
        spread.adt_spread_crossover_enabled = true;
        tabletfx::Enhancer enhancer(48000.0F, 2, spread);
        std::array<float, 32768> audio{};
        for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
            const float sample = 0.3F * std::sin(
                2.0F * 3.14159265358979323846F * frequency_hz *
                static_cast<float>(frame) / 48000.0F);
            audio[frame * 2U] = sample;
            audio[frame * 2U + 1U] = sample;
        }
        enhancer.process(audio, 2);
        double squared_difference = 0.0;
        std::size_t count = 0;
        for (std::size_t frame = audio.size() / 4U;
             frame < audio.size() / 2U; ++frame) {
            const double difference = static_cast<double>(
                audio[frame * 2U] - audio[frame * 2U + 1U]);
            squared_difference += difference * difference;
            ++count;
        }
        return std::sqrt(squared_difference / static_cast<double>(count));
    };

    const double low_band_difference = measure_difference(50.0F);
    const double high_band_difference = measure_difference(1100.0F);
    require(high_band_difference > 0.05,
            "ADT crossover did not create a delayed high-band side");
    require(low_band_difference < high_band_difference * 0.2,
            "ADT crossover did not keep low frequencies centered");
}

void test_adt_signed_delay_and_fractional_bounds() {
    auto parameters = adt_parameters(1.0F);
    tabletfx::Enhancer positive(8000.0F, 2, parameters);
    std::array<float, 40> positive_impulse{};
    positive_impulse[0] = 1.0F;
    positive_impulse[1] = 1.0F;
    positive.process(positive_impulse, 2);
    require(near(positive_impulse[0], 1.0F) &&
                near(positive_impulse[1], 0.0F),
            "positive ADT offset should leave the left side immediate");
    require(near(positive_impulse[16], 0.0F) &&
                near(positive_impulse[17], 1.1885022F),
            "positive ADT offset should delay the right side by 1 ms");

    parameters.adt_spread_offset_ms = -1.0F;
    tabletfx::Enhancer negative(8000.0F, 2, parameters);
    std::array<float, 40> negative_impulse{};
    negative_impulse[0] = 1.0F;
    negative_impulse[1] = 1.0F;
    negative.process(negative_impulse, 2);
    require(near(negative_impulse[0], 0.0F) &&
                near(negative_impulse[1], 1.0F),
            "negative ADT offset should leave the right side immediate");
    require(near(negative_impulse[16], 1.1885022F) &&
                near(negative_impulse[17], 0.0F),
            "negative ADT offset should delay the left side by 1 ms");

    parameters.adt_spread_offset_ms = 1.0625F;
    tabletfx::Enhancer fractional(8000.0F, 2, parameters);
    std::array<float, 40> fractional_impulse{};
    fractional_impulse[0] = 1.0F;
    fractional_impulse[1] = 1.0F;
    fractional.process(fractional_impulse, 2);
    require(near(fractional_impulse[17], 0.3714069F) &&
                near(fractional_impulse[19], 1.11422F, 2.0e-4F),
            "ADT fractional delay should interpolate between adjacent samples");
}

void test_adt_zero_offset_preserves_stereo_input() {
    auto parameters = adt_parameters(0.0F);
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);
    std::array<float, 8192> audio{};
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        audio[frame * 2U] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 330.0F *
            static_cast<float>(frame) / 48000.0F);
        audio[frame * 2U + 1U] = 0.15F * std::sin(
            2.0F * 3.14159265358979323846F * 880.0F *
            static_cast<float>(frame) / 48000.0F);
    }
    const auto original = audio;
    enhancer.process(audio, 2);
    for (std::size_t index = 0; index < audio.size(); ++index) {
        require(std::abs(audio[index] - original[index]) < 1.0e-5F,
                "zero-offset ADT changed an existing stereo input image");
    }
}

void test_adt_wobble_is_deterministic_and_chunk_continuous() {
    auto parameters = adt_parameters(6.0F);
    parameters.adt_spread_wobble_enabled = true;
    parameters.adt_spread_wobble_percent = 100.0F;
    tabletfx::Enhancer whole(48000.0F, 2, parameters);
    tabletfx::Enhancer chunked(48000.0F, 2, parameters);
    std::array<float, 48000> one_buffer{};
    std::array<float, 48000> many_buffers{};
    for (std::size_t frame = 0; frame < one_buffer.size() / 2U; ++frame) {
        const float sample = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 330.0F *
            static_cast<float>(frame) / 48000.0F);
        one_buffer[frame * 2U] = sample;
        one_buffer[frame * 2U + 1U] = sample;
    }
    many_buffers = one_buffer;
    whole.process(one_buffer, 2);

    constexpr std::size_t kFramesPerChunk = 127U;
    for (std::size_t frame = 0; frame < many_buffers.size() / 2U;
         frame += kFramesPerChunk) {
        const std::size_t frames = std::min(
            kFramesPerChunk, many_buffers.size() / 2U - frame);
        chunked.process(std::span<float>(many_buffers).subspan(frame * 2U,
                                                               frames * 2U),
                        2);
    }
    require(one_buffer == many_buffers,
            "ADT wobble must be deterministic and continuous across blocks");
    require(std::all_of(one_buffer.begin(), one_buffer.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "ADT wobble emitted a non-finite sample");
}

void test_adt_mix_toggle_is_smoothed() {
    auto parameters = adt_parameters(1.0F);
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);
    std::array<float, 512> warmup{};
    warmup.fill(0.2F);
    enhancer.process(warmup, 2);

    parameters.mix = 0.0F;
    enhancer.set_parameters(parameters);
    std::array<float, 2600> audio{};
    audio.fill(0.2F);
    enhancer.process(audio, 2);
    require(near(audio[1], 0.2377004F, 1.0e-3F),
            "ADT mix disable should start from the current wet level");
    require(near(audio.back(), 0.2F, 1.0e-6F),
            "ADT mix disable should reach the original dry signal");

    float maximum_step = 0.0F;
    for (std::size_t frame = 1; frame < audio.size() / 2U; ++frame) {
        maximum_step = std::max(
            maximum_step,
            std::abs(audio[frame * 2U + 1U] - audio[(frame - 1U) * 2U + 1U]));
    }
    require(maximum_step < 1.0e-3F,
            "ADT effect mix transition should not click when bypassing");
}

void test_adt_bypass_warms_state_without_changing_dry_audio() {
    auto parameters = adt_parameters(24.0F);
    parameters.adt_spread_wobble_percent = 100.0F;
    parameters.adt_spread_wobble_enabled = true;
    parameters.adt_spread_crossover_enabled = true;
    parameters.adt_spread_diffuse_enabled = true;
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);

    constexpr std::size_t kActiveFrames = 2400U;
    std::array<float, kActiveFrames * 2U> active{};
    for (std::size_t frame = 0; frame < kActiveFrames; ++frame) {
        const float sample = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        active[frame * 2U] = sample;
        active[frame * 2U + 1U] = sample;
    }
    enhancer.process(active, 2);

    constexpr std::size_t kBypassFrames = 4800U; // 100 ms > 25.2 ms maximum delay.
    std::array<float, kBypassFrames * 2U> bypass{};
    const auto bypass_input = bypass;
    allocation_count.store(0, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    enhancer.process_bypassed(bypass, 2);
    const bool bypass_preserved_dry = bypass == bypass_input;

    std::array<float, kBypassFrames * 2U> resumed_silence{};
    enhancer.process(resumed_silence, 2);
    count_allocations.store(false, std::memory_order_relaxed);
    require(bypass_preserved_dry,
            "ADT bypass state warming must leave dry input bit-identical");
    require(allocation_count.load(std::memory_order_relaxed) == 0,
            "ADT bypass warming and re-enable must not allocate");
    float peak = 0.0F;
    for (const float sample : resumed_silence) {
        peak = std::max(peak, std::abs(sample));
    }
    require(peak < 1.0e-3F,
            "ADT re-enable must not replay the stale pre-bypass capture");
}

void test_adt_crossover_frequency_changes_smoothly() {
    auto parameters = adt_parameters(15.0F);
    parameters.adt_spread_crossover_enabled = true;
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);
    std::array<float, 8192> warmup{};
    for (std::size_t frame = 0; frame < warmup.size() / 2U; ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F *
            static_cast<float>(frame) / 48000.0F);
        warmup[frame * 2U] = sample;
        warmup[frame * 2U + 1U] = sample;
    }
    enhancer.process(warmup, 2);

    parameters.adt_spread_crossover_hz = 520.0F;
    enhancer.set_parameters(parameters);
    std::array<float, 8192> transition{};
    for (std::size_t frame = 0; frame < transition.size() / 2U; ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F *
            static_cast<float>(frame + warmup.size() / 2U) / 48000.0F);
        transition[frame * 2U] = sample;
        transition[frame * 2U + 1U] = sample;
    }
    enhancer.process(transition, 2);

    float maximum_step = 0.0F;
    for (std::size_t frame = 1; frame < transition.size() / 2U; ++frame) {
        maximum_step = std::max(
            maximum_step,
            std::abs(transition[frame * 2U + 1U] -
                     transition[(frame - 1U) * 2U + 1U]));
    }
    require(maximum_step < 0.02F,
            "ADT crossover frequency update caused an abrupt output step");
}

void test_adt_diffuser_changes_tone_and_reset_replays_deterministically() {
    auto enabled = adt_parameters(4.0F);
    enabled.adt_spread_diffuse_enabled = true;
    auto disabled = enabled;
    disabled.adt_spread_diffuse_enabled = false;
    tabletfx::Enhancer with_diffuser(48000.0F, 2, enabled);
    tabletfx::Enhancer without_diffuser(48000.0F, 2, disabled);
    std::array<float, 4096> diffused{};
    std::array<float, 4096> plain{};
    diffused[0] = diffused[1] = 1.0F;
    plain = diffused;
    with_diffuser.process(diffused, 2);
    without_diffuser.process(plain, 2);
    double difference = 0.0;
    for (std::size_t index = 0; index < diffused.size(); ++index) {
        difference += std::abs(static_cast<double>(diffused[index] - plain[index]));
    }
    require(difference > 0.5,
            "ADT diffuser enable should produce its six-stage allpass treatment");

    auto repeat_parameters = adt_parameters(7.0F);
    repeat_parameters.adt_spread_wobble_enabled = true;
    tabletfx::Enhancer reused(48000.0F, 2, repeat_parameters);
    tabletfx::Enhancer fresh(48000.0F, 2, repeat_parameters);
    std::array<float, 512> warmup{};
    warmup.fill(0.15F);
    reused.process(warmup, 2);
    reused.reset();
    std::array<float, 2048> after_reset{};
    std::array<float, 2048> from_fresh{};
    for (std::size_t frame = 0; frame < after_reset.size() / 2U; ++frame) {
        const float sample = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
        after_reset[frame * 2U] = sample;
        after_reset[frame * 2U + 1U] = sample;
    }
    from_fresh = after_reset;
    reused.process(after_reset, 2);
    fresh.process(from_fresh, 2);
    require(after_reset == from_fresh,
            "ADT reset should clear delay, filters, diffuser, and wobble state");
}

void test_modern_widens_selected_band_and_preserves_mono_sum() {
    tabletfx::EnhancerParameters parameters;
    parameters.mode = tabletfx::EnhancerMode::Modern;
    parameters.width = 1.0F;
    parameters.depth = 0.8F;
    parameters.low_cut_hz = 100.0F;
    parameters.high_cut_hz = 6000.0F;
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);

    std::array<float, 4096> audio{};
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 900.0F *
            static_cast<float>(frame) / 48000.0F);
        audio[frame * 2U] = sample;
        audio[frame * 2U + 1U] = sample;
    }
    const auto original = audio;
    enhancer.process(audio, 2);

    double stereo_difference = 0.0;
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        const float left = audio[frame * 2U];
        const float right = audio[frame * 2U + 1U];
        stereo_difference += std::abs(static_cast<double>(left - right));
        require(near(left + right, original[frame * 2U] * 2.0F, 1.0e-4F),
                "Modern side enhancement changed the mono fold-down");
    }
    require(stereo_difference > 1.0,
            "Modern depth did not create a frequency-dependent stereo difference");
}

void test_classic_right_delay_pan_and_phase() {
    tabletfx::EnhancerParameters parameters;
    parameters.mode = tabletfx::EnhancerMode::Classic;
    parameters.classic_delay_ms = 1.0F;
    parameters.mix = 1.0F;
    tabletfx::Enhancer enhancer(8000.0F, 2, parameters);
    std::array<float, 40> impulse{};
    impulse[0] = 0.75F;
    impulse[1] = 0.5F;
    enhancer.process(impulse, 2);
    require(near(impulse[0], 0.75F) && near(impulse[1], 0.0F),
            "Classic mode should preserve left now and delay right");
    require(near(impulse[17], 0.5F),
            "Classic right-channel delay did not appear at 1 ms");

    parameters.classic_delay_ms = 0.0F;
    parameters.pan_left = 1.0F;
    parameters.pan_right = 0.0F;
    parameters.phase_invert = tabletfx::EnhancerPhaseInvert::Left;
    enhancer.set_parameters(parameters);
    std::array<float, 4> swapped{-0.25F, 0.5F, 0.0F, 0.0F};
    enhancer.process(swapped, 2);
    require(near(swapped[0], 0.5F) && near(swapped[1], 0.25F),
            "Classic L/R pan or left phase inversion is incorrect");
}

void test_stereoizer_creates_stereo_and_reset_clears_state() {
    tabletfx::EnhancerParameters parameters;
    parameters.mode = tabletfx::EnhancerMode::Stereoizer;
    parameters.width = 1.0F;
    parameters.depth = 0.8F;
    parameters.mix = 1.0F;
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);
    std::array<float, 2048> tone{};
    for (std::size_t frame = 0; frame < tone.size() / 2U; ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        tone[frame * 2U] = sample;
        tone[frame * 2U + 1U] = sample;
    }
    enhancer.process(tone, 2);
    double difference = 0.0;
    for (std::size_t frame = 0; frame < tone.size() / 2U; ++frame) {
        difference += std::abs(static_cast<double>(tone[frame * 2U] -
                                                   tone[frame * 2U + 1U]));
    }
    require(difference > 0.5,
            "Stereoizer mode did not produce a decorrelated stereo image");

    enhancer.reset();
    std::array<float, 128> silence{};
    enhancer.process(silence, 2);
    require(std::all_of(silence.begin(), silence.end(),
                        [](float sample) { return std::abs(sample) < 1.0e-7F; }),
            "reset should clear enhancer filter and delay history");
}

void test_mono_layout_mismatch_and_nonfinite_samples() {
    tabletfx::Enhancer mono(48000.0F, 1);
    std::array<float, 4> samples{0.1F, -0.2F, 0.3F, -0.4F};
    const auto original = samples;
    mono.process(samples, 1);
    require(samples == original,
            "mono in-place processing should remain pass-through");

    std::array<float, 4> mismatch{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before_mismatch = mismatch;
    mono.process(mismatch, 2);
    require(mismatch == before_mismatch,
            "mismatched channel layout should be left untouched");
    mono.process(mismatch, 0);
    require(mismatch == before_mismatch,
            "zero-channel processing should be left untouched");

    tabletfx::Enhancer stereo;
    std::array<float, 6> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(), 0.1F,
        -std::numeric_limits<float>::infinity(), 0.2F, -0.3F};
    stereo.process(invalid, 2);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "enhancer emitted non-finite output from invalid input");
}

void test_processing_allocates_nothing() {
    auto parameters = adt_parameters(15.0F);
    parameters.adt_spread_wobble_enabled = true;
    parameters.adt_spread_wobble_percent = 25.0F;
    parameters.adt_spread_crossover_enabled = true;
    parameters.adt_spread_diffuse_enabled = true;
    tabletfx::Enhancer enhancer(48000.0F, 2, parameters);
    std::array<float, 512> audio{};
    audio.fill(0.2F);
    allocation_count.store(0, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (int iteration = 0; iteration < 64; ++iteration) {
        enhancer.process(audio, 2);
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0,
            "enhancer process() allocated memory");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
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
        test_defaults_and_bounded_controls();
        test_adt_center_is_mono_safe_and_crossover_keeps_lows_centered();
        test_adt_signed_delay_and_fractional_bounds();
        test_adt_zero_offset_preserves_stereo_input();
        test_adt_wobble_is_deterministic_and_chunk_continuous();
        test_adt_mix_toggle_is_smoothed();
        test_adt_bypass_warms_state_without_changing_dry_audio();
        test_adt_crossover_frequency_changes_smoothly();
        test_adt_diffuser_changes_tone_and_reset_replays_deterministically();
        test_modern_widens_selected_band_and_preserves_mono_sum();
        test_classic_right_delay_pan_and_phase();
        test_stereoizer_creates_stereo_and_reset_clears_state();
        test_mono_layout_mismatch_and_nonfinite_samples();
        test_processing_allocates_nothing();
        std::cout << "All TabletFX enhancer tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
