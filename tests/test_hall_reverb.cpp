#include "tabletfx/effects/hall_reverb.hpp"
#include "reverb_bypass_test_helpers.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <cstdint>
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
    if (!condition) throw std::runtime_error(message);
}

std::size_t first_nonzero(std::span<const float> audio) {
    for (std::size_t index = 0; index < audio.size(); ++index) {
        if (std::abs(audio[index]) > 1.0e-7F) return index;
    }
    return audio.size();
}

double energy(std::span<const float> audio, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame,
              std::size_t channel = 0) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        const double sample = audio[frame * channels + channel];
        total += sample * sample;
    }
    return total;
}

void test_defaults_bounds_and_owned_memory() {
    tabletfx::HallReverb reverb(48000.0F, 2);
    const auto defaults = reverb.parameters();
    require(defaults.decay_seconds == 3.2F && defaults.pre_delay_ms == 32.0F &&
                defaults.damping_hz == 9000.0F && defaults.low_cut_hz == 100.0F &&
                defaults.mix == 0.25F && defaults.level_db == 0.0F &&
                defaults.hall_size_percent == 100.0F &&
                defaults.diffuse_percent == 72.0F &&
                defaults.low_eq_db == 0.0F && defaults.high_eq_db == 0.0F &&
                !defaults.global_mix_enabled && defaults.global_mix_offset == 0.0F &&
                !defaults.ducking_enabled && defaults.ducking_threshold_db == -36.0F &&
                defaults.ducking_amount_db == 12.0F &&
                defaults.ducking_attack_ms == 5.0F &&
                defaults.ducking_release_ms == 250.0F,
            "Hall reverb defaults changed unexpectedly");
    require(reverb.id() == "hall-reverb", "Hall reverb id changed unexpectedly");
    require(reverb.memory_bytes() > sizeof(reverb) && reverb.memory_bytes() < 280000,
            "stereo Hall reverb should stay fixed and below 280 kB at 48 kHz");

    tabletfx::HallReverbParameters extreme;
    extreme.decay_seconds = 100.0F;
    extreme.pre_delay_ms = 1000.0F;
    extreme.damping_hz = 100000.0F;
    extreme.low_cut_hz = 100000.0F;
    extreme.mix = 3.0F;
    extreme.level_db = 50.0F;
    extreme.hall_size_percent = 200.0F;
    extreme.diffuse_percent = 100.0F;
    extreme.low_eq_db = 20.0F;
    extreme.high_eq_db = -20.0F;
    extreme.global_mix_offset = 100.0F;
    extreme.ducking_enabled = true;
    extreme.ducking_threshold_db = 12.0F;
    extreme.ducking_amount_db = 50.0F;
    extreme.ducking_attack_ms = 0.0F;
    extreme.ducking_release_ms = 10000.0F;
    reverb.configure(extreme);
    const auto bounded = reverb.parameters();
    require(bounded.decay_seconds == 12.0F && bounded.pre_delay_ms == 120.0F &&
                bounded.damping_hz == 18000.0F && bounded.low_cut_hz == 1500.0F &&
                bounded.mix == 1.0F && bounded.level_db == 12.0F &&
                bounded.hall_size_percent == 150.0F &&
                bounded.diffuse_percent == 90.0F &&
                bounded.low_eq_db == 12.0F && bounded.high_eq_db == -12.0F &&
                bounded.global_mix_offset == 50.0F && bounded.ducking_enabled &&
                bounded.ducking_threshold_db == 0.0F &&
                bounded.ducking_amount_db == 24.0F &&
                bounded.ducking_attack_ms == 1.0F &&
                bounded.ducking_release_ms == 2000.0F,
            "Hall reverb controls were not clamped to documented safe ranges");

    auto below_minimum = extreme;
    below_minimum.hall_size_percent = -20.0F;
    reverb.configure(below_minimum);
    require(reverb.parameters().hall_size_percent == 50.0F,
            "Hall Size below range must clamp to 50 percent");

    tabletfx::HallReverbParameters invalid;
    invalid.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    invalid.pre_delay_ms = std::numeric_limits<float>::infinity();
    invalid.damping_hz = -std::numeric_limits<float>::infinity();
    invalid.low_cut_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.level_db = std::numeric_limits<float>::infinity();
    invalid.hall_size_percent = std::numeric_limits<float>::quiet_NaN();
    invalid.diffuse_percent = std::numeric_limits<float>::quiet_NaN();
    invalid.low_eq_db = std::numeric_limits<float>::infinity();
    invalid.high_eq_db = std::numeric_limits<float>::quiet_NaN();
    invalid.ducking_threshold_db = std::numeric_limits<float>::quiet_NaN();
    invalid.ducking_amount_db = std::numeric_limits<float>::infinity();
    invalid.ducking_attack_ms = std::numeric_limits<float>::quiet_NaN();
    invalid.ducking_release_ms = std::numeric_limits<float>::infinity();
    invalid.global_mix_offset = std::numeric_limits<float>::quiet_NaN();
    reverb.configure(invalid);
    const auto safe = reverb.parameters();
    require(safe.decay_seconds == 3.2F && safe.pre_delay_ms == 32.0F &&
                safe.damping_hz == 9000.0F && safe.low_cut_hz == 100.0F &&
                safe.mix == 0.25F && safe.level_db == 0.0F &&
                safe.hall_size_percent == 100.0F &&
                safe.diffuse_percent == 72.0F &&
                safe.low_eq_db == 0.0F && safe.high_eq_db == 0.0F &&
                safe.global_mix_offset == 0.0F &&
                safe.ducking_threshold_db == -36.0F &&
                safe.ducking_amount_db == 12.0F &&
                safe.ducking_attack_ms == 5.0F &&
                safe.ducking_release_ms == 250.0F,
            "non-finite Hall reverb controls must fall back to defaults");
}

void test_project_wet_eq_is_neutral_and_only_changes_reflections() {
    tabletfx::HallReverbParameters base;
    base.pre_delay_ms = 0.0F;
    base.decay_seconds = 2.4F;
    base.mix = 1.0F;
    tabletfx::HallReverb implicit_neutral(48000.0F, 1U, base);
    auto explicit_neutral_parameters = base;
    explicit_neutral_parameters.low_eq_db = 0.0F;
    explicit_neutral_parameters.high_eq_db = 0.0F;
    tabletfx::HallReverb explicit_neutral(48000.0F, 1U,
                                           explicit_neutral_parameters);

    auto low_boost_parameters = base;
    low_boost_parameters.low_eq_db = 12.0F;
    auto high_cut_parameters = base;
    high_cut_parameters.high_eq_db = -12.0F;
    tabletfx::HallReverb low_boost(48000.0F, 1U, low_boost_parameters);
    tabletfx::HallReverb high_cut(48000.0F, 1U, high_cut_parameters);

    std::vector<float> source(32768U, 0.0F);
    for (std::size_t frame = 0U; frame < 384U; ++frame) {
        const float phase = 6.28318530718F * 180.0F *
                            static_cast<float>(frame) / 48000.0F;
        source[frame] = 0.55F * std::sin(phase) +
                        0.12F * std::sin(phase * 17.0F);
    }
    source[0] += 0.25F;
    auto implicit_audio = source;
    auto explicit_audio = source;
    auto low_boost_audio = source;
    auto high_cut_audio = source;
    implicit_neutral.process(implicit_audio, 1U);
    explicit_neutral.process(explicit_audio, 1U);
    low_boost.process(low_boost_audio, 1U);
    high_cut.process(high_cut_audio, 1U);

    require(implicit_audio == explicit_audio,
            "neutral project EQ must preserve the default Hall output exactly");
    const double low_difference = energy(low_boost_audio, 1U, 0U,
                                         low_boost_audio.size());
    const double high_difference = energy(high_cut_audio, 1U, 0U,
                                          high_cut_audio.size());
    require(std::abs(low_difference - energy(implicit_audio, 1U, 0U,
                                             implicit_audio.size())) > 1.0e-6 &&
                std::abs(high_difference - energy(implicit_audio, 1U, 0U,
                                                  implicit_audio.size())) > 1.0e-6,
            "bounded project Low/High EQ must change the wet reflection output");
    require(std::all_of(low_boost_audio.begin(), low_boost_audio.end(),
                        [](float sample) { return std::isfinite(sample); }) &&
                std::all_of(high_cut_audio.begin(), high_cut_audio.end(),
                            [](float sample) { return std::isfinite(sample); }),
            "bounded project Low/High EQ must keep wet output finite");
    require(low_boost.memory_bytes() == implicit_neutral.memory_bytes() &&
                high_cut.memory_bytes() == implicit_neutral.memory_bytes(),
            "project EQ settings must reuse the same fixed Hall storage");

    base.mix = 0.0F;
    auto dry_eq_parameters = base;
    dry_eq_parameters.low_eq_db = 12.0F;
    dry_eq_parameters.high_eq_db = -12.0F;
    tabletfx::HallReverb dry_neutral(48000.0F, 1U, base);
    tabletfx::HallReverb dry_equalized(48000.0F, 1U, dry_eq_parameters);
    auto dry_reference = source;
    auto dry_changed = source;
    dry_neutral.process(dry_reference, 1U);
    dry_equalized.process(dry_changed, 1U);
    require(dry_reference == dry_changed,
            "project High/Low EQ must leave the dry path bit-identical");
}

void test_project_wet_eq_is_frequency_selective() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t tone_frames = 8192U;
    constexpr std::size_t total_frames = 32768U;
    const auto render_tone = [](float frequency_hz,
                                tabletfx::HallReverbParameters parameters) {
        parameters.pre_delay_ms = 0.0F;
        parameters.low_cut_hz = 20.0F;
        parameters.damping_hz = 18000.0F;
        parameters.mix = 1.0F;
        tabletfx::HallReverb effect(sample_rate, 1U, parameters);
        std::vector<float> audio(total_frames, 0.0F);
        for (std::size_t frame = 0U; frame < tone_frames; ++frame) {
            const float phase = 6.28318530718F * frequency_hz *
                                static_cast<float>(frame) / sample_rate;
            audio[frame] = 0.4F * std::sin(phase);
        }
        effect.process(audio, 1U);
        return audio;
    };
    tabletfx::HallReverbParameters neutral;
    auto low_boost = neutral;
    low_boost.low_eq_db = 12.0F;
    auto high_boost = neutral;
    high_boost.high_eq_db = 12.0F;

    const auto neutral_low = render_tone(120.0F, neutral);
    const auto low_boost_low = render_tone(120.0F, low_boost);
    const auto high_boost_low = render_tone(120.0F, high_boost);
    const auto neutral_high = render_tone(6000.0F, neutral);
    const auto low_boost_high = render_tone(6000.0F, low_boost);
    const auto high_boost_high = render_tone(6000.0F, high_boost);
    const auto rms_ratio = [](const std::vector<float>& changed,
                              const std::vector<float>& reference) {
        const double reference_energy = energy(reference, 1U, 0U,
                                               reference.size());
        return std::sqrt(energy(changed, 1U, 0U, changed.size()) /
                         reference_energy);
    };

    require(rms_ratio(low_boost_low, neutral_low) >
                rms_ratio(high_boost_low, neutral_low) * 1.5 &&
                rms_ratio(high_boost_high, neutral_high) >
                rms_ratio(low_boost_high, neutral_high) * 1.5,
            "project Low/High shelves must respond more strongly in their respective bands");
}

void test_project_wet_eq_mid_tail_activation_reseeds_each_channel() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.spillover = true;
    tabletfx::HallReverb reference(48000.0F, 2U, parameters);
    tabletfx::HallReverb effect(48000.0F, 2U, parameters);

    constexpr std::size_t history_frames = 12000U;
    std::vector<float> history(history_frames * 2U);
    for (std::size_t frame = 0U; frame < history_frames; ++frame) {
        const float sample = 0.3F * std::sin(0.037F * static_cast<float>(frame));
        history[frame * 2U] = sample;
        history[frame * 2U + 1U] = sample;
    }
    auto effect_history = history;
    reference.process(history, 2U);
    effect.process(effect_history, 2U);

    parameters.low_eq_db = 9.0F;
    parameters.high_eq_db = -5.0F;
    effect.configure(parameters);
    std::array<float, 2U> neutral_output{};
    std::array<float, 2U> equalized_output{};
    reference.process(neutral_output, 2U);
    effect.process(equalized_output, 2U);
    require(std::abs(neutral_output[0]) > 1.0e-7F &&
                std::abs(neutral_output[1]) > 1.0e-7F,
            "mid-tail stereo regression needs nonzero wet output in both channels");
    const float left_response =
        (equalized_output[0] - neutral_output[0]) / neutral_output[0];
    const float right_response =
        (equalized_output[1] - neutral_output[1]) / neutral_output[1];
    require(std::abs(left_response - right_response) < 1.0e-5F,
            "enabling wet EQ mid-tail must reseed each stereo channel independently");
}

void test_default_matches_pre_size_legacy_reference() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 0.73F;
    parameters.decay_seconds = 2.4F;
    tabletfx::HallReverb reverb(48000.0F, 1U, parameters);
    std::vector<float> audio(24000U, 0.0F);
    audio[0] = 0.8F;
    for (std::size_t i = 101U; i < audio.size(); i += 173U) {
        audio[i] = static_cast<float>(static_cast<int>(i % 19U) - 9) * 0.001F;
    }
    reverb.process(audio, 1U);
    std::uint64_t hash = 1469598103934665603ULL;
    for (const float sample : audio) {
        hash ^= std::bit_cast<std::uint32_t>(sample);
        hash *= 1099511628211ULL;
    }
    require(hash == 11343643918663910496ULL,
            "default Hall Size must preserve the pre-size processor output bit-for-bit");
}

void test_hall_size_default_identity_and_bounded_reflection_timing() {
    tabletfx::HallReverbParameters base_parameters;
    base_parameters.pre_delay_ms = 0.0F;
    base_parameters.mix = 1.0F;
    base_parameters.decay_seconds = 2.4F;

    auto explicit_default_parameters = base_parameters;
    explicit_default_parameters.hall_size_percent = 100.0F;
    auto small_parameters = base_parameters;
    small_parameters.hall_size_percent = 50.0F;
    auto large_parameters = base_parameters;
    large_parameters.hall_size_percent = 150.0F;

    tabletfx::HallReverb default_size(48000.0F, 1, base_parameters);
    tabletfx::HallReverb explicit_default(48000.0F, 1,
                                           explicit_default_parameters);
    tabletfx::HallReverb small(48000.0F, 1, small_parameters);
    tabletfx::HallReverb large(48000.0F, 1, large_parameters);

    std::vector<float> source(12000U, 0.0F);
    source[0] = 0.8F;
    auto default_audio = source;
    auto explicit_audio = source;
    auto small_audio = source;
    auto large_audio = source;
    default_size.process(default_audio, 1U);
    explicit_default.process(explicit_audio, 1U);
    small.process(small_audio, 1U);
    large.process(large_audio, 1U);

    require(default_audio == explicit_audio,
            "default Hall Size must match an explicit project size of 100 percent exactly");
    const auto default_onset = first_nonzero(default_audio);
    const auto small_onset = first_nonzero(small_audio);
    const auto large_onset = first_nonzero(large_audio);
    require(small_onset < default_onset && default_onset < large_onset,
            "smaller/larger Hall Size must shorten/lengthen the first wet reflection");
    require(energy(small_audio, 1U, 0U, small_audio.size()) > 0.0 &&
                energy(large_audio, 1U, 0U, large_audio.size()) > 0.0,
            "both bounded Hall Size endpoints must produce a finite wet response");
    require(std::all_of(small_audio.begin(), small_audio.end(), [](float sample) {
                return std::isfinite(sample);
            }) &&
                std::all_of(large_audio.begin(), large_audio.end(), [](float sample) {
                    return std::isfinite(sample);
                }),
            "bounded Hall Size endpoints must remain finite");
    require(small.memory_bytes() == default_size.memory_bytes() &&
                large.memory_bytes() == default_size.memory_bytes(),
            "Hall Size must use the same construction-time storage at every setting");

    base_parameters.mix = 0.35F;
    tabletfx::HallReverb dry_path(48000.0F, 1, base_parameters);
    std::array<float, 1U> impulse{0.4F};
    dry_path.process(impulse, 1U);
    require(std::abs(impulse[0] - 0.4F * (1.0F - base_parameters.mix)) < 1.0e-6F,
            "Hall Size must not add fixed dry-path latency");
}

void test_hall_size_smoothing_is_callback_partition_invariant() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.spillover = true;
    tabletfx::HallReverb contiguous(44100.0F, 2U, parameters);
    tabletfx::HallReverb partitioned(44100.0F, 2U, parameters);
    std::vector<float> source(12037U * 2U);
    for (std::size_t frame = 0U; frame < source.size() / 2U; ++frame) {
        const float sample = 0.3F * std::sin(0.023F * static_cast<float>(frame));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -0.6F * sample;
    }
    auto whole = source;
    auto split = source;
    contiguous.process(std::span<float>(whole.data(), 137U * 2U), 2U);
    partitioned.process(std::span<float>(split.data(), 137U * 2U), 2U);
    parameters.hall_size_percent = 150.0F;
    parameters.low_eq_db = -8.0F;
    parameters.high_eq_db = 6.0F;
    contiguous.configure(parameters);
    partitioned.configure(parameters);
    contiguous.process(std::span<float>(whole.data() + 137U * 2U,
                                        whole.size() - 137U * 2U), 2U);
    constexpr std::array<std::size_t, 6U> block_sizes{1U, 17U, 3U, 64U, 11U, 29U};
    std::size_t frame = 137U;
    std::size_t block = 0U;
    while (frame < split.size() / 2U) {
        const std::size_t count = std::min(block_sizes[block % block_sizes.size()],
                                           split.size() / 2U - frame);
        partitioned.process(std::span<float>(split.data() + frame * 2U,
                                             count * 2U), 2U);
        frame += count;
        ++block;
    }
    require(whole == split,
            "Hall Size smoothing must not depend on callback partitioning");
}

void test_diffuse_default_and_range_change_only_wet_response() {
    tabletfx::HallReverbParameters default_parameters;
    default_parameters.pre_delay_ms = 0.0F;
    default_parameters.mix = 0.75F;
    tabletfx::HallReverb implicit_default(48000.0F, 1, default_parameters);

    auto explicit_default_parameters = default_parameters;
    explicit_default_parameters.diffuse_percent = 72.0F;
    tabletfx::HallReverb explicit_default(48000.0F, 1,
                                          explicit_default_parameters);

    auto no_diffusion_parameters = default_parameters;
    no_diffusion_parameters.diffuse_percent = 0.0F;
    tabletfx::HallReverb no_diffusion(48000.0F, 1, no_diffusion_parameters);

    auto dense_parameters = default_parameters;
    dense_parameters.diffuse_percent = 90.0F;
    tabletfx::HallReverb dense(48000.0F, 1, dense_parameters);

    std::array<float, 24000U> implicit_audio{};
    implicit_audio[0] = 0.8F;
    auto explicit_audio = implicit_audio;
    auto shallow_audio = implicit_audio;
    auto dense_audio = implicit_audio;
    implicit_default.process(implicit_audio, 1U);
    explicit_default.process(explicit_audio, 1U);
    no_diffusion.process(shallow_audio, 1U);
    dense.process(dense_audio, 1U);

    require(implicit_audio == explicit_audio,
            "72% project Diffuse must preserve the previous 0.72 Hall response");
    double shallow_difference = 0.0;
    double dense_difference = 0.0;
    for (std::size_t index = 0U; index < implicit_audio.size(); ++index) {
        require(std::isfinite(shallow_audio[index]) &&
                    std::isfinite(dense_audio[index]),
                "bounded Hall Diffuse endpoints must remain finite");
        const double shallow_delta = implicit_audio[index] - shallow_audio[index];
        const double dense_delta = implicit_audio[index] - dense_audio[index];
        shallow_difference += shallow_delta * shallow_delta;
        dense_difference += dense_delta * dense_delta;
    }
    require(shallow_difference > 1.0e-5 && dense_difference > 1.0e-5,
            "Hall Diffuse must alter the wet response at both bounded endpoints");
}

void test_diffuse_smoothing_is_callback_partition_invariant() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.spillover = true;
    tabletfx::HallReverb contiguous(44100.0F, 2, parameters);
    tabletfx::HallReverb partitioned(44100.0F, 2, parameters);
    std::vector<float> source(12037U * 2U);
    for (std::size_t frame = 0U; frame < source.size() / 2U; ++frame) {
        const float sample = 0.3F * std::sin(0.023F * static_cast<float>(frame));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -0.6F * sample;
    }
    auto whole = source;
    auto split = source;
    contiguous.process(std::span<float>(whole.data(), 137U * 2U), 2U);
    partitioned.process(std::span<float>(split.data(), 137U * 2U), 2U);
    parameters.diffuse_percent = 0.0F;
    contiguous.configure(parameters);
    partitioned.configure(parameters);
    contiguous.process(std::span<float>(whole.data() + 137U * 2U,
                                        whole.size() - 137U * 2U), 2U);
    constexpr std::array<std::size_t, 6U> block_sizes{1U, 17U, 3U, 64U, 11U, 29U};
    std::size_t frame = 137U;
    std::size_t block = 0U;
    while (frame < split.size() / 2U) {
        const std::size_t count = std::min(block_sizes[block % block_sizes.size()],
                                           split.size() / 2U - frame);
        partitioned.process(std::span<float>(split.data() + frame * 2U,
                                             count * 2U), 2U);
        frame += count;
        ++block;
    }
    require(whole == split,
            "Hall Diffuse smoothing must not depend on callback partitioning");
}

void test_project_dispersion_is_default_off_wet_only_and_partition_invariant() {
    tabletfx::HallReverbParameters base;
    base.pre_delay_ms = 0.0F;
    base.low_cut_hz = 20.0F;
    base.mix = 1.0F;
    base.decay_seconds = 2.4F;
    base.spillover = true;
    tabletfx::HallReverb implicit_off(48000.0F, 1U, base);
    require(!implicit_off.parameters().dispersion_enabled,
            "project Hall Dispersion must default off");

    auto explicit_off_parameters = base;
    explicit_off_parameters.dispersion_enabled = false;
    tabletfx::HallReverb explicit_off(48000.0F, 1U,
                                     explicit_off_parameters);
    auto on_parameters = base;
    on_parameters.dispersion_enabled = true;
    tabletfx::HallReverb dispersed(48000.0F, 1U, on_parameters);
    require(implicit_off.memory_bytes() == explicit_off.memory_bytes() &&
                implicit_off.memory_bytes() == dispersed.memory_bytes(),
            "Hall Dispersion uses fixed preallocated memory regardless of switch state");

    std::vector<float> source(32768U, 0.0F);
    for (std::size_t frame = 0U; frame < 4096U; ++frame) {
        const float phase = 6.28318530718F * 180.0F *
                            static_cast<float>(frame) / 48000.0F;
        source[frame] = 0.28F * std::sin(phase) +
                        0.12F * std::sin(phase * (4200.0F / 180.0F));
    }
    source[0] += 0.35F;
    auto implicit_audio = source;
    auto explicit_audio = source;
    auto dispersed_audio = source;
    implicit_off.process(implicit_audio, 1U);
    explicit_off.process(explicit_audio, 1U);
    dispersed.process(dispersed_audio, 1U);
    require(implicit_audio == explicit_audio,
            "explicitly disabled Hall Dispersion preserves the default output exactly");
    double difference_energy = 0.0;
    for (std::size_t index = 0U; index < dispersed_audio.size(); ++index) {
        require(std::isfinite(dispersed_audio[index]),
                "project Hall Dispersion must keep the wet output finite");
        const double difference = dispersed_audio[index] - implicit_audio[index];
        difference_energy += difference * difference;
    }
    require(difference_energy > 1.0e-6,
            "project Hall Dispersion must change the wet reverb tail");

    tabletfx::HallReverb contiguous(44100.0F, 2U, base);
    tabletfx::HallReverb partitioned(44100.0F, 2U, base);
    std::vector<float> stereo_source(12037U * 2U);
    for (std::size_t frame = 0U; frame < stereo_source.size() / 2U; ++frame) {
        const float sample = 0.25F * std::sin(0.019F * static_cast<float>(frame));
        stereo_source[frame * 2U] = sample;
        stereo_source[frame * 2U + 1U] = -0.6F * sample;
    }
    auto whole = stereo_source;
    auto split = stereo_source;
    contiguous.process(std::span<float>(whole.data(), 137U * 2U), 2U);
    partitioned.process(std::span<float>(split.data(), 137U * 2U), 2U);
    auto switched_on = base;
    switched_on.dispersion_enabled = true;
    contiguous.configure(switched_on);
    partitioned.configure(switched_on);
    contiguous.process(std::span<float>(whole.data() + 137U * 2U,
                                        whole.size() - 137U * 2U), 2U);
    constexpr std::array<std::size_t, 6U> block_sizes{1U, 17U, 3U, 64U, 11U, 29U};
    std::size_t frame = 137U;
    std::size_t block = 0U;
    while (frame < split.size() / 2U) {
        const std::size_t count = std::min(block_sizes[block % block_sizes.size()],
                                           split.size() / 2U - frame);
        partitioned.process(std::span<float>(split.data() + frame * 2U,
                                             count * 2U), 2U);
        frame += count;
        ++block;
    }
    require(whole == split,
            "Hall Dispersion smoothing and delay state must be callback-partition invariant");

    auto dry_parameters = base;
    dry_parameters.mix = 0.0F;
    tabletfx::HallReverb dry_off(48000.0F, 1U, dry_parameters);
    dry_parameters.dispersion_enabled = true;
    tabletfx::HallReverb dry_on(48000.0F, 1U, dry_parameters);
    auto dry_input = source;
    auto dry_output = source;
    dry_off.process(dry_input, 1U);
    dry_on.process(dry_output, 1U);
    require(dry_input == source && dry_output == source,
            "Hall Dispersion must not delay or color the dry path");
}

void test_project_mod_depth_is_default_off_wet_only_and_partition_invariant() {
    tabletfx::HallReverbParameters base;
    base.pre_delay_ms = 0.0F;
    base.low_cut_hz = 20.0F;
    base.mix = 1.0F;
    base.decay_seconds = 2.4F;
    base.spillover = true;
    tabletfx::HallReverb implicit_off(48000.0F, 1U, base);
    require(implicit_off.parameters().modulation_depth_percent == 0.0F,
            "project Hall Mod Depth must default to zero");

    auto explicit_off_parameters = base;
    explicit_off_parameters.modulation_depth_percent = 0.0F;
    tabletfx::HallReverb explicit_off(48000.0F, 1U,
                                      explicit_off_parameters);
    auto maximum_parameters = base;
    maximum_parameters.modulation_depth_percent = 100.0F;
    tabletfx::HallReverb maximum_depth(48000.0F, 1U, maximum_parameters);
    require(implicit_off.memory_bytes() == explicit_off.memory_bytes() &&
                implicit_off.memory_bytes() == maximum_depth.memory_bytes(),
            "Hall Mod Depth uses fixed memory at all settings");

    std::vector<float> source(32768U, 0.0F);
    for (std::size_t frame = 0U; frame < 4096U; ++frame) {
        const float phase = 6.28318530718F * 180.0F *
                            static_cast<float>(frame) / 48000.0F;
        source[frame] = 0.28F * std::sin(phase) +
                        0.12F * std::sin(phase * (4200.0F / 180.0F));
    }
    source[0] += 0.35F;
    auto implicit_audio = source;
    auto explicit_audio = source;
    auto modulated_audio = source;
    implicit_off.process(implicit_audio, 1U);
    explicit_off.process(explicit_audio, 1U);
    maximum_depth.process(modulated_audio, 1U);
    require(implicit_audio == explicit_audio,
            "zero Hall Mod Depth must preserve the default output exactly");
    double difference_energy = 0.0;
    for (std::size_t index = 0U; index < modulated_audio.size(); ++index) {
        require(std::isfinite(modulated_audio[index]),
                "maximum project Hall Mod Depth must keep output finite");
        const double difference = modulated_audio[index] - implicit_audio[index];
        difference_energy += difference * difference;
    }
    require(difference_energy > 1.0e-6,
            "project Hall Mod Depth must change the wet reverb tail");

    tabletfx::HallReverbParameters bounded = base;
    bounded.modulation_depth_percent = 150.0F;
    maximum_depth.configure(bounded);
    require(maximum_depth.parameters().modulation_depth_percent == 100.0F,
            "Hall Mod Depth above range must clamp to 100 percent");
    bounded.modulation_depth_percent = -1.0F;
    maximum_depth.configure(bounded);
    require(maximum_depth.parameters().modulation_depth_percent == 0.0F,
            "Hall Mod Depth below range must clamp to zero");
    bounded.modulation_depth_percent =
        std::numeric_limits<float>::quiet_NaN();
    maximum_depth.configure(bounded);
    require(maximum_depth.parameters().modulation_depth_percent == 0.0F,
            "non-finite Hall Mod Depth must fall back to zero");

    auto dry_parameters = base;
    dry_parameters.mix = 0.0F;
    tabletfx::HallReverb dry(48000.0F, 1U, dry_parameters);
    dry_parameters.modulation_depth_percent = 100.0F;
    tabletfx::HallReverb dry_modulated(48000.0F, 1U, dry_parameters);
    auto dry_input = source;
    auto dry_output = source;
    dry.process(dry_input, 1U);
    dry_modulated.process(dry_output, 1U);
    require(dry_input == source && dry_output == source,
            "Hall Mod Depth must not delay or color the dry path");

    tabletfx::HallReverb contiguous(44100.0F, 2U, base);
    tabletfx::HallReverb partitioned(44100.0F, 2U, base);
    std::vector<float> stereo_source(12037U * 2U);
    for (std::size_t frame = 0U; frame < stereo_source.size() / 2U; ++frame) {
        const float sample = 0.25F * std::sin(0.019F * static_cast<float>(frame));
        stereo_source[frame * 2U] = sample;
        stereo_source[frame * 2U + 1U] = -0.6F * sample;
    }
    auto whole = stereo_source;
    auto split = stereo_source;
    contiguous.process(std::span<float>(whole.data(), 137U * 2U), 2U);
    partitioned.process(std::span<float>(split.data(), 137U * 2U), 2U);
    auto switch_on = base;
    switch_on.modulation_depth_percent = 100.0F;
    contiguous.configure(switch_on);
    partitioned.configure(switch_on);
    contiguous.process(std::span<float>(whole.data() + 137U * 2U,
                                       whole.size() - 137U * 2U), 2U);
    constexpr std::array<std::size_t, 6U> block_sizes{1U, 17U, 3U, 64U, 11U, 29U};
    std::size_t frame = 137U;
    std::size_t block = 0U;
    while (frame < split.size() / 2U) {
        const std::size_t count = std::min(block_sizes[block % block_sizes.size()],
                                           split.size() / 2U - frame);
        partitioned.process(std::span<float>(split.data() + frame * 2U,
                                             count * 2U), 2U);
        frame += count;
        ++block;
    }
    require(whole == split,
            "Hall Mod Depth smoothing and LFO phase must be callback-partition invariant");
}

void test_project_mod_depth_processing_does_not_allocate() {
    tabletfx::HallReverbParameters parameters;
    parameters.modulation_depth_percent = 100.0F;
    parameters.dispersion_enabled = true;
    tabletfx::HallReverb reverb(48000.0F, 2U, parameters);
    std::array<float, 1024U> audio{};
    for (std::size_t sample = 0U; sample < audio.size(); ++sample) {
        audio[sample] = 0.2F * std::sin(0.031F * static_cast<float>(sample));
    }
    const auto before = allocation_count.load(std::memory_order_relaxed);
    reverb.process(audio, 2U);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(before == after,
            "active Hall Mod Depth processing must not allocate");
}

void test_wet_ducking_reduces_reverb_and_recovers_after_phrases() {
    tabletfx::HallReverbParameters plain_parameters;
    plain_parameters.pre_delay_ms = 0.0F;
    plain_parameters.mix = 1.0F;
    plain_parameters.decay_seconds = 3.2F;
    plain_parameters.ducking_enabled = false;
    auto ducked_parameters = plain_parameters;
    ducked_parameters.ducking_enabled = true;
    ducked_parameters.ducking_threshold_db = -36.0F;
    ducked_parameters.ducking_amount_db = 18.0F;
    ducked_parameters.ducking_attack_ms = 2.0F;
    ducked_parameters.ducking_release_ms = 60.0F;

    tabletfx::HallReverb plain(48000.0F, 1, plain_parameters);
    tabletfx::HallReverb ducked(48000.0F, 1, ducked_parameters);
    std::vector<float> plain_audio(32000, 0.0F);
    for (std::size_t frame = 0; frame < 8000; ++frame) {
        plain_audio[frame] = 0.25F * std::sin(0.037F * static_cast<float>(frame));
    }
    auto ducked_audio = plain_audio;
    plain.process(plain_audio, 1);
    ducked.process(ducked_audio, 1);

    const double plain_play_energy = energy(plain_audio, 1, 6000, 8000);
    const double ducked_play_energy = energy(ducked_audio, 1, 6000, 8000);
    require(ducked_play_energy < plain_play_energy * 0.1,
            "ducking must reduce the complete wet reverb while the input is above threshold");

    const double plain_early_tail = energy(plain_audio, 1, 9000, 11000);
    const double ducked_early_tail = energy(ducked_audio, 1, 9000, 11000);
    const double plain_late_tail = energy(plain_audio, 1, 20000, 24000);
    const double ducked_late_tail = energy(ducked_audio, 1, 20000, 24000);
    require(plain_early_tail > 1.0e-8 && plain_late_tail > 1.0e-8,
            "reference Hall reverb should retain measurable tail energy");
    require(ducked_late_tail / plain_late_tail >
                (ducked_early_tail / plain_early_tail) * 5.0,
            "the wet reverb should recover as the input envelope releases between phrases");
}

void test_wet_ducking_is_stereo_linked_and_keeps_dry_path_immediate() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.ducking_enabled = true;
    parameters.ducking_threshold_db = -6.0F;
    parameters.ducking_amount_db = 18.0F;
    parameters.ducking_attack_ms = 1.0F;
    parameters.ducking_release_ms = 100.0F;

    tabletfx::HallReverb left_only(48000.0F, 2, parameters);
    tabletfx::HallReverb linked(48000.0F, 2, parameters);
    std::vector<float> quiet_right(12000 * 2, 0.0F);
    auto loud_right = quiet_right;
    for (std::size_t frame = 0; frame < 12000; ++frame) {
        const float wave = std::sin(0.041F * static_cast<float>(frame));
        quiet_right[frame * 2] = 0.2F * wave;
        loud_right[frame * 2] = 0.2F * wave;
        loud_right[frame * 2 + 1] = 0.9F * wave;
    }
    left_only.process(quiet_right, 2);
    linked.process(loud_right, 2);
    require(energy(loud_right, 2, 2500, 12000, 0) <
                energy(quiet_right, 2, 2500, 12000, 0) * 0.2,
            "a loud right channel must duck the shared stereo wet output, including left");

    parameters.mix = 0.35F;
    tabletfx::HallReverb dry_path(48000.0F, 1, parameters);
    std::array<float, 8> impulse{};
    impulse[0] = 0.4F;
    dry_path.process(impulse, 1);
    require(std::abs(impulse[0] - 0.4F * (1.0F - parameters.mix)) < 1.0e-6F,
            "wet ducking must leave the immediate dry signal path without added latency");
}

void test_ducking_state_clears_on_no_tail_bypass_and_spills_when_enabled() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 0.5F;
    parameters.ducking_enabled = true;
    parameters.ducking_threshold_db = -36.0F;
    parameters.ducking_amount_db = 18.0F;
    parameters.ducking_attack_ms = 2.0F;
    parameters.ducking_release_ms = 60.0F;

    tabletfx::HallReverb no_tails(48000.0F, 1, parameters);
    std::array<float, 2048> loud{};
    for (std::size_t frame = 0; frame < loud.size(); ++frame) {
        loud[frame] = 0.25F * std::sin(0.05F * static_cast<float>(frame));
    }
    no_tails.process(loud, 1);
    std::array<float, 64> bypass_audio{};
    bypass_audio.fill(0.125F);
    const auto dry_copy = bypass_audio;
    no_tails.process_bypassed(bypass_audio, 1);
    require(bypass_audio == dry_copy,
            "disabled spillover must clear the reverb and preserve bypassed dry audio");

    std::array<float, 256> quiet_after_reset{};
    quiet_after_reset.fill(0.01F);
    auto fresh_quiet = quiet_after_reset;
    no_tails.process(quiet_after_reset, 1);
    tabletfx::HallReverb fresh(48000.0F, 1, parameters);
    fresh.process(fresh_quiet, 1);
    require(quiet_after_reset == fresh_quiet,
            "reset-on-bypass must clear the detector envelope as well as the reverb tail");

    parameters.spillover = true;
    tabletfx::HallReverb with_tails(48000.0F, 1, parameters);
    std::array<float, 8192> excitation{};
    excitation[0] = 0.8F;
    with_tails.process(excitation, 1);
    std::array<float, 8192> tail{};
    with_tails.process_bypassed(tail, 1);
    require(std::any_of(tail.begin(), tail.end(), [](float sample) {
                return std::abs(sample) > 1.0e-7F;
            }),
            "enabled spillover must preserve a measurable wet tail through ducking");
}

void test_project_global_mix_offset() {
    tabletfx::HallReverbParameters project_parameters;
    project_parameters.pre_delay_ms = 0.0F;
    project_parameters.mix = 0.35F;
    project_parameters.global_mix_enabled = true;
    project_parameters.global_mix_offset = 10.0F;
    tabletfx::HallReverb project(48000.0F, 1, project_parameters);

    auto equivalent_parameters = project_parameters;
    equivalent_parameters.mix = 0.45F;
    equivalent_parameters.global_mix_enabled = false;
    equivalent_parameters.global_mix_offset = 0.0F;
    tabletfx::HallReverb equivalent(48000.0F, 1, equivalent_parameters);

    std::vector<float> project_audio(4096, 0.0F);
    for (std::size_t index = 0; index < 320; ++index) {
        project_audio[index] = 0.6F * std::sin(0.037F * static_cast<float>(index));
    }
    auto equivalent_audio = project_audio;
    project.process(project_audio, 1);
    equivalent.process(equivalent_audio, 1);
    require(project_audio == equivalent_audio,
            "enabled project Global Mix should match its equivalent static Mix");
    require(project.parameters().mix == 0.35F &&
                project.parameters().global_mix_offset == 10.0F,
            "project Global Mix must retain base Mix and its offset separately");

    project_parameters.global_mix_enabled = false;
    auto base_only_parameters = project_parameters;
    base_only_parameters.global_mix_offset = 0.0F;
    tabletfx::HallReverb base_only(48000.0F, 1, base_only_parameters);
    tabletfx::HallReverb offset_disabled(48000.0F, 1, project_parameters);
    std::vector<float> base_audio(2048, 0.0F);
    for (std::size_t index = 0; index < 240; ++index) {
        base_audio[index] = 0.5F * std::sin(0.029F * static_cast<float>(index));
    }
    auto offset_audio = base_audio;
    base_only.process(base_audio, 1);
    offset_disabled.process(offset_audio, 1);
    require(base_audio == offset_audio,
            "disabled project Global Mix must ignore a stored offset");

    project_parameters.mix = 0.95F;
    project_parameters.global_mix_enabled = true;
    project_parameters.global_mix_offset = 50.0F;
    tabletfx::HallReverb clamped_wet(48000.0F, 1, project_parameters);
    auto full_wet_parameters = project_parameters;
    full_wet_parameters.mix = 1.0F;
    full_wet_parameters.global_mix_enabled = false;
    full_wet_parameters.global_mix_offset = 0.0F;
    tabletfx::HallReverb full_wet(48000.0F, 1, full_wet_parameters);
    std::vector<float> clamped_audio(2048, 0.0F);
    clamped_audio[0] = 0.75F;
    auto full_wet_audio = clamped_audio;
    clamped_wet.process(clamped_audio, 1);
    full_wet.process(full_wet_audio, 1);
    require(clamped_audio == full_wet_audio,
            "positive project Global Mix must clamp effective Mix to 100 percent");

    project_parameters.mix = 0.05F;
    project_parameters.global_mix_offset = -50.0F;
    tabletfx::HallReverb clamped_dry(48000.0F, 1, project_parameters);
    auto full_dry_parameters = project_parameters;
    full_dry_parameters.mix = 0.0F;
    full_dry_parameters.global_mix_enabled = false;
    full_dry_parameters.global_mix_offset = 0.0F;
    tabletfx::HallReverb full_dry(48000.0F, 1, full_dry_parameters);
    std::vector<float> clamped_dry_audio(1024, 0.0F);
    clamped_dry_audio[0] = 0.75F;
    auto full_dry_audio = clamped_dry_audio;
    clamped_dry.process(clamped_dry_audio, 1);
    full_dry.process(full_dry_audio, 1);
    require(clamped_dry_audio == full_dry_audio,
            "negative project Global Mix must clamp effective Mix to 0 percent");
}

void test_dry_path_and_wet_predelay() {
    tabletfx::HallReverbParameters parameters;
    parameters.mix = 0.0F;
    parameters.pre_delay_ms = 120.0F;
    tabletfx::HallReverb dry(48000.0F, 1, parameters);
    std::array<float, 48> samples{};
    samples[0] = 0.375F;
    samples[17] = -0.125F;
    const auto original = samples;
    dry.process(samples, 1);
    require(samples == original,
            "mix=0 must preserve the dry path sample-for-sample with no added latency");

    parameters.mix = 1.0F;
    parameters.pre_delay_ms = 0.0F;
    tabletfx::HallReverb no_predelay(48000.0F, 1, parameters);
    std::vector<float> direct_wet(48000, 0.0F);
    direct_wet[0] = 1.0F;
    no_predelay.process(direct_wet, 1);
    const auto onset_without = first_nonzero(direct_wet);
    require(onset_without > 2000 && onset_without < 2600,
            "Hall wet response should begin after its first comb delay");

    parameters.pre_delay_ms = 20.0F;
    tabletfx::HallReverb delayed(48000.0F, 1, parameters);
    std::vector<float> predelayed(48000, 0.0F);
    predelayed[0] = 1.0F;
    delayed.process(predelayed, 1);
    const auto onset_with = first_nonzero(predelayed);
    require(onset_with >= onset_without + 959 && onset_with <= onset_without + 961,
            "wet onset should move by approximately the configured 20 ms predelay");
}

void test_decay_and_damping_change_the_tail() {
    tabletfx::HallReverbParameters short_parameters;
    short_parameters.decay_seconds = 0.6F;
    short_parameters.pre_delay_ms = 0.0F;
    short_parameters.mix = 1.0F;
    tabletfx::HallReverb short_hall(48000.0F, 1, short_parameters);
    auto long_parameters = short_parameters;
    long_parameters.decay_seconds = 4.0F;
    tabletfx::HallReverb long_hall(48000.0F, 1, long_parameters);
    std::vector<float> short_tail(48000 * 4, 0.0F);
    std::vector<float> long_tail(short_tail.size(), 0.0F);
    short_tail[0] = 0.8F;
    long_tail[0] = 0.8F;
    short_hall.process(short_tail, 1);
    long_hall.process(long_tail, 1);
    const double short_energy = energy(short_tail, 1, 48000, 96000);
    const double long_energy = energy(long_tail, 1, 48000, 96000);
    require(long_energy > short_energy * 1.5,
            "long Hall decay should retain materially more late energy");

    tabletfx::HallReverbParameters dark_parameters;
    dark_parameters.decay_seconds = 3.0F;
    dark_parameters.pre_delay_ms = 0.0F;
    dark_parameters.damping_hz = 700.0F;
    dark_parameters.mix = 1.0F;
    tabletfx::HallReverb dark(48000.0F, 1, dark_parameters);
    auto bright_parameters = dark_parameters;
    bright_parameters.damping_hz = 14000.0F;
    tabletfx::HallReverb bright(48000.0F, 1, bright_parameters);
    std::vector<float> bright_signal(48000, 0.0F);
    for (std::size_t frame = 0; frame < 240; ++frame) {
        bright_signal[frame] = 0.7F * std::sin(6.28318530718F * 7000.0F *
                                                static_cast<float>(frame) / 48000.0F);
    }
    auto dark_signal = bright_signal;
    dark.process(dark_signal, 1);
    bright.process(bright_signal, 1);
    const double dark_energy = energy(dark_signal, 1, 12000, 24000);
    const double bright_energy = energy(bright_signal, 1, 12000, 24000);
    require(bright_energy > dark_energy * 1.5,
            "higher damping frequency should preserve more high-frequency tail");
}

void test_stereo_isolation_reset_and_channel_guard() {
    tabletfx::HallReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.hall_size_percent = 150.0F;
    parameters.low_eq_db = 6.0F;
    parameters.high_eq_db = -4.0F;
    tabletfx::HallReverb reverb(48000.0F, 2, parameters);
    std::vector<float> stereo(8192 * 2, 0.0F);
    stereo[0] = 0.5F;
    reverb.process(stereo, 2);
    for (std::size_t frame = 0; frame < stereo.size() / 2; ++frame) {
        require(stereo[frame * 2 + 1] == 0.0F,
                "left reverb input must not leak into the independent right channel");
    }
    require(std::any_of(stereo.begin(), stereo.end(), [](float value) { return value != 0.0F; }),
            "left input should produce a Hall reverb tail");

    reverb.reset();
    std::array<float, 256> silence{};
    reverb.process(silence, 2);
    require(std::all_of(silence.begin(), silence.end(), [](float value) { return value == 0.0F; }),
            "reset must clear predelay, comb, diffuser, and filter state");

    std::array<float, 6> unchanged{1.0F, 2.0F, 3.0F, 4.0F, 5.0F, 6.0F};
    const auto before = unchanged;
    reverb.process(unchanged, 3);
    require(unchanged == before, "unsupported layouts must leave caller audio unchanged");
}

void test_block_partition_parameter_smoothing_and_invalid_audio() {
    tabletfx::HallReverbParameters parameters;
    parameters.decay_seconds = 2.4F;
    parameters.pre_delay_ms = 12.25F;
    parameters.damping_hz = 4600.0F;
    parameters.low_cut_hz = 80.0F;
    parameters.mix = 0.4F;
    tabletfx::HallReverb contiguous(44100.0F, 2, parameters);
    tabletfx::HallReverb partitioned(44100.0F, 2, parameters);
    std::vector<float> source(1603 * 2);
    for (std::size_t frame = 0; frame < source.size() / 2; ++frame) {
        const float sample = 0.6F * std::sin(0.021F * static_cast<float>(frame));
        source[frame * 2] = sample;
        source[frame * 2 + 1] = -0.4F * sample;
    }
    auto whole = source;
    auto split = source;
    contiguous.process(std::span<float>(whole.data(), 173 * 2), 2);
    partitioned.process(std::span<float>(split.data(), 173 * 2), 2);

    parameters.decay_seconds = 5.0F;
    parameters.pre_delay_ms = 23.75F;
    parameters.damping_hz = 10000.0F;
    parameters.mix = 0.7F;
    contiguous.configure(parameters);
    partitioned.configure(parameters);

    contiguous.process(std::span<float>(whole.data() + 173 * 2, whole.size() - 173 * 2), 2);
    constexpr std::array<std::size_t, 7> block_sizes{1, 9, 31, 3, 121, 17, 5};
    std::size_t frame_offset = 173;
    std::size_t block_index = 0;
    while (frame_offset < split.size() / 2) {
        const auto count = std::min(block_sizes[block_index % block_sizes.size()],
                                    split.size() / 2 - frame_offset);
        partitioned.process(
            std::span<float>(split.data() + frame_offset * 2, count * 2), 2);
        frame_offset += count;
        ++block_index;
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - split[index]) < 1.0e-6F,
                "variable block sizes changed the Hall reverb result");
    }

    std::array<float, 12> invalid{
        std::numeric_limits<float>::quiet_NaN(), std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(), 8.0F, -8.0F, 0.75F, -0.75F, 0.0F, 0.0F, 0.0F};
    contiguous.process(invalid, 2);
    require(std::all_of(invalid.begin(), invalid.end(), [](float value) {
                return std::isfinite(value);
            }),
            "non-finite and extreme input must not produce non-finite output");
}

void test_process_does_not_allocate() {
    tabletfx::HallReverbParameters parameters;
    parameters.spillover = true;
    parameters.ducking_enabled = true;
    parameters.low_eq_db = 6.0F;
    parameters.high_eq_db = -3.0F;
    parameters.dispersion_enabled = true;
    tabletfx::HallReverb reverb(48000.0F, 2, parameters);
    std::array<float, 1024> audio{};
    for (std::size_t frame = 0; frame < audio.size() / 2; ++frame) {
        audio[frame * 2] = 0.2F;
        audio[frame * 2 + 1] = -0.1F;
    }
    const auto before = allocation_count.load(std::memory_order_relaxed);
    reverb.process(audio, 2);
    parameters.hall_size_percent = 150.0F;
    reverb.configure(parameters);
    reverb.process(audio, 2);
    reverb.process_bypassed(audio, 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Hall reverb processing allocated memory");
}

void test_bypass_spillover() {
    tabletfx::HallReverbParameters parameters;
    parameters.decay_seconds = 1.8F;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 0.55F;
    auto tails_parameters = parameters;
    tails_parameters.spillover = true;
    tabletfx::HallReverb no_tails(48000.0F, 1, parameters);
    tabletfx::HallReverb tails(48000.0F, 1, tails_parameters);
    tabletfx::HallReverb partitioned(48000.0F, 1, tails_parameters);
    tabletfx::HallReverb dry_input(48000.0F, 1, tails_parameters);
    tabletfx::HallReverb reenabled(48000.0F, 1, tails_parameters);
    reverb_test_support::verify_bypass_spillover(
        no_tails, tails, partitioned, dry_input, reenabled, "Hall reverb");
}

void test_invalid_constructor_inputs_are_rejected() {
    bool rate_rejected = false;
    try {
        tabletfx::HallReverb invalid_rate(1000.0F, 1);
    } catch (const std::invalid_argument&) {
        rate_rejected = true;
    }
    require(rate_rejected, "unsupported sample rate must be rejected before allocation");

    bool channels_rejected = false;
    try {
        tabletfx::HallReverb invalid_channels(48000.0F, 3);
    } catch (const std::invalid_argument&) {
        channels_rejected = true;
    }
    require(channels_rejected, "unsupported channel layout must be rejected before allocation");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_owned_memory();
        test_default_matches_pre_size_legacy_reference();
        test_hall_size_default_identity_and_bounded_reflection_timing();
        test_hall_size_smoothing_is_callback_partition_invariant();
        test_project_wet_eq_is_neutral_and_only_changes_reflections();
        test_project_wet_eq_is_frequency_selective();
        test_project_wet_eq_mid_tail_activation_reseeds_each_channel();
        test_diffuse_default_and_range_change_only_wet_response();
        test_diffuse_smoothing_is_callback_partition_invariant();
        test_project_dispersion_is_default_off_wet_only_and_partition_invariant();
        test_project_mod_depth_is_default_off_wet_only_and_partition_invariant();
        test_project_mod_depth_processing_does_not_allocate();
        test_wet_ducking_reduces_reverb_and_recovers_after_phrases();
        test_wet_ducking_is_stereo_linked_and_keeps_dry_path_immediate();
        test_ducking_state_clears_on_no_tail_bypass_and_spills_when_enabled();
        test_project_global_mix_offset();
        test_dry_path_and_wet_predelay();
        test_decay_and_damping_change_the_tail();
        test_stereo_isolation_reset_and_channel_guard();
        test_block_partition_parameter_smoothing_and_invalid_audio();
        test_bypass_spillover();
        test_process_does_not_allocate();
        test_invalid_constructor_inputs_are_rejected();
        std::cout << "All Hall reverb tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Hall reverb test failure: " << error.what() << '\n';
        return 1;
    }
}
