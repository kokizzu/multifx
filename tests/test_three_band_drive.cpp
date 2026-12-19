#include "tabletfx/effects/three_band_drive.hpp"

#include <algorithm>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> g_count_allocations{false};
std::atomic<std::size_t> g_allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool near(float actual, float expected, float tolerance = 1.0e-5F) {
    return std::abs(actual - expected) <= tolerance;
}

std::vector<float> sine(float sample_rate, float frequency, std::size_t frames,
                        float amplitude = 0.2F) {
    std::vector<float> result(frames);
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        result[frame] = amplitude * static_cast<float>(std::sin(
            kTwoPi * frequency * static_cast<double>(frame) /
            static_cast<double>(sample_rate)));
    }
    return result;
}

float rms(std::span<const float> samples, std::size_t begin) {
    double square_sum = 0.0;
    std::size_t count = 0U;
    for (std::size_t index = begin; index < samples.size(); ++index) {
        square_sum += static_cast<double>(samples[index]) * samples[index];
        ++count;
    }
    return count == 0U ? 0.0F : static_cast<float>(std::sqrt(
        square_sum / static_cast<double>(count)));
}

float sine_amplitude(std::span<const float> samples, float sample_rate,
                     float frequency, std::size_t begin) {
    constexpr double kTwoPi = 6.28318530717958647692;
    double real = 0.0;
    double imaginary = 0.0;
    std::size_t count = 0U;
    for (std::size_t index = begin; index < samples.size(); ++index) {
        const double phase = kTwoPi * static_cast<double>(frequency) *
                             static_cast<double>(index) /
                             static_cast<double>(sample_rate);
        real += static_cast<double>(samples[index]) * std::cos(phase);
        imaginary -= static_cast<double>(samples[index]) * std::sin(phase);
        ++count;
    }
    return count == 0U ? 0.0F : static_cast<float>(2.0 *
        std::sqrt(real * real + imaginary * imaginary) /
        static_cast<double>(count));
}

void test_defaults_bounds_and_memory() {
    tabletfx::ThreeBandDrive drive;
    const auto defaults = drive.parameters();
    require(drive.id() == "three-band-drive", "effect ID changed");
    require(drive.memory_bytes() == sizeof(drive), "memory report must include inline state");
    require(defaults.low_mid_crossover_hz == 180.0F &&
                defaults.mid_high_crossover_hz == 2500.0F &&
                defaults.mid_drive == 0.0F && defaults.high_drive == 0.0F &&
                defaults.low_level_db == 0.0F && defaults.mid_level_db == 0.0F &&
                defaults.high_level_db == 0.0F && !defaults.low_mute &&
                !defaults.mid_mute && !defaults.high_mute &&
                !defaults.low_solo && !defaults.mid_solo && !defaults.high_solo,
            "default settings must be neutral and all bands active");

    auto bounded = defaults;
    bounded.low_mid_crossover_hz = 100000.0F;
    bounded.mid_high_crossover_hz = -100.0F;
    bounded.mid_drive = std::numeric_limits<float>::infinity();
    bounded.high_drive = -2.0F;
    bounded.low_level_db = 100.0F;
    bounded.mid_level_db = -100.0F;
    drive.set_parameters(bounded);
    const auto sanitized = drive.parameters();
    require(sanitized.low_mid_crossover_hz == 1000.0F &&
                sanitized.mid_high_crossover_hz == 1100.0F &&
                sanitized.mid_drive == 0.0F && sanitized.high_drive == 0.0F &&
                sanitized.low_level_db == 12.0F &&
                sanitized.mid_level_db == -24.0F,
            "invalid controls must clamp to ordered safe bounds");

    bounded.low_mid_crossover_hz = std::numeric_limits<float>::quiet_NaN();
    bounded.mid_high_crossover_hz = std::numeric_limits<float>::infinity();
    bounded.high_drive = 100.0F;
    drive.set_parameters(bounded);
    const auto repaired = drive.parameters();
    require(repaired.low_mid_crossover_hz == 180.0F &&
                repaired.mid_high_crossover_hz == 2500.0F &&
                repaired.high_drive == 4.0F,
            "non-finite controls must fall back to documented defaults");

    bool rejected = false;
    try {
        tabletfx::ThreeBandDrive invalid_rate(0.0F, 1U);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected, "invalid sample rate should be rejected");
    rejected = false;
    try {
        tabletfx::ThreeBandDrive invalid_channels(48000.0F, 3U);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected, "unsupported channel count should be rejected");
}

void test_neutral_exact_recombination_and_bad_samples() {
    constexpr float kSampleRate = 48000.0F;
    tabletfx::ThreeBandDrive drive(kSampleRate, 2U);
    std::vector<float> audio(4096U);
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        audio[index] = 0.48F * std::sin(static_cast<float>(index) * 0.043F) +
                       0.17F * std::sin(static_cast<float>(index) * 0.91F);
    }
    const auto original = audio;
    drive.process(audio, 2U);
    require(audio == original,
            "zero-drive neutral defaults must reconstruct without combing or latency");

    auto split_only = drive.parameters();
    split_only.low_mid_crossover_hz = 240.0F;
    split_only.mid_high_crossover_hz = 3200.0F;
    drive.set_parameters(split_only);
    auto crossover_change = original;
    drive.process(crossover_change, 2U);
    require(crossover_change == original,
            "moving neutral split points must preserve exact unity recombination");

    const float before = audio[0];
    drive.process(audio, 1U);
    require(audio[0] == before, "mismatched channels must leave input untouched");

    std::vector<float> malformed{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 123.0F, 0.25F, 0.2F,
        std::numeric_limits<float>::quiet_NaN(), 0.6F, 0.7F, 0.8F,
        std::numeric_limits<float>::infinity(), 0.9F, 0.45F};
    drive.process(malformed, 2U);
    require(malformed[0] == 0.0F && malformed[1] == 0.0F &&
                malformed[2] == 0.0F && malformed[3] == 123.0F &&
                malformed[4] == 0.25F && malformed[5] == 0.2F &&
                malformed[6] == 0.0F && malformed[10] == 0.0F &&
                malformed[11] == 0.9F && malformed[12] == 0.45F,
            "non-finite samples across later frames should be zeroed while trailing data is preserved");
}

float solo_rms(float sample_rate, float frequency, bool low, bool mid,
               bool high) {
    tabletfx::ThreeBandDrive effect(sample_rate, 1U);
    auto parameters = effect.parameters();
    parameters.low_mid_crossover_hz = 250.0F;
    parameters.mid_high_crossover_hz = 3000.0F;
    parameters.low_solo = low;
    parameters.mid_solo = mid;
    parameters.high_solo = high;
    effect.set_parameters(parameters);
    auto audio = sine(sample_rate, frequency,
                      static_cast<std::size_t>(sample_rate * 0.25F));
    effect.process(audio, 1U);
    const auto discard = static_cast<std::size_t>(sample_rate * 0.05F);
    return rms(audio, discard);
}

void test_band_isolation_and_controls() {
    const float low_at_35 = solo_rms(48000.0F, 35.0F, true, false, false);
    const float mid_at_35 = solo_rms(48000.0F, 35.0F, false, true, false);
    const float high_at_35 = solo_rms(48000.0F, 35.0F, false, false, true);
    const float low_at_8000 = solo_rms(48000.0F, 8000.0F, true, false, false);
    const float mid_at_1000 = solo_rms(48000.0F, 1000.0F, false, true, false);
    const float high_at_8000 = solo_rms(48000.0F, 8000.0F, false, false, true);
    require(low_at_35 > 0.12F && low_at_35 > mid_at_35 * 3.0F &&
                low_at_35 > high_at_35 * 3.0F,
            "low solo must isolate low-frequency energy");
    require(mid_at_1000 > 0.10F,
            "mid solo should pass the center of the mid band");
    require(high_at_8000 > 0.10F && high_at_8000 > low_at_8000 * 8.0F,
            "high solo must isolate high-frequency energy");

    tabletfx::ThreeBandDrive muted(48000.0F, 1U);
    auto mute_parameters = muted.parameters();
    mute_parameters.low_mute = true;
    mute_parameters.mid_mute = true;
    mute_parameters.high_mute = true;
    muted.set_parameters(mute_parameters);
    std::vector<float> silence(1024U, 0.3F);
    muted.process(silence, 1U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return std::isfinite(sample);
            }), "mute ramp must remain finite");
    muted.process(silence, 1U);
    require(rms(silence, 500U) < 1.0e-7F,
            "all muted bands must produce silence after their ramp");

    tabletfx::ThreeBandDrive solo_mute(48000.0F, 1U);
    auto conflicting = solo_mute.parameters();
    conflicting.low_solo = true;
    conflicting.low_mute = true;
    solo_mute.set_parameters(conflicting);
    std::vector<float> conflict_audio(1024U, 0.3F);
    solo_mute.process(conflict_audio, 1U);
    solo_mute.process(conflict_audio, 1U);
    require(rms(conflict_audio, 500U) < 1.0e-7F,
            "mute should override solo for that band");
}

void test_rates_and_finite_saturated_spectrum() {
    for (const float sample_rate : {44100.0F, 48000.0F, 96000.0F}) {
        tabletfx::ThreeBandDrive effect(sample_rate, 2U);
        auto parameters = effect.parameters();
        parameters.low_mid_crossover_hz = 280.0F;
        parameters.mid_high_crossover_hz = 3800.0F;
        parameters.mid_drive = 3.2F;
        parameters.high_drive = 2.7F;
        effect.set_parameters(parameters);
        std::vector<float> audio(8192U, 0.0F);
        for (std::size_t frame = 0U; frame < audio.size() / 2U; ++frame) {
            const float phase = static_cast<float>(frame) * 0.41F;
            audio[frame * 2U] = 7.5F * std::sin(phase);
            audio[frame * 2U + 1U] = 6.0F * std::sin(phase * 1.7F);
        }
        effect.process(audio, 2U);
        require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample) && std::abs(sample) <= 32.0F;
                }), "saturated output must be finite and bounded at all rates");
    }

    tabletfx::ThreeBandDrive saturated(48000.0F, 1U);
    auto parameters = saturated.parameters();
    parameters.low_mid_crossover_hz = 100.0F;
    parameters.mid_high_crossover_hz = 4000.0F;
    parameters.mid_drive = 3.5F;
    parameters.mid_solo = true;
    saturated.set_parameters(parameters);
    auto tone = sine(48000.0F, 1000.0F, 48000U, 0.8F);
    saturated.process(tone, 1U);
    const float fundamental = sine_amplitude(tone, 48000.0F, 1000.0F, 4800U);
    const float third_harmonic = sine_amplitude(tone, 48000.0F, 3000.0F, 4800U);
    require(fundamental > 0.05F && third_harmonic > 0.005F,
            "driven band should generate measurable nonlinear harmonics");
}

std::vector<float> render_mid_character(
    tabletfx::ThreeBandDriveCharacter character) {
    tabletfx::ThreeBandDrive effect(48000.0F, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.8F;
    parameters.high_drive = 0.0F;
    parameters.mid_solo = true;
    parameters.mid_character = character;
    effect.set_parameters(parameters);
    std::vector<float> audio(8192U);
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        const float frame = static_cast<float>(index);
        audio[index] = 0.28F * std::sin(frame * 0.117F) +
                       0.14F * std::sin(frame * 0.291F) +
                       0.08F * std::sin(frame * 0.763F);
    }
    effect.process(audio, 1U);
    return audio;
}

std::vector<float> render_high_character(
    tabletfx::ThreeBandDriveCharacter character) {
    tabletfx::ThreeBandDrive effect(48000.0F, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 0.0F;
    parameters.high_drive = 2.8F;
    parameters.high_solo = true;
    parameters.high_character = character;
    effect.set_parameters(parameters);
    auto audio = sine(48000.0F, 8000.0F, 8192U, 0.6F);
    effect.process(audio, 1U);
    return audio;
}

float rms_difference(std::span<const float> left,
                     std::span<const float> right) {
    require(left.size() == right.size(), "mode renders must have equal lengths");
    double square_sum = 0.0;
    for (std::size_t index = 0U; index < left.size(); ++index) {
        const double delta = static_cast<double>(left[index]) - right[index];
        square_sum += delta * delta;
    }
    return static_cast<float>(std::sqrt(square_sum /
                                        static_cast<double>(left.size())));
}

void test_independent_mid_and_high_characters() {
    using tabletfx::ThreeBandDriveCharacter;
    const auto soft_mid = render_mid_character(ThreeBandDriveCharacter::Soft);
    const auto tube_mid = render_mid_character(ThreeBandDriveCharacter::Tube);
    const auto grind_mid = render_mid_character(ThreeBandDriveCharacter::Grind);
    const auto fuzz_mid = render_mid_character(ThreeBandDriveCharacter::Fuzz);
    require(rms_difference(soft_mid, tube_mid) > 0.005F &&
                rms_difference(soft_mid, grind_mid) > 0.005F &&
                rms_difference(grind_mid, fuzz_mid) > 0.005F,
            "Mid Soft, Tube, Grind, and Fuzz voices must be independently audible");

    const auto soft_high = render_high_character(ThreeBandDriveCharacter::Soft);
    const auto tube_high = render_high_character(ThreeBandDriveCharacter::Tube);
    const auto fizz_high = render_high_character(ThreeBandDriveCharacter::Fizz);
    require(rms_difference(soft_high, tube_high) > 0.005F &&
                rms_difference(soft_high, fizz_high) > 0.005F &&
                std::all_of(fizz_high.begin(), fizz_high.end(), [](float value) {
                    return std::isfinite(value) && std::abs(value) <= 32.0F;
                }),
            "High Soft, Tube, and Fizz voices must be distinct and bounded");

    tabletfx::ThreeBandDrive bounded;
    auto invalid = bounded.parameters();
    invalid.mid_character = ThreeBandDriveCharacter::Fizz;
    invalid.high_character = ThreeBandDriveCharacter::Grind;
    bounded.set_parameters(invalid);
    require(bounded.parameters().mid_character == ThreeBandDriveCharacter::Soft &&
                bounded.parameters().high_character == ThreeBandDriveCharacter::Soft,
            "unsupported band/character pairs must fall back to Soft");
}

void test_character_switch_is_smooth_and_partition_invariant() {
    using tabletfx::ThreeBandDrive;
    using tabletfx::ThreeBandDriveCharacter;
    ThreeBandDrive whole(48000.0F, 1U);
    ThreeBandDrive chunked(48000.0F, 1U);
    auto initial = whole.parameters();
    initial.mid_drive = 2.4F;
    initial.mid_character = ThreeBandDriveCharacter::Tube;
    whole.set_parameters(initial);
    chunked.set_parameters(initial);
    std::vector<float> warmup(1024U);
    for (std::size_t index = 0U; index < warmup.size(); ++index) {
        warmup[index] = 0.35F * std::sin(static_cast<float>(index) * 0.071F);
    }
    auto warmup_copy = warmup;
    whole.process(warmup, 1U);
    chunked.process(warmup_copy, 1U);

    auto changed = initial;
    changed.mid_character = ThreeBandDriveCharacter::Fuzz;
    whole.set_parameters(changed);
    chunked.set_parameters(changed);
    std::vector<float> next(2048U);
    for (std::size_t index = 0U; index < next.size(); ++index) {
        next[index] = 0.35F * std::sin(static_cast<float>(index + 1024U) * 0.071F);
    }
    auto chunked_output = next;
    whole.process(next, 1U);
    for (std::size_t offset = 0U; offset < chunked_output.size();) {
        const std::size_t count = std::min<std::size_t>(chunked_output.size() - offset,
                                                        (offset % 73U) + 1U);
        chunked.process(std::span<float>(chunked_output).subspan(offset, count), 1U);
        offset += count;
    }
    for (std::size_t index = 0U; index < next.size(); ++index) {
        require(near(next[index], chunked_output[index], 2.0e-6F),
                "mode-transition output must not depend on callback partitioning");
        require(std::isfinite(next[index]), "mode transition must stay finite");
    }
    const float first_switch_step = std::abs(next.front() - warmup.back());
    require(first_switch_step < 0.20F && rms(next, 512U) > 0.02F,
            "mode changes must crossfade without a click or silent block");
}

void test_ramp_reset_and_chunk_invariance() {
    constexpr float kSampleRate = 44100.0F;
    tabletfx::ThreeBandDrive whole(kSampleRate, 2U);
    tabletfx::ThreeBandDrive chunked(kSampleRate, 2U);
    auto parameters = whole.parameters();
    parameters.low_mid_crossover_hz = 220.0F;
    parameters.mid_high_crossover_hz = 3100.0F;
    parameters.mid_drive = 2.3F;
    parameters.high_drive = 1.4F;
    parameters.mid_level_db = -1.0F;
    whole.set_parameters(parameters);
    chunked.set_parameters(parameters);

    std::vector<float> first(8192U);
    for (std::size_t index = 0U; index < first.size(); ++index) {
        first[index] = 0.3F * std::sin(static_cast<float>(index) * 0.17F);
    }
    auto second = first;
    whole.process(first, 2U);
    for (std::size_t offset = 0U; offset < second.size();) {
        const std::size_t remaining = second.size() - offset;
        const std::size_t count = std::min<std::size_t>(remaining,
                                                        ((offset / 2U) % 37U + 1U) * 2U);
        chunked.process(std::span<float>(second).subspan(offset, count), 2U);
        offset += count;
    }
    for (std::size_t index = 0U; index < first.size(); ++index) {
        require(near(first[index], second[index], 2.0e-6F),
                "processing chunk boundaries must not change output");
    }

    whole.reset();
    chunked.reset();
    std::vector<float> after_reset_a(4096U, 0.17F);
    std::vector<float> after_reset_b = after_reset_a;
    whole.process(after_reset_a, 2U);
    chunked.process(after_reset_b, 2U);
    require(after_reset_a == after_reset_b,
            "reset should clear filter state deterministically");

    tabletfx::ThreeBandDrive changing(48000.0F, 1U);
    auto changed = changing.parameters();
    changed.mid_drive = 3.0F;
    changing.set_parameters(changed);
    std::vector<float> ramp(48000U, 0.25F);
    changing.process(ramp, 1U);
    float maximum_step = 0.0F;
    for (std::size_t index = 1U; index < ramp.size(); ++index) {
        maximum_step = std::max(maximum_step,
                                std::abs(ramp[index] - ramp[index - 1U]));
    }
    require(maximum_step < 0.10F,
            "drive updates should ramp instead of switching abruptly");
}

void test_no_process_allocations() {
    tabletfx::ThreeBandDrive effect(48000.0F, 2U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.0F;
    parameters.high_drive = 1.5F;
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Tube;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    effect.set_parameters(parameters);
    std::vector<float> audio(128U * 2U, 0.15F);

    g_allocation_count.store(0U, std::memory_order_relaxed);
    g_count_allocations.store(true, std::memory_order_relaxed);
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Fuzz;
    effect.set_parameters(parameters);
    for (std::size_t callback = 0U; callback < 100U; ++callback) {
        effect.process(audio, 2U);
    }
    g_count_allocations.store(false, std::memory_order_relaxed);
    require(g_allocation_count.load(std::memory_order_relaxed) == 0U,
            "process must not allocate");
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_defaults_bounds_and_memory();
    test_neutral_exact_recombination_and_bad_samples();
    test_band_isolation_and_controls();
    test_rates_and_finite_saturated_spectrum();
    test_independent_mid_and_high_characters();
    test_character_switch_is_smooth_and_partition_invariant();
    test_ramp_reset_and_chunk_invariance();
    test_no_process_allocations();
}
