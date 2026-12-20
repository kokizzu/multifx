#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/multiband_compressor_profiles.hpp"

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

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

tabletfx::MultibandCompressorParameters neutral_parameters() {
    tabletfx::MultibandCompressorParameters parameters;
    parameters.low_mid_crossover_hz = 200.0F;
    parameters.mid_high_crossover_hz = 4000.0F;
    parameters.crossover_slope =
        tabletfx::MultibandCrossoverSlope::TwentyFourDbPerOctave;
    for (auto& band : parameters.bands) {
        band.threshold_db = -60.0F;
        band.ratio = 1.0F;
        band.attack_ms = 10.0F;
        band.release_ms = 100.0F;
        band.level_db = 0.0F;
        band.knee_db = 0.0F;
        band.detector = tabletfx::MultibandDetector::Rms;
        band.muted = false;
    }
    return parameters;
}

float tone_rms(tabletfx::MultibandCompressorParameters parameters,
               float frequency_hz, std::uint16_t target_band = 3U,
               bool mute_target = false,
               tabletfx::MultibandCrossoverSlope slope =
                   tabletfx::MultibandCrossoverSlope::TwentyFourDbPerOctave) {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 24000U;
    parameters.crossover_slope = slope;
    if (target_band < 3U) {
        parameters.bands[target_band].level_db = 6.0F;
        parameters.bands[target_band].muted = mute_target;
    }
    tabletfx::MultibandCompressor effect(sample_rate, 1U, parameters);
    std::vector<float> audio(frames);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        audio[frame] = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
    }
    effect.process(audio, 1U);

    double sum = 0.0;
    std::size_t count = 0U;
    for (std::size_t frame = frames / 2U; frame < frames; ++frame) {
        const double value = static_cast<double>(audio[frame]);
        sum += value * value;
        ++count;
    }
    return static_cast<float>(std::sqrt(sum / static_cast<double>(count)));
}

double component_rms(std::span<const float> interleaved,
                    std::uint16_t channels, std::size_t channel,
                    float frequency_hz, float sample_rate) {
    const std::size_t frames = interleaved.size() / channels;
    const std::size_t first_frame = frames / 2U;
    double cosine = 0.0;
    double sine = 0.0;
    for (std::size_t frame = first_frame; frame < frames; ++frame) {
        const double phase = 2.0 * 3.14159265358979323846 *
            static_cast<double>(frequency_hz) * static_cast<double>(frame) /
            static_cast<double>(sample_rate);
        const double sample = interleaved[frame * channels + channel];
        cosine += sample * std::cos(phase);
        sine += sample * std::sin(phase);
    }
    const double count = static_cast<double>(frames - first_frame);
    return std::sqrt(cosine * cosine + sine * sine) *
           std::sqrt(2.0) / count;
}

void test_external_key_is_split_into_independent_frequency_bands() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 24000U;
    constexpr std::array<float, 3U> frequencies{80.0F, 1000.0F, 12000.0F};

    for (std::size_t target_band = 0U; target_band < frequencies.size();
         ++target_band) {
        auto parameters = neutral_parameters();
        for (auto& band : parameters.bands) {
            band.detector = tabletfx::MultibandDetector::Peak;
        }
        parameters.bands[target_band].threshold_db = -30.0F;
        parameters.bands[target_band].ratio = 8.0F;
        parameters.bands[target_band].attack_ms = 0.1F;
        parameters.bands[target_band].release_ms = 50.0F;

        tabletfx::MultibandCompressor active(sample_rate, 2U, parameters);
        tabletfx::MultibandCompressor silent(sample_rate, 2U, parameters);
        std::vector<float> active_program(frames * 2U);
        std::vector<float> silent_program(frames * 2U);
        std::vector<float> active_key(frames);
        std::vector<float> silent_key(frames, 0.0F);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            float program = 0.0F;
            for (float frequency : frequencies) {
                program += 0.01F * std::sin(
                    2.0F * 3.14159265358979323846F * frequency *
                    static_cast<float>(frame) / sample_rate);
            }
            active_program[frame * 2U] = program;
            active_program[frame * 2U + 1U] = program * 0.5F;
            silent_program[frame * 2U] = program;
            silent_program[frame * 2U + 1U] = program * 0.5F;
            active_key[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F * frequencies[target_band] *
                static_cast<float>(frame) / sample_rate);
        }

        tabletfx::Effect& active_route = active;
        active_route.process_with_detector(
            active_program, 2U, active_key, 1U);
        silent.process_with_detector(
            silent_program, 2U, silent_key, 1U);

        const double active_target = component_rms(
            active_program, 2U, 0U, frequencies[target_band], sample_rate);
        const double silent_target = component_rms(
            silent_program, 2U, 0U, frequencies[target_band], sample_rate);
        require(active_target < silent_target * 0.65,
                "the external key did not compress its matching frequency band");

        for (std::size_t other_band = 0U; other_band < frequencies.size();
             ++other_band) {
            if (other_band == target_band) continue;
            const double active_other = component_rms(
                active_program, 2U, 0U, frequencies[other_band], sample_rate);
            const double silent_other = component_rms(
                silent_program, 2U, 0U, frequencies[other_band], sample_rate);
            require(std::abs(active_other / silent_other - 1.0) < 0.03,
                    "the external key altered a nonmatching program band");
        }

        const double active_right = component_rms(
            active_program, 2U, 1U, frequencies[target_band], sample_rate);
        require(std::abs(active_right / active_target - 0.5) < 0.015,
                "external per-band detection broke stereo-linked program gain");
    }
}

void test_external_detector_validation_leakage_and_zero_allocations() {
    auto parameters = neutral_parameters();
    for (auto& band : parameters.bands) {
        band.threshold_db = -36.0F;
        band.ratio = 8.0F;
        band.attack_ms = 0.1F;
        band.release_ms = 50.0F;
        band.detector = tabletfx::MultibandDetector::Peak;
    }
    tabletfx::MultibandCompressor rejected(48000.0F, 2U, parameters);
    tabletfx::MultibandCompressor untouched(48000.0F, 2U, parameters);
    std::array<float, 8U> zero_program{};
    std::array<float, 4U> key{0.8F, -0.8F, 0.8F, -0.8F};
    auto untouched_program = zero_program;
    rejected.process_with_detector(zero_program, 2U, key, 1U);
    untouched.process_with_detector(untouched_program, 2U, key, 1U);
    require(std::all_of(zero_program.begin(), zero_program.end(),
                        [](float sample) { return sample == 0.0F; }),
            "the external key leaked into the multiband program output");

    std::array<float, 8U> invalid_program{0.1F, -0.2F, 0.3F, -0.4F,
                                          0.5F, -0.6F, 0.7F, -0.8F};
    const auto before = invalid_program;
    const std::array<float, 3U> short_key{0.4F, 0.2F, -0.3F};
    rejected.process_with_detector(invalid_program, 2U, short_key, 1U);
    require(invalid_program == before,
            "mismatched detector frame counts changed the program samples");

    std::array<float, 8U> resumed{0.1F, -0.2F, 0.3F, -0.4F,
                                  0.5F, -0.6F, 0.7F, -0.8F};
    std::array<float, 8U> reference = resumed;
    rejected.process(resumed, 2U);
    untouched.process(reference, 2U);
    require(resumed == reference,
            "rejected external-key layout changed crossover/envelope state");

    std::array<float, 8U> program{};
    std::array<float, 4U> detector{};
    program.fill(0.1F);
    detector.fill(0.8F);
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        rejected.process_with_detector(program, 2U, detector, 1U);
    }
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(after_allocations == before_allocations,
            "external multiband detector processing allocated memory");
}

void test_cross_band_link_shares_gain_reduction_across_bands() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 24000U;
    auto parameters = neutral_parameters();
    for (auto& band : parameters.bands) {
        band.threshold_db = -30.0F;
        band.ratio = 8.0F;
        band.attack_ms = 0.1F;
        band.release_ms = 50.0F;
        band.detector = tabletfx::MultibandDetector::Peak;
    }

    std::array<float, frames> independent{};
    std::array<float, frames> linked{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float time = static_cast<float>(frame) / sample_rate;
        const float bass = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F * time);
        const float quiet_high = 0.02F * std::sin(
            2.0F * 3.14159265358979323846F * 6000.0F * time);
        independent[frame] = bass + quiet_high;
        linked[frame] = independent[frame];
    }

    tabletfx::MultibandCompressor independent_bands(
        sample_rate, 1U, parameters);
    independent_bands.process(independent, 1U);
    parameters.cross_band_link = 1.0F;
    tabletfx::MultibandCompressor cross_linked(
        sample_rate, 1U, parameters);
    cross_linked.process(linked, 1U);

    const double independent_high = component_rms(
        independent, 1U, 0U, 6000.0F, sample_rate);
    const double linked_high = component_rms(
        linked, 1U, 0U, 6000.0F, sample_rate);
    require(independent_high > 1.0e-4,
            "the independent high-band reference was not measurable");
    require(linked_high < independent_high * 0.2,
            "full cross-band link did not share low-band gain reduction");
    const auto linked_reduction = cross_linked.gain_reduction_db_by_band();
    const auto [minimum_reduction, maximum_reduction] = std::minmax_element(
        linked_reduction.begin(), linked_reduction.end());
    require(*maximum_reduction - *minimum_reduction < 1.0e-4F,
            "per-band gain-reduction reporting did not include full cross-band link");
}

void test_low_band_audio_high_pass_is_opt_in_audio_only_and_smooth() {
    constexpr float sample_rate = 48000.0F;
    auto dry_parameters = neutral_parameters();
    require(!dry_parameters.low_band_audio_high_pass,
            "low-band audio high-pass must default off");
    auto filtered_parameters = dry_parameters;
    filtered_parameters.low_band_audio_high_pass = true;

    const float dry_40 = tone_rms(dry_parameters, 40.0F);
    const float filtered_40 = tone_rms(filtered_parameters, 40.0F);
    const float dry_80 = tone_rms(dry_parameters, 80.0F);
    const float filtered_80 = tone_rms(filtered_parameters, 80.0F);
    const float dry_150 = tone_rms(dry_parameters, 150.0F);
    const float filtered_150 = tone_rms(filtered_parameters, 150.0F);
    const float dry_1000 = tone_rms(dry_parameters, 1000.0F);
    const float filtered_1000 = tone_rms(filtered_parameters, 1000.0F);
    require(filtered_40 < dry_40 * 0.30F,
            "80 Hz low-band audio high-pass did not attenuate 40 Hz");
    require(filtered_80 > dry_80 * 0.55F && filtered_80 < dry_80 * 0.85F,
            "80 Hz Butterworth high-pass did not have its expected corner");
    require(filtered_150 > dry_150 * 0.85F,
            "80 Hz low-band high-pass over-attenuated its low-band pass region");
    require(std::abs(filtered_1000 - dry_1000) < 1.0e-5F,
            "low-band audio high-pass changed the mid/high program output");

    auto compressed_dry = dry_parameters;
    for (auto& band : compressed_dry.bands) {
        band.threshold_db = -30.0F;
        band.ratio = 8.0F;
        band.attack_ms = 0.1F;
        band.release_ms = 50.0F;
        band.detector = tabletfx::MultibandDetector::Peak;
    }
    auto compressed_filtered = compressed_dry;
    compressed_filtered.low_band_audio_high_pass = true;
    tabletfx::MultibandCompressor dry_compressor(
        sample_rate, 2U, compressed_dry);
    tabletfx::MultibandCompressor filtered_compressor(
        sample_rate, 2U, compressed_filtered);
    std::vector<float> dry_input(8192U * 2U);
    std::vector<float> filtered_input(dry_input.size());
    for (std::size_t frame = 0U; frame < dry_input.size() / 2U; ++frame) {
        const float sample = 0.45F * std::sin(
            2.0F * 3.14159265358979323846F * 55.0F *
            static_cast<float>(frame) / sample_rate);
        dry_input[frame * 2U] = sample;
        dry_input[frame * 2U + 1U] = sample;
        filtered_input[frame * 2U] = sample;
        filtered_input[frame * 2U + 1U] = sample;
    }
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    dry_compressor.process(dry_input, 2U);
    filtered_compressor.process(filtered_input, 2U);
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(after_allocations == before_allocations,
            "low-band audio high-pass processing allocated memory");
    require(dry_compressor.gain_reduction_db() ==
                filtered_compressor.gain_reduction_db(),
            "low-band audio high-pass changed the compressor detector path");

    tabletfx::MultibandCompressor switching(sample_rate, 1U,
                                             dry_parameters);
    std::vector<float> warm(4096U);
    for (std::size_t frame = 0U; frame < warm.size(); ++frame) {
        warm[frame] = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F *
            static_cast<float>(frame) / sample_rate);
    }
    switching.process(warm, 1U);
    switching.set_parameters(filtered_parameters);
    std::vector<float> transition(1024U);
    for (std::size_t frame = 0U; frame < transition.size(); ++frame) {
        transition[frame] = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F *
            static_cast<float>(warm.size() + frame) / sample_rate);
    }
    switching.process(transition, 1U);
    float maximum_step = std::abs(transition.front() - warm.back());
    for (std::size_t frame = 1U; frame < transition.size(); ++frame) {
        maximum_step = std::max(maximum_step,
                                std::abs(transition[frame] - transition[frame - 1U]));
    }
    require(maximum_step < 0.02F,
            "live low-band high-pass switch produced an abrupt output step");

    switching.set_parameters(dry_parameters);
    std::vector<float> disable_transition(1024U);
    for (std::size_t frame = 0U; frame < disable_transition.size(); ++frame) {
        disable_transition[frame] = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 80.0F *
            static_cast<float>(warm.size() + transition.size() + frame) /
            sample_rate);
    }
    switching.process(disable_transition, 1U);
    maximum_step = std::abs(disable_transition.front() - transition.back());
    for (std::size_t frame = 1U; frame < disable_transition.size(); ++frame) {
        maximum_step = std::max(
            maximum_step,
            std::abs(disable_transition[frame] - disable_transition[frame - 1U]));
    }
    require(maximum_step < 0.02F,
            "live low-band high-pass bypass produced an abrupt output step");

    constexpr std::size_t partition_frames = 3072U;
    constexpr std::size_t warm_frames = 1024U;
    auto partitioned_on = dry_parameters;
    auto whole_on = dry_parameters;
    tabletfx::MultibandCompressor partitioned(sample_rate, 1U,
                                               partitioned_on);
    tabletfx::MultibandCompressor whole(sample_rate, 1U, whole_on);
    std::vector<float> warm_signal(warm_frames);
    std::vector<float> whole_warm_signal(warm_frames);
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        const float sample = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 55.0F *
            static_cast<float>(frame) / sample_rate);
        warm_signal[frame] = sample;
        whole_warm_signal[frame] = sample;
    }
    partitioned.process(warm_signal, 1U);
    whole.process(whole_warm_signal, 1U);
    partitioned_on.low_band_audio_high_pass = true;
    whole_on.low_band_audio_high_pass = true;
    partitioned.set_parameters(partitioned_on);
    whole.set_parameters(whole_on);
    std::vector<float> partitioned_signal(partition_frames);
    std::vector<float> whole_signal(partition_frames);
    for (std::size_t frame = 0U; frame < partition_frames; ++frame) {
        const float sample = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 55.0F *
            static_cast<float>(warm_frames + frame) / sample_rate);
        partitioned_signal[frame] = sample;
        whole_signal[frame] = sample;
    }
    whole.process(whole_signal, 1U);
    for (std::size_t offset = 0U; offset < partition_frames;) {
        const std::size_t count = std::min<std::size_t>(127U,
                                                        partition_frames - offset);
        partitioned.process(
            std::span<float>(partitioned_signal.data() + offset, count), 1U);
        offset += count;
    }
    for (std::size_t frame = 0U; frame < partition_frames; ++frame) {
        require(std::abs(partitioned_signal[frame] - whole_signal[frame]) < 1.0e-7F,
                "low-band audio high-pass changed with process block partitioning");
    }
}

void test_neutral_multiband_sum_has_unity_magnitude_and_no_fixed_latency() {
    auto parameters = neutral_parameters();
    tabletfx::MultibandCompressor compressor(48000.0F, 1U, parameters);
    std::array<float, 4096U> tone{};
    for (std::size_t frame = 0; frame < tone.size(); ++frame) {
        tone[frame] = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 733.0F *
            static_cast<float>(frame) / 48000.0F);
    }
    auto twelve_db_tone = tone;
    const double input_rms = [] (const auto& samples) {
        double sum = 0.0;
        for (std::size_t frame = 1024U; frame < samples.size(); ++frame) {
            const double value = static_cast<double>(samples[frame]);
            sum += value * value;
        }
        return std::sqrt(sum / static_cast<double>(samples.size() - 1024U));
    }(tone);
    compressor.process(tone, 1U);
    const double output_rms = [] (const auto& samples) {
        double sum = 0.0;
        for (std::size_t frame = 1024U; frame < samples.size(); ++frame) {
            const double value = static_cast<double>(samples[frame]);
            sum += value * value;
        }
        return std::sqrt(sum / static_cast<double>(samples.size() - 1024U));
    }(tone);
    require(std::abs(output_rms - input_rms) < 2.0e-3,
            "neutral band recombination changed steady-state magnitude");

    parameters.crossover_slope =
        tabletfx::MultibandCrossoverSlope::TwelveDbPerOctave;
    tabletfx::MultibandCompressor twelve_db_compressor(
        48000.0F, 1U, parameters);
    twelve_db_compressor.process(twelve_db_tone, 1U);
    const double twelve_db_rms = [] (const auto& samples) {
        double sum = 0.0;
        for (std::size_t frame = 1024U; frame < samples.size(); ++frame) {
            const double value = static_cast<double>(samples[frame]);
            sum += value * value;
        }
        return std::sqrt(sum / static_cast<double>(samples.size() - 1024U));
    }(twelve_db_tone);
    require(std::abs(twelve_db_rms - input_rms) < 2.0e-3,
            "neutral 12 dB/octave recombination changed steady-state magnitude");

    tabletfx::MultibandCompressor impulse_effect(48000.0F, 1U, parameters);
    std::array<float, 8U> impulse{1.0F, 0.0F, 0.0F, 0.0F,
                                  0.0F, 0.0F, 0.0F, 0.0F};
    impulse_effect.process(impulse, 1U);
    require(std::abs(impulse.front()) > 0.5F,
            "the crossover introduced a fixed dry-path delay");
}

void test_phase_aligned_mix_defaults_wet_and_supports_dry_endpoint() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 4096U;
    auto default_parameters = neutral_parameters();
    require(default_parameters.mix == 1.0F,
            "MBC Mix must default to 100% wet");

    auto dry_reference_parameters = neutral_parameters();
    auto processed_parameters = neutral_parameters();
    processed_parameters.bands[0U].level_db = 12.0F;
    processed_parameters.mix = 0.0F;

    tabletfx::MultibandCompressor dry_reference(
        sample_rate, 1U, dry_reference_parameters);
    tabletfx::MultibandCompressor dry_blend(
        sample_rate, 1U, processed_parameters);
    std::array<float, frames> reference{};
    std::array<float, frames> candidate{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float time = static_cast<float>(frame) / sample_rate;
        const float input = 0.2F * std::sin(
                                2.0F * 3.14159265358979323846F * 73.0F * time) +
                            0.15F * std::sin(
                                2.0F * 3.14159265358979323846F * 1173.0F * time) +
                            0.1F * std::sin(
                                2.0F * 3.14159265358979323846F * 7153.0F * time);
        reference[frame] = input;
        candidate[frame] = input;
    }
    dry_reference.process(reference, 1U);
    dry_blend.process(candidate, 1U);
    for (std::size_t frame = 1024U; frame < frames; ++frame) {
        require(std::abs(candidate[frame] - reference[frame]) < 2.0e-5F,
                "0% MBC Mix must select the crossover-phase-aligned dry path");
    }
}

void test_phase_aligned_mix_midpoint_and_live_ramp() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t warm_frames = 2048U;
    constexpr std::size_t ramp_frames = 576U;
    auto base = neutral_parameters();
    base.bands[0U].level_db = 12.0F;

    auto wet_parameters = base;
    wet_parameters.mix = 1.0F;
    auto dry_parameters = base;
    dry_parameters.mix = 0.0F;
    auto midpoint_parameters = base;
    midpoint_parameters.mix = 0.5F;
    tabletfx::MultibandCompressor wet(sample_rate, 1U, wet_parameters);
    tabletfx::MultibandCompressor dry(sample_rate, 1U, dry_parameters);
    tabletfx::MultibandCompressor midpoint(sample_rate, 1U,
                                            midpoint_parameters);

    std::array<float, warm_frames> wet_warm{};
    std::array<float, warm_frames> dry_warm{};
    std::array<float, warm_frames> midpoint_warm{};
    const auto input_sample = [sample_rate](std::size_t frame) {
        const float time = static_cast<float>(frame) / sample_rate;
        return 0.24F * std::sin(2.0F * 3.14159265358979323846F *
                                73.0F * time) +
               0.11F * std::sin(2.0F * 3.14159265358979323846F *
                                1173.0F * time) +
               0.07F * std::sin(2.0F * 3.14159265358979323846F *
                                7153.0F * time);
    };
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        const float input = input_sample(frame);
        wet_warm[frame] = input;
        dry_warm[frame] = input;
        midpoint_warm[frame] = input;
    }
    wet.process(wet_warm, 1U);
    dry.process(dry_warm, 1U);
    midpoint.process(midpoint_warm, 1U);

    for (std::size_t frame = 1024U; frame < warm_frames; ++frame) {
        const float expected = 0.5F * (wet_warm[frame] + dry_warm[frame]);
        require(std::abs(midpoint_warm[frame] - expected) < 3.0e-5F,
                "50% MBC Mix must blend phase-aligned dry and fully processed paths");
    }

    tabletfx::MultibandCompressor transition(sample_rate, 1U, wet_parameters);
    tabletfx::MultibandCompressor partitioned(sample_rate, 1U, wet_parameters);
    tabletfx::MultibandCompressor dry_reference(sample_rate, 1U,
                                                 dry_parameters);
    tabletfx::MultibandCompressor wet_reference(sample_rate, 1U,
                                                 wet_parameters);
    std::array<float, warm_frames> transition_warm{};
    std::array<float, warm_frames> partitioned_warm{};
    std::array<float, warm_frames> dry_reference_warm{};
    std::array<float, warm_frames> wet_reference_warm{};
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        const float input = input_sample(frame);
        transition_warm[frame] = input;
        partitioned_warm[frame] = input;
        dry_reference_warm[frame] = input;
        wet_reference_warm[frame] = input;
    }
    transition.process(transition_warm, 1U);
    partitioned.process(partitioned_warm, 1U);
    dry_reference.process(dry_reference_warm, 1U);
    wet_reference.process(wet_reference_warm, 1U);

    auto transition_parameters = wet_parameters;
    transition_parameters.mix = 0.0F;
    transition.set_parameters(transition_parameters);
    partitioned.set_parameters(transition_parameters);
    std::array<float, ramp_frames> actual{};
    std::array<float, ramp_frames> partitioned_actual{};
    std::array<float, ramp_frames> wet_samples{};
    std::array<float, ramp_frames> dry_samples{};
    for (std::size_t frame = 0U; frame < ramp_frames; ++frame) {
        const float input = input_sample(warm_frames + frame);
        actual[frame] = input;
        partitioned_actual[frame] = input;
        wet_samples[frame] = input;
        dry_samples[frame] = input;
    }
    transition.process(actual, 1U);
    dry_reference.process(dry_samples, 1U);
    wet_reference.process(wet_samples, 1U);
    constexpr std::array<std::size_t, 6U> partitions{1U, 127U, 3U,
                                                     256U, 7U, 182U};
    std::size_t offset = 0U;
    for (const std::size_t count : partitions) {
        partitioned.process(
            std::span<float>(partitioned_actual.data() + offset, count), 1U);
        offset += count;
    }
    require(offset == ramp_frames,
            "mix-ramp partition fixture must cover the full 12 ms ramp");

    for (std::size_t frame = 0U; frame < ramp_frames; ++frame) {
        const float dry_weight =
            static_cast<float>(frame + 1U) / static_cast<float>(ramp_frames);
        const float expected = wet_samples[frame] * (1.0F - dry_weight) +
                               dry_samples[frame] * dry_weight;
        require(std::abs(actual[frame] - expected) < 3.0e-5F,
                "MBC Mix must linearly ramp over 12 ms without a step");
        require(std::abs(actual[frame] - partitioned_actual[frame]) < 1.0e-7F,
                "MBC Mix ramp must not depend on process block partitioning");
    }
}

void test_per_band_harmonic_modes_are_opt_in_distinct_and_gapless() {
    constexpr float sample_rate = 48000.0F;
    constexpr float frequency_hz = 400.0F;
    constexpr std::size_t frames = 48000U;
    constexpr std::size_t transition_frames = 384U;
    auto clean_parameters = neutral_parameters();
    require(clean_parameters.bands[1U].harmonic_mode ==
                tabletfx::MultibandHarmonicMode::Clean,
            "MBC harmonic modes must default to Clean in every band");

    auto explicit_clean_parameters = clean_parameters;
    explicit_clean_parameters.bands[1U].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Clean;
    tabletfx::MultibandCompressor default_clean(sample_rate, 1U,
                                                 clean_parameters);
    tabletfx::MultibandCompressor explicit_clean(sample_rate, 1U,
                                                  explicit_clean_parameters);
    std::vector<float> clean(frames);
    std::vector<float> explicit_clean_audio(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        clean[frame] = sample;
        explicit_clean_audio[frame] = sample;
    }
    default_clean.process(clean, 1U);
    explicit_clean.process(explicit_clean_audio, 1U);
    require(clean == explicit_clean_audio,
            "explicit Clean must preserve the default sample path exactly");

    auto even_parameters = clean_parameters;
    even_parameters.bands[1U].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist2;
    auto odd_parameters = clean_parameters;
    odd_parameters.bands[1U].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist3;
    tabletfx::MultibandCompressor even_effect(sample_rate, 1U,
                                               even_parameters);
    tabletfx::MultibandCompressor odd_effect(sample_rate, 1U,
                                              odd_parameters);
    std::vector<float> even(frames);
    std::vector<float> odd(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        even[frame] = sample;
        odd[frame] = sample;
    }
    even_effect.process(even, 1U);
    odd_effect.process(odd, 1U);
    require(component_rms(even, 1U, 0U, frequency_hz * 2.0F,
                          sample_rate) > 0.002,
            "Dist2 must add measurable second-harmonic energy to its selected band");
    require(component_rms(odd, 1U, 0U, frequency_hz * 3.0F,
                          sample_rate) > 0.002,
            "Dist3 must add measurable third-harmonic energy to its selected band");

    auto invalid_parameters = clean_parameters;
    invalid_parameters.bands[1U].harmonic_mode =
        static_cast<tabletfx::MultibandHarmonicMode>(255U);
    tabletfx::MultibandCompressor invalid_effect(sample_rate, 1U,
                                                  invalid_parameters);
    require(invalid_effect.parameters().bands[1U].harmonic_mode ==
                tabletfx::MultibandHarmonicMode::Clean,
            "an unsupported MBC harmonic mode must normalize to Clean");

    tabletfx::MultibandCompressor transition(sample_rate, 1U,
                                              clean_parameters);
    tabletfx::MultibandCompressor partitioned(sample_rate, 1U,
                                               clean_parameters);
    constexpr std::size_t warm_frames = 2048U;
    std::array<float, warm_frames> warm{};
    std::array<float, warm_frames> partitioned_warm{};
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        warm[frame] = sample;
        partitioned_warm[frame] = sample;
    }
    transition.process(warm, 1U);
    partitioned.process(partitioned_warm, 1U);
    auto transition_parameters = clean_parameters;
    transition_parameters.bands[1U].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist2;
    transition.set_parameters(transition_parameters);
    partitioned.set_parameters(transition_parameters);
    std::array<float, transition_frames> actual{};
    std::array<float, transition_frames> actual_partitioned{};
    for (std::size_t frame = 0U; frame < transition_frames; ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(warm_frames + frame) / sample_rate);
        actual[frame] = sample;
        actual_partitioned[frame] = sample;
    }
    transition.process(actual, 1U);
    constexpr std::array<std::size_t, 6U> partitions{1U, 127U, 3U,
                                                     64U, 188U, 1U};
    std::size_t offset = 0U;
    for (const std::size_t count : partitions) {
        partitioned.process(
            std::span<float>(actual_partitioned.data() + offset, count), 1U);
        offset += count;
    }
    require(offset == transition_frames,
            "MBC harmonic-mode partition fixture must cover the full transition");
    float maximum_step = 0.0F;
    bool audible = false;
    for (std::size_t frame = 0U; frame < transition_frames; ++frame) {
        require(std::isfinite(actual[frame]),
                "MBC harmonic-mode transition produced a non-finite sample");
        audible = audible || std::abs(actual[frame]) > 0.01F;
        if (frame > 0U) {
            maximum_step = std::max(maximum_step,
                                    std::abs(actual[frame] - actual[frame - 1U]));
        }
        require(std::abs(actual[frame] - actual_partitioned[frame]) < 1.0e-7F,
                "MBC harmonic-mode ramp must not depend on process block partitioning");
    }
    require(audible && maximum_step < 0.1F,
            "live MBC harmonic-mode switching must remain audible and gapless");

    std::array<float, transition_frames> returned_to_clean{};
    for (std::size_t frame = 0U; frame < transition_frames; ++frame) {
        returned_to_clean[frame] = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(warm_frames + transition_frames + frame) /
            sample_rate);
    }
    const float before_return = actual.back();
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    transition.set_parameters(clean_parameters);
    transition.process(returned_to_clean, 1U);
    if (allocation_count.load(std::memory_order_relaxed) != allocations_before) {
        throw std::runtime_error(
            "live MBC harmonic-mode changes and processing must not allocate");
    }
    float return_maximum_step = std::abs(
        returned_to_clean.front() - before_return);
    for (std::size_t frame = 1U; frame < transition_frames; ++frame) {
        require(std::isfinite(returned_to_clean[frame]),
                "MBC harmonic-mode return transition produced a non-finite sample");
        return_maximum_step = std::max(
            return_maximum_step,
            std::abs(returned_to_clean[frame] - returned_to_clean[frame - 1U]));
    }
    require(return_maximum_step < 0.1F,
            "Dist2-to-Clean retarget must remain gapless");
}

void test_harmonic_modes_restart_clean_after_reconfigure_and_bypass() {
    constexpr float sample_rate = 48000.0F;
    constexpr float frequency_hz = 400.0F;
    constexpr float amplitude = 0.8F;
    constexpr std::size_t warm_frames = 4096U;
    constexpr std::size_t bypass_frames = 500U;
    constexpr std::size_t active_frames = 384U;
    auto dist2_parameters = neutral_parameters();
    dist2_parameters.bands[1U].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist2;

    tabletfx::MultibandCompressor reconfigured(
        sample_rate, 1U, dist2_parameters);
    tabletfx::MultibandCompressor steady(
        sample_rate, 1U, dist2_parameters);
    std::array<float, warm_frames> reconfigured_warm{};
    std::array<float, warm_frames> steady_warm{};
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        const float sample = amplitude * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        reconfigured_warm[frame] = sample;
        steady_warm[frame] = sample;
    }
    reconfigured.process(reconfigured_warm, 1U);
    steady.process(steady_warm, 1U);
    reconfigured.configure(sample_rate, dist2_parameters);
    std::array<float, active_frames> reconfigured_output{};
    std::array<float, active_frames> steady_output{};
    for (std::size_t frame = 0U; frame < active_frames; ++frame) {
        const float sample = amplitude * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(warm_frames + frame) / sample_rate);
        reconfigured_output[frame] = sample;
        steady_output[frame] = sample;
    }
    steady.process(steady_output, 1U);
    reconfigured.process(reconfigured_output, 1U);
    require(std::abs(reconfigured_output.front()) > 0.2F,
            "reconfiguring the same Dist2 mode must restart through Clean, not a cold zero-state shaper");
    for (std::size_t frame = 0U; frame < active_frames; ++frame) {
        require(std::isfinite(reconfigured_output[frame]),
                "same-mode reconfiguration produced a non-finite output");
    }

    tabletfx::MultibandCompressor bypass_return(
        sample_rate, 1U, dist2_parameters);
    tabletfx::MultibandCompressor clean_bypass_return(
        sample_rate, 1U, neutral_parameters());
    std::array<float, warm_frames> bypass_warm{};
    std::array<float, warm_frames> clean_bypass_warm{};
    for (std::size_t frame = 0U; frame < warm_frames; ++frame) {
        bypass_warm[frame] = amplitude * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / sample_rate);
        clean_bypass_warm[frame] = bypass_warm[frame];
    }
    bypass_return.process(bypass_warm, 1U);
    clean_bypass_return.process(clean_bypass_warm, 1U);
    std::array<float, bypass_frames> bypassed{};
    std::array<float, bypass_frames> clean_bypassed{};
    for (std::size_t frame = 0U; frame < bypass_frames; ++frame) {
        bypassed[frame] = amplitude * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(warm_frames + frame) / sample_rate);
        clean_bypassed[frame] = bypassed[frame];
    }
    bypass_return.process_bypassed(bypassed, 1U);
    clean_bypass_return.process_bypassed(clean_bypassed, 1U);
    std::array<float, active_frames> resumed{};
    std::array<float, active_frames> clean_resumed{};
    for (std::size_t frame = 0U; frame < active_frames; ++frame) {
        resumed[frame] = amplitude * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(warm_frames + bypass_frames + frame) /
            sample_rate);
        clean_resumed[frame] = resumed[frame];
    }
    bypass_return.process(resumed, 1U);
    clean_bypass_return.process(clean_resumed, 1U);
    require(std::abs(resumed.front() - clean_resumed.front()) < 1.0e-6F,
            "MBC Dist2 bypass return must resume from the warmed Clean path");
    for (std::size_t frame = 0U; frame < active_frames; ++frame) {
        require(std::isfinite(resumed[frame]),
                "MBC Dist2 bypass return produced a non-finite sample");
    }
}

void test_independent_band_gain_and_mute() {
    const auto neutral = neutral_parameters();
    const std::array<float, 3U> frequencies{80.0F, 1000.0F, 7000.0F};
    for (std::size_t band = 0; band < frequencies.size(); ++band) {
        const float baseline = tone_rms(neutral, frequencies[band]);
        const float boosted = tone_rms(neutral, frequencies[band],
                                       static_cast<std::uint16_t>(band));
        require(boosted > baseline * 1.45F,
                "the selected band level did not affect its frequency range");
        require(boosted < baseline * 2.2F,
                "the selected band level affected more than its own frequency range");
    }

    for (std::size_t band = 0; band < frequencies.size(); ++band) {
        const float audible = tone_rms(neutral, frequencies[band]);
        const float muted = tone_rms(neutral, frequencies[band],
                                     static_cast<std::uint16_t>(band), true);
        require(muted < audible * 0.25F,
                "muting one band did not isolate its corresponding frequency range");
    }
}

void test_crossover_frequency_and_slope_change_band_distribution() {
    auto low_crossover = neutral_parameters();
    low_crossover.low_mid_crossover_hz = 100.0F;
    low_crossover.bands[0].level_db = 12.0F;
    auto high_crossover = low_crossover;
    high_crossover.low_mid_crossover_hz = 500.0F;
    const float low_split_rms = tone_rms(low_crossover, 250.0F);
    const float high_split_rms = tone_rms(high_crossover, 250.0F);
    require(high_split_rms > low_split_rms * 1.25F,
            "changing the Low/Mid crossover did not move energy between bands");

    auto mute_low = neutral_parameters();
    mute_low.low_mid_crossover_hz = 500.0F;
    mute_low.bands[0].muted = true;
    const float twelve_db = tone_rms(
        mute_low, 100.0F, 3U, false,
        tabletfx::MultibandCrossoverSlope::TwelveDbPerOctave);
    const float twenty_four_db = tone_rms(
        mute_low, 100.0F, 3U, false,
        tabletfx::MultibandCrossoverSlope::TwentyFourDbPerOctave);
    require(twenty_four_db < twelve_db * 0.45F,
            "the 24 dB/octave crossover did not reject low-band energy more steeply");
}

void test_stereo_link_applies_the_same_gain_to_both_channels() {
    auto parameters = neutral_parameters();
    for (auto& band : parameters.bands) {
        band.threshold_db = -30.0F;
        band.ratio = 6.0F;
        band.attack_ms = 0.1F;
        band.release_ms = 50.0F;
        band.detector = tabletfx::MultibandDetector::Peak;
    }
    tabletfx::MultibandCompressor compressor(48000.0F, 2U, parameters);
    std::array<float, 24000U * 2U> audio{};
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        audio[frame * 2U] = 0.1F;
        audio[frame * 2U + 1U] = 0.5F;
    }
    compressor.process(audio, 2U);
    const float left = audio[audio.size() - 2U];
    const float right = audio.back();
    require(std::abs(right) > 1.0e-4F,
            "the stereo-linked test did not produce measurable output");
    require(std::abs(left / right - 0.2F) < 2.0e-3F,
            "linked stereo compression changed the input channel balance");
}

void test_auto_attack_release_shortens_on_transients_but_manual_is_unchanged() {
    auto parameters = neutral_parameters();
    parameters.auto_attack_release = true;
    parameters.bands[0].attack_ms = 20.0F;
    parameters.bands[0].release_ms = 400.0F;
    tabletfx::MultibandCompressor automatic(48000.0F, 1U, parameters);
    std::array<float, 512U> attack{};
    attack.fill(0.8F);
    automatic.process(attack, 1U);
    require(automatic.effective_attack_ms(0U) < 19.0F,
            "auto attack did not shorten its time on a fast level change");

    std::array<float, 128U> release{};
    automatic.process(release, 1U);
    require(automatic.effective_release_ms(0U) < 380.0F,
            "auto release did not shorten its time after a fast level drop");

    parameters.auto_attack_release = false;
    tabletfx::MultibandCompressor manual(48000.0F, 1U, parameters);
    manual.process(attack, 1U);
    require(manual.effective_attack_ms(0U) == 20.0F &&
                manual.effective_release_ms(0U) == 400.0F,
            "manual mode changed its configured attack or release times");
}

void test_crossover_ranges_and_invalid_parameters_are_bounded() {
    auto parameters = neutral_parameters();
    parameters.low_mid_crossover_hz = 9000.0F;
    parameters.mid_high_crossover_hz = 20.0F;
    parameters.cross_band_link = 1.5F;
    parameters.crossover_slope =
        static_cast<tabletfx::MultibandCrossoverSlope>(255U);
    parameters.bands[0].threshold_db = -100.0F;
    parameters.bands[0].ratio = 100.0F;
    parameters.bands[0].attack_ms = 0.0F;
    parameters.bands[0].release_ms = 1.0F;
    parameters.bands[0].level_db = 100.0F;
    parameters.bands[0].knee_db = 50.0F;
    parameters.bands[0].detector =
        static_cast<tabletfx::MultibandDetector>(255U);
    tabletfx::MultibandCompressor compressor(48000.0F, 1U, parameters);
    const auto bounded = compressor.parameters();
    require(bounded.low_mid_crossover_hz >= 50.0F &&
                bounded.low_mid_crossover_hz <= 5000.0F &&
                bounded.mid_high_crossover_hz >= 100.0F &&
                bounded.mid_high_crossover_hz <= 10000.0F &&
                bounded.mid_high_crossover_hz -
                        bounded.low_mid_crossover_hz >= 9.99F,
            "crossover frequencies were not bounded and ordered");
    require(bounded.crossover_slope ==
                tabletfx::MultibandCrossoverSlope::TwentyFourDbPerOctave,
            "invalid crossover slope did not use its project default");
    require(bounded.cross_band_link == 1.0F,
            "cross-band link exceeded its project 0..1 range");
    parameters.cross_band_link = -0.5F;
    tabletfx::MultibandCompressor negative_link(48000.0F, 1U, parameters);
    require(negative_link.parameters().cross_band_link == 0.0F,
            "negative cross-band link did not clamp to the neutral default");
    require(bounded.bands[0].threshold_db == -60.0F &&
                bounded.bands[0].ratio == 20.0F &&
                bounded.bands[0].attack_ms == 0.1F &&
                bounded.bands[0].release_ms == 5.0F &&
                bounded.bands[0].level_db == 24.0F &&
                bounded.bands[0].knee_db == 18.0F &&
                bounded.bands[0].detector == tabletfx::MultibandDetector::Rms,
            "out-of-range band controls were not clamped to project bounds");
}

void test_reset_block_invariance_finite_and_bounded_output() {
    {
        auto defaults = neutral_parameters();
        tabletfx::MultibandCompressor transparent(48000.0F, 2U, defaults);
        const auto default_values = transparent.parameters();
        require(default_values.output_level_db == 0.0F &&
                    default_values.balance_percent == 0.0F &&
                    default_values.cross_band_link == 0.0F &&
                    default_values.bypass_mode ==
                        tabletfx::MultibandBypassMode::Thru,
                "block-level controls must default to transparent output");

        auto bounded_parameters = defaults;
        bounded_parameters.output_level_db = 99.0F;
        bounded_parameters.balance_percent = -200.0F;
        bounded_parameters.bypass_mode =
            static_cast<tabletfx::MultibandBypassMode>(255U);
        transparent.set_parameters(bounded_parameters);
        const auto bounded = transparent.parameters();
        require(bounded.output_level_db == 12.0F &&
                    bounded.balance_percent == -100.0F &&
                    bounded.bypass_mode ==
                        tabletfx::MultibandBypassMode::Thru,
                "block-level controls did not clamp to project bounds/default");

        constexpr float expected_level_gain = 1.9952623F;
        std::array<float, 512U> input{};
        for (std::size_t frame = 0; frame < input.size() / 2U; ++frame) {
            const float sample = 0.2F * std::sin(
                static_cast<float>(frame) * 0.13F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        auto unity_output = input;
        auto level_output = input;
        auto center = defaults;
        center.output_level_db = 0.0F;
        tabletfx::MultibandCompressor unity(48000.0F, 2U, center);
        auto plus_six = center;
        plus_six.output_level_db = 6.0F;
        tabletfx::MultibandCompressor level(48000.0F, 2U, plus_six);
        unity.process(unity_output, 2U);
        level.process(level_output, 2U);
        for (std::size_t index = 0; index < input.size(); ++index) {
            require(std::abs(level_output[index] -
                             unity_output[index] * expected_level_gain) < 1.0e-5F,
                    "block output level did not apply its project dB gain");
        }

        auto right_balance = center;
        right_balance.balance_percent = 100.0F;
        tabletfx::MultibandCompressor right(48000.0F, 2U, right_balance);
        auto panned = input;
        right.process(panned, 2U);
        for (std::size_t frame = 0; frame < input.size() / 2U; ++frame) {
            require(panned[frame * 2U] == 0.0F &&
                        std::abs(panned[frame * 2U + 1U] -
                                 unity_output[frame * 2U + 1U]) < 1.0e-6F,
                    "positive project balance did not pan fully right");
        }

        auto left_balance = center;
        left_balance.balance_percent = -100.0F;
        tabletfx::MultibandCompressor left(48000.0F, 2U, left_balance);
        auto panned_left = input;
        left.process(panned_left, 2U);
        for (std::size_t frame = 0; frame < input.size() / 2U; ++frame) {
            require(std::abs(panned_left[frame * 2U] -
                             unity_output[frame * 2U]) < 1.0e-6F &&
                        panned_left[frame * 2U + 1U] == 0.0F,
                    "negative project balance did not pan fully left");
        }

        auto bypass_audio = input;
        unity.process_bypassed(bypass_audio, 2U);
        require(bypass_audio == input,
                "default Thru bypass mode changed the signal");
        auto mute_parameters = center;
        mute_parameters.bypass_mode = tabletfx::MultibandBypassMode::Mute;
        tabletfx::MultibandCompressor muted(48000.0F, 2U, mute_parameters);
        muted.process_bypassed(bypass_audio, 2U);
        require(std::all_of(bypass_audio.begin(), bypass_audio.end(),
                            [](float sample) { return sample == 0.0F; }),
                "Mute bypass mode did not silence the block");
    }

    auto parameters = neutral_parameters();
    parameters.auto_attack_release = true;
    for (auto& band : parameters.bands) {
        band.threshold_db = -35.0F;
        band.ratio = 4.0F;
        band.level_db = 3.0F;
    }
    tabletfx::MultibandCompressor whole(48000.0F, 2U, parameters);
    tabletfx::MultibandCompressor chunked(48000.0F, 2U, parameters);
    std::array<float, 4096U> whole_audio{};
    for (std::size_t index = 0; index < whole_audio.size(); ++index) {
        whole_audio[index] = 0.6F * std::sin(
            static_cast<float>(index) * 0.017F) +
            0.25F * std::sin(static_cast<float>(index) * 0.19F);
    }
    auto chunked_audio = whole_audio;
    whole.process(whole_audio, 2U);
    for (std::size_t offset = 0; offset < chunked_audio.size();) {
        const std::size_t samples = std::min<std::size_t>(
            94U, chunked_audio.size() - offset);
        chunked.process(std::span<float>(chunked_audio.data() + offset, samples),
                        2U);
        offset += samples;
    }
    for (std::size_t index = 0; index < whole_audio.size(); ++index) {
        require(std::abs(whole_audio[index] - chunked_audio[index]) < 1.0e-6F,
                "output changed when the same audio used different block sizes");
        require(std::isfinite(whole_audio[index]),
                "a non-finite sample escaped the compressor");
    }

    whole.reset();
    tabletfx::MultibandCompressor fresh(48000.0F, 2U, parameters);
    std::array<float, 256U> reset_audio{};
    reset_audio.fill(0.4F);
    auto fresh_audio = reset_audio;
    whole.process(reset_audio, 2U);
    fresh.process(fresh_audio, 2U);
    for (std::size_t index = 0; index < reset_audio.size(); ++index) {
        require(std::abs(reset_audio[index] - fresh_audio[index]) < 1.0e-7F,
                "reset did not clear crossover, detector, and auto state");
    }

    auto extreme = neutral_parameters();
    for (auto& band : extreme.bands) {
        band.level_db = 24.0F;
    }
    tabletfx::MultibandCompressor bounded(48000.0F, 1U, extreme);
    std::array<float, 128U> loud{};
    loud.fill(1.0F);
    bounded.process(loud, 1U);
    bool reached_safety_ceiling = false;
    for (float sample : loud) {
        require(std::isfinite(sample) && std::abs(sample) <= 4.0F,
                "output exceeded the documented project safety ceiling");
        reached_safety_ceiling = reached_safety_ceiling ||
                                 std::abs(sample) >= 3.99F;
    }
    require(reached_safety_ceiling,
            "extreme band gain did not exercise the output safety ceiling");

    std::array<float, 4U> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        0.25F,
    };
    bounded.process(invalid, 1U);
    for (float sample : invalid) {
        require(std::isfinite(sample),
                "non-finite audio escaped the multiband compressor");
    }
}

void test_peak_maximizer_reaches_full_scale_without_sample_clipping() {
    auto parameters = neutral_parameters();
    require(!parameters.peak_maximize,
            "peak maximizer must be off by default");
    parameters.peak_maximize = true;

    tabletfx::MultibandCompressor maximizer(48000.0F, 2U, parameters);
    constexpr std::size_t frames = 48000U;
    std::array<float, frames * 2U> quiet_guitar{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = 0.1F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        quiet_guitar[frame * 2U] = sample * 0.5F;
        quiet_guitar[frame * 2U + 1U] = sample;
    }
    maximizer.process(quiet_guitar, 2U);

    float quiet_peak = 0.0F;
    for (std::size_t frame = frames / 2U; frame < frames; ++frame) {
        const float left = quiet_guitar[frame * 2U];
        const float right = quiet_guitar[frame * 2U + 1U];
        require(std::isfinite(left) && std::isfinite(right),
                "peak maximizer emitted non-finite guitar audio");
        quiet_peak = std::max(quiet_peak, std::abs(right));
        require(std::abs(left - 0.5F * right) < 1.5e-3F,
                "peak maximizer must link stereo gain to preserve image");
    }
    require(quiet_peak > 0.95F && quiet_peak <= 1.0F,
            "peak maximizer did not approach unity without exceeding full scale");

    auto hot_parameters = neutral_parameters();
    hot_parameters.peak_maximize = true;
    tabletfx::MultibandCompressor hot(48000.0F, 2U, hot_parameters);
    std::array<float, 2048U> hot_signal{};
    hot_signal.fill(2.0F);
    hot.process(hot_signal, 2U);
    for (float sample : hot_signal) {
        require(std::isfinite(sample) && std::abs(sample) <= 1.0F,
                "peak maximizer allowed a hot sample to clip");
    }
}

void test_bypassed_crossover_state_is_warm_for_effect_enable() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames = 4096U;
    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t enable_frame = 2048U;
    const auto verify_bypass_case = [&](bool high_pass, bool mute) {
        auto active_parameters = neutral_parameters();
        active_parameters.low_band_audio_high_pass = high_pass;
        auto bypass_parameters = active_parameters;
        if (mute) {
            bypass_parameters.bypass_mode =
                tabletfx::MultibandBypassMode::Mute;
        }
        tabletfx::MultibandCompressor continuous(
            sample_rate, channels, active_parameters);
        tabletfx::MultibandCompressor switched(
            sample_rate, channels, bypass_parameters);
        std::array<float, block_frames * channels> expected{};
        std::array<float, block_frames * channels> actual{};
        float maximum_error = 0.0F;
        std::size_t maximum_error_index = 0U;

        for (std::size_t start = 0U; start < frames; start += block_frames) {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const float time =
                    static_cast<float>(start + frame) / sample_rate;
                const float guitar =
                    0.24F * std::sin(
                        2.0F * 3.14159265358979323846F * 73.0F * time) +
                    0.17F * std::sin(
                        2.0F * 3.14159265358979323846F * 733.0F * time) +
                    0.09F * std::sin(
                        2.0F * 3.14159265358979323846F * 4361.0F * time);
                expected[frame * channels] = guitar;
                expected[frame * channels + 1U] = guitar * 0.83F;
            }
            actual = expected;
            continuous.process(expected, channels);
            if (start < enable_frame) {
                const auto dry = actual;
                switched.process_bypassed(actual, channels);
                if (mute) {
                    require(std::all_of(
                                actual.begin(), actual.end(),
                                [](float sample) { return sample == 0.0F; }),
                            "Mute bypass changed its silent output");
                } else {
                    require(actual == dry,
                            "Thru bypass changed the dry samples");
                }
            } else {
                if (start == enable_frame && mute) {
                    switched.set_parameters(active_parameters);
                }
                switched.process(actual, channels);
                if (start == enable_frame) {
                    for (std::size_t index = 0U; index < actual.size(); ++index) {
                        maximum_error = std::max(
                            maximum_error, std::abs(actual[index] - expected[index]));
                        if (std::abs(actual[index] - expected[index]) >=
                            maximum_error) {
                            maximum_error_index = index;
                        }
                    }
                }
            }
        }
        require(maximum_error < 1.0e-6F,
                std::string("MBC bypass warm-state mismatch (low-band HPF=") +
                    (high_pass ? "on" : "off") + ", mute=" +
                    (mute ? "on" : "off") + "); first active block differed from continuous processing by " +
                    std::to_string(maximum_error) + " at sample " +
                    std::to_string(maximum_error_index) + " (" +
                    std::to_string(actual[maximum_error_index]) + " vs " +
                    std::to_string(expected[maximum_error_index]) + ")");
    };

    verify_bypass_case(false, false);
    verify_bypass_case(true, true);
}

void test_peak_maximizer_enable_and_disable_are_gapless() {
    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t channels = 2U;
    constexpr std::size_t enabled_blocks = 375U;
    tabletfx::MultibandCompressorParameters parameters = neutral_parameters();
    tabletfx::MultibandCompressor compressor(48000.0F, channels, parameters);
    std::array<float, block_frames * channels> input{};
    std::array<float, block_frames * channels> output{};
    float previous_left = 0.0F;
    float previous_right = 0.0F;
    float largest_step = 0.0F;
    bool no_silent_block = true;
    bool finite_output = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);

    const auto process_block = [&](std::size_t absolute_start_frame,
                                   bool check_audible) {
        double energy = 0.0;
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            const float sample = 0.1F * std::sin(
                2.0F * 3.14159265358979323846F * 440.0F *
                static_cast<float>(absolute_start_frame + frame) / 48000.0F);
            input[frame * channels] = sample;
            input[frame * channels + 1U] = sample;
        }
        std::copy(input.begin(), input.end(), output.begin());
        compressor.process(output, channels);
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            const float left = output[frame * channels];
            const float right = output[frame * channels + 1U];
            finite_output = finite_output && std::isfinite(left) &&
                            std::isfinite(right);
            energy += static_cast<double>(left) * left +
                      static_cast<double>(right) * right;
            largest_step = std::max(largest_step,
                std::max(std::abs(left - previous_left),
                         std::abs(right - previous_right)));
            previous_left = left;
            previous_right = right;
        }
        if (check_audible) {
            const double rms = std::sqrt(energy /
                static_cast<double>(block_frames * channels));
            no_silent_block = no_silent_block && rms > 1.0e-4;
        }
    };

    process_block(0U, true);
    parameters.peak_maximize = true;
    compressor.set_parameters(parameters);
    for (std::size_t block = 0U; block < enabled_blocks; ++block) {
        process_block((block + 1U) * block_frames, true);
    }
    parameters.peak_maximize = false;
    compressor.set_parameters(parameters);
    for (std::size_t block = 0U; block < 4U; ++block) {
        process_block((enabled_blocks + block + 1U) * block_frames, true);
    }

    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(no_silent_block,
            "enabling or disabling peak maximization created a silent block");
    require(finite_output,
            "peak maximizer toggle emitted non-finite audio");
    require(largest_step < 0.08F,
            "peak maximizer enable/disable transition introduced an excessive sample step");
    require(allocations_after == allocations_before,
            "peak maximizer enable/disable transition allocated memory");
}

void test_process_does_not_allocate() {
    auto parameters = neutral_parameters();
    parameters.auto_attack_release = true;
    parameters.peak_maximize = true;
    tabletfx::MultibandCompressor compressor(44100.0F, 2U, parameters);
    require(compressor.memory_bytes() == sizeof(compressor),
            "effect state should remain fixed in the processor object");
    std::array<float, 1U> mono_frame{0.2F};
    std::array<float, 18U> stereo_irregular{};
    std::array<float, 512U> stereo_block{};
    stereo_irregular.fill(0.1F);
    stereo_block.fill(0.3F);
    compressor.process(mono_frame, 1U);
    compressor.process(stereo_irregular, 2U);
    compressor.process(stereo_block, 2U);

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        compressor.process(stereo_irregular, 2U);
        compressor.process(stereo_block, 2U);
    }
    parameters.mix = 0.25F;
    compressor.set_parameters(parameters);
    for (int iteration = 0; iteration < 100; ++iteration) {
        compressor.process(stereo_irregular, 2U);
        compressor.process(stereo_block, 2U);
    }
    parameters.mix = 0.0F;
    compressor.set_parameters(parameters);
    for (int iteration = 0; iteration < 100; ++iteration) {
        compressor.process(stereo_irregular, 2U);
        compressor.process(stereo_block, 2U);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "process() allocated memory on the audio path");
}

void test_project_profile_bank_is_complete_bounded_and_preserves_defaults() {
    using namespace tabletfx;
    const auto& profiles = multiband_compressor_profiles::profiles();
    require(profiles.size() == 8U,
            "project multiband compressor profile bank must have eight entries");
    require(!multiband_compressor_profiles::profile_at(profiles.size()).has_value(),
            "profile lookup must reject an out-of-range index");

    const auto same_band = [](const MultibandBandParameters& left,
                              const MultibandBandParameters& right) {
        return left.threshold_db == right.threshold_db &&
            left.ratio == right.ratio && left.attack_ms == right.attack_ms &&
            left.release_ms == right.release_ms && left.level_db == right.level_db &&
            left.knee_db == right.knee_db && left.detector == right.detector &&
            left.harmonic_mode == right.harmonic_mode && left.muted == right.muted;
    };
    const auto same_parameters = [&same_band](
        const MultibandCompressorParameters& left,
        const MultibandCompressorParameters& right) {
        if (left.low_mid_crossover_hz != right.low_mid_crossover_hz ||
            left.mid_high_crossover_hz != right.mid_high_crossover_hz ||
            left.mix != right.mix || left.cross_band_link != right.cross_band_link ||
            left.low_band_audio_high_pass != right.low_band_audio_high_pass ||
            left.crossover_slope != right.crossover_slope ||
            left.auto_attack_release != right.auto_attack_release ||
            left.peak_maximize != right.peak_maximize ||
            left.output_level_db != right.output_level_db ||
            left.balance_percent != right.balance_percent ||
            left.bypass_mode != right.bypass_mode) {
            return false;
        }
        for (std::size_t band = 0U; band < left.bands.size(); ++band) {
            if (!same_band(left.bands[band], right.bands[band])) {
                return false;
            }
        }
        return true;
    };

    const MultibandCompressor untouched_default;
    const auto default_parameters = untouched_default.parameters();
    require(same_parameters(profiles[0U].parameters, default_parameters),
            "the first profile must exactly match the constructor's neutral default");
    for (std::size_t index = 0U; index < profiles.size(); ++index) {
        const auto selected = multiband_compressor_profiles::profile_at(index);
        require(selected.has_value(), "every profile index must resolve");
        const auto& profile = *selected;
        require(!profile.id.empty() && !profile.name.empty(),
                "profile ids and names must be nonempty");
        for (std::size_t previous = 0U; previous < index; ++previous) {
            require(profiles[previous].id != profile.id,
                    "profile ids must be unique");
            require(profiles[previous].name != profile.name,
                    "profile names must be unique");
        }

        const auto& parameters = profile.parameters;
        const auto browser_values =
            multiband_compressor_profiles::browser_parameter_values(parameters);
        require(multiband_compressor_profiles::kBrowserParameterValueCount ==
                    browser_values.size(),
                "profile browser ABI must retain the 38-control MBC shape");
        require(browser_values[0] == parameters.low_mid_crossover_hz &&
                    browser_values[1] == parameters.mid_high_crossover_hz &&
                    browser_values[2] ==
                        (parameters.crossover_slope ==
                                 MultibandCrossoverSlope::TwelveDbPerOctave
                             ? 0.0F : 1.0F) &&
                    browser_values[3] ==
                        (parameters.auto_attack_release ? 1.0F : 0.0F),
                "profile browser ABI must begin with crossover/slope/auto values");
        for (std::size_t band_index = 0U;
             band_index < parameters.bands.size(); ++band_index) {
            const auto& band = parameters.bands[band_index];
            const std::size_t offset = 4U + band_index * 8U;
            require(browser_values[offset + 0U] == band.threshold_db &&
                        browser_values[offset + 1U] == band.ratio &&
                        browser_values[offset + 2U] == band.knee_db &&
                        browser_values[offset + 3U] == band.attack_ms &&
                        browser_values[offset + 4U] == band.release_ms &&
                        browser_values[offset + 5U] == band.level_db &&
                        browser_values[offset + 6U] ==
                            (band.detector == MultibandDetector::Peak
                                 ? 0.0F : 1.0F) &&
                        browser_values[offset + 7U] ==
                            (band.muted ? 1.0F : 0.0F) &&
                        browser_values[35U + band_index] ==
                            static_cast<float>(band.harmonic_mode),
                    "profile browser ABI must preserve band controls and enums");
        }
        require(browser_values[28] == parameters.output_level_db &&
                    browser_values[29] == parameters.balance_percent &&
                    browser_values[30] ==
                        (parameters.bypass_mode == MultibandBypassMode::Mute
                             ? 1.0F : 0.0F) &&
                    browser_values[31] == parameters.cross_band_link &&
                    browser_values[32] ==
                        (parameters.low_band_audio_high_pass ? 1.0F : 0.0F) &&
                    browser_values[33] ==
                        (parameters.peak_maximize ? 1.0F : 0.0F) &&
                    browser_values[34] == parameters.mix,
                "profile browser ABI must preserve block controls and enums");
        require(parameters.low_mid_crossover_hz >= 50.0F &&
                    parameters.low_mid_crossover_hz <= 5000.0F &&
                    parameters.mid_high_crossover_hz >= 100.0F &&
                    parameters.mid_high_crossover_hz <= 10000.0F &&
                    parameters.mid_high_crossover_hz -
                            parameters.low_mid_crossover_hz >= 10.0F,
                "profile crossovers must stay within separated project bounds");
        require(parameters.mix >= 0.0F && parameters.mix <= 1.0F &&
                    parameters.cross_band_link >= 0.0F &&
                    parameters.cross_band_link <= 1.0F &&
                    parameters.output_level_db >= -24.0F &&
                    parameters.output_level_db <= 12.0F &&
                    parameters.balance_percent >= -100.0F &&
                    parameters.balance_percent <= 100.0F,
                "profile block parameters must stay within project bounds");
        require(!parameters.low_band_audio_high_pass &&
                    !parameters.auto_attack_release && !parameters.peak_maximize,
                "profiles must leave optional processing modes off");
        for (const auto& band : parameters.bands) {
            require(band.threshold_db >= -60.0F && band.threshold_db <= 0.0F &&
                        band.ratio >= 1.0F && band.ratio <= 20.0F &&
                        band.attack_ms >= 0.1F && band.attack_ms <= 200.0F &&
                        band.release_ms >= 5.0F && band.release_ms <= 2000.0F &&
                        band.level_db >= -24.0F && band.level_db <= 24.0F &&
                        band.knee_db >= 0.0F && band.knee_db <= 18.0F,
                    "profile band parameters must stay within project bounds");
            require(!band.muted &&
                        band.harmonic_mode == MultibandHarmonicMode::Clean,
                    "profiles must leave mute and harmonic modes off");
        }

        MultibandCompressor configured(48000.0F, 2U, parameters);
        require(same_parameters(configured.parameters(), parameters),
                "profile must be a complete already-bounded parameter snapshot");

        std::array<float, 2048U * 2U> loud_guitar{};
        for (std::size_t frame = 0U; frame < 2048U; ++frame) {
            const float sample = 3.8F * std::sin(
                2.0F * 3.14159265358979323846F * 440.0F *
                static_cast<float>(frame) / 48000.0F);
            loud_guitar[frame * 2U] = sample;
            loud_guitar[frame * 2U + 1U] = sample * -0.5F;
        }
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        configured.process(loud_guitar, 2U);
        if (allocation_count.load(std::memory_order_relaxed) !=
            allocations_before) {
            throw std::runtime_error(
                "applying and processing a profile must allocate nothing on the callback");
        }
        for (const float sample : loud_guitar) {
            require(std::isfinite(sample) && std::abs(sample) <= 4.0F,
                    "loud profile audio must remain finite within the project safety ceiling");
        }
    }
    require(same_parameters(untouched_default.parameters(), default_parameters),
            "enumerating profiles must not change the compressor default");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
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
        test_project_profile_bank_is_complete_bounded_and_preserves_defaults();
        test_neutral_multiband_sum_has_unity_magnitude_and_no_fixed_latency();
        test_phase_aligned_mix_defaults_wet_and_supports_dry_endpoint();
        test_phase_aligned_mix_midpoint_and_live_ramp();
        test_per_band_harmonic_modes_are_opt_in_distinct_and_gapless();
        test_harmonic_modes_restart_clean_after_reconfigure_and_bypass();
        test_independent_band_gain_and_mute();
        test_crossover_frequency_and_slope_change_band_distribution();
        test_stereo_link_applies_the_same_gain_to_both_channels();
        test_auto_attack_release_shortens_on_transients_but_manual_is_unchanged();
        test_crossover_ranges_and_invalid_parameters_are_bounded();
        test_reset_block_invariance_finite_and_bounded_output();
        test_external_key_is_split_into_independent_frequency_bands();
        test_external_detector_validation_leakage_and_zero_allocations();
        test_cross_band_link_shares_gain_reduction_across_bands();
        test_low_band_audio_high_pass_is_opt_in_audio_only_and_smooth();
        test_bypassed_crossover_state_is_warm_for_effect_enable();
        test_peak_maximizer_reaches_full_scale_without_sample_clipping();
        test_peak_maximizer_enable_and_disable_are_gapless();
        test_process_does_not_allocate();
        std::cout << "All TabletFX multiband compressor tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
