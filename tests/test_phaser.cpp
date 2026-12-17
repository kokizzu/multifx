#include "tabletfx/effects/phaser.hpp"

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

std::vector<float> make_tone(float frequency_hz, std::size_t frames,
                             std::uint32_t sample_rate = 48000) {
    std::vector<float> samples(frames);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        samples[frame] = 0.5F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / static_cast<float>(sample_rate));
    }
    return samples;
}

float rms(std::span<const float> samples) {
    double energy = 0.0;
    for (float sample : samples) energy += static_cast<double>(sample) * sample;
    return static_cast<float>(std::sqrt(energy / static_cast<double>(samples.size())));
}

void test_defaults_bounds_and_stage_choices() {
    tabletfx::Phaser phaser;
    const auto defaults = phaser.parameters();
    require(phaser.id() == "phaser", "phaser stable ID changed");
    require(defaults.rate_hz == 0.5F && !defaults.tempo_sync &&
                defaults.tempo_bpm == 120.0F &&
                defaults.tap_division == tabletfx::DelayDivision::quarter &&
                defaults.minimum_hz == 250.0F &&
                defaults.maximum_hz == 1600.0F && defaults.feedback == 0.2F &&
                defaults.stages == 4 && defaults.mix == 0.5F &&
                defaults.smoothing_ms == 10.0F && defaults.stereo &&
                !defaults.global_mix_enabled && defaults.global_mix_offset == 0.0F,
            "sane phaser defaults changed");
    require(phaser.effective_rate_hz() == defaults.rate_hz,
            "Sync-off default did not retain the free-running LFO rate");
    require(phaser.memory_bytes() == sizeof(phaser),
            "phaser fixed-state memory estimate is inaccurate");

    tabletfx::PhaserParameters parameters;
    parameters.rate_hz = 20.0F;
    parameters.minimum_hz = 1800.0F;
    parameters.maximum_hz = 800.0F;
    parameters.feedback = 2.0F;
    parameters.stages = 7;
    parameters.mix = -1.0F;
    parameters.smoothing_ms = 2000.0F;
    phaser.set_parameters(parameters);
    const auto bounds = phaser.parameters();
    require(bounds.rate_hz == 8.0F && bounds.minimum_hz == 800.0F &&
                bounds.maximum_hz == 1800.0F && bounds.feedback == 0.7F &&
                bounds.stages == 4 && bounds.mix == 0.0F &&
                bounds.smoothing_ms == 1000.0F,
            "phaser parameter bounds or stage fallback changed");

    tabletfx::PhaserParameters output_rate_parameters;
    output_rate_parameters.rate_hz = 9.5F;
    tabletfx::Phaser output_rate(48000.0F, 2, output_rate_parameters, true);
    require(output_rate.parameters().rate_hz == 9.5F,
            "explicit output phaser rate range was not retained");

    parameters.stages = 6;
    parameters.feedback = -0.7F;
    phaser.set_parameters(parameters);
    require(phaser.parameters().stages == 6 && phaser.parameters().feedback == -0.7F,
            "phaser rejected a supported stage count or negative feedback");
    parameters.stages = 8;
    phaser.set_parameters(parameters);
    require(phaser.parameters().stages == 8, "phaser rejected eight stages");
    parameters.stages = 10;
    phaser.set_parameters(parameters);
    require(phaser.parameters().stages == 10, "phaser rejected ten stages");
    parameters.stages = 12;
    phaser.set_parameters(parameters);
    require(phaser.parameters().stages == 12, "phaser rejected twelve stages");

    parameters = {};
    parameters.rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.minimum_hz = std::numeric_limits<float>::infinity();
    parameters.maximum_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.feedback = std::numeric_limits<float>::quiet_NaN();
    parameters.mix = std::numeric_limits<float>::infinity();
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    phaser.set_parameters(parameters);
    const auto finite = phaser.parameters();
    require(finite.rate_hz == 0.5F && finite.minimum_hz == 250.0F &&
                finite.maximum_hz == 1600.0F && finite.feedback == 0.2F &&
                finite.mix == 0.5F && finite.smoothing_ms == 10.0F,
            "non-finite phaser parameters did not use safe defaults");
}

void test_project_global_mix_is_opt_in_and_preserves_base_mix() {
    using tabletfx::Phaser;
    using tabletfx::PhaserParameters;

    PhaserParameters baseline_parameters;
    Phaser baseline(48000.0F, 2U, baseline_parameters);
    PhaserParameters stored_parameters = baseline_parameters;
    stored_parameters.global_mix_offset = 20.0F;
    Phaser stored_but_disabled(48000.0F, 2U, stored_parameters);
    require(stored_but_disabled.parameters().mix == baseline_parameters.mix &&
                stored_but_disabled.parameters().global_mix_offset == 20.0F &&
                !stored_but_disabled.parameters().global_mix_enabled,
            "disabled offset did not preserve its stored value and base Mix");

    stored_parameters.global_mix_offset = 75.0F;
    Phaser bounded_offset(48000.0F, 2U, stored_parameters);
    require(bounded_offset.parameters().global_mix_offset == 50.0F,
            "Global Mix offset exceeded its project-authored ±50 pp range");
    stored_parameters.global_mix_offset = 20.0F;

    std::vector<float> base_audio = make_tone(330.0F, 4096U);
    std::vector<float> disabled_audio = base_audio;
    baseline.process(base_audio, 2U);
    stored_but_disabled.process(disabled_audio, 2U);
    require(base_audio == disabled_audio,
            "stored Global Mix offset changed Phaser while the option was disabled");

    stored_parameters.global_mix_enabled = true;
    Phaser raised(48000.0F, 2U, stored_parameters);
    std::vector<float> raised_audio = make_tone(330.0F, 4096U);
    raised.process(raised_audio, 2U);
    double raised_difference = 0.0;
    for (std::size_t i = 0U; i < raised_audio.size(); ++i) {
        const double delta = static_cast<double>(raised_audio[i]) - base_audio[i];
        raised_difference += delta * delta;
    }
    require(raised_difference > 1.0e-4,
            "enabled positive Global Mix offset did not change the wet/dry balance");
    require(raised.parameters().mix == baseline_parameters.mix &&
                raised.parameters().global_mix_offset == 20.0F &&
                raised.parameters().global_mix_enabled,
            "effective project mix overwrote the user's base Mix value");

    stored_parameters.global_mix_offset = -20.0F;
    Phaser lowered(48000.0F, 2U, stored_parameters);
    std::vector<float> lowered_audio = make_tone(330.0F, 4096U);
    lowered.process(lowered_audio, 2U);
    require(lowered_audio != base_audio,
            "enabled negative Global Mix offset did not change the wet/dry balance");

    stored_parameters.mix = 0.9F;
    stored_parameters.global_mix_offset = 50.0F;
    Phaser upper_clamped(48000.0F, 2U, stored_parameters);
    stored_parameters.mix = 1.0F;
    stored_parameters.global_mix_offset = 0.0F;
    Phaser full_wet(48000.0F, 2U, stored_parameters);
    std::vector<float> upper_audio = make_tone(220.0F, 2048U);
    std::vector<float> full_wet_audio = upper_audio;
    upper_clamped.process(upper_audio, 2U);
    full_wet.process(full_wet_audio, 2U);
    require(upper_audio == full_wet_audio,
            "positive project mix offset did not clamp the effective mix to 100%");

    stored_parameters.mix = 0.1F;
    stored_parameters.global_mix_offset = -50.0F;
    Phaser lower_clamped(48000.0F, 2U, stored_parameters);
    stored_parameters.mix = 0.0F;
    stored_parameters.global_mix_offset = 0.0F;
    Phaser full_dry(48000.0F, 2U, stored_parameters);
    std::vector<float> lower_audio = make_tone(220.0F, 2048U);
    std::vector<float> full_dry_audio = lower_audio;
    lower_clamped.process(lower_audio, 2U);
    full_dry.process(full_dry_audio, 2U);
    require(lower_audio == full_dry_audio,
            "negative project mix offset did not clamp the effective mix to 0%");

    stored_parameters.global_mix_offset = std::numeric_limits<float>::infinity();
    Phaser non_finite(48000.0F, 2U, stored_parameters);
    require(non_finite.parameters().global_mix_offset == 0.0F,
            "non-finite project offset did not fall back to zero");
}

void test_stereo_toggle_and_default_compatibility() {
    // Preserve source compatibility for callers that aggregate-initialize the
    // previous parameter fields and rely on trailing defaults.
    const tabletfx::PhaserParameters legacy_parameters{
        1.3F, false, 120.0F, tabletfx::DelayDivision::quarter,
        150.0F, 2800.0F, 0.0F, 4, 1.0F, 0.0F};
    require(legacy_parameters.stereo,
            "omitting the new trailing stereo field changed legacy defaults");

    auto defaults = legacy_parameters;
    auto explicit_stereo = legacy_parameters;
    explicit_stereo.stereo = true;
    tabletfx::Phaser default_phaser(48000.0F, 2, defaults);
    tabletfx::Phaser explicit_stereo_phaser(48000.0F, 2, explicit_stereo);
    std::array<float, 4096> default_output{};
    for (std::size_t frame = 0; frame < default_output.size() / 2; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 437.0F *
            static_cast<float>(frame) / 48000.0F);
        default_output[frame * 2] = sample;
        default_output[frame * 2 + 1] = sample;
    }
    auto explicit_output = default_output;
    default_phaser.process(default_output, 2);
    explicit_stereo_phaser.process(explicit_output, 2);
    require(default_output == explicit_output,
            "default stereo mode differs from explicit legacy stereo behavior");
    bool stereo_channels_differ = false;
    for (std::size_t frame = 0; frame < default_output.size() / 2; ++frame) {
        stereo_channels_differ = stereo_channels_differ ||
            std::abs(default_output[frame * 2] - default_output[frame * 2 + 1]) > 1.0e-5F;
    }
    require(stereo_channels_differ,
            "stereo-enabled phaser no longer uses opposing L/R LFO sweeps");

    auto linked = legacy_parameters;
    linked.stereo = false;
    tabletfx::Phaser linked_phaser(48000.0F, 2, legacy_parameters);
    linked_phaser.set_parameters(linked);
    require(!linked_phaser.parameters().stereo,
            "phaser parameter update did not retain stereo-off state");
    std::array<float, 4096> linked_output{};
    for (std::size_t frame = 0; frame < linked_output.size() / 2; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 437.0F *
            static_cast<float>(frame) / 48000.0F);
        linked_output[frame * 2] = sample;
        linked_output[frame * 2 + 1] = sample;
    }
    linked_phaser.process(linked_output, 2);
    for (std::size_t frame = 0; frame < linked_output.size() / 2; ++frame) {
        require(linked_output[frame * 2] == linked_output[frame * 2 + 1],
                "stereo-off phaser did not link L/R sweep phase");
    }
}

void test_tempo_sync_divisions() {
    constexpr std::array<float, 14> expected_rates{
        0.5F, 2.0F / 3.0F, 1.0F, 4.0F / 3.0F, 2.0F, 3.0F,
        8.0F / 3.0F, 4.0F, 6.0F, 16.0F / 3.0F, 8.0F, 12.0F,
        16.0F, 32.0F,
    };
    tabletfx::PhaserParameters parameters;
    parameters.tempo_sync = true;
    parameters.tempo_bpm = 120.0F;
    tabletfx::Phaser phaser(48000.0F, 1, parameters);
    for (std::size_t index = 0; index < expected_rates.size(); ++index) {
        parameters.tap_division = static_cast<tabletfx::DelayDivision>(index);
        phaser.set_parameters(parameters);
        require(std::abs(phaser.effective_rate_hz() - expected_rates[index]) < 1.0e-5F,
                "Phaser Tap Division does not map to the expected 120 BPM rate");
    }

    tabletfx::PhaserParameters free_parameters;
    free_parameters.rate_hz = 1.7F;
    tabletfx::Phaser free_rate(48000.0F, 1, free_parameters);
    auto stored_sync_values = free_parameters;
    stored_sync_values.tempo_bpm = 300.0F;
    stored_sync_values.tap_division = tabletfx::DelayDivision::sixty_fourth;
    tabletfx::Phaser free_with_stored_sync(48000.0F, 1, stored_sync_values);
    require(!free_with_stored_sync.parameters().tempo_sync &&
                free_with_stored_sync.effective_rate_hz() ==
                    free_rate.effective_rate_hz(),
            "stored BPM/division changed the Phaser rate while Sync was off");
    auto free_input = make_tone(330.0F, 4096U);
    auto stored_input = free_input;
    free_rate.process(free_input, 1U);
    free_with_stored_sync.process(stored_input, 1U);
    require(free_input == stored_input,
            "stored BPM/division changed audio while Sync was off");

    parameters.tempo_bpm = 1.0F;
    parameters.tap_division = tabletfx::DelayDivision::quarter;
    phaser.set_parameters(parameters);
    require(phaser.parameters().tempo_bpm == 20.0F &&
                std::abs(phaser.effective_rate_hz() - (1.0F / 3.0F)) < 1.0e-5F,
            "tempo sync did not clamp to the project-authored minimum BPM");

    parameters.tempo_bpm = 1000.0F;
    parameters.tap_division = tabletfx::DelayDivision::sixty_fourth;
    phaser.set_parameters(parameters);
    require(phaser.parameters().tempo_bpm == 300.0F &&
                phaser.effective_rate_hz() == 80.0F,
            "tempo sync did not clamp BPM and the project rate ceiling");

    parameters.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    parameters.tap_division = static_cast<tabletfx::DelayDivision>(255);
    phaser.set_parameters(parameters);
    require(phaser.parameters().tempo_bpm == 120.0F &&
                phaser.parameters().tap_division == tabletfx::DelayDivision::quarter &&
                phaser.effective_rate_hz() == 2.0F,
            "Phaser tempo controls did not use safe invalid-value fallbacks");

    parameters.tempo_sync = false;
    parameters.rate_hz = 0.5F;
    phaser.set_parameters(parameters);
    require(phaser.effective_rate_hz() == 0.5F,
            "Phaser free-rate mode changed when tempo sync is disabled");
}

void test_tempo_sync_stereo_reset_and_finite_recovery() {
    tabletfx::PhaserParameters parameters;
    parameters.tempo_sync = true;
    parameters.tempo_bpm = 120.0F;
    parameters.tap_division = tabletfx::DelayDivision::eighth;
    parameters.minimum_hz = 250.0F;
    parameters.maximum_hz = 1600.0F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::Phaser stereo(48000.0F, 2U, parameters);
    std::array<float, 4096> stereo_input{};
    for (std::size_t frame = 0; frame < stereo_input.size() / 2U; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 437.0F *
            static_cast<float>(frame) / 48000.0F);
        stereo_input[frame * 2U] = sample;
        stereo_input[frame * 2U + 1U] = sample;
    }
    stereo.process(stereo_input, 2U);
    bool stereo_channels_differ = false;
    for (std::size_t frame = 0; frame < stereo_input.size() / 2U; ++frame) {
        stereo_channels_differ = stereo_channels_differ ||
            std::abs(stereo_input[frame * 2U] - stereo_input[frame * 2U + 1U]) > 1.0e-5F;
    }
    require(stereo_channels_differ,
            "tempo sync disabled the opposing stereo LFO phases");

    parameters.stereo = false;
    tabletfx::Phaser linked(48000.0F, 2U, parameters);
    auto linked_input = std::array<float, 4096>{};
    for (std::size_t frame = 0; frame < linked_input.size() / 2U; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 437.0F *
            static_cast<float>(frame) / 48000.0F);
        linked_input[frame * 2U] = sample;
        linked_input[frame * 2U + 1U] = sample;
    }
    linked.process(linked_input, 2U);
    for (std::size_t frame = 0; frame < linked_input.size() / 2U; ++frame) {
        require(linked_input[frame * 2U] == linked_input[frame * 2U + 1U],
                "tempo sync broke linked stereo behavior when Stereo was off");
    }

    parameters.stereo = true;
    std::array<float, 512> impulse{};
    impulse[0] = 1.0F;
    auto reset_output = impulse;
    stereo.reset();
    tabletfx::Phaser fresh(48000.0F, 2U, parameters);
    auto fresh_output = impulse;
    stereo.process(reset_output, 2U);
    fresh.process(fresh_output, 2U);
    require(reset_output == fresh_output,
            "tempo-synced phaser reset did not match a fresh instance");

    tabletfx::Phaser recovery(48000.0F, 2U, parameters);
    std::array<float, 8> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.2F,
        std::numeric_limits<float>::quiet_NaN(), 0.1F,
        std::numeric_limits<float>::infinity(), -0.1F};
    recovery.process(invalid, 2U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "tempo-synced phaser emitted non-finite output during recovery");
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "tempo-synced phaser did not silence non-finite input samples");
}

void test_modulation_phase_reset_preserves_filter_history() {
    tabletfx::PhaserParameters parameters;
    parameters.rate_hz = 8.0F;
    parameters.minimum_hz = 250.0F;
    parameters.maximum_hz = 1600.0F;
    parameters.feedback = 0.4F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::Phaser seeded(48000.0F, 1U, parameters);
    std::array<float, 256> prefix{};
    prefix[0] = 1.0F;
    seeded.process(prefix, 1U);

    auto phase_reset = seeded;
    auto uninterrupted = seeded;
    phase_reset.reset_modulation_phase();
    std::array<float, 256> probe{};
    for (std::size_t frame = 0; frame < probe.size(); ++frame) {
        probe[frame] = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 437.0F *
            static_cast<float>(frame + prefix.size()) / 48000.0F);
    }
    auto reset_probe = probe;
    uninterrupted.process(probe, 1U);
    phase_reset.process(reset_probe, 1U);
    require(probe != reset_probe,
            "phase-only reset did not restart the Phaser LFO sweep");

    auto retained_history = seeded;
    auto full_reset = seeded;
    retained_history.reset_modulation_phase();
    full_reset.reset();
    std::array<float, 256> silence{};
    auto retained_tail = silence;
    auto cleared_tail = silence;
    retained_history.process(retained_tail, 1U);
    full_reset.process(cleared_tail, 1U);
    require(rms(retained_tail) > 1.0e-6F,
            "phase-only reset discarded the existing all-pass/feedback tail");
    require(std::all_of(cleared_tail.begin(), cleared_tail.end(),
                        [](float sample) { return sample == 0.0F; }),
            "full Phaser reset no longer clears filter and feedback history");
    require(retained_history.parameters().rate_hz == parameters.rate_hz &&
                retained_history.parameters().stages == parameters.stages &&
                retained_history.parameters().stereo == parameters.stereo,
            "phase-only reset changed Phaser controls");
}

void test_notch_and_selectable_stages() {
    tabletfx::PhaserParameters parameters;
    parameters.rate_hz = 0.5F;
    parameters.minimum_hz = 1000.0F;
    parameters.maximum_hz = 1000.0F;
    parameters.feedback = 0.0F;
    parameters.stages = 4;
    parameters.mix = 0.5F;
    parameters.smoothing_ms = 0.0F;

    auto four_stage_tone = make_tone(500.0F, 8192);
    const auto dry_reference = make_tone(500.0F, 7168);
    tabletfx::Phaser four_stage(48000.0F, 1, parameters);
    four_stage.process(four_stage_tone, 1);
    const float output_ratio = rms(std::span<const float>(four_stage_tone).subspan(1024)) /
                               rms(dry_reference);
    require(output_ratio < 0.4F,
            "four-stage phaser did not create a dry/wet cancellation notch");

    std::array<float, 1024> four{}, six{}, eight{}, ten{}, twelve{};
    four[0] = six[0] = eight[0] = ten[0] = twelve[0] = 1.0F;
    tabletfx::Phaser four_effect(48000.0F, 1, parameters);
    parameters.stages = 6;
    tabletfx::Phaser six_effect(48000.0F, 1, parameters);
    parameters.stages = 8;
    tabletfx::Phaser eight_effect(48000.0F, 1, parameters);
    parameters.stages = 10;
    tabletfx::Phaser ten_effect(48000.0F, 1, parameters);
    parameters.stages = 12;
    tabletfx::Phaser twelve_effect(48000.0F, 1, parameters);
    four_effect.process(four, 1);
    six_effect.process(six, 1);
    eight_effect.process(eight, 1);
    ten_effect.process(ten, 1);
    twelve_effect.process(twelve, 1);
    require(four != six && six != eight && four != eight &&
                eight != ten && ten != twelve && four != twelve,
            "selectable 4/6/8/10/12-stage phasers did not produce distinct responses");

    parameters.stages = 12;
    parameters.mix = 1.0F;
    tabletfx::Phaser switching(48000.0F, 1, parameters);
    std::array<float, 1024> prior_tail{};
    prior_tail[0] = 1.0F;
    switching.process(prior_tail, 1);
    parameters.stages = 10;
    switching.set_parameters(parameters);
    std::array<float, 128> cleared_tail{};
    switching.process(cleared_tail, 1);
    require(std::all_of(cleared_tail.begin(), cleared_tail.end(),
                        [](float sample) { return sample == 0.0F; }),
            "phaser stage-count change retained stale all-pass history");
}

void test_dry_mix_stereo_and_modulation() {
    tabletfx::PhaserParameters parameters;
    parameters.minimum_hz = 500.0F;
    parameters.maximum_hz = 1800.0F;
    parameters.feedback = 0.4F;
    parameters.mix = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Phaser dry(48000.0F, 1, parameters);
    std::array<float, 256> dry_signal{};
    for (std::size_t i = 0; i < dry_signal.size(); ++i) {
        dry_signal[i] = static_cast<float>(static_cast<int>(i % 23) - 11) / 11.0F;
    }
    const auto expected_dry = dry_signal;
    dry.process(dry_signal, 1);
    require(dry_signal == expected_dry, "zero-mix phaser changed the dry signal");

    parameters.mix = 1.0F;
    tabletfx::Phaser stereo(48000.0F, 2, parameters);
    std::array<float, 512> stereo_impulse{};
    stereo_impulse[0] = 1.0F;
    stereo.process(stereo_impulse, 2);
    for (std::size_t i = 1; i < stereo_impulse.size(); i += 2) {
        require(std::abs(stereo_impulse[i]) < 1.0e-7F,
                "stereo phaser leaked the left input into the right channel");
    }

    parameters.rate_hz = 1.0F;
    parameters.minimum_hz = 250.0F;
    parameters.maximum_hz = 1600.0F;
    tabletfx::Phaser moving(48000.0F, 1, parameters);
    parameters.minimum_hz = 900.0F;
    parameters.maximum_hz = 900.0F;
    tabletfx::Phaser fixed(48000.0F, 1, parameters);
    auto input = make_tone(500.0F, 12000);
    auto modulated = input;
    auto stationary = input;
    moving.process(modulated, 1);
    fixed.process(stationary, 1);
    double difference_energy = 0.0;
    for (std::size_t i = 256; i < modulated.size(); ++i) {
        const double difference = static_cast<double>(modulated[i] - stationary[i]);
        difference_energy += difference * difference;
    }
    require(std::sqrt(difference_energy / static_cast<double>(modulated.size() - 256)) > 0.01,
            "phaser LFO did not move its notch response");
}

void test_smoothing_blocks_reset_and_feedback_stability() {
    tabletfx::Phaser whole(48000.0F, 2);
    tabletfx::Phaser chunks(48000.0F, 2);
    std::vector<float> input(4096);
    for (std::size_t frame = 0; frame < input.size() / 2; ++frame) {
        const float value = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 330.0F *
            static_cast<float>(frame) / 48000.0F);
        input[frame * 2] = value;
        input[frame * 2 + 1] = -value * 0.5F;
    }
    auto a = input;
    auto b = input;
    whole.process(a, 2);
    for (std::size_t offset = 0; offset < b.size();) {
        const std::size_t count = std::min<std::size_t>(318, b.size() - offset);
        chunks.process(std::span<float>(b.data() + offset, count), 2);
        offset += count;
    }
    require(a == b, "phaser output changed with block partitioning");

    tabletfx::PhaserParameters changed;
    changed.rate_hz = 2.0F;
    changed.minimum_hz = 350.0F;
    changed.maximum_hz = 2400.0F;
    changed.feedback = -0.65F;
    changed.stages = 8;
    changed.mix = 0.8F;
    whole.set_parameters(changed);
    chunks.set_parameters(changed);
    std::array<float, 256> changed_a{};
    changed_a.fill(0.2F);
    auto changed_b = changed_a;
    whole.process(changed_a, 2);
    chunks.process(changed_b, 2);
    require(changed_a == changed_b, "smoothed phaser retarget differs across blocks");

    std::array<float, 512> impulse{};
    impulse[0] = 1.0F;
    auto reset_output = impulse;
    whole.reset();
    tabletfx::Phaser fresh(48000.0F, 2, changed);
    auto fresh_output = impulse;
    whole.process(reset_output, 2);
    fresh.process(fresh_output, 2);
    require(reset_output == fresh_output, "phaser reset does not match fresh state");

    changed.feedback = 0.7F;
    tabletfx::Phaser bounded_feedback(48000.0F, 1, changed);
    std::vector<float> feedback_impulse(48000, 0.0F);
    feedback_impulse[0] = 1.0F;
    bounded_feedback.process(feedback_impulse, 1);
    require(std::all_of(feedback_impulse.begin(), feedback_impulse.end(),
                        [](float sample) { return std::isfinite(sample) &&
                                                   std::abs(sample) < 8.0F; }),
            "bounded phaser feedback became unstable");
}

void test_no_allocations_invalid_samples_and_layout() {
    tabletfx::Phaser mono(48000.0F, 1);
    std::array<float, 5> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(invalid, 1);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "phaser did not replace non-finite input with silence");

    std::array<float, 4> wrong_layout{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = wrong_layout;
    mono.process(wrong_layout, 2);
    require(wrong_layout == before, "phaser modified a mismatched channel layout");

    std::array<float, 512> block{};
    block.fill(0.25F);
    tabletfx::Phaser stereo;
    tabletfx::PhaserParameters linked_parameters;
    linked_parameters.stereo = false;
    tabletfx::Phaser linked(48000.0F, 2, linked_parameters);
    tabletfx::PhaserParameters synced_parameters;
    synced_parameters.tempo_sync = true;
    synced_parameters.tempo_bpm = 300.0F;
    synced_parameters.tap_division = tabletfx::DelayDivision::sixty_fourth;
    tabletfx::Phaser synced(48000.0F, 2, synced_parameters);
    const std::size_t before_allocations = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        stereo.process(block, 2);
        linked.process(block, 2);
        synced.process(block, 2);
        synced.reset_modulation_phase();
    }
    const std::size_t after_allocations = allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations, "phaser allocated during process()");
    require(std::all_of(block.begin(), block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "phaser emitted a non-finite output");
}

void test_invalid_construction() {
    bool bad_rate = false;
    try { tabletfx::Phaser invalid(100.0F, 1); }
    catch (const std::invalid_argument&) { bad_rate = true; }
    require(bad_rate, "phaser accepted an unsupported sample rate");

    bool bad_channels = false;
    try { tabletfx::Phaser invalid(48000.0F, 3); }
    catch (const std::invalid_argument&) { bad_channels = true; }
    require(bad_channels, "phaser accepted an unsupported channel count");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_stage_choices();
        test_project_global_mix_is_opt_in_and_preserves_base_mix();
        test_tempo_sync_divisions();
        test_tempo_sync_stereo_reset_and_finite_recovery();
        test_modulation_phase_reset_preserves_filter_history();
        test_stereo_toggle_and_default_compatibility();
        test_notch_and_selectable_stages();
        test_dry_mix_stereo_and_modulation();
        test_smoothing_blocks_reset_and_feedback_stability();
        test_no_allocations_invalid_samples_and_layout();
        test_invalid_construction();
        std::cout << "Phaser tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << "Phaser test failure: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
