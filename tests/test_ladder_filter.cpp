#include "tabletfx/effects/ladder_filter.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "ladder_filter test failed: " << message << '\n';
        std::abort();
    }
}

std::vector<float> sine(float frequency_hz, float amplitude,
                        std::size_t frames) {
    constexpr float pi = 3.14159265358979323846F;
    std::vector<float> samples(frames);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float phase = 2.0F * pi * frequency_hz *
            static_cast<float>(frame) / kSampleRate;
        samples[frame] = amplitude * std::sin(phase);
    }
    return samples;
}

float filtered_rms(tabletfx::LadderFilterParameters parameters,
                   float frequency_hz, float amplitude = 0.5F) {
    constexpr std::size_t frames = 28800U;
    constexpr std::size_t measured_from = 9600U;
    auto samples = sine(frequency_hz, amplitude, frames);
    tabletfx::LadderFilter effect(kSampleRate, parameters);
    effect.process(samples, 1);

    double sum = 0.0;
    for (std::size_t i = measured_from; i < samples.size(); ++i) {
        const double value = static_cast<double>(samples[i]);
        sum += value * value;
    }
    const auto count = samples.size() - measured_from;
    return static_cast<float>(std::sqrt(sum / static_cast<double>(count)));
}

void test_low_pass_rolloff_and_pole_order() {
    tabletfx::LadderFilterParameters four_pole;
    four_pole.cutoff_hz = 800.0F;
    four_pole.smoothing_ms = 0.0F;
    const float low = filtered_rms(four_pole, 100.0F);
    const float high = filtered_rms(four_pole, 6000.0F);
    require(low > high * 5.0F, "four-pole low-pass attenuates high frequencies");

    auto two_pole = four_pole;
    two_pole.order = tabletfx::LadderFilterOrder::TwoPole;
    const float two_pole_high = filtered_rms(two_pole, 6000.0F);
    require(two_pole_high > high * 1.5F,
            "two-pole low-pass rolls off more gently than four-pole");
}

void test_band_pass_has_a_mid_frequency_peak() {
    tabletfx::LadderFilterParameters parameters;
    parameters.mode = tabletfx::LadderFilterMode::BandPass;
    parameters.cutoff_hz = 1000.0F;
    parameters.smoothing_ms = 0.0F;
    const float low = filtered_rms(parameters, 100.0F);
    const float middle = filtered_rms(parameters, 1000.0F);
    const float high = filtered_rms(parameters, 8000.0F);
    require(middle > low * 1.5F, "band-pass rejects low frequencies");
    require(middle > high * 1.5F, "band-pass rejects high frequencies");
}

void test_lfo_and_touch_cutoff_controls() {
    tabletfx::LadderFilterParameters static_parameters;
    static_parameters.cutoff_hz = 1000.0F;
    static_parameters.smoothing_ms = 0.0F;
    auto lfo_parameters = static_parameters;
    lfo_parameters.cutoff_control = tabletfx::LadderCutoffControl::Lfo;
    lfo_parameters.start_frequency_hz = 200.0F;
    lfo_parameters.stop_frequency_hz = 6000.0F;
    lfo_parameters.lfo_rate_hz = 2.0F;

    auto static_signal = sine(1000.0F, 0.5F, 24000U);
    auto lfo_signal = static_signal;
    tabletfx::LadderFilter static_filter(kSampleRate, static_parameters);
    tabletfx::LadderFilter lfo_filter(kSampleRate, lfo_parameters);
    static_filter.process(static_signal, 1);
    lfo_filter.process(lfo_signal, 1);
    double difference = 0.0;
    for (std::size_t i = 0; i < static_signal.size(); ++i) {
        difference += std::abs(static_signal[i] - lfo_signal[i]);
    }
    require(difference / static_cast<double>(static_signal.size()) > 0.01,
            "LFO control changes the cutoff over time");

    auto touch_parameters = static_parameters;
    touch_parameters.cutoff_control = tabletfx::LadderCutoffControl::Touch;
    touch_parameters.start_frequency_hz = 300.0F;
    touch_parameters.stop_frequency_hz = 8000.0F;
    touch_parameters.touch_sensitivity = 0.35F;
    touch_parameters.touch_attack_ms = 2.0F;
    touch_parameters.touch_release_ms = 30.0F;

    const float soft_ratio = filtered_rms(touch_parameters, 2500.0F, 0.05F) /
        0.05F;
    const float strong_ratio = filtered_rms(touch_parameters, 2500.0F, 0.5F) /
        0.5F;
    require(strong_ratio > soft_ratio * 1.2F,
            "Touch cutoff opens farther for a stronger input");
}

void test_bass_compensation_only_changes_low_pass() {
    tabletfx::LadderFilterParameters low_pass;
    low_pass.cutoff_hz = 800.0F;
    low_pass.resonance = 0.8F;
    low_pass.smoothing_ms = 0.0F;
    const float without_comp = filtered_rms(low_pass, 100.0F);
    low_pass.bass_compensation = 1.0F;
    const float with_comp = filtered_rms(low_pass, 100.0F);
    require(with_comp > without_comp,
            "bass compensation restores some low-pass bass response");

    low_pass.mode = tabletfx::LadderFilterMode::BandPass;
    low_pass.bass_compensation = 0.0F;
    auto band_without_comp = sine(100.0F, 0.5F, 24000U);
    auto band_with_comp = band_without_comp;
    tabletfx::LadderFilter no_comp(kSampleRate, low_pass);
    low_pass.bass_compensation = 1.0F;
    tabletfx::LadderFilter comp(kSampleRate, low_pass);
    no_comp.process(band_without_comp, 1);
    comp.process(band_with_comp, 1);
    for (std::size_t i = 0; i < band_without_comp.size(); ++i) {
        require(std::abs(band_without_comp[i] - band_with_comp[i]) < 1.0e-6F,
                "bass compensation is ignored in band-pass mode");
    }
}

void test_maximum_resonance_stays_finite_and_bounded() {
    tabletfx::LadderFilterParameters parameters;
    parameters.resonance = 1.0F; // configure() clamps to the safe project maximum.
    parameters.drive_db = 24.0F;
    parameters.cutoff_hz = 5000.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::LadderFilter effect(kSampleRate, parameters);

    std::vector<float> block(257U);
    std::uint32_t random_state = 0x12345678U;
    for (std::size_t block_number = 0; block_number < 1000U; ++block_number) {
        for (float& sample : block) {
            random_state = random_state * 1664525U + 1013904223U;
            const float normalized = static_cast<float>(random_state >> 8U) /
                static_cast<float>(0x00ffffffU);
            sample = (normalized * 2.0F - 1.0F) * 2.0F;
        }
        effect.process(block, 1);
        for (const float sample : block) {
            require(std::isfinite(sample), "resonant output remains finite");
            require(std::abs(sample) <= 8.0F,
                    "resonant output remains within its safety bound");
        }
    }
}

void test_stereo_reset_memory_and_unsupported_channels() {
    tabletfx::LadderFilter effect(kSampleRate);
    require(effect.memory_bytes() == sizeof(effect),
            "memory report covers the fixed processor object");

    std::vector<float> stereo(512U);
    for (std::size_t i = 0; i < stereo.size() / 2U; ++i) {
        stereo[i * 2U] = 0.2F;
        stereo[i * 2U + 1U] = -0.2F;
    }
    effect.process(stereo, 2);
    for (const float sample : stereo) {
        require(std::isfinite(sample), "stereo processing stays finite");
    }

    std::vector<float> unsupported{0.1F, 0.2F, 0.3F};
    const auto original = unsupported;
    effect.process(unsupported, 3);
    require(unsupported == original,
            "unsupported channel counts pass through unchanged");

    effect.reset();
    auto first = sine(440.0F, 0.3F, 4096U);
    effect.process(first, 1);
    effect.reset();
    auto second = sine(440.0F, 0.3F, 4096U);
    effect.process(second, 1);
    require(first == second, "reset restores deterministic filter state");
}

} // namespace

int main() {
    test_low_pass_rolloff_and_pole_order();
    test_band_pass_has_a_mid_frequency_peak();
    test_lfo_and_touch_cutoff_controls();
    test_bass_compensation_only_changes_low_pass();
    test_maximum_resonance_stays_finite_and_bounded();
    test_stereo_reset_memory_and_unsupported_channels();
    std::cout << "ladder_filter tests passed\n";
    return 0;
}
