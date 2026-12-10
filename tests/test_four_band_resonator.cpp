#include "tabletfx/effects/four_band_resonator.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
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

float energy(std::span<const float> audio) {
    double sum = 0.0;
    for (float sample : audio) {
        sum += static_cast<double>(sample) * sample;
    }
    return static_cast<float>(sum);
}

void test_defaults_bounds_and_memory() {
    tabletfx::FourBandResonator resonator;
    const auto defaults = resonator.parameters();
    require(resonator.id() == "four-band-resonator",
            "stable effect ID changed");
    require(defaults.mode == tabletfx::FourBandResonatorMode::Manual &&
                defaults.master_frequency == 1.0F &&
                defaults.chord_root_frequency_hz == 110.0F &&
                defaults.manual_frequency_hz[0] == 110.0F &&
                defaults.manual_frequency_hz[3] == 329.63F &&
                defaults.feedback[0] == 0.75F && defaults.q[0] == 2.0F &&
                defaults.level[0] == 0.5F && defaults.master_level == 1.0F &&
                defaults.master_pan == 1.0F &&
                defaults.master_feedback == 1.0F &&
                defaults.master_q == 1.0F &&
                defaults.input_mode ==
                    tabletfx::FourBandResonatorInputMode::Mono &&
                defaults.mix == 0.5F && defaults.input_gain_db == 0.0F &&
                defaults.output_level_db == 0.0F &&
                defaults.balance_percent == 0.0F &&
                !defaults.global_mix_enabled &&
                defaults.global_mix_offset_percentage_points == 0.0F,
            "project-authored defaults changed");
    require(resonator.memory_bytes() ==
                sizeof(resonator) + 4U * 2U * 962U * sizeof(float),
            "delay-buffer memory estimate is inaccurate at 48 kHz");
}

void test_input_gain_bounds_and_nonfinite_fallback() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.input_gain_db = -100.0F;
    tabletfx::FourBandResonator minimum(48000.0F, parameters);
    require(minimum.parameters().input_gain_db == -24.0F,
            "input gain did not clamp to its project-authored minimum");

    parameters.input_gain_db = 100.0F;
    tabletfx::FourBandResonator maximum(48000.0F, parameters);
    require(maximum.parameters().input_gain_db == 12.0F,
            "input gain did not clamp to its project-authored maximum");

    parameters.input_gain_db = std::numeric_limits<float>::quiet_NaN();
    tabletfx::FourBandResonator invalid(48000.0F, parameters);
    require(invalid.parameters().input_gain_db == 0.0F,
            "nonfinite input gain did not fall back to project unity");
}

void test_mix_page_bounds_and_nonfinite_fallback() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.output_level_db = -100.0F;
    parameters.balance_percent = 150.0F;
    parameters.global_mix_offset_percentage_points = -100.0F;
    tabletfx::FourBandResonator minimum(48000.0F, parameters);
    require(minimum.parameters().output_level_db == -24.0F &&
                minimum.parameters().balance_percent == 100.0F &&
                minimum.parameters().global_mix_offset_percentage_points == -50.0F,
            "Mix page controls did not clamp to project-authored bounds");

    parameters.output_level_db = 100.0F;
    parameters.balance_percent = -150.0F;
    parameters.global_mix_offset_percentage_points = 100.0F;
    tabletfx::FourBandResonator maximum(48000.0F, parameters);
    require(maximum.parameters().output_level_db == 12.0F &&
                maximum.parameters().balance_percent == -100.0F &&
                maximum.parameters().global_mix_offset_percentage_points == 50.0F,
            "Mix page controls exceeded project-authored bounds");

    parameters.output_level_db = std::numeric_limits<float>::quiet_NaN();
    parameters.balance_percent = std::numeric_limits<float>::infinity();
    parameters.global_mix_offset_percentage_points =
        std::numeric_limits<float>::quiet_NaN();
    tabletfx::FourBandResonator invalid(48000.0F, parameters);
    require(invalid.parameters().output_level_db == 0.0F &&
                invalid.parameters().balance_percent == 0.0F &&
                invalid.parameters().global_mix_offset_percentage_points == 0.0F,
            "nonfinite Mix page control did not fall back to a neutral value");
}

void test_mix_page_output_level_and_stereo_balance() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.mix = 0.0F;
    parameters.output_level_db = 6.0205999F;
    parameters.balance_percent = 100.0F;
    tabletfx::FourBandResonator resonator(48000.0F, parameters);
    std::array<float, 8> audio{0.25F, 0.5F, -0.25F, -0.5F,
                               0.125F, 0.25F, -0.125F, -0.25F};
    resonator.process(audio, 2U);
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        require(audio[frame * 2U] == 0.0F,
                "full-right Balance did not attenuate the left output");
        const float expected =
            std::array<float, 4>{0.5F, -0.5F, 0.25F, -0.25F}[frame] * 2.0F;
        require(std::abs(audio[frame * 2U + 1U] - expected) < 1.0e-6F,
                "block output Level did not apply after the dry/wet mix");
    }

    parameters.balance_percent = -100.0F;
    parameters.output_level_db = 0.0F;
    tabletfx::FourBandResonator left(48000.0F, parameters);
    std::array<float, 2> left_audio{0.25F, 0.5F};
    left.process(left_audio, 2U);
    require(left_audio[0] == 0.25F && left_audio[1] == 0.0F,
            "full-left Balance did not attenuate the right output");

    std::array<float, 2> mono_audio{0.25F, 0.5F};
    left.process(mono_audio, 1U);
    require(mono_audio[0] == 0.25F && mono_audio[1] == 0.5F,
            "stereo Balance changed mono output");
}

void test_global_mix_offset_is_opt_in_additive_and_clamped() {
    std::vector<float> source(4800U * 2U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        source[frame * 2U] = 0.25F * std::sin(
            2.0F * 3.14159265358979323846F * 110.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2U + 1U] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
    }

    tabletfx::FourBandResonatorParameters base;
    base.mix = 0.25F;
    tabletfx::FourBandResonatorParameters ignored = base;
    ignored.global_mix_offset_percentage_points = 25.0F;
    tabletfx::FourBandResonatorParameters enabled = ignored;
    enabled.global_mix_enabled = true;
    tabletfx::FourBandResonatorParameters equivalent = base;
    equivalent.mix = 0.5F;
    tabletfx::FourBandResonator off(48000.0F, base);
    tabletfx::FourBandResonator disabled(48000.0F, ignored);
    tabletfx::FourBandResonator global(48000.0F, enabled);
    tabletfx::FourBandResonator direct(48000.0F, equivalent);
    auto off_audio = source;
    auto disabled_audio = source;
    auto global_audio = source;
    auto direct_audio = source;
    off.process(off_audio, 2U);
    disabled.process(disabled_audio, 2U);
    global.process(global_audio, 2U);
    direct.process(direct_audio, 2U);
    require(off_audio == disabled_audio,
            "Global Mix offset affected audio while its switch was off");
    require(global_audio == direct_audio,
            "Global Mix did not add percentage points to the block Mix");

    enabled.mix = 0.75F;
    enabled.global_mix_offset_percentage_points = 50.0F;
    equivalent.mix = 1.0F;
    tabletfx::FourBandResonator clipped_high(48000.0F, enabled);
    tabletfx::FourBandResonator full_wet(48000.0F, equivalent);
    auto clipped_audio = source;
    auto full_wet_audio = source;
    clipped_high.process(clipped_audio, 2U);
    full_wet.process(full_wet_audio, 2U);
    require(clipped_audio == full_wet_audio,
            "Global Mix above 100% did not clamp to full wet");

    enabled.mix = 0.25F;
    enabled.global_mix_offset_percentage_points = -50.0F;
    equivalent.mix = 0.0F;
    tabletfx::FourBandResonator clipped_low(48000.0F, enabled);
    tabletfx::FourBandResonator full_dry(48000.0F, equivalent);
    auto clipped_low_audio = source;
    auto full_dry_audio = source;
    clipped_low.process(clipped_low_audio, 2U);
    full_dry.process(full_dry_audio, 2U);
    require(clipped_low_audio == full_dry_audio,
            "Global Mix below 0% did not clamp to full dry");
}

void test_input_gain_changes_wet_feed_but_not_dry() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.manual_frequency_hz = {220.0F, 220.0F, 220.0F, 220.0F};
    parameters.feedback.fill(0.0F);
    parameters.level.fill(1.0F);
    parameters.mix = 1.0F;

    std::array<float, 4096> source{};
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        source[frame] = 0.1F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
    }
    auto unity_audio = source;
    auto boosted_audio = source;
    tabletfx::FourBandResonator unity(48000.0F, parameters);
    parameters.input_gain_db = 12.0F;
    tabletfx::FourBandResonator boosted(48000.0F, parameters);
    unity.process(unity_audio, 1);
    boosted.process(boosted_audio, 1);

    const float expected_gain = std::pow(10.0F, 12.0F / 20.0F);
    std::size_t compared = 0;
    double baseline_energy = 0.0;
    double error_energy = 0.0;
    for (std::size_t frame = 100; frame < source.size(); ++frame) {
        if (std::abs(unity_audio[frame]) < 1.0e-5F) continue;
        const double expected = static_cast<double>(unity_audio[frame]) *
                                static_cast<double>(expected_gain);
        const double error = static_cast<double>(boosted_audio[frame]) - expected;
        baseline_energy += expected * expected;
        error_energy += error * error;
        ++compared;
    }
    require(compared > 1000U,
            "input-gain wet-response test did not compare enough active samples");
    const double relative_error = std::sqrt(error_energy / baseline_energy);
    require(relative_error < 1.0e-4,
            "input gain did not scale the resonator wet feed in dB; relative error=" +
                std::to_string(relative_error));

    parameters.mix = 0.0F;
    parameters.input_gain_db = -24.0F;
    tabletfx::FourBandResonator dry(48000.0F, parameters);
    auto dry_audio = source;
    dry.process(dry_audio, 1);
    require(dry_audio == source,
            "input gain changed the dry signal with zero wet mix");
}

void test_input_gain_stereo_block_partition_and_reset() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Stereo;
    parameters.input_gain_db = 6.0F;
    parameters.mix = 0.75F;

    std::vector<float> source(6000U * 2U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        source[frame * 2U] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 110.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2U + 1U] = 0.17F * std::sin(
            2.0F * 3.14159265358979323846F * 164.8138F *
            static_cast<float>(frame) / 48000.0F);
    }

    auto whole_audio = source;
    auto partitioned_audio = source;
    tabletfx::FourBandResonator whole(48000.0F, parameters);
    tabletfx::FourBandResonator partitioned(48000.0F, parameters);
    whole.process(whole_audio, 2);
    std::size_t frame_offset = 0;
    constexpr std::array<std::size_t, 5> block_sizes{1U, 17U, 128U, 509U, 73U};
    std::size_t block_index = 0;
    while (frame_offset < source.size() / 2U) {
        const std::size_t frames = std::min(
            block_sizes[block_index++ % block_sizes.size()],
            source.size() / 2U - frame_offset);
        partitioned.process(
            std::span<float>(partitioned_audio).subspan(frame_offset * 2U,
                                                        frames * 2U),
            2);
        frame_offset += frames;
    }
    require(whole_audio == partitioned_audio,
            "input gain changed stereo behavior across irregular blocks");

    tabletfx::FourBandResonator resettable(48000.0F, parameters);
    auto first = source;
    resettable.process(first, 2);
    resettable.reset();
    auto second = source;
    resettable.process(second, 2);
    require(first == second && resettable.parameters().input_gain_db == 6.0F,
            "reset did not preserve gain while restoring deterministic response");
}

void test_manual_frequency_and_parameter_bounds() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.manual_frequency_hz = {
        std::numeric_limits<float>::quiet_NaN(), -1.0F, 250.0F, 20000.0F};
    parameters.feedback = {-1.0F, 0.5F, 1.0F, 3.0F};
    parameters.q = {0.1F, 1.0F, 6.0F, 100.0F};
    parameters.level = {-1.0F, 0.25F, 1.0F, 100.0F};
    parameters.pan = {-5.0F, -0.25F, 0.5F, 5.0F};
    parameters.master_level = 8.0F;
    parameters.master_pan = -4.0F;
    parameters.master_feedback = -1.0F;
    parameters.master_q = 8.0F;
    parameters.mix = 2.0F;
    tabletfx::FourBandResonator resonator(48000.0F, parameters);
    const auto bounded = resonator.parameters();
    const auto frequencies = resonator.effective_frequencies_hz();
    require(bounded.manual_frequency_hz[0] == 110.0F &&
                bounded.manual_frequency_hz[1] == 100.0F &&
                bounded.manual_frequency_hz[2] == 250.0F &&
                bounded.manual_frequency_hz[3] == 10000.0F,
            "manual frequency bounds or nonfinite fallback failed");
    require(frequencies[0] == 110.0F && frequencies[1] == 100.0F &&
                frequencies[2] == 250.0F && frequencies[3] == 10000.0F,
            "manual mode did not use its bounded frequencies");
    require(bounded.feedback[0] == 0.0F && bounded.feedback[2] == 0.98F &&
                bounded.feedback[3] == 0.98F && bounded.q[0] == 0.5F &&
                bounded.q[3] == 12.0F && bounded.level[0] == 0.0F &&
                bounded.level[3] == 2.0F && bounded.pan[0] == -1.0F &&
                bounded.pan[3] == 1.0F && bounded.master_level == 2.0F &&
                bounded.master_pan == -1.0F &&
                bounded.master_feedback == 0.0F &&
                bounded.master_q == 4.0F && bounded.mix == 1.0F,
            "project-authored parameter bounds failed");

    parameters.master_frequency = 2.0F;
    tabletfx::FourBandResonator scaled(48000.0F, parameters);
    const auto scaled_frequencies = scaled.effective_frequencies_hz();
    require(scaled_frequencies[0] == 220.0F &&
                scaled_frequencies[1] == 200.0F &&
                scaled_frequencies[2] == 500.0F &&
                scaled_frequencies[3] == 20000.0F,
            "Manual master-frequency scaler was not applied");

    parameters.master_frequency = 100.0F;
    tabletfx::FourBandResonator bounded_scaler(48000.0F, parameters);
    require(bounded_scaler.parameters().master_frequency == 10.0F &&
                bounded_scaler.effective_frequencies_hz()[3] <= 21600.0F,
            "project-authored master-frequency bounds failed");
}

void test_chord_frequency_mapping_and_sample_rate_limit() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.mode = tabletfx::FourBandResonatorMode::Chord;
    parameters.chord = tabletfx::FourBandResonatorChord::Major;
    parameters.master_frequency = 10.0F;
    parameters.chord_root_frequency_hz = 110.0F;
    tabletfx::FourBandResonator major(48000.0F, parameters);
    auto major_frequencies = major.effective_frequencies_hz();
    require(std::abs(major_frequencies[0] - 110.0F) < 0.01F &&
                std::abs(major_frequencies[1] - 138.591F) < 0.02F &&
                std::abs(major_frequencies[2] - 164.814F) < 0.02F &&
                std::abs(major_frequencies[3] - 220.0F) < 0.02F,
            "CHORD mode did not use its root instead of the Manual scaler");

    parameters.chord = tabletfx::FourBandResonatorChord::Diminished;
    parameters.chord_root_frequency_hz = 10000.0F;
    tabletfx::FourBandResonator low_rate(8000.0F, parameters);
    require(low_rate.parameters().chord_root_frequency_hz == 5000.0F,
            "CHORD root frequency did not obey its documented range");
    const auto limited = low_rate.effective_frequencies_hz();
    require(std::all_of(limited.begin(), limited.end(),
                        [](float frequency) {
                            return frequency > 0.0F && frequency <= 3600.1F;
                        }),
            "CHORD frequencies exceeded the sample-rate Nyquist guard");

    parameters.chord = static_cast<tabletfx::FourBandResonatorChord>(255);
    parameters.chord_root_frequency_hz =
        std::numeric_limits<float>::infinity();
    tabletfx::FourBandResonator invalid(48000.0F, parameters);
    require(invalid.parameters().chord ==
                tabletfx::FourBandResonatorChord::Major &&
                invalid.parameters().chord_root_frequency_hz == 110.0F,
            "invalid chord or nonfinite root did not use safe defaults");
}

void test_filter_location_is_independent_per_band() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.manual_frequency_hz = {220.0F, 330.0F, 440.0F, 660.0F};
    parameters.feedback.fill(0.5F);
    parameters.filter_location.fill(
        tabletfx::FourBandResonatorFilterLocation::Pre);
    parameters.filter_location[1] =
        tabletfx::FourBandResonatorFilterLocation::Post;
    parameters.filter_location[3] =
        static_cast<tabletfx::FourBandResonatorFilterLocation>(255);
    tabletfx::FourBandResonator resonator(48000.0F, parameters);
    const auto normalized = resonator.parameters();
    require(normalized.filter_location[0] ==
                tabletfx::FourBandResonatorFilterLocation::Pre &&
                normalized.filter_location[1] ==
                    tabletfx::FourBandResonatorFilterLocation::Post &&
                normalized.filter_location[2] ==
                    tabletfx::FourBandResonatorFilterLocation::Pre &&
                normalized.filter_location[3] ==
                    tabletfx::FourBandResonatorFilterLocation::Post,
            "per-band PRE/POST filter locations or invalid fallback failed");

    std::array<float, 1024> audio{};
    audio[0] = 1.0F;
    resonator.process(audio, 1);
    require(energy(audio) > 0.0F,
            "mixed PRE/POST resonators produced no output");
}

void test_master_input_routing_and_invalid_input_mode() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.mode = tabletfx::FourBandResonatorMode::Manual;
    parameters.manual_frequency_hz.fill(220.0F);
    parameters.feedback.fill(0.0F);
    parameters.level = {0.0F, 0.0F, 1.0F, 1.0F};
    parameters.pan = {0.0F, 0.0F, 1.0F, 1.0F};
    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Stereo;
    parameters.master_level = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::FourBandResonator silent(48000.0F, parameters);
    std::array<float, 1024> left_only{};
    left_only[0] = 1.0F;
    silent.process(left_only, 2);
    require(std::all_of(left_only.begin(), left_only.end(),
                        [](float value) { return value == 0.0F; }),
            "Master Level zero did not mute the wet-only signal");

    parameters.master_level = 1.0F;
    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Stereo;
    tabletfx::FourBandResonator routed(48000.0F, parameters);
    std::array<float, 1024> left_input{};
    left_input[0] = 1.0F;
    routed.process(left_input, 2);
    const auto first_left_leak = std::find_if(
        left_input.begin(), left_input.end(),
        [](float value) { return std::abs(value) > 1.0e-8F; });
    if (first_left_leak != left_input.end()) {
        throw std::runtime_error(
            "STEREO input mode routed left input into bands 3 and 4 at sample " +
            std::to_string(first_left_leak - left_input.begin()) +
            " (value " + std::to_string(*first_left_leak) + ")");
    }

    tabletfx::FourBandResonator right_routed(48000.0F, parameters);
    std::array<float, 1024> right_input{};
    right_input[1] = 1.0F;
    right_routed.process(right_input, 2);
    bool right_wet = false;
    for (std::size_t frame = 160U; frame < right_input.size() / 2U; ++frame) {
        require(std::abs(right_input[frame * 2U]) < 1.0e-8F,
                "right-panned bands unexpectedly leaked wet signal left");
        right_wet = right_wet ||
                    std::abs(right_input[frame * 2U + 1U]) > 1.0e-8F;
    }
    require(right_wet, "STEREO input mode produced no right-side resonator tail");

    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Mono;
    tabletfx::FourBandResonator mono_sum(48000.0F, parameters);
    std::array<float, 1024> opposite_polarity{};
    opposite_polarity[0] = 1.0F;
    opposite_polarity[1] = -1.0F;
    mono_sum.process(opposite_polarity, 2);
    require(std::all_of(opposite_polarity.begin(), opposite_polarity.end(),
                        [](float value) { return value == 0.0F; }),
            "MONO input mode did not sum L/R before feeding all four bands");

    parameters.input_mode =
        static_cast<tabletfx::FourBandResonatorInputMode>(255);
    tabletfx::FourBandResonator invalid(48000.0F, parameters);
    require(invalid.parameters().input_mode ==
                tabletfx::FourBandResonatorInputMode::Mono,
            "invalid input mode did not fall back safely");
}

void test_master_pan_scales_and_reverses_band_pans() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.feedback.fill(0.0F);
    parameters.level = {1.0F, 0.7F, 0.4F, 0.2F};
    parameters.pan = {-1.0F, -0.25F, 0.5F, 1.0F};
    parameters.mix = 1.0F;
    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Mono;

    const auto render = [&parameters](float master_pan) {
        parameters.master_pan = master_pan;
        tabletfx::FourBandResonator resonator(48000.0F, parameters);
        std::array<float, 8192> audio{};
        audio[0] = 1.0F;
        audio[1] = 1.0F;
        resonator.process(audio, 2);
        return audio;
    };

    const auto unchanged = render(1.0F);
    const auto centered = render(0.0F);
    const auto reversed = render(-1.0F);
    for (std::size_t frame = 0; frame < unchanged.size() / 2U; ++frame) {
        const std::size_t left = frame * 2U;
        const std::size_t right = left + 1U;
        require(std::abs(centered[left] - centered[right]) < 1.0e-6F,
                "zero Master Pan did not center the stereo image");
        require(std::abs(unchanged[left] - reversed[right]) < 1.0e-6F &&
                    std::abs(unchanged[right] - reversed[left]) < 1.0e-6F,
                "negative Master Pan did not reverse the complete stereo image");
    }
}

void test_delay_response_mix_and_stereo_isolation() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.manual_frequency_hz = {220.0F, 330.0F, 440.0F, 660.0F};
    parameters.feedback.fill(0.0F);
    parameters.level.fill(1.0F);
    parameters.pan = {-1.0F, -1.0F, 1.0F, 1.0F};
    parameters.input_mode = tabletfx::FourBandResonatorInputMode::Stereo;
    parameters.mix = 1.0F;

    tabletfx::FourBandResonator mono(48000.0F, parameters);
    std::array<float, 2048> impulse{};
    impulse[0] = 1.0F;
    mono.process(impulse, 1);
    require(std::all_of(impulse.begin(), impulse.begin() + 50,
                        [](float value) { return std::abs(value) < 1.0e-8F; }),
            "resonator produced output before its shortest configured delay");
    require(energy(std::span<const float>(impulse).subspan(50U)) > 1.0e-8F,
            "resonator produced no delayed band-pass output");

    tabletfx::FourBandResonator stereo(48000.0F, parameters);
    std::array<float, 4096> stereo_impulse{};
    stereo_impulse[0] = 1.0F;
    stereo.process(stereo_impulse, 2);
    bool left_wet = false;
    for (std::size_t frame = 0; frame < stereo_impulse.size() / 2U; ++frame) {
        left_wet = left_wet || std::abs(stereo_impulse[frame * 2U]) > 1.0e-7F;
        require(std::abs(stereo_impulse[frame * 2U + 1U]) < 1.0e-8F,
                "independent right-channel resonators received left input");
    }
    require(left_wet, "stereo left channel produced no resonator tail");

    parameters.mix = 0.0F;
    tabletfx::FourBandResonator dry(48000.0F, parameters);
    std::array<float, 8> original{0.1F, -0.2F, 0.3F, -0.4F,
                                  0.5F, -0.6F, 0.7F, -0.8F};
    const auto expected = original;
    dry.process(original, 2);
    require(original == expected, "zero mix changed the dry signal");
}

void test_reset_block_invariance_and_finite_recovery() {
    tabletfx::FourBandResonator whole;
    tabletfx::FourBandResonator split;
    std::vector<float> input(4800U, 0.0F);
    input[0] = 1.0F;
    input[333U] = -0.75F;
    input[1333U] = 0.5F;
    auto whole_audio = input;
    auto split_audio = input;
    whole.process(whole_audio, 1);
    for (std::size_t offset = 0; offset < split_audio.size();) {
        const std::size_t count =
            std::min<std::size_t>(79U, split_audio.size() - offset);
        split.process(std::span<float>(split_audio).subspan(offset, count), 1);
        offset += count;
    }
    require(std::equal(whole_audio.begin(), whole_audio.end(),
                       split_audio.begin(),
                       [](float a, float b) {
                           return std::abs(a - b) < 1.0e-7F;
                       }),
            "resonator output changed across irregular block boundaries");
    require(std::all_of(whole_audio.begin(), whole_audio.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "resonator produced nonfinite output");

    tabletfx::FourBandResonator resettable;
    auto first = input;
    resettable.process(first, 1);
    resettable.reset();
    auto second = input;
    resettable.process(second, 1);
    require(first == second, "reset did not restore deterministic response");

    std::array<float, 6> invalid{0.25F,
                                 std::numeric_limits<float>::quiet_NaN(),
                                 0.5F,
                                 std::numeric_limits<float>::infinity(),
                                 -0.25F,
                                 0.0F};
    resettable.reset();
    resettable.process(invalid, 1);
    require(invalid[1] == 0.0F && invalid[3] == 0.0F &&
                std::all_of(invalid.begin(), invalid.end(),
                            [](float value) { return std::isfinite(value); }),
            "nonfinite input was not contained");
}

void test_process_does_not_allocate() {
    tabletfx::FourBandResonatorParameters parameters;
    parameters.input_gain_db = 6.0F;
    parameters.output_level_db = 6.0F;
    parameters.balance_percent = 50.0F;
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset_percentage_points = 20.0F;
    tabletfx::FourBandResonator resonator(48000.0F, parameters);
    std::array<float, 256> audio{};
    const std::size_t before = allocation_count.load();
    for (int i = 0; i < 20; ++i) {
        resonator.process(audio, 2);
    }
    const bool allocation_free = allocation_count.load() == before;
    require(allocation_free,
            "process() allocated memory");
}

void test_project_authored_mute_thru_bypass_modes() {
    std::vector<float> source(4096U * 2U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        source[frame * 2U] = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2U + 1U] = -0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 330.0F *
            static_cast<float>(frame) / 48000.0F);
    }

    tabletfx::FourBandResonatorParameters thru_parameters;
    tabletfx::FourBandResonator thru(48000.0F, thru_parameters);
    auto thru_audio = source;
    thru.process_bypassed(thru_audio, 2U);
    require(thru_audio == source &&
                thru.parameters().bypass_mode ==
                    tabletfx::FourBandResonatorBypassMode::Thru,
            "default THRU bypass changed the input samples");

    auto mute_parameters = thru_parameters;
    mute_parameters.bypass_mode =
        tabletfx::FourBandResonatorBypassMode::Mute;
    tabletfx::FourBandResonator muted(48000.0F, mute_parameters);
    auto muted_audio = source;
    muted.process_bypassed(muted_audio, 2U);
    require(std::all_of(muted_audio.begin(), muted_audio.end(),
                        [](float sample) { return sample == 0.0F; }),
            "MUTE bypass did not silence wet and dry output");

    auto reenabled_audio = source;
    muted.process(reenabled_audio, 2U);
    tabletfx::FourBandResonator fresh(48000.0F, mute_parameters);
    auto fresh_audio = source;
    fresh.process(fresh_audio, 2U);
    require(reenabled_audio == fresh_audio,
            "re-enabling after bypass did not restore the normal response");

    mute_parameters.bypass_mode =
        static_cast<tabletfx::FourBandResonatorBypassMode>(255);
    tabletfx::FourBandResonator invalid(48000.0F, mute_parameters);
    require(invalid.parameters().bypass_mode ==
                tabletfx::FourBandResonatorBypassMode::Thru,
            "invalid bypass mode did not fall back to safe THRU");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_input_gain_bounds_and_nonfinite_fallback();
        test_mix_page_bounds_and_nonfinite_fallback();
        test_mix_page_output_level_and_stereo_balance();
        test_global_mix_offset_is_opt_in_additive_and_clamped();
        test_input_gain_changes_wet_feed_but_not_dry();
        test_input_gain_stereo_block_partition_and_reset();
        test_manual_frequency_and_parameter_bounds();
        test_chord_frequency_mapping_and_sample_rate_limit();
        test_filter_location_is_independent_per_band();
        test_master_input_routing_and_invalid_input_mode();
        test_master_pan_scales_and_reverses_band_pans();
        test_delay_response_mix_and_stereo_isolation();
        test_reset_block_invariance_and_finite_recovery();
        test_process_does_not_allocate();
        test_project_authored_mute_thru_bypass_modes();
        std::cout << "four-band-resonator tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "four-band-resonator test failure: " << error.what() << '\n';
        return 1;
    }
}
