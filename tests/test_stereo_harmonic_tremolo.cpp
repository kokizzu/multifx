#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <fstream>
#include <iostream>
#include <limits>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

const tabletfx::EffectParameterDescriptor& parameter_descriptor(
    const tabletfx::EffectDescriptor& descriptor, std::string_view key) {
    for (const auto& parameter : descriptor.parameters) {
        if (parameter.key == key) {
            return parameter;
        }
    }
    throw std::runtime_error("missing effect parameter descriptor: " +
                             std::string(key));
}

void test_descriptor_matches_runtime_and_picker() {
    const auto& descriptor = tabletfx::stereo_harmonic_tremolo_descriptor();
    const tabletfx::StereoHarmonicTremolo effect;
    const auto defaults = effect.parameters();
    require(descriptor.stable_id == effect.id() &&
                descriptor.display_name == "Stereo Harmonic Tremolo" &&
                descriptor.category_key == "modulation" &&
                descriptor.category_label == "Modulation",
            "effect descriptor identity or picker category changed");
    require(descriptor.parameters.size() == 6U,
            "effect descriptor parameter count changed");
    require(descriptor.channel_support ==
                tabletfx::EffectChannelSupport::mono_and_stereo &&
                descriptor.fixed_latency_frames == 0U &&
                descriptor.state_bytes == effect.memory_bytes() &&
                descriptor.default_parameter_smoothing_ms ==
                    defaults.smoothing_ms &&
                !descriptor.process_allocates &&
                !descriptor.process_uses_locks,
            "effect descriptor runtime claims changed");

    const auto& rate = parameter_descriptor(descriptor, "rate_hz");
    const auto& depth = parameter_descriptor(descriptor, "depth");
    const auto& crossover = parameter_descriptor(descriptor, "crossover_hz");
    const auto& width = parameter_descriptor(descriptor, "stereo_width");
    const auto& mix = parameter_descriptor(descriptor, "mix");
    const auto& smoothing = parameter_descriptor(descriptor, "smoothing_ms");
    require(rate.label == "Rate" && rate.unit == "Hz" &&
                rate.kind == tabletfx::EffectParameterKind::continuous &&
                rate.default_value == defaults.rate_hz &&
                rate.minimum == 0.05F && rate.maximum == 15.0F &&
                rate.step == 0.01F &&
                rate.smoothing == tabletfx::EffectParameterSmoothing::immediate,
            "rate descriptor does not match the live control");
    require(depth.label == "Depth" && depth.unit == "ratio" &&
                depth.kind == tabletfx::EffectParameterKind::continuous &&
                depth.default_value == defaults.depth &&
                depth.minimum == 0.0F && depth.maximum == 1.0F &&
                depth.step == 0.01F &&
                depth.smoothing ==
                    tabletfx::EffectParameterSmoothing::effect_controlled,
            "depth descriptor does not match the live control");
    require(crossover.label == "Crossover" && crossover.unit == "Hz" &&
                crossover.kind == tabletfx::EffectParameterKind::continuous &&
                crossover.default_value == defaults.crossover_hz &&
                crossover.minimum == 80.0F && crossover.maximum == 6000.0F &&
                crossover.step == 1.0F &&
                crossover.maximum_rule ==
                    tabletfx::EffectParameterMaximumRule::
                        minimum_of_fixed_and_sample_rate_fraction &&
                crossover.sample_rate_maximum_fraction == 0.45F &&
                !crossover.range_caveat.empty() &&
                crossover.smoothing ==
                    tabletfx::EffectParameterSmoothing::effect_controlled,
            "crossover descriptor must preserve its dynamic sample-rate cap");
    require(width.label == "Stereo width" && width.unit == "ratio" &&
                width.default_value == defaults.stereo_width &&
                width.minimum == 0.0F && width.maximum == 1.0F &&
                width.step == 0.01F &&
                width.smoothing ==
                    tabletfx::EffectParameterSmoothing::effect_controlled,
            "stereo width descriptor does not match the live control");
    require(mix.label == "Mix" && mix.unit == "ratio" &&
                mix.default_value == defaults.mix && mix.minimum == 0.0F &&
                mix.maximum == 1.0F && mix.step == 0.01F &&
                mix.smoothing ==
                    tabletfx::EffectParameterSmoothing::effect_controlled,
            "mix descriptor does not match the live control");
    require(smoothing.label == "Parameter smoothing" &&
                smoothing.unit == "ms" &&
                smoothing.default_value == defaults.smoothing_ms &&
                smoothing.minimum == 0.0F && smoothing.maximum == 100.0F &&
                smoothing.step == 1.0F &&
                descriptor.default_parameter_smoothing_ms ==
                    smoothing.default_value,
            "smoothing descriptor does not match the live control");

    std::ifstream picker_file(
        std::string(TABLETFX_SOURCE_DIR) + "/web/index.html");
    require(static_cast<bool>(picker_file),
            "could not open the picker metadata for descriptor validation");
    constexpr std::string_view picker_index = "data-effect=\"133\"";
    std::string picker_row;
    std::string line;
    while (std::getline(picker_file, line)) {
        if (line.find(picker_index) != std::string::npos) {
            picker_row = line;
            break;
        }
    }
    require(!picker_row.empty() &&
                picker_row.find("data-category=\"" +
                                std::string(descriptor.category_key) +
                                "\"") != std::string::npos &&
                picker_row.find(descriptor.display_name) != std::string::npos &&
                picker_row.find("effect-category-tag\">" +
                                std::string(descriptor.category_label) +
                                "</span>") != std::string::npos,
            "effect descriptor does not match its categorized picker row");

    tabletfx::StereoHarmonicTremolo low_sample_rate(8000.0F);
    tabletfx::StereoHarmonicTremoloParameters high_crossover;
    high_crossover.crossover_hz = crossover.maximum;
    low_sample_rate.configure(8000.0F, high_crossover);
    require(low_sample_rate.parameters().crossover_hz == 3600.0F,
            "crossover effective maximum must be limited to 0.45 x sample rate");
}

float rms(std::span<const float> signal, std::size_t begin,
          std::size_t end) {
    begin = std::min(begin, signal.size());
    end = std::min(end, signal.size());
    if (end <= begin) {
        return 0.0F;
    }
    double sum = 0.0;
    for (std::size_t index = begin; index < end; ++index) {
        const double sample = signal[index];
        sum += sample * sample;
    }
    return static_cast<float>(std::sqrt(sum / static_cast<double>(end - begin)));
}

std::vector<float> render_tone(float frequency_hz,
                               tabletfx::StereoHarmonicTremoloParameters parameters) {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 48000U;
    parameters.smoothing_ms = 0.0F;
    tabletfx::StereoHarmonicTremolo effect(sample_rate, parameters);
    std::vector<float> audio(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        audio[frame] = std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
    }
    effect.process(audio, 1U);
    return audio;
}

void test_defaults_bounds_and_memory() {
    tabletfx::StereoHarmonicTremolo effect;
    const auto defaults = effect.parameters();
    const auto& descriptor = tabletfx::stereo_harmonic_tremolo_descriptor();
    const auto& rate_descriptor = parameter_descriptor(descriptor, "rate_hz");
    const auto& depth_descriptor = parameter_descriptor(descriptor, "depth");
    const auto& crossover_descriptor =
        parameter_descriptor(descriptor, "crossover_hz");
    const auto& width_descriptor = parameter_descriptor(descriptor, "stereo_width");
    const auto& mix_descriptor = parameter_descriptor(descriptor, "mix");
    const auto& smoothing_descriptor =
        parameter_descriptor(descriptor, "smoothing_ms");
    require(effect.id() == "stereo-harmonic-tremolo",
            "stable effect ID changed");
    require(defaults.rate_hz == 3.0F && defaults.depth == 0.55F &&
                defaults.crossover_hz == 800.0F &&
                defaults.stereo_width == 0.7F && defaults.mix == 0.65F &&
                defaults.smoothing_ms == 10.0F,
            "project-authored default controls changed unexpectedly");
    require(effect.memory_bytes() == sizeof(effect),
            "the effect must report its fixed in-object state accurately");

    tabletfx::StereoHarmonicTremoloParameters extreme;
    extreme.rate_hz = 1000.0F;
    extreme.depth = -2.0F;
    extreme.crossover_hz = 0.0F;
    extreme.stereo_width = 4.0F;
    extreme.mix = 3.0F;
    extreme.smoothing_ms = 1000.0F;
    effect.configure(48000.0F, extreme);
    const auto bounded = effect.parameters();
    require(bounded.rate_hz == rate_descriptor.maximum &&
                bounded.depth == depth_descriptor.minimum &&
                bounded.crossover_hz == crossover_descriptor.minimum &&
                bounded.stereo_width == width_descriptor.maximum &&
                bounded.mix == mix_descriptor.maximum &&
                bounded.smoothing_ms == smoothing_descriptor.maximum,
            "controls were not clamped to project-authored bounds");

    tabletfx::StereoHarmonicTremoloParameters below_minimum;
    below_minimum.rate_hz = -1000.0F;
    below_minimum.depth = -1000.0F;
    below_minimum.crossover_hz = -1000.0F;
    below_minimum.stereo_width = -1000.0F;
    below_minimum.mix = -1000.0F;
    below_minimum.smoothing_ms = -1000.0F;
    effect.configure(48000.0F, below_minimum);
    const auto lower = effect.parameters();
    require(lower.rate_hz == rate_descriptor.minimum &&
                lower.depth == depth_descriptor.minimum &&
                lower.crossover_hz == crossover_descriptor.minimum &&
                lower.stereo_width == width_descriptor.minimum &&
                lower.mix == mix_descriptor.minimum &&
                lower.smoothing_ms == smoothing_descriptor.minimum,
            "controls did not clamp to the descriptor minimums");

    tabletfx::StereoHarmonicTremoloParameters above_maximum;
    above_maximum.rate_hz = 1000.0F;
    above_maximum.depth = 1000.0F;
    above_maximum.crossover_hz = 10000.0F;
    above_maximum.stereo_width = 1000.0F;
    above_maximum.mix = 1000.0F;
    above_maximum.smoothing_ms = 1000.0F;
    effect.configure(48000.0F, above_maximum);
    const auto upper = effect.parameters();
    require(upper.rate_hz == rate_descriptor.maximum &&
                upper.depth == depth_descriptor.maximum &&
                upper.crossover_hz == crossover_descriptor.maximum &&
                upper.stereo_width == width_descriptor.maximum &&
                upper.mix == mix_descriptor.maximum &&
                upper.smoothing_ms == smoothing_descriptor.maximum,
            "controls did not clamp to the descriptor maximums");

    tabletfx::StereoHarmonicTremoloParameters invalid;
    invalid.rate_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.depth = std::numeric_limits<float>::infinity();
    invalid.crossover_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.stereo_width = std::numeric_limits<float>::infinity();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    effect.configure(std::numeric_limits<float>::infinity(), invalid);
    const auto safe = effect.parameters();
    require(safe.rate_hz == 3.0F && safe.depth == 0.55F &&
                safe.crossover_hz == 800.0F && safe.stereo_width == 0.7F &&
                safe.mix == 0.65F && safe.smoothing_ms == 10.0F,
            "non-finite values must fall back to project defaults");
}

void test_zero_depth_and_zero_mix_are_transparent() {
    tabletfx::StereoHarmonicTremoloParameters parameters;
    parameters.depth = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::StereoHarmonicTremolo mono(48000.0F, parameters);
    std::array<float, 64U> mono_audio{};
    for (std::size_t index = 0U; index < mono_audio.size(); ++index) {
        mono_audio[index] = std::sin(static_cast<float>(index) * 0.13F);
    }
    const auto mono_original = mono_audio;
    mono.process(mono_audio, 1U);
    for (std::size_t index = 0U; index < mono_audio.size(); ++index) {
        require(std::abs(mono_audio[index] - mono_original[index]) < 2.0e-6F,
                "zero depth must reconstruct the dry mono signal");
    }

    parameters.depth = 1.0F;
    parameters.mix = 0.0F;
    tabletfx::StereoHarmonicTremolo stereo(48000.0F, parameters);
    std::array<float, 64U> stereo_audio{};
    for (std::size_t index = 0U; index < stereo_audio.size(); ++index) {
        stereo_audio[index] = std::cos(static_cast<float>(index) * 0.07F);
    }
    const auto stereo_original = stereo_audio;
    stereo.process(stereo_audio, 2U);
    for (std::size_t index = 0U; index < stereo_audio.size(); ++index) {
        require(std::abs(stereo_audio[index] - stereo_original[index]) < 2.0e-6F,
                "zero mix must preserve stereo input exactly");
    }
}

void test_low_and_high_bands_tremolo_in_opposite_phases() {
    tabletfx::StereoHarmonicTremoloParameters parameters;
    parameters.rate_hz = 2.0F;
    parameters.depth = 1.0F;
    parameters.stereo_width = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    const auto low = render_tone(60.0F, parameters);
    const auto high = render_tone(8000.0F, parameters);

    constexpr std::size_t window = 1920U;
    const float low_minimum = rms(low, 6000U - window / 2U,
                                  6000U + window / 2U);
    const float low_maximum = rms(low, 18000U - window / 2U,
                                  18000U + window / 2U);
    const float high_maximum = rms(high, 6000U - window / 2U,
                                   6000U + window / 2U);
    const float high_minimum = rms(high, 18000U - window / 2U,
                                   18000U + window / 2U);
    require(low_maximum > low_minimum * 8.0F,
            "low-band level did not follow the low-band LFO phase");
    require(high_maximum > high_minimum * 8.0F,
            "high-band level did not follow the opposing LFO phase");
    require(low_minimum < low_maximum && high_minimum < high_maximum,
            "both split bands must be modulated");
}

void test_stereo_band_movement_and_invalid_samples() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 24000U;
    tabletfx::StereoHarmonicTremoloParameters parameters;
    parameters.rate_hz = 2.0F;
    parameters.depth = 1.0F;
    parameters.stereo_width = 1.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::StereoHarmonicTremolo effect(sample_rate, parameters);
    std::vector<float> audio(frames * 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        audio[frame * 2U] = std::sin(
            2.0F * 3.14159265358979323846F * 8000.0F *
            static_cast<float>(frame) / sample_rate);
    }
    effect.process(audio, 2U);

    std::vector<float> left(frames);
    std::vector<float> right(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        left[frame] = audio[frame * 2U];
        right[frame] = audio[frame * 2U + 1U];
    }
    constexpr std::size_t window = 1920U;
    const float right_during_high_phase = rms(
        right, 6000U - window / 2U, 6000U + window / 2U);
    const float left_during_high_phase = rms(
        left, 6000U - window / 2U, 6000U + window / 2U);
    const float right_during_low_phase = rms(
        right, 18000U - window / 2U, 18000U + window / 2U);
    require(right_during_high_phase > left_during_high_phase * 3.0F,
            "upper-band energy did not move toward the right channel");
    require(right_during_high_phase > right_during_low_phase * 5.0F,
            "upper-band level was not suppressed in the opposing LFO phase");

    std::array<float, 4U> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(), -2.0F, 2.0F};
    effect.process(invalid, 2U);
    for (const float sample : invalid) {
        require(std::isfinite(sample),
                "non-finite input must not propagate through the effect");
    }
}

void test_unsupported_layout_is_left_untouched() {
    tabletfx::StereoHarmonicTremolo effect;
    std::array<float, 6U> audio{0.1F, -0.2F, 0.3F, -0.4F, 0.5F, -0.6F};
    const auto original = audio;
    effect.process(audio, 3U);
    require(audio == original,
            "unsupported channel layouts must remain untouched");
}

} // namespace

int main() {
    try {
        test_descriptor_matches_runtime_and_picker();
        test_defaults_bounds_and_memory();
        test_zero_depth_and_zero_mix_are_transparent();
        test_low_and_high_bands_tremolo_in_opposite_phases();
        test_stereo_band_movement_and_invalid_samples();
        test_unsupported_layout_is_left_untouched();
        std::cout << "Stereo harmonic tremolo tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Stereo harmonic tremolo test failed: " << error.what()
                  << '\n';
        return 1;
    }
}
