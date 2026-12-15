#include "tabletfx/effects.hpp"
#include "reverb_bypass_test_helpers.hpp"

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
    if (!condition) throw std::runtime_error(message);
}

std::size_t first_nonzero(const std::vector<float>& audio) {
    for (std::size_t index = 0; index < audio.size(); ++index) {
        if (std::abs(audio[index]) > 1.0e-7F) return index;
    }
    return audio.size();
}

double energy(std::span<const float> audio, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        for (std::size_t channel = 0; channel < channels; ++channel) {
            const double sample = audio[frame * channels + channel];
            total += sample * sample;
        }
    }
    return total;
}

void test_defaults_bounds_and_owned_memory() {
    tabletfx::RoomReverb reverb(48000.0F, 2);
    const auto parameters = reverb.parameters();
    require(parameters.size == tabletfx::RoomSize::small &&
                parameters.room_size_percent == 100.0F &&
                parameters.decay_seconds == 0.8F && parameters.pre_delay_ms == 10.0F &&
                parameters.damping_hz == 6000.0F && parameters.mix == 0.2F &&
                parameters.level_db == 0.0F && parameters.diffuse_percent == 68.0F &&
                parameters.low_eq_db == 0.0F && parameters.high_eq_db == 0.0F &&
                !parameters.frequency_dependent_decay &&
                parameters.crossover_hz == 500.0F &&
                parameters.low_freq_time_seconds == 0.8F &&
                parameters.high_freq_time_seconds == 0.8F &&
                !parameters.dispersion_enabled &&
                parameters.tail_mode == tabletfx::RoomReverbTailMode::off,
            "room reverb defaults changed unexpectedly");
    require(reverb.id() == "room-reverb", "room reverb id changed unexpectedly");
    require(reverb.memory_bytes() > sizeof(reverb) && reverb.memory_bytes() < 200000,
            "stereo room reverb memory should stay fixed and below 200 kB at 48 kHz");

    tabletfx::RoomReverbParameters extreme;
    extreme.size = tabletfx::RoomSize::large;
    extreme.room_size_percent = 0.0F;
    extreme.decay_seconds = 100.0F;
    extreme.pre_delay_ms = 1000.0F;
    extreme.damping_hz = 100000.0F;
    extreme.mix = 4.0F;
    extreme.level_db = 100.0F;
    extreme.low_eq_db = -100.0F;
    extreme.high_eq_db = 100.0F;
    extreme.frequency_dependent_decay = true;
    extreme.crossover_hz = 100000.0F;
    extreme.low_freq_time_seconds = -10.0F;
    extreme.high_freq_time_seconds = 100.0F;
    extreme.tail_mode = static_cast<tabletfx::RoomReverbTailMode>(255);
    extreme.gate_threshold_db = 20.0F;
    extreme.gate_attenuation_db = -200.0F;
    extreme.gate_hysteresis_db = 50.0F;
    extreme.gate_attack_ms = -1.0F;
    extreme.gate_hold_ms = 6000.0F;
    extreme.gate_release_ms = -1.0F;
    reverb.configure(extreme);
    const auto bounded = reverb.parameters();
    require(bounded.size == tabletfx::RoomSize::large &&
                bounded.room_size_percent == 50.0F && bounded.decay_seconds == 8.0F &&
                bounded.pre_delay_ms == 80.0F && bounded.damping_hz == 18000.0F &&
                bounded.mix == 1.0F && bounded.level_db == 12.0F &&
                bounded.low_eq_db == -12.0F && bounded.high_eq_db == 12.0F &&
                bounded.frequency_dependent_decay && bounded.crossover_hz == 8000.0F &&
                bounded.low_freq_time_seconds == 0.15F &&
                bounded.high_freq_time_seconds == 8.0F &&
                bounded.tail_mode == tabletfx::RoomReverbTailMode::off &&
                bounded.gate_threshold_db == 0.0F &&
                bounded.gate_attenuation_db == -96.0F &&
                bounded.gate_hysteresis_db == 24.0F &&
                bounded.gate_attack_ms == 0.0F &&
                bounded.gate_hold_ms == 5000.0F &&
                bounded.gate_release_ms == 0.0F,
            "room reverb controls were not clamped to their documented limits");

    tabletfx::RoomReverbParameters invalid;
    invalid.size = static_cast<tabletfx::RoomSize>(255);
    invalid.room_size_percent = std::numeric_limits<float>::quiet_NaN();
    invalid.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    invalid.pre_delay_ms = std::numeric_limits<float>::infinity();
    invalid.damping_hz = -std::numeric_limits<float>::infinity();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.level_db = std::numeric_limits<float>::infinity();
    invalid.low_eq_db = std::numeric_limits<float>::quiet_NaN();
    invalid.high_eq_db = std::numeric_limits<float>::infinity();
    invalid.crossover_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.low_freq_time_seconds = std::numeric_limits<float>::infinity();
    invalid.high_freq_time_seconds = std::numeric_limits<float>::quiet_NaN();
    reverb.configure(invalid);
    const auto safe = reverb.parameters();
    require(safe.size == tabletfx::RoomSize::small &&
                safe.room_size_percent == 100.0F && safe.decay_seconds == 0.8F &&
                safe.pre_delay_ms == 10.0F && safe.damping_hz == 6000.0F &&
                safe.mix == 0.2F && safe.level_db == 0.0F &&
                safe.diffuse_percent == 68.0F && safe.low_eq_db == 0.0F &&
                safe.high_eq_db == 0.0F && !safe.frequency_dependent_decay &&
                safe.crossover_hz == 500.0F && safe.low_freq_time_seconds == 0.8F &&
                safe.high_freq_time_seconds == 0.8F,
            "non-finite room reverb controls must fall back to defaults");
}

void test_project_room_size_shortens_reflections_without_extra_storage() {
    const auto check_size_curve = [](tabletfx::RoomSize size) {
        tabletfx::RoomReverbParameters half_parameters;
        half_parameters.size = size;
        half_parameters.pre_delay_ms = 0.0F;
        half_parameters.mix = 1.0F;
        half_parameters.diffuse_percent = 0.0F;
        half_parameters.room_size_percent = 50.0F;
        tabletfx::RoomReverbParameters middle_parameters = half_parameters;
        middle_parameters.room_size_percent = 75.0F;
        tabletfx::RoomReverbParameters full_parameters = half_parameters;
        full_parameters.room_size_percent = 100.0F;

        tabletfx::RoomReverb half_size(48000.0F, 1, half_parameters);
        tabletfx::RoomReverb three_quarter_size(48000.0F, 1, middle_parameters);
        tabletfx::RoomReverb full_size(48000.0F, 1, full_parameters);
        require(half_size.memory_bytes() == three_quarter_size.memory_bytes() &&
                    three_quarter_size.memory_bytes() == full_size.memory_bytes(),
                "Room Size must reuse preallocated comb storage for either room mode");

        std::vector<float> half_size_impulse(6000, 0.0F);
        std::vector<float> three_quarter_impulse(6000, 0.0F);
        std::vector<float> full_size_impulse(6000, 0.0F);
        half_size_impulse[0] = 0.5F;
        three_quarter_impulse[0] = 0.5F;
        full_size_impulse[0] = 0.5F;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        half_size.process(half_size_impulse, 1);
        three_quarter_size.process(three_quarter_impulse, 1);
        full_size.process(full_size_impulse, 1);
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);

        const auto half_first = first_nonzero(half_size_impulse);
        const auto three_quarter_first = first_nonzero(three_quarter_impulse);
        const auto full_first = first_nonzero(full_size_impulse);
        require(half_first < three_quarter_first &&
                    three_quarter_first < full_first,
                "higher Room Size settings must lengthen the first comb reflection");
        require(allocations_before == allocations_after &&
                    std::all_of(half_size_impulse.begin(), half_size_impulse.end(),
                                [](float sample) { return std::isfinite(sample); }) &&
                    std::all_of(three_quarter_impulse.begin(),
                                three_quarter_impulse.end(),
                                [](float sample) { return std::isfinite(sample); }) &&
                    std::all_of(full_size_impulse.begin(), full_size_impulse.end(),
                                [](float sample) { return std::isfinite(sample); }),
                "Room Size processing must stay finite and allocation-free");
    };
    check_size_curve(tabletfx::RoomSize::small);
    check_size_curve(tabletfx::RoomSize::large);

    tabletfx::RoomReverbParameters active_parameters;
    active_parameters.pre_delay_ms = 0.0F;
    active_parameters.mix = 1.0F;
    active_parameters.room_size_percent = 100.0F;
    tabletfx::RoomReverb active(48000.0F, 1, active_parameters);
    tabletfx::RoomReverb control(48000.0F, 1, active_parameters);
    std::array<float, 512> excitation{};
    excitation[0] = 0.5F;
    auto control_excitation = excitation;
    active.process(excitation, 1);
    control.process(control_excitation, 1);
    active_parameters.room_size_percent = 50.0F;
    active.configure(active_parameters);
    std::array<float, 4096> active_tail{};
    std::array<float, 4096> control_tail{};
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    active.process(active_tail, 1);
    control.process(control_tail, 1);
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    require(active_tail != control_tail && allocations_before == allocations_after,
            "changing Room Size reconfigures an active tail without callback allocation");

    tabletfx::RoomReverbParameters implicit_default_parameters;
    tabletfx::RoomReverbParameters explicit_default_parameters;
    explicit_default_parameters.room_size_percent = 100.0F;
    tabletfx::RoomReverb default_room(48000.0F, 1, implicit_default_parameters);
    tabletfx::RoomReverb explicit_default_room(48000.0F, 1,
                                               explicit_default_parameters);
    std::array<float, 4096> default_audio{};
    default_audio[0] = 0.75F;
    auto explicit_default_audio = default_audio;
    default_room.process(default_audio, 1);
    explicit_default_room.process(explicit_default_audio, 1);
    require(default_audio == explicit_default_audio,
            "implicit and explicit 100 percent Room Size must match bit-exactly");
}

void test_frequency_dependent_decay_controls_low_and_high_tails() {
    const auto render_tone_tail = [](float frequency_hz, float low_time_seconds,
                                    float high_time_seconds) {
        tabletfx::RoomReverbParameters parameters;
        parameters.pre_delay_ms = 0.0F;
        parameters.decay_seconds = 0.8F;
        parameters.damping_hz = 18000.0F;
        parameters.mix = 1.0F;
        parameters.frequency_dependent_decay = true;
        parameters.crossover_hz = 500.0F;
        parameters.low_freq_time_seconds = low_time_seconds;
        parameters.high_freq_time_seconds = high_time_seconds;
        tabletfx::RoomReverb reverb(48000.0F, 1, parameters);
        std::vector<float> audio(57600, 0.0F);
        for (std::size_t frame = 0; frame < 4096; ++frame) {
            audio[frame] = 0.2F * std::sin(
                6.28318530718F * frequency_hz * static_cast<float>(frame) / 48000.0F);
        }
        reverb.process(audio, 1);
        return audio;
    };
    const auto late_energy = [](const std::vector<float>& audio) {
        return energy(audio, 1, 36000, 48000);
    };

    const auto low_long = render_tone_tail(150.0F, 3.0F, 0.18F);
    const auto low_short = render_tone_tail(150.0F, 0.18F, 3.0F);
    const auto high_long = render_tone_tail(4000.0F, 0.18F, 3.0F);
    const auto high_short = render_tone_tail(4000.0F, 3.0F, 0.18F);
    require(late_energy(low_long) > late_energy(low_short) * 20.0,
            "Low Freq Time must control the low-band reverb tail independently");
    require(late_energy(high_long) > late_energy(high_short) * 20.0,
            "High Freq Time must control the high-band reverb tail independently");
}

void test_equal_frequency_decay_matches_legacy_and_ramps_by_partition() {
    tabletfx::RoomReverbParameters legacy_parameters;
    legacy_parameters.pre_delay_ms = 0.0F;
    legacy_parameters.mix = 1.0F;
    tabletfx::RoomReverbParameters multiband_parameters = legacy_parameters;
    multiband_parameters.frequency_dependent_decay = true;
    multiband_parameters.low_freq_time_seconds = legacy_parameters.decay_seconds;
    multiband_parameters.high_freq_time_seconds = legacy_parameters.decay_seconds;
    tabletfx::RoomReverb legacy(48000.0F, 2, legacy_parameters);
    tabletfx::RoomReverb equal_bands(48000.0F, 2, multiband_parameters);
    std::vector<float> input(24000, 0.0F);
    for (std::size_t index = 0; index < input.size(); ++index) {
        input[index] = 0.2F * std::sin(0.017F * static_cast<float>(index));
    }
    auto expected = input;
    auto actual = input;
    legacy.process(expected, 2);
    equal_bands.process(actual, 2);
    for (std::size_t index = 0; index < expected.size(); ++index) {
        require(std::abs(expected[index] - actual[index]) < 1.0e-6F,
                "equal Low/High Freq Time must preserve the legacy Room response");
    }

    tabletfx::RoomReverbParameters changed = multiband_parameters;
    changed.low_freq_time_seconds = 3.0F;
    changed.high_freq_time_seconds = 0.18F;
    changed.crossover_hz = 720.0F;
    tabletfx::RoomReverb contiguous(48000.0F, 2, multiband_parameters);
    tabletfx::RoomReverb partitioned(48000.0F, 2, multiband_parameters);
    std::vector<float> seed(8192, 0.0F);
    seed[0] = 0.7F;
    seed[1] = -0.3F;
    auto partitioned_seed = seed;
    contiguous.process(seed, 2);
    partitioned.process(partitioned_seed, 2);
    contiguous.configure(changed);
    partitioned.configure(changed);
    std::vector<float> whole(24000, 0.0F);
    for (std::size_t index = 0; index < whole.size(); ++index) {
        whole[index] = 0.1F * std::cos(0.011F * static_cast<float>(index));
    }
    auto chunks = whole;
    contiguous.process(whole, 2);
    std::size_t offset = 0U;
    for (const std::size_t frames : {1U, 13U, 127U, 511U, 1024U}) {
        const std::size_t samples = std::min(frames * 2U, chunks.size() - offset);
        partitioned.process(std::span<float>(chunks).subspan(offset, samples), 2);
        offset += samples;
        if (offset == chunks.size()) break;
    }
    if (offset < chunks.size()) {
        partitioned.process(std::span<float>(chunks).subspan(offset), 2);
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - chunks[index]) < 1.0e-6F,
                "frequency-dependent decay ramps must ignore callback partitioning");
    }
    partitioned.reset();
    std::array<float, 256> cleared{};
    partitioned.process(cleared, 2);
    require(std::all_of(cleared.begin(), cleared.end(), [](float sample) {
                return sample == 0.0F;
            }),
            "reset must clear frequency-dependent Room Reverb state");
}

void test_post_reverb_eq_shelves_change_only_the_wet_path() {
    const auto render_impulse = [](float low_eq_db, float high_eq_db) {
        tabletfx::RoomReverbParameters parameters;
        parameters.pre_delay_ms = 0.0F;
        parameters.decay_seconds = 1.8F;
        parameters.mix = 1.0F;
        parameters.low_eq_db = low_eq_db;
        parameters.high_eq_db = high_eq_db;
        tabletfx::RoomReverb reverb(48000.0F, 1, parameters);
        std::vector<float> output(48000, 0.0F);
        output[0] = 1.0F;
        reverb.process(output, 1);
        return output;
    };
    const auto flat = render_impulse(0.0F, 0.0F);
    const auto low_shelf = render_impulse(12.0F, 0.0F);
    const auto high_shelf = render_impulse(0.0F, 12.0F);
    const auto difference_energy = [](const std::vector<float>& left,
                                      const std::vector<float>& right) {
        double result = 0.0;
        for (std::size_t index = 0; index < left.size(); ++index) {
            const double difference = static_cast<double>(left[index]) - right[index];
            result += difference * difference;
        }
        return result;
    };
    require(energy(flat, 1, 0, flat.size()) > 1.0e-5,
            "flat Room Reverb should produce a wet impulse response");
    require(difference_energy(flat, low_shelf) > 1.0e-5 &&
                difference_energy(flat, high_shelf) > 1.0e-5,
            "post-reverb Low EQ and High EQ must independently change the wet response");

    tabletfx::RoomReverbParameters dry_parameters;
    dry_parameters.mix = 0.0F;
    dry_parameters.pre_delay_ms = 0.0F;
    dry_parameters.low_eq_db = 12.0F;
    dry_parameters.high_eq_db = -12.0F;
    tabletfx::RoomReverb dry_reverb(48000.0F, 1, dry_parameters);
    std::vector<float> dry_input(2048);
    for (std::size_t index = 0; index < dry_input.size(); ++index) {
        dry_input[index] = 0.4F * std::sin(0.031F * static_cast<float>(index));
    }
    const auto expected_dry = dry_input;
    dry_reverb.process(dry_input, 1);
    require(dry_input == expected_dry,
            "post-reverb EQ must leave the immediate dry path bit-exact at Mix 0");
}

void test_post_reverb_eq_ramp_is_callback_partition_invariant() {
    tabletfx::RoomReverb contiguous(48000.0F, 2);
    tabletfx::RoomReverb partitioned(48000.0F, 2);
    std::vector<float> seed(4096, 0.0F);
    seed[0] = 0.8F;
    seed[1] = -0.4F;
    auto contiguous_seed = seed;
    auto partitioned_seed = seed;
    contiguous.process(contiguous_seed, 2);
    partitioned.process(partitioned_seed, 2);

    tabletfx::RoomReverbParameters changed;
    changed.low_eq_db = -9.0F;
    changed.high_eq_db = 10.0F;
    contiguous.configure(changed);
    partitioned.configure(changed);
    std::vector<float> whole(12288, 0.0F);
    for (std::size_t index = 0; index < whole.size(); ++index) {
        whole[index] = 0.1F * std::sin(0.013F * static_cast<float>(index));
    }
    auto chunks = whole;
    contiguous.process(whole, 2);
    std::size_t offset = 0U;
    for (const std::size_t frames : {1U, 13U, 127U, 511U, 1024U}) {
        const std::size_t samples = std::min(frames * 2U, chunks.size() - offset);
        partitioned.process(std::span<float>(chunks).subspan(offset, samples), 2);
        offset += samples;
        if (offset == chunks.size()) break;
    }
    if (offset < chunks.size()) {
        partitioned.process(std::span<float>(chunks).subspan(offset), 2);
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - chunks[index]) < 1.0e-6F,
                "post-reverb EQ smoothing must be invariant to callback partitioning");
    }
}

void test_diffuse_bounds_and_changes_wet_response() {
    tabletfx::RoomReverbParameters defaults;
    defaults.pre_delay_ms = 0.0F;
    defaults.mix = 1.0F;
    tabletfx::RoomReverb default_diffusion(48000.0F, 1, defaults);

    auto shallow_parameters = defaults;
    shallow_parameters.diffuse_percent = -1.0F;
    tabletfx::RoomReverb shallow(48000.0F, 1, shallow_parameters);
    require(shallow.parameters().diffuse_percent == 0.0F,
            "Diffuse must clamp to its project-authored lower bound");

    auto dense_parameters = defaults;
    dense_parameters.diffuse_percent = 100.0F;
    tabletfx::RoomReverb dense(48000.0F, 1, dense_parameters);
    require(dense.parameters().diffuse_percent == 90.0F,
            "Diffuse must clamp below the allpass stability limit");

    auto invalid_parameters = defaults;
    invalid_parameters.diffuse_percent = std::numeric_limits<float>::quiet_NaN();
    tabletfx::RoomReverb invalid(48000.0F, 1, invalid_parameters);
    require(invalid.parameters().diffuse_percent == 68.0F,
            "non-finite Diffuse must fall back to the safe default");

    std::vector<float> default_impulse(24000, 0.0F);
    std::vector<float> shallow_impulse(24000, 0.0F);
    std::vector<float> dense_impulse(24000, 0.0F);
    default_impulse[0] = shallow_impulse[0] = dense_impulse[0] = 1.0F;
    default_diffusion.process(default_impulse, 1);
    shallow.process(shallow_impulse, 1);
    dense.process(dense_impulse, 1);
    double shallow_difference = 0.0;
    double dense_difference = 0.0;
    for (std::size_t index = 0; index < default_impulse.size(); ++index) {
        require(std::isfinite(default_impulse[index]) &&
                    std::isfinite(shallow_impulse[index]) &&
                    std::isfinite(dense_impulse[index]),
                "Diffuse extremes must keep the wet response finite");
        const double shallow_delta = default_impulse[index] - shallow_impulse[index];
        const double dense_delta = default_impulse[index] - dense_impulse[index];
        shallow_difference += shallow_delta * shallow_delta;
        dense_difference += dense_delta * dense_delta;
    }
    require(shallow_difference > 1.0e-5 && dense_difference > 1.0e-5,
            "Diffuse must change wet echo density through the existing diffuser stages");
}

void test_diffuse_ramp_is_callback_partition_invariant() {
    tabletfx::RoomReverb contiguous(48000.0F, 2);
    tabletfx::RoomReverb partitioned(48000.0F, 2);
    std::vector<float> seed(4096, 0.0F);
    seed[0] = 0.8F;
    seed[1] = -0.4F;
    auto contiguous_seed = seed;
    auto partitioned_seed = seed;
    contiguous.process(contiguous_seed, 2);
    partitioned.process(partitioned_seed, 2);

    tabletfx::RoomReverbParameters changed;
    changed.diffuse_percent = 0.0F;
    contiguous.configure(changed);
    partitioned.configure(changed);
    std::vector<float> whole(12288, 0.0F);
    for (std::size_t index = 0; index < whole.size(); ++index) {
        whole[index] = 0.1F * std::sin(0.013F * static_cast<float>(index));
    }
    auto chunks = whole;
    contiguous.process(whole, 2);
    std::size_t offset = 0U;
    for (const std::size_t frames : {1U, 13U, 127U, 511U, 1024U}) {
        const std::size_t samples = std::min(frames * 2U, chunks.size() - offset);
        partitioned.process(std::span<float>(chunks).subspan(offset, samples), 2);
        offset += samples;
        if (offset == chunks.size()) break;
    }
    if (offset < chunks.size()) {
        partitioned.process(std::span<float>(chunks).subspan(offset), 2);
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - chunks[index]) < 1.0e-6F,
                "Diffuse smoothing must be invariant to callback partitioning");
    }
}

void test_damping_parameter_reports_rate_aware_bound() {
    tabletfx::RoomReverb reverb(8000.0F, 1);
    require(reverb.parameters().damping_hz == 3600.0F,
            "reported damping must reflect the effective low-rate cutoff limit");
    tabletfx::RoomReverbParameters parameters;
    parameters.damping_hz = 18000.0F;
    reverb.configure(parameters);
    require(reverb.parameters().damping_hz == 3600.0F,
            "configured damping must report its effective sample-rate bound");
}

void test_dry_path_is_immediate_and_predelay_is_wet_only() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 80.0F;
    parameters.mix = 0.0F;
    tabletfx::RoomReverb dry(48000.0F, 1, parameters);
    std::array<float, 32> samples{};
    samples[0] = 0.375F;
    samples[7] = -0.125F;
    const auto original = samples;
    dry.process(samples, 1);
    require(samples == original,
            "mix=0 must preserve the dry signal sample-for-sample without latency");

    parameters.mix = 1.0F;
    parameters.pre_delay_ms = 0.0F;
    tabletfx::RoomReverb no_predelay(48000.0F, 1, parameters);
    std::vector<float> impulse(48000, 0.0F);
    impulse[0] = 1.0F;
    no_predelay.process(impulse, 1);
    const auto onset_without_predelay = first_nonzero(impulse);
    require(onset_without_predelay > 1000 && onset_without_predelay < 2000,
            "wet room response should begin after its shortest room comb, not on the dry sample");

    parameters.pre_delay_ms = 10.0F;
    tabletfx::RoomReverb with_predelay(48000.0F, 1, parameters);
    std::vector<float> delayed_impulse(48000, 0.0F);
    delayed_impulse[0] = 1.0F;
    with_predelay.process(delayed_impulse, 1);
    const auto onset_with_predelay = first_nonzero(delayed_impulse);
    require(onset_with_predelay >= onset_without_predelay + 479 &&
                onset_with_predelay <= onset_without_predelay + 481,
            "wet onset should move by the selected 10 ms predelay");
}

void test_decay_and_damping_change_tail() {
    tabletfx::RoomReverbParameters short_parameters;
    short_parameters.mix = 1.0F;
    short_parameters.pre_delay_ms = 0.0F;
    short_parameters.decay_seconds = 0.45F;
    tabletfx::RoomReverb short_room(48000.0F, 1, short_parameters);
    auto long_parameters = short_parameters;
    long_parameters.decay_seconds = 2.0F;
    tabletfx::RoomReverb long_room(48000.0F, 1, long_parameters);
    std::vector<float> short_tail(48000 * 3, 0.0F);
    std::vector<float> long_tail(short_tail.size(), 0.0F);
    short_tail[0] = 0.8F;
    long_tail[0] = 0.8F;
    short_room.process(short_tail, 1);
    long_room.process(long_tail, 1);
    const double short_energy = energy(short_tail, 1, 24000, 57600);
    const double long_energy = energy(long_tail, 1, 24000, 57600);
    require(long_energy > short_energy * 1.4,
            "longer decay setting should retain materially more late reverb energy");

    tabletfx::RoomReverbParameters dark_parameters;
    dark_parameters.mix = 1.0F;
    dark_parameters.pre_delay_ms = 0.0F;
    dark_parameters.decay_seconds = 1.5F;
    dark_parameters.damping_hz = 700.0F;
    tabletfx::RoomReverb dark(48000.0F, 1, dark_parameters);
    auto bright_parameters = dark_parameters;
    bright_parameters.damping_hz = 12000.0F;
    tabletfx::RoomReverb bright(48000.0F, 1, bright_parameters);
    std::vector<float> high_tone(48000, 0.0F);
    for (std::size_t frame = 0; frame < 240; ++frame) {
        high_tone[frame] = 0.7F * std::sin(6.28318530718F * 7000.0F *
                                             static_cast<float>(frame) / 48000.0F);
    }
    auto dark_tone = high_tone;
    dark.process(dark_tone, 1);
    bright.process(high_tone, 1);
    const double dark_energy = energy(dark_tone, 1, 12000, 24000);
    const double bright_energy = energy(high_tone, 1, 12000, 24000);
    require(bright_energy > dark_energy * 1.5,
            "higher damping cutoff should retain more high-frequency tail energy");
}

void test_stereo_isolation_reset_and_channel_guard() {
    tabletfx::RoomReverbParameters parameters;
    parameters.mix = 1.0F;
    parameters.pre_delay_ms = 0.0F;
    tabletfx::RoomReverb reverb(48000.0F, 2, parameters);
    std::vector<float> stereo(4096 * 2, 0.0F);
    stereo[0] = 0.5F;
    reverb.process(stereo, 2);
    for (std::size_t frame = 0; frame < stereo.size() / 2; ++frame) {
        require(stereo[frame * 2 + 1] == 0.0F,
                "a left input must not leak into the independent right reverb channel");
    }
    require(std::any_of(stereo.begin(), stereo.end(), [](float sample) { return sample != 0.0F; }),
            "left input should produce a reverberant output");

    reverb.reset();
    std::array<float, 256> silence{};
    reverb.process(silence, 2);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) { return sample == 0.0F; }),
            "reset must clear every reverb tail buffer");

    std::array<float, 6> unchanged{1.0F, 2.0F, 3.0F, 4.0F, 5.0F, 6.0F};
    const auto before = unchanged;
    reverb.process(unchanged, 3);
    require(unchanged == before, "unsupported channel layouts must leave caller audio unchanged");
}

void test_variable_block_partition_and_finite_recovery() {
    tabletfx::RoomReverbParameters parameters;
    parameters.size = tabletfx::RoomSize::large;
    parameters.decay_seconds = 1.4F;
    parameters.pre_delay_ms = 17.25F;
    parameters.damping_hz = 4200.0F;
    parameters.mix = 0.66F;
    parameters.level_db = 2.0F;
    tabletfx::RoomReverb contiguous(44100.0F, 2, parameters);
    tabletfx::RoomReverb partitioned(44100.0F, 2, parameters);
    std::vector<float> source(1501 * 2);
    for (std::size_t frame = 0; frame < source.size() / 2; ++frame) {
        const float sample = 0.65F * std::sin(0.017F * static_cast<float>(frame));
        source[frame * 2] = sample;
        source[frame * 2 + 1] = -0.5F * sample;
    }
    auto whole = source;
    auto split = source;
    contiguous.process(whole, 2);
    constexpr std::array<std::size_t, 7> block_sizes{1, 11, 3, 71, 8, 127, 29};
    std::size_t frame_offset = 0;
    std::size_t block_index = 0;
    while (frame_offset < split.size() / 2) {
        const auto count = std::min(block_sizes[block_index % block_sizes.size()],
                                    split.size() / 2 - frame_offset);
        partitioned.process(std::span<float>(split.data() + frame_offset * 2, count * 2), 2);
        frame_offset += count;
        ++block_index;
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - split[index]) < 1.0e-6F,
                "variable processing blocks changed the sample result");
    }

    std::array<float, 12> extreme{
        std::numeric_limits<float>::quiet_NaN(), std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(), 8.0F, 1.0F, -1.0F, 0.5F, -0.5F, 0.0F, 0.0F};
    contiguous.process(extreme, 2);
    require(std::all_of(extreme.begin(), extreme.end(), [](float sample) {
                return std::isfinite(sample);
            }),
            "non-finite and extreme input must not create non-finite output");
}

void test_process_does_not_allocate() {
    tabletfx::RoomReverbParameters parameters;
    parameters.mix = 0.5F;
    parameters.spillover = true;
    parameters.low_eq_db = -12.0F;
    parameters.high_eq_db = 12.0F;
    tabletfx::RoomReverb reverb(48000.0F, 2, parameters);
    std::array<float, 1024> audio{};
    for (std::size_t frame = 0; frame < audio.size() / 2; ++frame) {
        audio[frame * 2] = 0.2F;
        audio[frame * 2 + 1] = -0.1F;
    }
    const auto before = allocation_count.load(std::memory_order_relaxed);
    reverb.process(audio, 2);
    reverb.process_bypassed(audio, 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "room reverb processing allocated memory");
}

void test_bypass_spillover() {
    tabletfx::RoomReverbParameters parameters;
    parameters.decay_seconds = 1.8F;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 0.55F;
    auto tails_parameters = parameters;
    tails_parameters.spillover = true;
    tabletfx::RoomReverb no_tails(48000.0F, 1, parameters);
    tabletfx::RoomReverb tails(48000.0F, 1, tails_parameters);
    tabletfx::RoomReverb partitioned(48000.0F, 1, tails_parameters);
    tabletfx::RoomReverb dry_input(48000.0F, 1, tails_parameters);
    tabletfx::RoomReverb reenabled(48000.0F, 1, tails_parameters);
    reverb_test_support::verify_bypass_spillover(
        no_tails, tails, partitioned, dry_input, reenabled, "room reverb");
}

void test_hold_sustains_tail_and_mutes_new_excitation() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.decay_seconds = 0.8F;
    parameters.mix = 1.0F;
    tabletfx::RoomReverb held(48000.0F, 1, parameters);
    tabletfx::RoomReverb ordinary(48000.0F, 1, parameters);
    std::vector<float> excitation(4800, 0.0F);
    excitation[0] = 1.0F;
    auto held_excitation = excitation;
    auto ordinary_excitation = excitation;
    held.process(held_excitation, 1);
    ordinary.process(ordinary_excitation, 1);

    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    held.configure(parameters);
    std::vector<float> held_quiet(48000, 0.0F);
    std::vector<float> ordinary_quiet(48000, 0.0F);
    held.process(held_quiet, 1);
    ordinary.process(ordinary_quiet, 1);
    const double held_energy = energy(held_quiet, 1, 43200, 48000);
    const double ordinary_energy = energy(ordinary_quiet, 1, 43200, 48000);
    require(held_energy > std::max(1.0e-7, ordinary_energy * 10.0),
            "Hold must keep the existing room tail audible after its normal decay time");

    parameters.tail_mode = tabletfx::RoomReverbTailMode::off;
    tabletfx::RoomReverb held_with_input(48000.0F, 1, parameters);
    tabletfx::RoomReverb held_without_input(48000.0F, 1, parameters);
    std::vector<float> second_excitation(4800, 0.0F);
    second_excitation[0] = 1.0F;
    auto input_excitation = second_excitation;
    auto zero_excitation = second_excitation;
    held_with_input.process(input_excitation, 1);
    held_without_input.process(zero_excitation, 1);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    held_with_input.configure(parameters);
    held_without_input.configure(parameters);
    std::vector<float> new_material(2048, 0.25F);
    std::vector<float> no_material(2048, 0.0F);
    held_with_input.process(new_material, 1);
    held_without_input.process(no_material, 1);
    require(new_material == no_material,
            "Hold must exclude new wet input while preserving the existing tail");

    tabletfx::RoomReverbParameters dry_parameters;
    dry_parameters.pre_delay_ms = 0.0F;
    dry_parameters.mix = 0.5F;
    dry_parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    tabletfx::RoomReverb dry_hold(48000.0F, 1, dry_parameters);
    std::array<float, 1> immediate_dry{0.375F};
    dry_hold.process(immediate_dry, 1);
    require(std::abs(immediate_dry[0] - 0.1875F) < 1.0e-6F,
            "Hold must preserve the immediate dry mix without adding latency");
}

void test_hold_flushes_pending_predelay_and_reset_clears_frozen_state() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 80.0F;
    parameters.mix = 1.0F;
    tabletfx::RoomReverb reverb(48000.0F, 1, parameters);
    std::vector<float> queued_input(2048, 0.0F);
    queued_input[0] = 1.0F;
    reverb.process(queued_input, 1);

    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    reverb.configure(parameters);
    std::vector<float> silence(12000, 0.0F);
    reverb.process(silence, 1);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return std::abs(sample) < 1.0e-7F;
            }),
            "Hold must flush notes that were still queued in wet pre-delay");

    reverb.reset();
    std::vector<float> after_reset(12000, 0.0F);
    reverb.process(after_reset, 1);
    require(std::all_of(after_reset.begin(), after_reset.end(), [](float sample) {
                return std::abs(sample) < 1.0e-7F;
            }),
            "reset must clear frozen reverb and queued pre-delay state");
}

void test_held_tail_spillover_and_no_spillover_clear() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.spillover = true;
    tabletfx::RoomReverb spillover(48000.0F, 1, parameters);
    std::vector<float> excitation(4800, 0.0F);
    excitation[0] = 1.0F;
    spillover.process(excitation, 1);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    spillover.configure(parameters);
    std::vector<float> bypassed_tail(4096, 0.0F);
    spillover.process_bypassed(bypassed_tail, 1);
    require(energy(bypassed_tail, 1, 0, 4096) > 1.0e-8,
            "held reverb tail must continue through bypass when spillover is enabled");

    parameters.spillover = false;
    parameters.tail_mode = tabletfx::RoomReverbTailMode::off;
    tabletfx::RoomReverb cleared(48000.0F, 1, parameters);
    std::vector<float> second_excitation(4800, 0.0F);
    second_excitation[0] = 1.0F;
    cleared.process(second_excitation, 1);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    cleared.configure(parameters);
    std::vector<float> cleared_bypass(4096, 0.0F);
    cleared.process_bypassed(cleared_bypass, 1);
    std::vector<float> after_bypass(4096, 0.0F);
    cleared.process(after_bypass, 1);
    require(energy(after_bypass, 1, 0, 4096) == 0.0,
            "bypass without spillover must clear a frozen reverb state");
}

void test_tail_modes_restore_decay_and_block_partition() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.decay_seconds = 0.8F;
    parameters.mix = 1.0F;
    tabletfx::RoomReverb released(48000.0F, 2, parameters);
    tabletfx::RoomReverb frozen(48000.0F, 2, parameters);
    std::vector<float> excitation(4096, 0.0F);
    excitation[0] = 0.8F;
    excitation[1] = -0.6F;
    auto first_excitation = excitation;
    auto second_excitation = excitation;
    released.process(first_excitation, 2);
    frozen.process(second_excitation, 2);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    released.configure(parameters);
    frozen.configure(parameters);
    std::vector<float> hold_in(24000, 0.0F);
    std::vector<float> frozen_in = hold_in;
    released.process(hold_in, 2);
    frozen.process(frozen_in, 2);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::off;
    released.configure(parameters);
    std::vector<float> release_audio(48000, 0.0F);
    std::vector<float> held_audio(48000, 0.0F);
    released.process(release_audio, 2);
    frozen.process(held_audio, 2);
    require(energy(release_audio, 2, 21600, 24000) <
                energy(held_audio, 2, 21600, 24000) * 0.1,
            "leaving Hold must restore normal decay and damping");

    for (const auto mode : {tabletfx::RoomReverbTailMode::off,
                            tabletfx::RoomReverbTailMode::hold,
                            tabletfx::RoomReverbTailMode::stack,
                            tabletfx::RoomReverbTailMode::gated}) {
        tabletfx::RoomReverb contiguous(48000.0F, 2);
        tabletfx::RoomReverb partitioned(48000.0F, 2);
        std::vector<float> seed(2048, 0.0F);
        seed[0] = 0.7F;
        seed[1] = 0.4F;
        auto contiguous_seed = seed;
        auto partitioned_seed = seed;
        contiguous.process(contiguous_seed, 2);
        partitioned.process(partitioned_seed, 2);
        tabletfx::RoomReverbParameters frozen_parameters;
        frozen_parameters.pre_delay_ms = 0.0F;
        frozen_parameters.mix = 0.7F;
        frozen_parameters.tail_mode = mode;
        contiguous.configure(frozen_parameters);
        partitioned.configure(frozen_parameters);
        std::vector<float> whole(8192, 0.0F);
        for (std::size_t index = 0; index < whole.size(); ++index) {
            whole[index] = 0.12F * std::sin(0.017F * static_cast<float>(index));
        }
        auto chunks = whole;
        contiguous.process(whole, 2);
        std::size_t offset = 0;
        for (const std::size_t frames : {1U, 13U, 127U, 511U, 2048U}) {
            const std::size_t samples = std::min(frames * 2U, chunks.size() - offset);
            partitioned.process(std::span<float>(chunks).subspan(offset, samples), 2);
            offset += samples;
            if (offset == chunks.size()) break;
        }
        if (offset < chunks.size()) {
            partitioned.process(std::span<float>(chunks).subspan(offset), 2);
        }
        for (std::size_t index = 0; index < whole.size(); ++index) {
            require(std::abs(whole[index] - chunks[index]) < 1.0e-6F,
                    "Room Reverb tail modes must be invariant to callback partitioning");
        }
    }
}

void test_stack_layers_input_with_bounded_output_and_no_allocation() {
    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.decay_seconds = 0.8F;
    parameters.mix = 1.0F;
    tabletfx::RoomReverb stacked(48000.0F, 1, parameters);
    tabletfx::RoomReverb held(48000.0F, 1, parameters);
    std::vector<float> excitation(4800, 0.0F);
    excitation[0] = 1.0F;
    auto stacked_excitation = excitation;
    auto held_excitation = excitation;
    stacked.process(stacked_excitation, 1);
    held.process(held_excitation, 1);

    parameters.tail_mode = tabletfx::RoomReverbTailMode::stack;
    stacked.configure(parameters);
    parameters.tail_mode = tabletfx::RoomReverbTailMode::hold;
    held.configure(parameters);
    std::vector<float> new_material(48000, 0.25F);
    std::vector<float> no_new_material(48000, 0.25F);
    stacked.process(new_material, 1);
    held.process(no_new_material, 1);
    require(energy(new_material, 1, 0, 48000) >
                energy(no_new_material, 1, 0, 48000) + 1.0e-4,
            "Stack must continue accepting new input while the existing tail is held");
    for (float sample : new_material) {
        require(std::isfinite(sample) && std::abs(sample) <= 8.0F,
                "Stack output must stay finite and inside its documented safety bound");
    }

    std::vector<float> sustained_input(24000, 8.0F);
    stacked.process(sustained_input, 1);
    for (float sample : sustained_input) {
        require(std::isfinite(sample) && std::abs(sample) <= 8.0F,
                "long full-scale Stack input must remain bounded");
    }

    const auto before = allocation_count.load(std::memory_order_relaxed);
    std::array<float, 128> allocation_probe{};
    stacked.process(allocation_probe, 1);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Stack processing allocated memory");
}

void test_gated_tail_gates_wet_only_and_releases_after_hold() {
    tabletfx::RoomReverbParameters gated_parameters;
    gated_parameters.pre_delay_ms = 0.0F;
    gated_parameters.decay_seconds = 2.0F;
    gated_parameters.mix = 0.5F;
    gated_parameters.tail_mode = tabletfx::RoomReverbTailMode::gated;
    gated_parameters.gate_threshold_db = -24.0F;
    gated_parameters.gate_attenuation_db = -96.0F;
    gated_parameters.gate_hysteresis_db = 0.0F;
    gated_parameters.gate_attack_ms = 0.0F;
    gated_parameters.gate_hold_ms = 80.0F;
    gated_parameters.gate_release_ms = 0.0F;
    auto natural_parameters = gated_parameters;
    natural_parameters.tail_mode = tabletfx::RoomReverbTailMode::off;

    tabletfx::RoomReverb gated(48000.0F, 1, gated_parameters);
    tabletfx::RoomReverb natural(48000.0F, 1, natural_parameters);
    std::vector<float> input(12000, 0.0F);
    input[0] = 1.0F;
    auto gated_audio = input;
    auto natural_audio = input;
    gated.process(gated_audio, 1);
    natural.process(natural_audio, 1);

    require(std::abs(gated_audio[0] - 0.5F) < 1.0e-6F,
            "Gated tail mode must preserve the immediate dry path");
    require(energy(gated_audio, 1, 800, 3200) > 1.0e-7,
            "Gated tail must pass early wet energy while the gate is open");
    const double gated_late_energy = energy(gated_audio, 1, 6000, 12000);
    const double natural_late_energy = energy(natural_audio, 1, 6000, 12000);
    require(natural_late_energy > 1.0e-7 &&
                gated_late_energy < natural_late_energy * 1.0e-8,
            "Gated tail must attenuate wet reverb after hold while preserving dry audio");

    gated.reset();
    std::array<float, 128> allocation_probe{};
    const auto before = allocation_count.load(std::memory_order_relaxed);
    gated.process(allocation_probe, 1);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Gated Room Reverb processing allocated memory");
}

void test_dispersion_is_wet_only_low_frequency_and_partition_invariant() {
    const auto render = [](float frequency_hz, bool dispersion, float mix) {
        tabletfx::RoomReverbParameters parameters;
        parameters.pre_delay_ms = 0.0F;
        parameters.decay_seconds = 1.8F;
        parameters.damping_hz = 18000.0F;
        parameters.mix = mix;
        parameters.dispersion_enabled = dispersion;
        tabletfx::RoomReverb reverb(48000.0F, 1, parameters);
        std::vector<float> audio(24000, 0.0F);
        for (std::size_t frame = 0; frame < 4800; ++frame) {
            audio[frame] = 0.2F * std::sin(
                6.28318530718F * frequency_hz * static_cast<float>(frame) / 48000.0F);
        }
        reverb.process(audio, 1);
        return audio;
    };
    const auto difference_energy = [](std::span<const float> first,
                                      std::span<const float> second) {
        double total = 0.0;
        for (std::size_t index = 0; index < first.size(); ++index) {
            const double difference = static_cast<double>(first[index]) - second[index];
            total += difference * difference;
        }
        return total;
    };

    const auto low_off = render(150.0F, false, 1.0F);
    const auto low_on = render(150.0F, true, 1.0F);
    const auto high_off = render(4000.0F, false, 1.0F);
    const auto high_on = render(4000.0F, true, 1.0F);
    const double low_change = difference_energy(low_off, low_on);
    const double high_change = difference_energy(high_off, high_on);
    require(low_change > 1.0e-7 && low_change > high_change * 2.0,
            "Dispersion must shift the wet low-frequency response more than the high band");

    const auto dry_off = render(150.0F, false, 0.0F);
    const auto dry_on = render(150.0F, true, 0.0F);
    require(difference_energy(dry_off, dry_on) == 0.0,
            "Dispersion must not change the dry-only output");

    tabletfx::RoomReverbParameters parameters;
    parameters.pre_delay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.dispersion_enabled = true;
    tabletfx::RoomReverb contiguous(48000.0F, 2, parameters);
    tabletfx::RoomReverb partitioned(48000.0F, 2, parameters);
    std::vector<float> whole(12000, 0.0F);
    for (std::size_t index = 0; index < whole.size(); ++index) {
        whole[index] = 0.1F * std::sin(0.019F * static_cast<float>(index));
    }
    auto chunks = whole;
    contiguous.process(whole, 2);
    std::size_t offset = 0;
    for (const std::size_t frames : {1U, 7U, 63U, 128U, 511U, 1024U}) {
        const std::size_t samples = std::min(frames * 2U, chunks.size() - offset);
        partitioned.process(std::span<float>(chunks).subspan(offset, samples), 2);
        offset += samples;
        if (offset == chunks.size()) break;
    }
    if (offset < chunks.size()) {
        partitioned.process(std::span<float>(chunks).subspan(offset), 2);
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        require(std::abs(whole[index] - chunks[index]) < 1.0e-6F,
                "Dispersion must be invariant to callback partitioning");
    }

    tabletfx::RoomReverbParameters toggle_parameters;
    toggle_parameters.pre_delay_ms = 0.0F;
    toggle_parameters.mix = 1.0F;
    tabletfx::RoomReverb toggled_contiguous(48000.0F, 2, toggle_parameters);
    tabletfx::RoomReverb toggled_partitioned(48000.0F, 2, toggle_parameters);
    std::array<float, 512> seed{};
    seed[0] = 0.7F;
    seed[1] = -0.3F;
    auto second_seed = seed;
    toggled_contiguous.process(seed, 2);
    toggled_partitioned.process(second_seed, 2);
    toggle_parameters.dispersion_enabled = true;
    toggled_contiguous.configure(toggle_parameters);
    toggled_partitioned.configure(toggle_parameters);
    std::vector<float> toggled_whole(12000, 0.0F);
    for (std::size_t index = 0; index < toggled_whole.size(); ++index) {
        toggled_whole[index] = 0.08F * std::cos(0.013F * static_cast<float>(index));
    }
    auto toggled_chunks = toggled_whole;
    toggled_contiguous.process(toggled_whole, 2);
    offset = 0;
    for (const std::size_t frames : {1U, 17U, 127U, 509U, 1024U}) {
        const std::size_t samples = std::min(
            frames * 2U, toggled_chunks.size() - offset);
        toggled_partitioned.process(
            std::span<float>(toggled_chunks).subspan(offset, samples), 2);
        offset += samples;
        if (offset == toggled_chunks.size()) break;
    }
    if (offset < toggled_chunks.size()) {
        toggled_partitioned.process(
            std::span<float>(toggled_chunks).subspan(offset), 2);
    }
    for (std::size_t index = 0; index < toggled_whole.size(); ++index) {
        require(std::abs(toggled_whole[index] - toggled_chunks[index]) < 1.0e-6F,
                "Dispersion switch ramp must be invariant to callback partitioning");
    }

    contiguous.reset();
    std::array<float, 512> silence{};
    const auto before = allocation_count.load(std::memory_order_relaxed);
    contiguous.process(silence, 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before &&
                std::all_of(silence.begin(), silence.end(), [](float sample) {
                    return std::abs(sample) < 1.0e-7F;
                }),
            "Dispersion processing must allocate nothing and reset cleanly");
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
        test_project_room_size_shortens_reflections_without_extra_storage();
        test_frequency_dependent_decay_controls_low_and_high_tails();
        test_equal_frequency_decay_matches_legacy_and_ramps_by_partition();
        test_diffuse_bounds_and_changes_wet_response();
        test_post_reverb_eq_shelves_change_only_the_wet_path();
        test_post_reverb_eq_ramp_is_callback_partition_invariant();
        test_diffuse_ramp_is_callback_partition_invariant();
        test_damping_parameter_reports_rate_aware_bound();
        test_dry_path_is_immediate_and_predelay_is_wet_only();
        test_decay_and_damping_change_tail();
        test_stereo_isolation_reset_and_channel_guard();
        test_variable_block_partition_and_finite_recovery();
        test_bypass_spillover();
        test_hold_sustains_tail_and_mutes_new_excitation();
        test_hold_flushes_pending_predelay_and_reset_clears_frozen_state();
        test_held_tail_spillover_and_no_spillover_clear();
        test_tail_modes_restore_decay_and_block_partition();
        test_stack_layers_input_with_bounded_output_and_no_allocation();
        test_gated_tail_gates_wet_only_and_releases_after_hold();
        test_dispersion_is_wet_only_low_frequency_and_partition_invariant();
        test_process_does_not_allocate();
        std::cout << "All room reverb tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Room reverb test failure: " << error.what() << '\n';
        return 1;
    }
}
