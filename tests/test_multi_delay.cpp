#include "tabletfx/effects/multi_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

tabletfx::MultiDelayParameters impulse_parameters() {
    tabletfx::MultiDelayParameters parameters;
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.time_mode.fill(tabletfx::DelayTimeMode::milliseconds);
    parameters.feedback.fill(0.0F);
    parameters.cross_feedback.fill(0.0F);
    parameters.level = {1.0F, 1.0F, 1.0F, 1.0F};
    parameters.pan = {0.0F, 1.0F, 0.5F, 0.5F};
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mix = 1.0F;
    return parameters;
}

std::array<float, 40> render_impulse(tabletfx::MultiDelayParameters parameters) {
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 40> audio{};
    audio[0] = 1.0F;
    delay.process(audio, 1U);
    return audio;
}

} // namespace

void* operator new(std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_four_independent_times_and_pans() {
    auto parameters = impulse_parameters();
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
    require(delay.delay_samples(0U) == 8U &&
                delay.delay_samples(1U) == 16U &&
                delay.delay_samples(2U) == 24U &&
                delay.delay_samples(3U) == 32U,
            "the four parallel lines must retain independent delay times");

    std::array<float, 80> stereo{};
    stereo[0] = 1.0F;
    stereo[1] = 1.0F;
    delay.process(stereo, 2U);
    require(stereo[0] == 0.0F && stereo[1] == 0.0F &&
                stereo[16] > 0.8F && stereo[16] > stereo[17] &&
                stereo[33] > 0.8F && stereo[33] > stereo[32],
            "tap times and per-line stereo pan must be audible at their outputs");
}

void test_cyclic_cross_feedback_routes_between_lines() {
    auto parameters = impulse_parameters();
    parameters.level = {0.0F, 1.0F, 0.0F, 0.0F};
    parameters.pan = {0.5F, 0.5F, 0.5F, 0.5F};
    parameters.cross_feedback[0] = 0.5F;
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 40> mono{};
    mono[0] = 1.0F;
    delay.process(mono, 1U);
    require(mono[16] > 0.8F && mono[24] > mono[16] * 0.35F &&
                mono[24] < mono[16] * 0.65F,
            "line 1 must cross-feed line 2 and create its later repeat");
}

void test_quad_tap_keeps_four_feedback_lines_independent() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_tap;
    parameters.level = {0.0F, 1.0F, 0.0F, 0.0F};
    parameters.feedback[1] = 0.5F;
    parameters.master_feedback = 0.8F;
    parameters.cross_feedback[0] = 0.5F;
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 48> mono{};
    mono[0] = 1.0F;
    delay.process(mono, 1U);
    require(mono[16] > 0.8F && std::abs(mono[24]) < 1e-6F &&
                mono[32] > 0.3F && mono[32] < 0.45F,
            "Quad-Tap lines must keep their self-feedback independent and ignore cross-feedback");
    parameters = delay.parameters();
    parameters.master_time = 1.5F;
    delay.configure(parameters);
    require(delay.delay_samples(0U) == 12U &&
                delay.delay_samples(1U) == 24U &&
                delay.delay_samples(2U) == 36U &&
                delay.delay_samples(3U) == 48U,
            "Quad-Tap Master Time must scale all four independent delays");
}

void test_quad_tap_band_places_filters_outside_feedback_loop() {
    const auto render = [](tabletfx::MultiDelayTopology topology) {
        auto parameters = impulse_parameters();
        parameters.topology = topology;
        parameters.time_ms = {1.0F, 100.0F, 100.0F, 100.0F};
        parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
        parameters.feedback[0] = 0.5F;
        parameters.master_feedback = 1.0F;
        parameters.high_cut_hz = 1000.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 32> mono{};
        mono[0] = 1.0F;
        delay.process(mono, 1U);
        return mono;
    };
    const auto filtered_feedback = render(tabletfx::MultiDelayTopology::quad_tap);
    const auto external_filter = render(tabletfx::MultiDelayTopology::quad_tap_band);
    require(external_filter[8] > 0.1F &&
                external_filter[16] > filtered_feedback[16] * 1.4F,
            "Quad Tap Band must filter audible taps outside the feedback loop");
}

void test_quad_tape_motor_speed_scales_times_and_bends_echo_pitch() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_tape;
    parameters.time_ms = {250.0F, 300.0F, 350.0F, 400.0F};
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.pan.fill(0.5F);
    parameters.feedback.fill(0.0F);
    parameters.master_feedback = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::MultiDelay delay(48000.0F, 1000.0F, parameters);
    require(delay.delay_samples(0U) == 12000U,
            "normal Quad Tape motor speed must preserve the selected delay time");

    std::vector<float> pre_roll(19200U);
    for (std::size_t frame = 0; frame < pre_roll.size(); ++frame) {
        pre_roll[frame] = std::sin(
            2.0F * 3.14159265358979323846F * 1000.0F *
            static_cast<float>(frame) / 48000.0F);
    }
    delay.process(pre_roll, 1U);

    parameters = delay.parameters();
    parameters.motor_speed = 0.8F;
    delay.configure(parameters);
    require(delay.delay_samples(0U) == 15000U,
            "slower Quad Tape motor speed must lengthen the echo spacing");

    std::vector<float> moving_tape(4800U);
    for (std::size_t frame = 0; frame < moving_tape.size(); ++frame) {
        const std::size_t input_frame = pre_roll.size() + frame;
        moving_tape[frame] = std::sin(
            2.0F * 3.14159265358979323846F * 1000.0F *
            static_cast<float>(input_frame) / 48000.0F);
    }
    delay.process(moving_tape, 1U);

    std::size_t positive_zero_crossings = 0U;
    for (std::size_t frame = 2401U; frame < moving_tape.size(); ++frame) {
        if (moving_tape[frame - 1U] <= 0.0F && moving_tape[frame] > 0.0F) {
            ++positive_zero_crossings;
        }
    }
    require(positive_zero_crossings >= 34U && positive_zero_crossings <= 45U,
            "changing Quad Tape motor speed must bend the repeated tone toward 800 Hz");

    auto near_normal_parameters = impulse_parameters();
    near_normal_parameters.topology = tabletfx::MultiDelayTopology::quad_tape;
    near_normal_parameters.time_ms[0] = 250.0F;
    near_normal_parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    near_normal_parameters.pan.fill(0.5F);
    near_normal_parameters.mix = 1.0F;
    tabletfx::MultiDelay near_normal(48000.0F, 1000.0F,
                                    near_normal_parameters);
    std::vector<float> near_normal_pre_roll(19200U);
    for (std::size_t frame = 0; frame < near_normal_pre_roll.size(); ++frame) {
        near_normal_pre_roll[frame] = std::sin(
            2.0F * 3.14159265358979323846F * 1000.0F *
            static_cast<float>(frame) / 48000.0F);
    }
    near_normal.process(near_normal_pre_roll, 1U);
    near_normal_parameters = near_normal.parameters();
    near_normal_parameters.motor_speed = 0.9F;
    near_normal.configure(near_normal_parameters);
    std::vector<float> near_normal_tape(4800U);
    for (std::size_t frame = 0; frame < near_normal_tape.size(); ++frame) {
        const std::size_t input_frame = near_normal_pre_roll.size() + frame;
        near_normal_tape[frame] = std::sin(
            2.0F * 3.14159265358979323846F * 1000.0F *
            static_cast<float>(input_frame) / 48000.0F);
    }
    near_normal.process(near_normal_tape, 1U);
    positive_zero_crossings = 0U;
    for (std::size_t frame = 2401U; frame < near_normal_tape.size(); ++frame) {
        if (near_normal_tape[frame - 1U] <= 0.0F &&
            near_normal_tape[frame] > 0.0F) {
            ++positive_zero_crossings;
        }
    }
    require(positive_zero_crossings >= 39U && positive_zero_crossings <= 51U,
            "a smaller Quad Tape motor-speed change must create a proportionally smaller pitch bend");

    parameters.motor_speed = 4.0F;
    delay.configure(parameters);
    require(delay.parameters().motor_speed == 1.2F,
            "Quad Tape motor speed must obey the project-authored upper bound");
    parameters.motor_speed = -1.0F;
    delay.configure(parameters);
    require(delay.parameters().motor_speed == 0.8F,
            "Quad Tape motor speed must obey the project-authored lower bound");
}

void test_self_feedback_and_negative_phase() {
    auto parameters = impulse_parameters();
    parameters.time_ms = {1.0F, 10.0F, 10.0F, 10.0F};
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.feedback[0] = 0.4F;
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 32> mono{};
    mono[0] = 1.0F;
    delay.process(mono, 1U);
    require(mono[8] > 0.8F && mono[16] > mono[8] * 0.3F &&
                mono[16] < mono[8] * 0.5F,
            "self feedback must repeat a selected line at a bounded gain");

    parameters.feedback[0] = -0.4F;
    delay.configure(parameters);
    delay.reset();
    mono.fill(0.0F);
    mono[0] = 1.0F;
    delay.process(mono, 1U);
    require(mono[8] > 0.8F && mono[16] < 0.0F,
            "negative feedback must invert the next repeat's polarity");
}

void test_tempo_sync_and_project_bounds() {
    auto parameters = impulse_parameters();
    parameters.time_mode[0] = tabletfx::DelayTimeMode::tempo_sync;
    parameters.division[0] = tabletfx::DelayDivision::quarter;
    parameters.tempo_bpm = 120.0F;
    tabletfx::MultiDelay delay(8000.0F, 2000.0F, parameters);
    require(delay.delay_samples(0U) == 4000U,
            "quarter-note sync at 120 BPM must resolve to 500 ms");

    parameters = delay.parameters();
    parameters.time_ms[0] = 9000.0F;
    parameters.time_ms[1] = -5.0F;
    parameters.feedback[0] = 3.0F;
    parameters.cross_feedback[0] = -3.0F;
    parameters.level[0] = 9.0F;
    parameters.pan[1] = -2.0F;
    parameters.mix = 2.0F;
    delay.configure(parameters);
    const auto bounded = delay.parameters();
    require(bounded.time_ms[0] == 2000.0F && bounded.time_ms[1] == 1.0F &&
                bounded.feedback[0] == 0.45F &&
                bounded.cross_feedback[0] == -0.45F &&
                bounded.level[0] == 2.0F && bounded.pan[1] == 0.0F &&
                bounded.mix == 1.0F,
            "project-authored ranges must clamp times, feedback, levels and mix");
}

void test_global_mix_defaults_disabled_identity_and_base_mix_storage() {
    const tabletfx::MultiDelayParameters defaults{};
    require(!defaults.global_mix_enabled && defaults.global_mix_offset == 0.0F,
            "Global Mix must default to disabled with a zero offset");

    auto disabled = impulse_parameters();
    disabled.mix = 0.35F;
    disabled.global_mix_enabled = false;
    disabled.global_mix_offset = 0.4F;
    auto disabled_zero_offset = disabled;
    disabled_zero_offset.global_mix_offset = 0.0F;
    const auto with_ignored_offset = render_impulse(disabled);
    const auto without_offset = render_impulse(disabled_zero_offset);
    require(with_ignored_offset == without_offset,
            "a disabled Global Mix offset must be an exact sonic identity");

    tabletfx::MultiDelay delay(8000.0F, 100.0F, disabled);
    require(delay.parameters().mix == 0.35F &&
                delay.parameters().global_mix_offset == 0.4F,
            "Global Mix must keep base Mix and the disabled offset separately stored");
}

void test_global_mix_offsets_adjust_final_wet_dry_mix() {
    auto parameters = impulse_parameters();
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.pan.fill(0.5F);
    parameters.feedback.fill(0.0F);
    parameters.mix = 0.25F;

    const auto base = render_impulse(parameters);
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 0.2F;
    const auto positive = render_impulse(parameters);
    parameters.global_mix_offset = -0.2F;
    const auto negative = render_impulse(parameters);

    require(std::abs(positive[0] - 0.55F) < 1e-6F &&
                std::abs(negative[0] - 0.95F) < 1e-6F &&
                positive[8] > base[8] && base[8] > negative[8],
            "positive and negative Global Mix offsets must adjust wet/dry balance around the base Mix");

    tabletfx::MultiDelay stored(8000.0F, 100.0F, parameters);
    require(stored.parameters().mix == 0.25F &&
                stored.parameters().global_mix_offset == -0.2F,
            "applying Global Mix must not overwrite the separately stored base Mix");
}

void test_global_mix_clamps_offset_and_effective_mix_endpoints() {
    auto parameters = impulse_parameters();
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.pan.fill(0.5F);
    parameters.mix = 0.8F;
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 1.0F;
    tabletfx::MultiDelay upper(8000.0F, 100.0F, parameters);
    const auto upper_output = render_impulse(upper.parameters());
    require(upper.parameters().mix == 0.8F &&
                upper.parameters().global_mix_offset == 0.5F &&
                std::abs(upper_output[0]) < 1e-6F && upper_output[8] > 0.8F,
            "Global Mix offset must clamp to +0.5 and effective Mix to fully wet");

    parameters.mix = 0.2F;
    parameters.global_mix_offset = -1.0F;
    tabletfx::MultiDelay lower(8000.0F, 100.0F, parameters);
    const auto lower_output = render_impulse(lower.parameters());
    require(lower.parameters().mix == 0.2F &&
                lower.parameters().global_mix_offset == -0.5F &&
                std::abs(lower_output[0] - 1.0F) < 1e-6F &&
                std::abs(lower_output[8]) < 1e-6F,
            "Global Mix offset must clamp to -0.5 and effective Mix to fully dry");
}

void test_global_mix_nonfinite_offsets_fall_back_to_zero() {
    auto parameters = impulse_parameters();
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.pan.fill(0.5F);
    parameters.mix = 0.3F;
    parameters.global_mix_enabled = true;
    const auto zero_offset = render_impulse(parameters);

    for (const float invalid_offset : {
             std::numeric_limits<float>::quiet_NaN(),
             std::numeric_limits<float>::infinity()}) {
        parameters.global_mix_offset = invalid_offset;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        require(delay.parameters().global_mix_offset == 0.0F &&
                    render_impulse(delay.parameters()) == zero_offset,
                "nonfinite Global Mix offsets must fall back to zero");
    }
}

void test_quad_series_compounds_delays_and_routes_selected_feedback() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_series;
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.feedback.fill(0.0F);
    parameters.cross_feedback.fill(0.0F);
    tabletfx::MultiDelay series(8000.0F, 100.0F, parameters);
    std::array<float, 112> mono{};
    mono[0] = 1.0F;
    series.process(mono, 1U);
    require(mono[8] > 0.5F && mono[24] > 0.5F &&
                mono[48] > 0.5F && mono[80] > 0.5F,
            "Quad Series taps must occur at compounded cumulative delay times");

    parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_series;
    parameters.time_ms = {1.0F, 20.0F, 30.0F, 40.0F};
    parameters.feedback.fill(0.0F);
    parameters.cross_feedback.fill(0.0F);
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.series_feedback = 0.5F;
    parameters.series_feedback_send = 0U;
    parameters.series_feedback_return = 0U;
    tabletfx::MultiDelay feedback(8000.0F, 100.0F, parameters);
    mono.fill(0.0F);
    mono[0] = 1.0F;
    feedback.process(mono, 1U);
    require(mono[8] > 0.8F && mono[16] > 0.35F && mono[16] < 0.65F,
            "Quad Series send/return feedback must create a bounded repeat");

    parameters.series_feedback = 4.0F;
    parameters.series_feedback_send = 9U;
    parameters.series_feedback_return = 9U;
    feedback.configure(parameters);
    const auto bounded = feedback.parameters();
    require(bounded.series_feedback == 0.9F &&
                bounded.series_feedback_send == 3U &&
                bounded.series_feedback_return == 3U,
            "project Quad Series feedback and selector bounds must be enforced");
}

void test_quad_diffusor_allpass_chain_and_project_master_controls() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.master_feedback = 0.5F;
    parameters.cross_feedback.fill(0.0F);
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mix = 1.0F;
    tabletfx::MultiDelay diffuser(8000.0F, 100.0F, parameters);
    std::array<float, 128> mono{};
    mono[0] = 1.0F;
    diffuser.process(mono, 1U);
    require(std::abs(mono[0]) > 0.03F && std::abs(mono[80]) > 0.01F,
            "Quad Diffusor must cascade four feedback all-pass sections");
    require(std::all_of(mono.begin(), mono.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) <= 8.0F;
            }),
            "Quad Diffusor output must remain finite and bounded");

    parameters = diffuser.parameters();
    parameters.master_time = 2.0F;
    parameters.master_feedback = 0.9F;
    diffuser.configure(parameters);
    require(diffuser.delay_samples(0U) == 16U &&
                diffuser.delay_samples(1U) == 32U &&
                diffuser.delay_samples(2U) == 48U &&
                diffuser.delay_samples(3U) == 64U,
            "Quad Diffusor Master Time must scale all four diffuser delays");
    parameters.master_time = 20.0F;
    parameters.master_feedback = 20.0F;
    diffuser.configure(parameters);
    require(diffuser.parameters().master_time == 2.0F &&
                diffuser.parameters().master_feedback == 0.9F,
            "project Quad Diffusor master-control bounds must be enforced");
}

void test_time_lfo_zero_depth_bounds_and_all_waveforms() {
    const tabletfx::MultiDelayParameters defaults{};
    require(defaults.time_lfo[0].waveform == tabletfx::MultiDelayLfoWaveform::sine &&
                defaults.time_lfo[0].phase_degrees == 90.0F &&
                defaults.time_lfo[0].rate_hz == 0.5F &&
                !defaults.time_lfo[0].tempo_sync &&
                defaults.time_lfo[0].division == tabletfx::DelayDivision::quarter &&
                defaults.time_lfo[0].depth_ms == 0.0F,
            "time-LFO defaults must be safe and disabled");

    const auto render_zero_depth = [](bool set_zero_explicitly) {
        auto parameters = impulse_parameters();
        parameters.topology = tabletfx::MultiDelayTopology::quad_tap;
        parameters.mix = 1.0F;
        if (set_zero_explicitly) {
            parameters.time_lfo[0].depth_ms = 0.0F;
            parameters.time_lfo[1].depth_ms = 0.0F;
        }
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 128> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };
    const auto defaults_output = render_zero_depth(false);
    const auto explicit_zero_output = render_zero_depth(true);
    require(defaults_output == explicit_zero_output &&
                defaults_output[8] > 0.8F && defaults_output[16] > 0.8F &&
                defaults_output[24] > 0.8F && defaults_output[32] > 0.8F,
            "zero LFO depth must retain exact legacy tap timing and output");

    auto extreme = impulse_parameters();
    extreme.time_lfo[0].phase_degrees = 400.0F;
    extreme.time_lfo[0].rate_hz = 100.0F;
    extreme.time_lfo[0].depth_ms = 100.0F;
    extreme.time_lfo[0].waveform =
        static_cast<tabletfx::MultiDelayLfoWaveform>(255U);
    extreme.time_lfo[0].division =
        static_cast<tabletfx::DelayDivision>(255U);
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, extreme);
    const auto bounded_lfo = bounded.parameters().time_lfo[0];
    require(bounded_lfo.waveform == tabletfx::MultiDelayLfoWaveform::sine &&
                bounded_lfo.phase_degrees == 180.0F &&
                bounded_lfo.rate_hz == 20.0F &&
                bounded_lfo.depth_ms == 20.0F &&
                bounded_lfo.division == tabletfx::DelayDivision::quarter,
            "invalid time-LFO values must fall back or clamp to project bounds");

    for (std::uint32_t waveform = 0U; waveform <= 9U; ++waveform) {
        auto parameters = impulse_parameters();
        parameters.time_lfo[0].waveform =
            static_cast<tabletfx::MultiDelayLfoWaveform>(waveform);
        parameters.time_lfo[0].depth_ms = 4.0F;
        parameters.time_lfo[0].rate_hz = 3.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 4096> audio{};
        for (std::size_t frame = 0; frame < audio.size(); ++frame) {
            audio[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F *
                static_cast<float>(frame) / 24.0F);
        }
        delay.process(audio, 1U);
        require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample);
                }),
                "every documented LFO waveform must produce finite audio");
    }
}

void test_time_lfo_phase_tempo_sync_fast_sync_and_random_reset() {
    const auto render = [](std::size_t line, float delay_ms, float phase_degrees,
                          bool tempo_sync, float tempo_bpm,
                          tabletfx::DelayDivision division,
                          float free_rate_hz, std::size_t frames) {
        auto parameters = impulse_parameters();
        parameters.topology = tabletfx::MultiDelayTopology::quad_tap;
        parameters.time_ms.fill(delay_ms);
        parameters.level.fill(0.0F);
        parameters.level[line] = 1.0F;
        parameters.pan.fill(0.5F);
        parameters.master_feedback = 0.0F;
        parameters.mix = 1.0F;
        auto& lfo = parameters.time_lfo[0];
        lfo.waveform = tabletfx::MultiDelayLfoWaveform::square;
        lfo.phase_degrees = phase_degrees;
        lfo.rate_hz = free_rate_hz;
        lfo.tempo_sync = tempo_sync;
        lfo.division = division;
        lfo.depth_ms = 2.0F;

        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::vector<float> audio(frames + 1U);
        for (std::size_t frame = 0; frame < audio.size(); ++frame) {
            audio[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F *
                static_cast<float>(frame) / 24.0F);
        }
        delay.process(audio, 1U);
        return audio;
    };

    const auto tap_two_phase_zero = render(
        1U, 10.0F, 0.0F, false, 120.0F,
        tabletfx::DelayDivision::quarter, 2.0F, 1100U);
    const auto tap_two_phase_ninety = render(
        1U, 10.0F, 90.0F, false, 120.0F,
        tabletfx::DelayDivision::quarter, 2.0F, 1100U);
    require(std::abs(tap_two_phase_zero[1100] -
                     tap_two_phase_ninety[1100]) > 0.3F,
            "tap 2 Phase must offset its delay modulation by the selected degrees");

    const auto free_quarter_rate = render(
        0U, 10.0F, 90.0F, false, 120.0F,
        tabletfx::DelayDivision::quarter, 2.0F, 1100U);
    const auto synced_quarter_rate = render(
        0U, 10.0F, 90.0F, true, 120.0F,
        tabletfx::DelayDivision::quarter, 9.0F, 1100U);
    require(free_quarter_rate == synced_quarter_rate,
            "120 BPM quarter-note sync must match a 2 Hz free LFO");

    const auto fastest_sync = render(
        0U, 25.0F, 90.0F, true, 300.0F,
        tabletfx::DelayDivision::sixty_fourth, 1.0F, 310U);
    const auto capped_free_rate = render(
        0U, 25.0F, 90.0F, false, 120.0F,
        tabletfx::DelayDivision::quarter, 20.0F, 310U);
    require(std::abs(fastest_sync[310] - capped_free_rate[310]) > 0.3F,
            "300 BPM 64th sync must run at its 80 Hz derived rate");

    const auto render_random = [] {
        auto parameters = impulse_parameters();
        parameters.time_lfo[0].waveform =
            tabletfx::MultiDelayLfoWaveform::random;
        parameters.time_lfo[0].rate_hz = 4.0F;
        parameters.time_lfo[0].depth_ms = 3.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::vector<float> audio(8000U);
        for (std::size_t frame = 0; frame < audio.size(); ++frame) {
            audio[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F *
                static_cast<float>(frame) / 24.0F);
        }
        delay.process(audio, 1U);
        return audio;
    };
    const auto random_first = render_random();
    const auto random_second = render_random();
    require(random_first == random_second,
            "random LFO must use reproducible seeded sample-and-hold values");

    auto reset_parameters = impulse_parameters();
    reset_parameters.time_lfo[0].waveform =
        tabletfx::MultiDelayLfoWaveform::random;
    reset_parameters.time_lfo[0].rate_hz = 4.0F;
    reset_parameters.time_lfo[0].depth_ms = 3.0F;
    tabletfx::MultiDelay resettable(8000.0F, 100.0F, reset_parameters);
    std::vector<float> before_reset(8000U);
    std::vector<float> after_reset(8000U);
    for (std::size_t frame = 0; frame < before_reset.size(); ++frame) {
        const float sample = 0.5F * std::sin(
            2.0F * 3.14159265358979323846F *
            static_cast<float>(frame) / 24.0F);
        before_reset[frame] = sample;
        after_reset[frame] = sample;
    }
    resettable.process(before_reset, 1U);
    resettable.reset();
    resettable.process(after_reset, 1U);
    require(before_reset == after_reset,
            "reset must restore the deterministic random-LFO sequence");
}

void test_memory_cap_reset_and_process_no_allocations() {
    tabletfx::MultiDelay capped(384000.0F, 2000.0F);
    require(capped.maximum_delay_ms() < 200.0F &&
                capped.memory_bytes() <= sizeof(capped) +
                    tabletfx::multi_delay_storage_limit_bytes,
            "the fixed storage cap must bound high-rate delay duration");

    auto parameters = impulse_parameters();
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.cross_feedback[0] = 0.2F;
    parameters.time_lfo[0].waveform =
        tabletfx::MultiDelayLfoWaveform::random;
    parameters.time_lfo[0].depth_ms = 4.0F;
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 0.1F;
    tabletfx::MultiDelay delay(48000.0F, 100.0F, parameters);
    std::array<float, 256> audio{};
    audio[0] = 0.75F;
    audio[1] = -0.25F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    delay.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "Multi-Delay process() must not allocate");
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return std::isfinite(sample);
            }),
            "stereo output with feedback must remain finite");

    delay.reset();
    std::array<float, 128> silence{};
    delay.process(silence, 2U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return sample == 0.0F;
            }),
            "reset must clear all four delay lines and filter state");

    std::array<float, 4> unsupported{1.0F, 2.0F, 3.0F, 4.0F};
    delay.process(unsupported, 3U);
    require(unsupported[0] == 1.0F && unsupported[3] == 4.0F,
            "unsupported channel layouts must leave input unchanged");
}

} // namespace

int main() {
    try {
        test_four_independent_times_and_pans();
        test_cyclic_cross_feedback_routes_between_lines();
        test_quad_tap_keeps_four_feedback_lines_independent();
        test_quad_tap_band_places_filters_outside_feedback_loop();
        test_quad_tape_motor_speed_scales_times_and_bends_echo_pitch();
        test_self_feedback_and_negative_phase();
        test_tempo_sync_and_project_bounds();
        test_global_mix_defaults_disabled_identity_and_base_mix_storage();
        test_global_mix_offsets_adjust_final_wet_dry_mix();
        test_global_mix_clamps_offset_and_effective_mix_endpoints();
        test_global_mix_nonfinite_offsets_fall_back_to_zero();
        test_quad_series_compounds_delays_and_routes_selected_feedback();
        test_quad_diffusor_allpass_chain_and_project_master_controls();
        test_time_lfo_zero_depth_bounds_and_all_waveforms();
        test_time_lfo_phase_tempo_sync_fast_sync_and_random_reset();
        test_memory_cap_reset_and_process_no_allocations();
        std::cout << "Multi-Delay tests passed\n";
    } catch (const std::exception& exception) {
        std::cerr << "Multi-Delay tests failed: " << exception.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
