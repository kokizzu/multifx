#include "tabletfx/effects/prime_drum_machine.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

using tabletfx::effects::DrumMachine;
using tabletfx::effects::DrumMachineAccent;
using tabletfx::effects::DrumMachineFillSelect;
using tabletfx::effects::DrumMachineNextPatternMode;
using tabletfx::effects::DrumMachineParameters;
using tabletfx::effects::DrumMachineStyle;

#ifdef assert
#undef assert
#endif
#define assert(...)                                                         \
    do {                                                                    \
        if (!static_cast<bool>((__VA_ARGS__))) {                            \
            std::fprintf(stderr, "TEST FAILURE: %s (%s:%d)\n",             \
                         #__VA_ARGS__, __FILE__, __LINE__);                 \
            std::abort();                                                   \
        }                                                                   \
    } while (false)

namespace {

std::atomic<std::size_t> allocation_count{0U};

constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFourStepsAndMarginFrames = 24008U;

double energy(const std::span<const float> samples) {
    double sum = 0.0;
    for (const float sample : samples) {
        sum += static_cast<double>(sample) * sample;
    }
    return sum;
}

bool all_finite(const std::span<const float> samples) {
    return std::all_of(samples.begin(), samples.end(),
                       [](const float sample) { return std::isfinite(sample); });
}

template <typename Callable>
bool throws_invalid_argument(Callable&& callable) {
    try {
        callable();
    } catch (const std::invalid_argument&) {
        return true;
    }
    return false;
}

void test_defaults_and_controls_are_bounded() {
    DrumMachine effect(kSampleRate, 2U);
    assert(effect.id() == "drum-machine");
    assert(effect.parameters().tempo_bpm == 120.0);
    assert(effect.parameters().mix == 0.25F);
    assert(effect.parameters().volume == 1.0F);
    assert(effect.parameters().accent_select == DrumMachineAccent::crash);
    assert(effect.parameters().accent_one_shot);
    assert(!effect.parameters().accent_quantize);
    assert(effect.parameters().accent_volume == 1.0F);
    assert(effect.parameters().fill_select == DrumMachineFillSelect::fixed);
    assert(effect.parameters().fill_enabled_mask == 0x0FU);
    assert(effect.parameters().fixed_fill_index == 0U);
    assert(effect.parameters().next_pattern_mode ==
           DrumMachineNextPatternMode::bridge);
    assert(effect.parameters().groove == 0.0F);
    assert(!effect.parameters().auto_tempo);
    assert(!effect.parameters().auto_fill);
    assert(effect.parameters().auto_fill_rate_bars == 4U);
    assert(effect.current_step() == 0U);
    assert(effect.current_bar() == 0U);
    assert(!effect.running());
    assert(!effect.muted());

    auto parameters = effect.parameters();
    parameters.tempo_bpm = 999.0;
    parameters.mix = -2.0F;
    parameters.volume = -2.0F;
    parameters.intensity = 3.0F;
    parameters.groove = 4.0F;
    parameters.kick_mix = -1.0F;
    parameters.snare_mix = 3.0F;
    parameters.cymbal_mix = 4.0F;
    parameters.tom_mix = -4.0F;
    parameters.eq_db = 48.0F;
    parameters.timbre = -2.0F;
    parameters.tuning_semitones = 48.0F;
    parameters.reverb = -1.0F;
    parameters.drive = 3.0F;
    parameters.length_bars = 0U;
    parameters.auto_fill_rate_bars = 0U;
    parameters.style = static_cast<DrumMachineStyle>(99U);
    parameters.accent_select = static_cast<DrumMachineAccent>(99U);
    parameters.accent_volume = 3.0F;
    parameters.fill_select = static_cast<DrumMachineFillSelect>(99U);
    parameters.fill_enabled_mask = 0xFFU;
    parameters.fixed_fill_index = 99U;
    parameters.next_pattern_mode =
        static_cast<DrumMachineNextPatternMode>(99U);
    effect.configure(parameters);
    const auto& bounded = effect.parameters();
    assert(bounded.tempo_bpm == 300.0);
    assert(bounded.mix == 0.0F);
    assert(bounded.volume == 0.0F);
    assert(bounded.intensity == 1.0F);
    assert(bounded.groove == 1.0F);
    assert(bounded.kick_mix == 0.0F);
    assert(bounded.snare_mix == 1.0F);
    assert(bounded.cymbal_mix == 1.0F);
    assert(bounded.tom_mix == 0.0F);
    assert(bounded.eq_db == 12.0F);
    assert(bounded.timbre == 0.0F);
    assert(bounded.tuning_semitones == 12.0F);
    assert(bounded.reverb == 0.0F);
    assert(bounded.drive == 1.0F);
    assert(bounded.length_bars == 1U);
    assert(bounded.auto_fill_rate_bars == 1U);
    assert(bounded.style == DrumMachineStyle::rock);
    assert(bounded.accent_select == DrumMachineAccent::crash);
    assert(bounded.accent_volume == 1.0F);
    assert(bounded.fill_select == DrumMachineFillSelect::fixed);
    assert(bounded.fill_enabled_mask == 0x0FU);
    assert(bounded.fixed_fill_index == 3U);
    assert(bounded.next_pattern_mode == DrumMachineNextPatternMode::bridge);

    parameters = bounded;
    parameters.tempo_bpm = std::numeric_limits<double>::quiet_NaN();
    parameters.mix = std::numeric_limits<float>::infinity();
    parameters.volume = std::numeric_limits<float>::infinity();
    parameters.eq_db = std::numeric_limits<float>::quiet_NaN();
    parameters.tuning_semitones = -std::numeric_limits<float>::infinity();
    parameters.style = static_cast<DrumMachineStyle>(255U);
    parameters.accent_select = static_cast<DrumMachineAccent>(255U);
    parameters.accent_volume = std::numeric_limits<float>::infinity();
    effect.configure(parameters);
    assert(effect.parameters().tempo_bpm == 300.0);
    assert(effect.parameters().mix == 0.0F);
    assert(effect.parameters().volume == 0.0F);
    assert(effect.parameters().eq_db == 12.0F);
    assert(effect.parameters().tuning_semitones == 12.0F);
    assert(effect.parameters().style == DrumMachineStyle::rock);
    assert(effect.parameters().accent_select == DrumMachineAccent::crash);
    assert(effect.parameters().accent_volume == 1.0F);
}

void test_project_fill_select_modes_and_enabled_set() {
    constexpr std::size_t kBarFrames = 96000U;
    std::array<float, kBarFrames> bar{};

    DrumMachineParameters fixed_parameters;
    fixed_parameters.fill_select = DrumMachineFillSelect::fixed;
    fixed_parameters.fill_enabled_mask = 0x01U;
    fixed_parameters.fixed_fill_index = 3U;
    DrumMachine fixed(kSampleRate, 1U, fixed_parameters);
    fixed.trigger_fill();
    assert(fixed.selected_fill_index() == 3U);

    DrumMachineParameters round_robin_parameters;
    round_robin_parameters.fill_select = DrumMachineFillSelect::round_robin;
    round_robin_parameters.fill_enabled_mask = 0x0AU;  // Project fills 2 and 4.
    DrumMachine round_robin(kSampleRate, 1U, round_robin_parameters);
    round_robin.trigger_fill();
    assert(round_robin.selected_fill_index() == 1U);
    round_robin.trigger_fill();  // A held/pending request does not advance.
    assert(round_robin.selected_fill_index() == 1U);
    round_robin.set_running(true);
    round_robin.process(bar, 1U);
    round_robin.trigger_fill();
    assert(round_robin.selected_fill_index() == 3U);
    round_robin.process(bar, 1U);
    round_robin.trigger_fill();
    assert(round_robin.selected_fill_index() == 1U);

    DrumMachineParameters empty_parameters;
    empty_parameters.fill_select = DrumMachineFillSelect::random;
    empty_parameters.fill_enabled_mask = 0U;
    empty_parameters.fixed_fill_index = 2U;
    DrumMachine empty(kSampleRate, 1U, empty_parameters);
    empty.trigger_fill();
    assert(empty.selected_fill_index() == 2U);

    DrumMachineParameters single_random_parameters;
    single_random_parameters.fill_select = DrumMachineFillSelect::random;
    single_random_parameters.fill_enabled_mask = 0x04U;
    single_random_parameters.fixed_fill_index = 0U;
    DrumMachine single_random(kSampleRate, 1U, single_random_parameters);
    single_random.trigger_fill();
    assert(single_random.selected_fill_index() == 2U);

    const auto random_sequence = [&bar](const std::uint8_t enabled_mask) {
        DrumMachineParameters parameters;
        parameters.fill_select = DrumMachineFillSelect::random;
        parameters.fill_enabled_mask = enabled_mask;
        DrumMachine effect(kSampleRate, 1U, parameters);
        effect.set_running(true);
        std::array<std::uint8_t, 8U> sequence{};
        for (auto& index : sequence) {
            effect.trigger_fill();
            index = effect.selected_fill_index();
            effect.process(bar, 1U);
        }
        return sequence;
    };
    const auto first_random_sequence = random_sequence(0x0AU);
    const auto second_random_sequence = random_sequence(0x0AU);
    assert(first_random_sequence == second_random_sequence);
    bool saw_second_fill = false;
    bool saw_fourth_fill = false;
    for (const std::uint8_t index : first_random_sequence) {
        assert(index == 1U || index == 3U);
        saw_second_fill = saw_second_fill || index == 1U;
        saw_fourth_fill = saw_fourth_fill || index == 3U;
    }
    assert(saw_second_fill && saw_fourth_fill);

    DrumMachineParameters auto_fill_parameters;
    auto_fill_parameters.auto_fill = true;
    auto_fill_parameters.auto_fill_rate_bars = 1U;
    auto_fill_parameters.fill_select = DrumMachineFillSelect::round_robin;
    auto_fill_parameters.fill_enabled_mask = 0x0CU;
    DrumMachine automatic(kSampleRate, 1U, auto_fill_parameters);
    automatic.set_running(true);
    automatic.process(bar, 1U);
    assert(automatic.selected_fill_index() == 2U);
}

void test_project_fill_variations_change_only_project_authored_turnaround() {
    constexpr std::size_t kBarFrames = 96000U;
    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.reverb = 0.0F;
    parameters.cymbal_mix = 0.0F;
    parameters.fill_select = DrumMachineFillSelect::fixed;
    std::array<float, kBarFrames> baseline{};
    std::array<float, kBarFrames> candidate{};

    DrumMachine default_fill(kSampleRate, 1U, parameters);
    default_fill.set_running(true);
    default_fill.trigger_fill();
    default_fill.process(baseline, 1U);

    for (std::uint8_t fill = 0U; fill < 4U; ++fill) {
        parameters.fixed_fill_index = fill;
        DrumMachine effect(kSampleRate, 1U, parameters);
        effect.set_running(true);
        effect.trigger_fill();
        candidate.fill(0.0F);
        effect.process(candidate, 1U);
        if (fill == 0U) {
            assert(candidate == baseline);
        } else {
            assert(candidate != baseline);
        }
        assert(all_finite(candidate));
    }
}

void test_accent_select_one_shot_quantize_and_volume() {
    const auto render_accent = [](DrumMachineParameters parameters,
                                  const bool release_before_process) {
        parameters.mix = 1.0F;
        parameters.volume = 1.0F;
        parameters.reverb = 0.0F;
        parameters.drive = 0.0F;
        parameters.kick_mix = 0.0F;
        parameters.snare_mix = 0.0F;
        parameters.cymbal_mix = 0.0F;
        parameters.tom_mix = 0.0F;
        parameters.accent_quantize = false;
        DrumMachine effect(kSampleRate, 2U, parameters);
        effect.trigger_accent();
        if (release_before_process) effect.release_accent();
        std::array<float, 4096U> audio{};
        effect.process(audio, 2U);
        return audio;
    };

    DrumMachineParameters parameters;
    parameters.accent_select = DrumMachineAccent::kick;
    const auto one_shot = render_accent(parameters, true);
    parameters.accent_one_shot = false;
    const auto stopped_on_release = render_accent(parameters, true);
    assert(energy(one_shot) > 1.0e-6);
    assert(energy(stopped_on_release) == 0.0);

    parameters.mix = 1.0F;
    parameters.volume = 1.0F;
    parameters.reverb = 0.0F;
    parameters.kick_mix = 0.0F;
    parameters.snare_mix = 0.0F;
    parameters.cymbal_mix = 0.0F;
    parameters.tom_mix = 0.0F;
    parameters.accent_select = DrumMachineAccent::kick;
    DrumMachine held_accent(kSampleRate, 2U, parameters);
    held_accent.trigger_accent();
    std::array<float, 256U> held_samples{};
    held_accent.process(held_samples, 2U);
    assert(energy(held_samples) > 1.0e-6);
    held_accent.release_accent();
    std::array<float, 256U> released_samples{};
    held_accent.process(released_samples, 2U);
    assert(energy(released_samples) > 0.0);
    for (std::size_t sample = 96U * 2U; sample < released_samples.size(); ++sample) {
        assert(released_samples[sample] == 0.0F);
    }

    parameters.accent_one_shot = true;
    parameters.accent_volume = 0.5F;
    const auto half_volume = render_accent(parameters, false);
    parameters.accent_volume = 1.0F;
    const auto full_volume = render_accent(parameters, false);
    assert(energy(full_volume) > 1.0e-6);
    assert(std::abs(std::sqrt(energy(half_volume) / energy(full_volume)) -
                    0.5) < 1.0e-5);

    std::array<std::array<float, 4096U>, 5U> selections{};
    constexpr std::array<DrumMachineAccent, 5U> accents{
        DrumMachineAccent::kick, DrumMachineAccent::snare,
        DrumMachineAccent::hi_hat, DrumMachineAccent::tom,
        DrumMachineAccent::crash};
    for (std::size_t index = 0U; index < accents.size(); ++index) {
        parameters.accent_select = accents[index];
        selections[index] = render_accent(parameters, false);
        assert(all_finite(selections[index]));
        assert(energy(selections[index]) > 1.0e-6);
    }
    assert(selections[0] != selections[1]);
    assert(selections[1] != selections[2]);
    assert(selections[2] != selections[3]);
    assert(selections[3] != selections[4]);

    DrumMachineParameters quantized_parameters;
    quantized_parameters.mix = 1.0F;
    quantized_parameters.reverb = 0.0F;
    quantized_parameters.kick_mix = 0.0F;
    quantized_parameters.snare_mix = 0.0F;
    quantized_parameters.cymbal_mix = 0.0F;
    quantized_parameters.tom_mix = 0.0F;
    quantized_parameters.accent_select = DrumMachineAccent::kick;
    quantized_parameters.accent_quantize = true;
    DrumMachine quantized(kSampleRate, 2U, quantized_parameters);
    quantized.set_running(true);
    std::array<float, 2U> first_frame{};
    quantized.process(first_frame, 2U);
    quantized.trigger_accent();

    std::array<float, (24000U - 2U) * 2U> before_next_beat{};
    quantized.process(before_next_beat, 2U);
    assert(energy(before_next_beat) == 0.0);
    std::array<float, 256U> at_next_beat{};
    quantized.process(at_next_beat, 2U);
    assert(energy(at_next_beat) > 1.0e-6);

    quantized_parameters.accent_one_shot = false;
    DrumMachine cancelled(kSampleRate, 2U, quantized_parameters);
    cancelled.set_running(true);
    cancelled.process(first_frame, 2U);
    cancelled.trigger_accent();
    cancelled.release_accent();
    std::array<float, (24000U + 256U) * 2U> cancelled_capture{};
    cancelled.process(cancelled_capture, 2U);
    assert(energy(cancelled_capture) == 0.0);
}

void test_auto_tempo_applies_project_pattern_bpm_on_style_change() {
    DrumMachineParameters parameters;
    parameters.tempo_bpm = 137.0;
    parameters.auto_tempo = true;
    DrumMachine effect(kSampleRate, 1U, parameters);

    parameters = effect.parameters();
    parameters.style = DrumMachineStyle::pop;
    effect.configure(parameters);
    assert(effect.parameters().tempo_bpm == 100.0);

    parameters = effect.parameters();
    parameters.tempo_bpm = 147.0;
    effect.configure(parameters);
    assert(effect.parameters().tempo_bpm == 147.0);

    parameters = effect.parameters();
    parameters.style = DrumMachineStyle::shuffle;
    effect.configure(parameters);
    assert(effect.parameters().tempo_bpm == 110.0);

    parameters = effect.parameters();
    parameters.auto_tempo = false;
    parameters.tempo_bpm = 147.0;
    parameters.style = DrumMachineStyle::half_time;
    effect.configure(parameters);
    assert(effect.parameters().tempo_bpm == 147.0);
}

void test_constructor_rejects_invalid_layout_and_sample_rate() {
    assert(throws_invalid_argument([] { DrumMachine effect(0.0F, 1U); }));
    assert(throws_invalid_argument([] {
        DrumMachine effect(std::numeric_limits<float>::quiet_NaN(), 1U);
    }));
    assert(throws_invalid_argument([] { DrumMachine effect(96001.0F, 1U); }));
    assert(throws_invalid_argument([] { DrumMachine effect(7999.0F, 1U); }));
    assert(throws_invalid_argument([] { DrumMachine effect(kSampleRate, 0U); }));
    assert(throws_invalid_argument([] { DrumMachine effect(kSampleRate, 3U); }));
}

void test_supported_rates_keep_all_reverb_taps_in_bounds() {
    constexpr std::array<float, 4U> delay_ms{17.3F, 21.7F, 25.1F, 29.9F};
    for (const float sample_rate : {44100.0F, 48000.0F, 96000.0F}) {
        DrumMachine effect(sample_rate, 2U);
        for (std::size_t line = 0U; line < delay_ms.size(); ++line) {
            const auto expected = static_cast<std::size_t>(std::lround(
                sample_rate * delay_ms[line] * 0.001F));
            assert(effect.reverb_delay_frames(line) == expected);
            assert(effect.reverb_delay_frames(line) > 0U);
            assert(effect.reverb_delay_frames(line) < 3072U);
        }
        assert(effect.reverb_delay_frames(delay_ms.size()) == 0U);
        std::array<float, 1024U> audio{};
        effect.set_running(true);
        allocation_count.store(0U, std::memory_order_relaxed);
        effect.process(audio, 2U);
        assert(allocation_count.load(std::memory_order_relaxed) == 0U);
        assert(all_finite(audio));
    }
}

void test_generates_audible_finite_stereo_and_mono_output() {
    DrumMachine mono(kSampleRate, 1U);
    mono.set_running(true);
    std::array<float, 48000U> mono_audio{};
    mono.process(mono_audio, 1U);
    assert(energy(mono_audio) > 0.01);
    assert(all_finite(mono_audio));

    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    DrumMachine stereo(kSampleRate, 2U, parameters);
    stereo.set_running(true);
    std::array<float, 96000U> stereo_audio{};
    stereo.process(stereo_audio, 2U);
    assert(all_finite(stereo_audio));
    double left_energy = 0.0;
    double right_energy = 0.0;
    for (std::size_t frame = 0U; frame < stereo_audio.size() / 2U; ++frame) {
        left_energy += std::abs(stereo_audio[frame * 2U]);
        right_energy += std::abs(stereo_audio[frame * 2U + 1U]);
    }
    assert(left_energy > 1.0);
    assert(right_energy > 1.0);
    assert(std::abs(left_energy - right_energy) > 1.0e-3);
}

void test_silence_mute_and_input_safety() {
    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.reverb = 0.0F;
    DrumMachine muted(kSampleRate, 2U, parameters);
    muted.set_running(true);
    muted.set_muted(true);
    std::array<float, 4096U> muted_guitar{};
    muted_guitar.fill(0.125F);
    const auto dry_guitar = muted_guitar;
    muted.process(muted_guitar, 2U);
    assert(muted_guitar == dry_guitar);

    muted.set_muted(false);
    std::array<float, 96000U> unmuted_guitar{};
    unmuted_guitar.fill(0.125F);
    muted.process(unmuted_guitar, 2U);
    double drum_energy = 0.0;
    for (const float sample : unmuted_guitar) {
        const double drum = static_cast<double>(sample) - 0.125;
        drum_energy += drum * drum;
    }
    assert(drum_energy > 0.01);

    std::array<float, 64U> unsafe{};
    unsafe.fill(std::numeric_limits<float>::quiet_NaN());
    muted.process(unsafe, 2U);
    assert(all_finite(unsafe));

    unsafe.fill(std::numeric_limits<float>::infinity());
    muted.process(unsafe, 2U);
    assert(all_finite(unsafe));

    std::array<float, 16U> unsupported{};
    unsupported.fill(0.375F);
    const auto before = unsupported;
    muted.process(unsupported, 3U);
    assert(unsupported == before);
}

void test_volume_and_mix_are_independent_layer_controls() {
    std::array<float, 1024U> passthrough{};
    passthrough.fill(0.125F);
    const auto original = passthrough;

    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.volume = 0.0F;
    DrumMachine muted_layer(kSampleRate, 2U, parameters);
    muted_layer.set_running(true);
    muted_layer.process(passthrough, 2U);
    assert(passthrough == original);

    parameters.volume = 1.0F;
    DrumMachine unity_layer(kSampleRate, 2U, parameters);
    unity_layer.set_running(true);
    std::array<float, 1024U> generated{};
    generated.fill(0.125F);
    unity_layer.process(generated, 2U);
    assert(generated != original);
}

void test_timing_pause_variation_and_fill_events() {
    DrumMachine timing(kSampleRate, 1U);
    timing.set_running(true);
    std::array<float, kFourStepsAndMarginFrames> beat{};
    timing.process(beat, 1U);
    assert(timing.current_step() == 4U);
    timing.set_running(false);
    std::array<float, 4096U> paused{};
    timing.process(paused, 1U);
    assert(timing.current_step() == 4U);
    timing.set_running(true);

    DrumMachineParameters phrase_parameters;
    phrase_parameters.length_bars = 2U;
    DrumMachine phrase(kSampleRate, 1U, phrase_parameters);
    phrase.set_running(true);
    std::array<float, 16U * 6000U + 8U> bar{};
    phrase.process(bar, 1U);
    assert(phrase.current_bar() == 1U);
    phrase.process(bar, 1U);
    assert(phrase.current_bar() == 0U);

    for (const auto style : {DrumMachineStyle::rock, DrumMachineStyle::pop,
                             DrumMachineStyle::shuffle,
                             DrumMachineStyle::half_time}) {
        DrumMachineParameters style_parameters;
        style_parameters.mix = 1.0F;
        style_parameters.style = style;
        DrumMachine main(kSampleRate, 1U, style_parameters);
        DrumMachine variation(kSampleRate, 1U, style_parameters);
        main.set_running(true);
        variation.set_running(true);
        variation.set_variation(true);
        std::array<float, 96000U> main_audio{};
        std::array<float, 96000U> variation_audio{};
        main.process(main_audio, 1U);
        variation.process(variation_audio, 1U);
        assert(main_audio != variation_audio);
    }

    DrumMachine no_fill(kSampleRate, 1U);
    DrumMachine fill(kSampleRate, 1U);
    no_fill.set_running(true);
    fill.set_running(true);
    fill.trigger_fill();
    std::array<float, 96000U> no_fill_audio{};
    std::array<float, 96000U> fill_audio{};
    no_fill.process(no_fill_audio, 1U);
    fill.process(fill_audio, 1U);
    assert(no_fill_audio != fill_audio);
}

void test_next_pattern_press_hold_transition_and_outro_modes() {
    constexpr std::size_t kBarFrames = 96008U;
    const auto render_bar = [](DrumMachine& effect) {
        std::array<float, kBarFrames> audio{};
        effect.process(audio, 1U);
        return energy(audio);
    };

    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.reverb = 0.0F;

    DrumMachine stopped(kSampleRate, 1U, parameters);
    stopped.next_pattern_press();
    stopped.next_pattern_release();
    stopped.request_outro();
    stopped.set_running(true);
    (void)render_bar(stopped);
    assert(stopped.current_project_part() == 1U);
    assert(!stopped.bridge_transition_active());
    assert(!stopped.outro_active());

    DrumMachine bridge_tap(kSampleRate, 1U, parameters);
    bridge_tap.set_running(true);
    bridge_tap.next_pattern_press();
    bridge_tap.next_pattern_release();
    (void)render_bar(bridge_tap);
    assert(bridge_tap.current_project_part() == 1U);
    assert(!bridge_tap.bridge_transition_active());

    DrumMachine bridge_hold(kSampleRate, 1U, parameters);
    bridge_hold.set_running(true);
    bridge_hold.next_pattern_press();
    allocation_count.store(0U, std::memory_order_relaxed);
    (void)render_bar(bridge_hold);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(bridge_hold.current_project_part() == 1U);
    assert(bridge_hold.bridge_transition_active());
    (void)render_bar(bridge_hold);
    assert(bridge_hold.bridge_transition_active());
    bridge_hold.next_pattern_release();
    (void)render_bar(bridge_hold);
    assert(!bridge_hold.bridge_transition_active());
    assert(bridge_hold.current_project_part() == 2U);

    DrumMachine fill_tap(kSampleRate, 1U, parameters);
    auto fill_parameters = fill_tap.parameters();
    fill_parameters.next_pattern_mode = DrumMachineNextPatternMode::fill;
    fill_tap.configure(fill_parameters);
    fill_tap.set_running(true);
    fill_tap.next_pattern_press();
    fill_tap.next_pattern_release();
    (void)render_bar(fill_tap);
    assert(fill_tap.current_project_part() == 2U);

    DrumMachine fill_hold(kSampleRate, 1U, parameters);
    auto hold_parameters = fill_hold.parameters();
    hold_parameters.next_pattern_mode = DrumMachineNextPatternMode::fill;
    fill_hold.configure(hold_parameters);
    fill_hold.set_running(true);
    fill_hold.next_pattern_press();
    (void)render_bar(fill_hold);
    assert(fill_hold.current_project_part() == 1U);
    fill_hold.next_pattern_release();
    (void)render_bar(fill_hold);
    assert(fill_hold.current_project_part() == 1U);

    DrumMachine fill_hold_tap(kSampleRate, 1U, parameters);
    auto fill_hold_tap_parameters = fill_hold_tap.parameters();
    fill_hold_tap_parameters.next_pattern_mode =
        DrumMachineNextPatternMode::fill_hold;
    fill_hold_tap.configure(fill_hold_tap_parameters);
    fill_hold_tap.set_running(true);
    fill_hold_tap.next_pattern_press();
    fill_hold_tap.next_pattern_release();
    (void)render_bar(fill_hold_tap);
    assert(fill_hold_tap.current_project_part() == 1U);

    DrumMachine fill_hold_long(kSampleRate, 1U, parameters);
    auto fill_hold_long_parameters = fill_hold_long.parameters();
    fill_hold_long_parameters.next_pattern_mode =
        DrumMachineNextPatternMode::fill_hold;
    fill_hold_long.configure(fill_hold_long_parameters);
    fill_hold_long.set_running(true);
    fill_hold_long.next_pattern_press();
    (void)render_bar(fill_hold_long);
    assert(fill_hold_long.current_project_part() == 2U);

    // A double-tap request cancels the pending Next Pattern action and uses
    // the same project-authored Outro path under every documented mode.
    for (const auto mode : {DrumMachineNextPatternMode::bridge,
                            DrumMachineNextPatternMode::fill,
                            DrumMachineNextPatternMode::fill_hold}) {
        DrumMachine outro(kSampleRate, 1U, parameters);
        auto outro_parameters = outro.parameters();
        outro_parameters.next_pattern_mode = mode;
        outro.configure(outro_parameters);
        outro.set_running(true);
        outro.next_pattern_press();
        outro.next_pattern_release();
        outro.request_outro();
        assert(render_bar(outro) > 0.0);
        assert(outro.outro_active());
        assert(outro.current_project_part() == 1U);
        assert(render_bar(outro) > 0.0);
        assert(!outro.running());
        assert(!outro.outro_active());
        assert(outro.current_project_part() == 1U);
    }

    DrumMachineParameters selector_parameters;
    selector_parameters.fill_select = DrumMachineFillSelect::round_robin;
    selector_parameters.fill_enabled_mask = 0x0BU;  // Project fills 1, 2, and 4.
    selector_parameters.next_pattern_mode = DrumMachineNextPatternMode::fill;
    selector_parameters.mix = 1.0F;
    selector_parameters.reverb = 0.0F;

    DrumMachine cancelled_round_robin(kSampleRate, 1U, selector_parameters);
    cancelled_round_robin.set_running(true);
    cancelled_round_robin.next_pattern_press();
    cancelled_round_robin.next_pattern_release();
    assert(cancelled_round_robin.selected_fill_index() == 0U);
    cancelled_round_robin.request_outro();
    (void)render_bar(cancelled_round_robin);
    (void)render_bar(cancelled_round_robin);
    assert(!cancelled_round_robin.running());
    assert(cancelled_round_robin.selected_fill_index() == 0U);
    cancelled_round_robin.trigger_fill();
    assert(cancelled_round_robin.selected_fill_index() == 0U);

    DrumMachine completed_round_robin(kSampleRate, 1U, selector_parameters);
    completed_round_robin.set_running(true);
    completed_round_robin.next_pattern_press();
    completed_round_robin.next_pattern_release();
    (void)render_bar(completed_round_robin);
    assert(completed_round_robin.selected_fill_index() == 0U);
    completed_round_robin.trigger_fill();
    assert(completed_round_robin.selected_fill_index() == 1U);

    auto random_selector_parameters = selector_parameters;
    random_selector_parameters.fill_select = DrumMachineFillSelect::random;
    DrumMachine cancelled_random(kSampleRate, 1U, random_selector_parameters);
    cancelled_random.set_running(true);
    cancelled_random.next_pattern_press();
    cancelled_random.next_pattern_release();
    cancelled_random.request_outro();
    (void)render_bar(cancelled_random);
    (void)render_bar(cancelled_random);
    cancelled_random.trigger_fill();
    DrumMachine fresh_random(kSampleRate, 1U, random_selector_parameters);
    fresh_random.trigger_fill();
    assert(cancelled_random.selected_fill_index() ==
           fresh_random.selected_fill_index());

    DrumMachine reset_pending(kSampleRate, 1U, parameters);
    reset_pending.set_running(true);
    reset_pending.next_pattern_press();
    (void)render_bar(reset_pending);
    assert(reset_pending.bridge_transition_active());
    reset_pending.reset();
    assert(!reset_pending.bridge_transition_active());
    assert(!reset_pending.outro_active());
    assert(reset_pending.current_project_part() == 1U);
    reset_pending.set_running(true);
    (void)render_bar(reset_pending);
    assert(!reset_pending.bridge_transition_active());
    assert(reset_pending.current_project_part() == 1U);
}

void test_auto_fill_runs_at_the_selected_pattern_bar_interval() {
    DrumMachineParameters two_bar_parameters;
    two_bar_parameters.mix = 1.0F;
    two_bar_parameters.reverb = 0.0F;
    two_bar_parameters.kick_mix = 0.0F;
    two_bar_parameters.snare_mix = 0.0F;
    two_bar_parameters.cymbal_mix = 0.0F;
    two_bar_parameters.tom_mix = 1.0F;
    two_bar_parameters.length_bars = 4U;
    two_bar_parameters.auto_fill = true;
    two_bar_parameters.auto_fill_rate_bars = 2U;

    auto four_bar_parameters = two_bar_parameters;
    four_bar_parameters.auto_fill_rate_bars = 4U;

    DrumMachine every_two_bars(kSampleRate, 1U, two_bar_parameters);
    DrumMachine every_four_bars(kSampleRate, 1U, four_bar_parameters);
    assert(every_two_bars.parameters().auto_fill);
    assert(every_two_bars.parameters().auto_fill_rate_bars == 2U);
    assert(every_four_bars.parameters().auto_fill_rate_bars == 4U);
    every_two_bars.set_running(true);
    every_four_bars.set_running(true);

    constexpr std::size_t frames_per_bar = 96000U;
    constexpr std::size_t frames = frames_per_bar * 4U + 8U;
    std::vector<float> two_bar_audio(frames, 0.0F);
    std::vector<float> four_bar_audio(frames, 0.0F);
    allocation_count.store(0U, std::memory_order_relaxed);
    every_two_bars.process(two_bar_audio, 1U);
    every_four_bars.process(four_bar_audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(two_bar_audio != four_bar_audio);
    assert(energy(two_bar_audio) > energy(four_bar_audio));

    std::array<std::size_t, 4U> changed_samples_by_bar{};
    constexpr std::size_t frames_per_step = frames_per_bar / 16U;
    for (std::size_t bar = 0U; bar < changed_samples_by_bar.size(); ++bar) {
        const std::size_t fill_window =
            bar * frames_per_bar + 12U * frames_per_step;
        for (std::size_t offset = 0U; offset < frames_per_step; ++offset) {
            const std::size_t frame = fill_window + offset;
            if (std::abs(two_bar_audio[frame] - four_bar_audio[frame]) >
                1.0e-3F) {
                ++changed_samples_by_bar[bar];
            }
        }
    }
    assert(changed_samples_by_bar[0U] == 0U);
    assert(changed_samples_by_bar[1U] > 0U);
    assert(changed_samples_by_bar[2U] == 0U);
    assert(changed_samples_by_bar[3U] == 0U);

    auto bounded = two_bar_parameters;
    bounded.auto_fill_rate_bars = 99U;
    every_two_bars.configure(bounded);
    assert(every_two_bars.parameters().auto_fill_rate_bars == 16U);
}

void test_one_bar_count_in_precedes_the_pattern() {
    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.reverb = 0.0F;
    DrumMachine effect(kSampleRate, 1U, parameters);

    effect.start_with_count_in();
    assert(effect.count_in_active());
    std::array<float, 96008U> count_in{};
    allocation_count.store(0U, std::memory_order_relaxed);
    effect.process(std::span<float>(count_in.data(), 95992U), 1U);
    assert(effect.count_in_active());
    effect.process(std::span<float>(count_in.data() + 95992U, 16U), 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(energy(count_in) > 0.01);
    assert(!effect.count_in_active());
    assert(effect.current_step() == 0U);

    std::array<float, 6008U> pattern_start{};
    effect.process(pattern_start, 1U);
    assert(energy(pattern_start) > 0.01);
    assert(effect.current_step() == 1U);

    effect.reset();
    assert(!effect.count_in_active());
    effect.start_with_count_in();
    assert(effect.count_in_active());
}

void test_sample_rate_can_be_reconfigured_without_allocation() {
    DrumMachine effect(48000.0F, 2U);
    assert(effect.set_sample_rate(44100.0F));
    effect.start_with_count_in();
    std::array<float, 2U * 128U> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 689U; ++callback) {
        effect.process(block, 2U);
    }
    assert(effect.count_in_active());
    effect.process(block, 2U);
    assert(!effect.count_in_active());
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(!effect.set_sample_rate(96001.0F));
    assert(!effect.set_sample_rate(std::numeric_limits<float>::quiet_NaN()));
}

void test_phrase_length_changes_turnaround_content() {
    DrumMachineParameters one_bar_parameters;
    one_bar_parameters.mix = 1.0F;
    one_bar_parameters.reverb = 0.0F;
    one_bar_parameters.kick_mix = 0.0F;
    one_bar_parameters.snare_mix = 0.0F;
    one_bar_parameters.cymbal_mix = 0.0F;
    one_bar_parameters.tom_mix = 1.0F;
    one_bar_parameters.length_bars = 1U;
    auto two_bar_parameters = one_bar_parameters;
    two_bar_parameters.length_bars = 2U;

    DrumMachine one_bar(kSampleRate, 1U, one_bar_parameters);
    DrumMachine two_bar(kSampleRate, 1U, two_bar_parameters);
    one_bar.set_running(true);
    two_bar.set_running(true);
    std::array<float, 192008U> one_bar_audio{};
    std::array<float, 192008U> two_bar_audio{};
    one_bar.process(one_bar_audio, 1U);
    two_bar.process(two_bar_audio, 1U);
    assert(one_bar_audio != two_bar_audio);
    assert(energy(one_bar_audio) > energy(two_bar_audio));
}

void test_generated_output_is_bounded_at_extreme_project_settings() {
    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    parameters.intensity = 1.0F;
    parameters.groove = 1.0F;
    parameters.kick_mix = 1.0F;
    parameters.snare_mix = 1.0F;
    parameters.cymbal_mix = 1.0F;
    parameters.tom_mix = 1.0F;
    parameters.eq_db = 12.0F;
    parameters.timbre = 1.0F;
    parameters.tuning_semitones = 12.0F;
    parameters.reverb = 1.0F;
    parameters.drive = 1.0F;
    DrumMachine effect(kSampleRate, 2U, parameters);
    effect.set_running(true);
    std::array<float, 96000U> generated{};
    effect.process(generated, 2U);
    assert(all_finite(generated));
    for (const float sample : generated) {
        assert(std::abs(sample) <= 8.0F);
    }

    generated.fill(std::numeric_limits<float>::max());
    effect.process(generated, 2U);
    assert(all_finite(generated));
    for (const float sample : generated) {
        assert(std::abs(sample) <= 1000008.0F);
    }
}

void test_partition_invariance_and_reset_reproducibility() {
    DrumMachineParameters parameters;
    parameters.tempo_bpm = 127.3;
    parameters.mix = 0.7F;
    parameters.groove = 0.8F;
    parameters.style = DrumMachineStyle::shuffle;
    parameters.length_bars = 3U;
    DrumMachine whole(kSampleRate, 2U, parameters);
    DrumMachine partitioned(kSampleRate, 2U, parameters);
    whole.set_running(true);
    partitioned.set_running(true);
    std::array<float, 32768U * 2U> whole_audio{};
    std::array<float, 32768U * 2U> partitioned_audio{};
    whole.process(whole_audio, 2U);

    std::size_t offset_frames = 0U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t frames = std::min(
            block_frames, 32768U - offset_frames);
        partitioned.process(std::span<float>(
            partitioned_audio.data() + offset_frames * 2U, frames * 2U), 2U);
        offset_frames += frames;
    }
    while (offset_frames < 32768U) {
        const std::size_t frames =
            std::min<std::size_t>(333U, 32768U - offset_frames);
        partitioned.process(std::span<float>(
            partitioned_audio.data() + offset_frames * 2U, frames * 2U), 2U);
        offset_frames += frames;
    }
    assert(whole_audio == partitioned_audio);

    std::array<float, 8192U> after_reset{};
    std::array<float, 8192U> fresh{};
    DrumMachine reset_effect(kSampleRate, 1U, parameters);
    reset_effect.set_running(true);
    reset_effect.process(after_reset, 1U);
    reset_effect.reset();
    reset_effect.process(fresh, 1U);
    assert(after_reset == fresh);
}

void test_process_has_no_allocations_and_reports_memory() {
    DrumMachineParameters parameters;
    parameters.mix = 0.8F;
    parameters.reverb = 0.6F;
    DrumMachine effect(kSampleRate, 2U, parameters);
    effect.set_running(true);
    std::array<float, 4096U> audio{};
    allocation_count.store(0U, std::memory_order_relaxed);
    effect.process(audio, 2U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(all_finite(audio));
    assert(effect.memory_bytes() == sizeof(effect));
    assert(effect.memory_bytes() >= 49152U);
    assert(effect.memory_bytes() < 55000U);
}

void test_stopped_transport_is_passthrough_until_started() {
    DrumMachineParameters parameters;
    parameters.mix = 1.0F;
    DrumMachine effect(kSampleRate, 2U, parameters);
    std::array<float, 8192U> audio{};
    audio.fill(0.125F);
    const auto original = audio;
    effect.process(audio, 2U);
    assert(audio == original);
    assert(effect.current_step() == 0U);

    effect.set_running(true);
    effect.process(audio, 2U);
    assert(audio != original);
}

}  // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_defaults_and_controls_are_bounded();
    test_project_fill_select_modes_and_enabled_set();
    test_project_fill_variations_change_only_project_authored_turnaround();
        test_accent_select_one_shot_quantize_and_volume();
    test_auto_tempo_applies_project_pattern_bpm_on_style_change();
    test_constructor_rejects_invalid_layout_and_sample_rate();
    test_supported_rates_keep_all_reverb_taps_in_bounds();
    test_generates_audible_finite_stereo_and_mono_output();
    test_silence_mute_and_input_safety();
    test_volume_and_mix_are_independent_layer_controls();
    test_timing_pause_variation_and_fill_events();
    test_next_pattern_press_hold_transition_and_outro_modes();
    test_auto_fill_runs_at_the_selected_pattern_bar_interval();
    test_one_bar_count_in_precedes_the_pattern();
    test_sample_rate_can_be_reconfigured_without_allocation();
    test_phrase_length_changes_turnaround_content();
    test_generated_output_is_bounded_at_extreme_project_settings();
    test_partition_invariance_and_reset_reproducibility();
    test_process_has_no_allocations_and_reports_memory();
    test_stopped_transport_is_passthrough_until_started();
    std::fprintf(stdout, "All TabletFX Prime Drum Machine tests passed.\n");
    return 0;
}
