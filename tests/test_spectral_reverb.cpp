#include "tabletfx/effects/spectral_reverb.hpp"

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
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr double kTwoPi = 6.28318530717958647692;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

double rms(std::span<const float> values) {
    double sum = 0.0;
    for (const float value : values) {
        sum += static_cast<double>(value) * static_cast<double>(value);
    }
    return std::sqrt(sum / static_cast<double>(std::max<std::size_t>(1U, values.size())));
}

void test_defaults_bounds_and_validation() {
    tabletfx::effects::SpectralReverb effect;
    require(effect.id() == "spectral-reverb", "Spectral Reverb ID changed");
    require(effect.memory_bytes() > sizeof(effect),
            "memory accounting must include the contained pitch/reverb state");
    require(effect.fixed_latency_samples() == 0U,
            "the dry path must not add fixed latency");
    const auto defaults = effect.parameters();
    require(defaults.decay_seconds == 4.0F && defaults.tone_hz == 8500.0F &&
                defaults.mix == 0.25F && defaults.spectrum == 0.35F &&
                defaults.pitch_semitones == 12.0F && defaults.spillover,
            "project-authored defaults changed unexpectedly");

    auto parameters = defaults;
    parameters.decay_seconds = 30.0F;
    parameters.tone_hz = 50000.0F;
    parameters.mix = -1.0F;
    parameters.spectrum = 2.0F;
    parameters.pitch_semitones = 20.0F;
    effect.configure(parameters);
    const auto bounded = effect.parameters();
    require(bounded.decay_seconds == 12.0F && bounded.tone_hz == 20000.0F &&
                bounded.mix == 0.0F && bounded.spectrum == 1.0F &&
                bounded.pitch_semitones == 12.0F,
            "parameters must stay within project-authored bounds");

    parameters = defaults;
    parameters.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    parameters.mix = std::numeric_limits<float>::infinity();
    parameters.spectrum = -std::numeric_limits<float>::infinity();
    effect.configure(parameters);
    const auto recovered = effect.parameters();
    require(recovered.decay_seconds == defaults.decay_seconds &&
                recovered.mix == defaults.mix &&
                recovered.spectrum == defaults.spectrum,
            "non-finite parameters must use project defaults");

    const auto rejects = [](auto&& construct) {
        try {
            construct();
        } catch (const std::invalid_argument&) {
            return true;
        }
        return false;
    };
    require(rejects([] { tabletfx::effects::SpectralReverb invalid(7999.0F, 1U); }),
            "sample rates below 8 kHz must be rejected");
    require(rejects([] { tabletfx::effects::SpectralReverb invalid(48000.0F, 3U); }),
            "channel counts above stereo must be rejected");
}

void test_dry_mix_and_channel_guard() {
    tabletfx::effects::SpectralReverbParameters parameters;
    parameters.mix = 0.0F;
    tabletfx::effects::SpectralReverb effect(kSampleRate, 1U, parameters);
    std::array<float, 12U> samples{
        0.2F, -0.3F, 0.0F, 0.5F, -0.1F, 0.4F,
        -0.2F, 0.1F, 0.3F, -0.7F, 0.11F, 0.8F};
    const auto original = samples;
    effect.process(samples, 1U);
    require(samples == original, "0% wet must preserve dry samples exactly");

    auto wrong_channels = original;
    effect.process(wrong_channels, 2U);
    require(wrong_channels == original,
            "mismatched channel count must leave audio untouched");
}

std::vector<float> render_spectral(float spectrum, float pitch,
                                   float tone_hz) {
    tabletfx::effects::SpectralReverbParameters parameters;
    parameters.decay_seconds = 1.5F;
    parameters.tone_hz = tone_hz;
    parameters.mix = 1.0F;
    parameters.spectrum = spectrum;
    parameters.pitch_semitones = pitch;
    tabletfx::effects::SpectralReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> samples(24000U, 0.0F);
    for (std::size_t frame = 0U; frame < samples.size(); ++frame) {
        const double time = static_cast<double>(frame) / kSampleRate;
        samples[frame] = static_cast<float>(
            0.20 * std::sin(kTwoPi * 220.0 * time) +
            0.08 * std::sin(kTwoPi * 659.0 * time));
    }
    effect.process(samples, 1U);
    return samples;
}

void test_pitch_spectrum_and_tone_controls_change_wet_audio() {
    const auto unshifted = render_spectral(0.0F, 12.0F, 18000.0F);
    const auto pitched = render_spectral(1.0F, 12.0F, 18000.0F);
    const auto darker = render_spectral(1.0F, 7.0F, 900.0F);
    double shift_difference = 0.0;
    double tone_difference = 0.0;
    for (std::size_t index = 0U; index < unshifted.size(); ++index) {
        const double a = static_cast<double>(pitched[index] - unshifted[index]);
        const double b = static_cast<double>(darker[index] - pitched[index]);
        shift_difference += a * a;
        tone_difference += b * b;
        require(std::isfinite(pitched[index]) && std::isfinite(darker[index]),
                "wet output must remain finite");
    }
    require(std::sqrt(shift_difference / unshifted.size()) > 1.0e-4,
            "Spectrum must change the pitched-reflection blend");
    require(std::sqrt(tone_difference / unshifted.size()) > 1.0e-4,
            "Pitch/Tone changes must alter wet output");
}

void test_spillover_and_transparent_bypass() {
    tabletfx::effects::SpectralReverbParameters parameters;
    parameters.decay_seconds = 0.5F;
    parameters.mix = 1.0F;
    parameters.spectrum = 0.6F;
    parameters.spillover = true;
    tabletfx::effects::SpectralReverb effect(kSampleRate, 1U, parameters);
    std::array<float, 4096U> driven{};
    for (std::size_t frame = 0U; frame < driven.size(); ++frame) {
        driven[frame] = frame < 2048U
            ? static_cast<float>(0.2 * std::sin(
                  kTwoPi * 220.0 * static_cast<double>(frame) / kSampleRate))
            : 0.0F;
    }
    effect.process(driven, 1U);
    std::array<float, 4096U> tail{};
    effect.process_bypassed(tail, 1U);
    require(rms(tail) > 1.0e-6,
            "spillover must emit the stored wet tail while bypassed");

    tabletfx::effects::SpectralReverb prepared_but_unused(
        kSampleRate, 1U, parameters);
    std::array<float, 16U> prepared_dry{};
    prepared_dry.fill(0.125F);
    const auto prepared_dry_original = prepared_dry;
    prepared_but_unused.process_bypassed(prepared_dry, 1U);
    require(prepared_dry == prepared_dry_original,
            "a prepared, never-engaged spillover effect must pass dry audio");

    tabletfx::effects::SpectralReverb tail_reference(
        kSampleRate, 1U, parameters);
    tabletfx::effects::SpectralReverb tail_with_dry(
        kSampleRate, 1U, parameters);
    std::array<float, 4096U> tail_excitation{};
    for (std::size_t frame = 0U; frame < tail_excitation.size(); ++frame) {
        tail_excitation[frame] = frame < 2048U
            ? static_cast<float>(0.2 * std::sin(
                  kTwoPi * 220.0 * static_cast<double>(frame) / kSampleRate))
            : 0.0F;
    }
    auto tail_excitation_copy = tail_excitation;
    tail_reference.process(tail_excitation, 1U);
    tail_with_dry.process(tail_excitation_copy, 1U);
    std::array<float, 4096U> wet_tail{};
    std::array<float, 4096U> dry_plus_tail{};
    dry_plus_tail.fill(0.125F);
    tail_reference.process_bypassed(wet_tail, 1U);
    tail_with_dry.process_bypassed(dry_plus_tail, 1U);
    for (std::size_t frame = 0U; frame < dry_plus_tail.size(); ++frame) {
        require(std::abs(dry_plus_tail[frame] - (0.125F + wet_tail[frame])) <
                    1.0e-6F,
                "spillover bypass must preserve dry audio alongside the wet tail");
    }

    parameters.spillover = false;
    tabletfx::effects::SpectralReverb no_tail(kSampleRate, 1U, parameters);
    std::array<float, 16U> pass_through{};
    pass_through.fill(0.125F);
    const auto original = pass_through;
    no_tail.process_bypassed(pass_through, 1U);
    require(pass_through == original,
            "no-spillover bypass must pass the dry signal unchanged");
}

void test_processing_does_not_allocate() {
    tabletfx::effects::SpectralReverb effect;
    std::array<float, 256U> samples{};
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        samples[index] = static_cast<float>(0.2 * std::sin(
            kTwoPi * 330.0 * static_cast<double>(index) / kSampleRate));
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 16U; ++callback) {
        effect.process(samples, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate");
}

}  // namespace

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
        test_defaults_bounds_and_validation();
        test_dry_mix_and_channel_guard();
        test_pitch_spectrum_and_tone_controls_change_wet_audio();
        test_spillover_and_transparent_bypass();
        test_processing_does_not_allocate();
        std::cout << "Spectral Reverb tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Spectral Reverb test failed: " << error.what() << '\n';
        return 1;
    }
}
