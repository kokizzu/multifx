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

double render_sine_rms(tabletfx::MultiDelayParameters parameters,
                       float frequency_hz) {
    constexpr float sample_rate_hz = 8000.0F;
    constexpr std::size_t frame_count = 16000U;
    constexpr std::size_t measured_frames = 4096U;
    tabletfx::MultiDelay delay(sample_rate_hz, 100.0F, parameters);
    std::vector<float> audio(frame_count);
    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        const float time_seconds = static_cast<float>(frame) / sample_rate_hz;
        audio[frame] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz * time_seconds);
    }
    delay.process(audio, 1U);
    double sum_squares = 0.0;
    const std::size_t start_frame = frame_count - measured_frames;
    for (std::size_t frame = start_frame; frame < frame_count; ++frame) {
        const double sample = static_cast<double>(audio[frame]);
        sum_squares += sample * sample;
    }
    return std::sqrt(sum_squares / static_cast<double>(measured_frames));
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

void test_per_tap_bandpass_filters_only_feedback_returns() {
    const auto render = [](tabletfx::MultiDelayParameters parameters) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 40> mono{};
        mono[0] = 1.0F;
        delay.process(mono, 1U);
        return mono;
    };
    auto base = impulse_parameters();
    base.topology = tabletfx::MultiDelayTopology::quad_tap;
    base.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    base.level = {1.0F, 0.0F, 0.0F, 0.0F};
    base.pan.fill(0.5F);
    base.feedback[0] = 0.5F;
    base.master_feedback = 1.0F;
    const auto unfiltered = render(base);

    auto disabled = base;
    disabled.bandpass_frequency_hz = {1000.0F, 2200.0F, 3300.0F, 4400.0F};
    disabled.bandpass_q = {2.0F, 3.0F, 4.0F, 5.0F};
    disabled.master_filter_frequency_scale = 1.0F;
    disabled.master_filter_q_scale = 0.0F;
    require(render(disabled) == unfiltered,
            "minimum Master Filter Q must preserve every legacy sample exactly");

    auto enabled = disabled;
    enabled.master_filter_q_scale = 1.0F;
    const auto filtered = render(enabled);
    require(filtered[8] == unfiltered[8] &&
                std::abs(filtered[16] - unfiltered[16]) > 1e-3F,
            "feedback BPF must leave the first echo unchanged and color later repeats");

    auto second_tap_only = base;
    second_tap_only.bandpass_frequency_hz[1] = 1200.0F;
    second_tap_only.bandpass_q[1] = 2.0F;
    second_tap_only.master_filter_q_scale = 1.0F;
    auto unchanged_unused_tap = second_tap_only;
    unchanged_unused_tap.bandpass_frequency_hz[1] = 1000.0F;
    unchanged_unused_tap.bandpass_q[1] = 1.0F;
    require(render(second_tap_only) == render(unchanged_unused_tap),
            "a tap with zero feedback must not be changed by its feedback filter");

    auto bounded = enabled;
    bounded.bandpass_frequency_hz[0] = std::numeric_limits<float>::infinity();
    bounded.bandpass_q[0] = 1000.0F;
    bounded.master_filter_frequency_scale = -1.0F;
    bounded.master_filter_q_scale = 1000.0F;
    tabletfx::MultiDelay normalized(8000.0F, 100.0F, bounded);
    const auto actual = normalized.parameters();
    require(actual.bandpass_frequency_hz[0] == 1000.0F &&
                actual.bandpass_q[0] == 8.0F &&
                actual.master_filter_frequency_scale == 0.25F &&
                actual.master_filter_q_scale == 2.0F,
            "project-authored Multi-Delay band-pass bounds must be enforced");

    auto quad_tap_band = enabled;
    quad_tap_band.topology = tabletfx::MultiDelayTopology::quad_tap_band;
    auto quad_tap_band_off = quad_tap_band;
    quad_tap_band_off.master_filter_q_scale = 0.0F;
    require(render(quad_tap_band)[8] != render(quad_tap_band_off)[8],
            "Quad Tap Band must keep its band-pass filters on the audible output path");

    auto stressed = enabled;
    stressed.topology = tabletfx::MultiDelayTopology::quad_parallel;
    stressed.time_ms.fill(1.0F);
    stressed.feedback.fill(0.45F);
    stressed.cross_feedback.fill(0.45F);
    stressed.bandpass_q.fill(8.0F);
    stressed.master_filter_q_scale = 2.0F;
    stressed.bandpass_lfo.waveform =
        tabletfx::MultiDelayLfoWaveform::triangle;
    stressed.bandpass_lfo.rate_hz = 10.0F;
    stressed.bandpass_lfo.depth_octaves = 1.0F;
    tabletfx::MultiDelay stable(8000.0F, 100.0F, stressed);
    std::array<float, 16000> tail{};
    tail[0] = 1.0F;
    stable.process(tail, 1U);
    require(std::all_of(tail.begin(), tail.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) <= 8.0F;
            }),
            "high-Q feedback band-pass stress must remain finite and bounded");

    tabletfx::MultiDelay resettable(8000.0F, 100.0F, enabled);
    std::array<float, 40> before_reset{};
    std::array<float, 40> after_reset{};
    before_reset[0] = 1.0F;
    after_reset[0] = 1.0F;
    resettable.process(before_reset, 1U);
    resettable.reset();
    resettable.process(after_reset, 1U);
    require(before_reset == after_reset,
            "reset must restore deterministic band-pass feedback state");

    tabletfx::MultiDelay whole(8000.0F, 100.0F, enabled);
    tabletfx::MultiDelay partitioned(8000.0F, 100.0F, enabled);
    std::array<float, 128> whole_audio{};
    std::array<float, 128> partitioned_audio{};
    for (std::size_t index = 0; index < whole_audio.size(); ++index) {
        const float sample = 0.2F * std::sin(0.09F * static_cast<float>(index));
        whole_audio[index] = sample;
        partitioned_audio[index] = sample;
    }
    whole.process(whole_audio, 1U);
    partitioned.process(std::span<float>(partitioned_audio.data(), 37U), 1U);
    partitioned.process(std::span<float>(partitioned_audio.data() + 37U, 91U), 1U);
    require(whole_audio == partitioned_audio,
            "band-pass feedback output must be invariant to callback partitioning");
}

void test_multitap_cut_slopes_and_project_bounds() {
    tabletfx::MultiDelayParameters defaults{};
    require(defaults.low_cut_slope_db_per_octave == 6U &&
                defaults.high_cut_slope_db_per_octave == 6U,
            "Multi-Delay cut slopes must default to 6 dB/octave for legacy response");

    auto parameters = impulse_parameters();
    parameters.low_cut_slope_db_per_octave = 0U;
    parameters.high_cut_slope_db_per_octave = 99U;
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, parameters);
    require(bounded.parameters().low_cut_slope_db_per_octave == 6U &&
                bounded.parameters().high_cut_slope_db_per_octave == 36U,
            "Multi-Delay cut slopes must clamp to the 6–36 dB/octave project range");
    parameters = bounded.parameters();
    parameters.low_cut_slope_db_per_octave = 11U;
    parameters.high_cut_slope_db_per_octave = 34U;
    bounded.configure(parameters);
    require(bounded.parameters().low_cut_slope_db_per_octave == 12U &&
                bounded.parameters().high_cut_slope_db_per_octave == 36U,
            "Multi-Delay cut slopes must snap to 6 dB/octave increments");

    auto low_cut_6_db = impulse_parameters();
    low_cut_6_db.low_cut_hz = 1000.0F;
    low_cut_6_db.high_cut_hz = 3500.0F;
    low_cut_6_db.low_cut_slope_db_per_octave = 6U;
    const double low_cut_6_rms = render_sine_rms(low_cut_6_db, 200.0F);
    auto low_cut_36_db = low_cut_6_db;
    low_cut_36_db.low_cut_slope_db_per_octave = 36U;
    const double low_cut_36_rms = render_sine_rms(low_cut_36_db, 200.0F);
    require(low_cut_36_rms < low_cut_6_rms * 0.01,
            "steeper low-cut slopes must progressively attenuate sub-cutoff wet audio");

    auto high_cut_6_db = impulse_parameters();
    high_cut_6_db.low_cut_hz = 0.0F;
    high_cut_6_db.high_cut_hz = 1000.0F;
    high_cut_6_db.high_cut_slope_db_per_octave = 6U;
    const double high_cut_6_rms = render_sine_rms(high_cut_6_db, 3000.0F);
    auto high_cut_36_db = high_cut_6_db;
    high_cut_36_db.high_cut_slope_db_per_octave = 36U;
    const double high_cut_36_rms = render_sine_rms(high_cut_36_db, 3000.0F);
    require(high_cut_36_rms < high_cut_6_rms * 0.02,
            "steeper high-cut slopes must progressively attenuate above-cutoff wet audio");

    auto dry_6_db = impulse_parameters();
    dry_6_db.mix = 0.0F;
    dry_6_db.low_cut_hz = 1000.0F;
    dry_6_db.high_cut_hz = 1000.0F;
    std::array<float, 40> dry_6{};
    dry_6[0] = 1.0F;
    tabletfx::MultiDelay dry_6_delay(8000.0F, 100.0F, dry_6_db);
    dry_6_delay.process(dry_6, 1U);
    auto dry_36_db = dry_6_db;
    dry_36_db.low_cut_slope_db_per_octave = 36U;
    dry_36_db.high_cut_slope_db_per_octave = 36U;
    std::array<float, 40> dry_36{};
    dry_36[0] = 1.0F;
    tabletfx::MultiDelay dry_36_delay(8000.0F, 100.0F, dry_36_db);
    dry_36_delay.process(dry_36, 1U);
    require(dry_36 == dry_6,
            "Multi-Delay slope filters must leave the dry path unchanged");

    auto wet_latency = impulse_parameters();
    wet_latency.low_cut_hz = 0.0F;
    wet_latency.high_cut_hz = 1000.0F;
    wet_latency.high_cut_slope_db_per_octave = 36U;
    std::array<float, 40> wet_impulse{};
    wet_impulse[0] = 1.0F;
    tabletfx::MultiDelay latency_delay(8000.0F, 100.0F, wet_latency);
    latency_delay.process(wet_impulse, 1U);
    const auto first_wet = std::find_if(
        wet_impulse.begin(), wet_impulse.end(),
        [](float sample) { return std::abs(sample) > 1.0e-7F; });
    require(static_cast<std::size_t>(first_wet - wet_impulse.begin()) == 8U,
            "slope filters must add no fixed delay before the configured tap");
}

void test_multi_delay_comb_filter_modes_and_project_bounds() {
    const auto render = [](tabletfx::MultiDelayParameters parameters) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 48> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };
    auto base = impulse_parameters();
    base.level = {1.0F, 0.0F, 0.0F, 0.0F};
    base.comb_time_ms.fill(1.0F);
    base.comb_feedback = {0.5F, 0.0F, 0.0F, 0.0F};
    base.master_comb_time_scale = 1.0F;
    base.master_comb_depth = 1.0F;

    auto feedforward = base;
    feedforward.comb_type = tabletfx::MultiDelayCombType::feedforward;
    const auto feedforward_audio = render(feedforward);
    auto legacy = impulse_parameters();
    legacy.level = {1.0F, 0.0F, 0.0F, 0.0F};
    const auto legacy_audio = render(legacy);
    require(std::abs(feedforward_audio[8] - legacy_audio[8]) < 1e-6F &&
                std::abs(feedforward_audio[16] - legacy_audio[8] * 0.45F) < 1e-6F &&
                std::abs(feedforward_audio[24]) < 1e-6F,
            "feedforward comb must add one delayed copy of each tap return");

    auto feedback = base;
    feedback.comb_type = tabletfx::MultiDelayCombType::feedback;
    const auto feedback_audio = render(feedback);
    require(std::abs(feedback_audio[8] - legacy_audio[8]) < 1e-6F &&
                std::abs(feedback_audio[16] - legacy_audio[8] * 0.45F) < 1e-6F &&
                std::abs(feedback_audio[24] - legacy_audio[8] * 0.2025F) < 1e-6F,
            "feedback comb must feed its filtered output back at the comb period");

    auto negative_feedback = feedback;
    negative_feedback.comb_feedback[0] = -0.5F;
    const auto negative_feedback_audio = render(negative_feedback);
    require(std::abs(negative_feedback_audio[16] +
                     legacy_audio[8] * 0.45F) < 1e-6F &&
                std::abs(negative_feedback_audio[24] -
                         legacy_audio[8] * 0.2025F) < 1e-6F,
            "negative feedback comb gain must alternate the repeated polarity");

    auto scaled_time = feedback;
    scaled_time.master_comb_time_scale = 2.0F;
    const auto scaled_time_audio = render(scaled_time);
    require(std::abs(scaled_time_audio[16]) < 1e-6F &&
                std::abs(scaled_time_audio[24] - legacy_audio[8] * 0.45F) < 1e-6F,
            "Master Comb Time must scale the per-tap recurrence period");

    auto scaled_feedback = feedback;
    scaled_feedback.comb_feedback[0] = 0.25F;
    const auto scaled_feedback_audio = render(scaled_feedback);
    require(std::abs(scaled_feedback_audio[16] -
                     legacy_audio[8] * 0.225F) < 1e-6F,
            "per-tap Comb Feedback must scale the repeated return");

    for (std::size_t line = 0; line < tabletfx::multi_delay_line_count; ++line) {
        auto per_tap = impulse_parameters();
        per_tap.level.fill(0.0F);
        per_tap.level[line] = 1.0F;
        per_tap.comb_time_ms.fill(1.0F);
        per_tap.comb_feedback.fill(0.0F);
        per_tap.comb_feedback[line] = 0.5F;
        per_tap.master_comb_depth = 1.0F;
        std::array<float, 80> audio{};
        audio[0] = 1.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, per_tap);
        delay.process(audio, 1U);
        const std::size_t first_echo = 8U * (line + 1U);
        require(audio[first_echo] > 0.5F &&
                    std::abs(audio[first_echo + 8U] -
                             audio[first_echo] * 0.45F) < 1e-6F,
                "each tap must use its own Comb delay and feedback control");
    }

    auto disabled = feedback;
    disabled.master_comb_depth = 0.0F;
    require(render(disabled) == legacy_audio,
            "zero Master Comb Depth must preserve the legacy Multi-Delay output exactly");

    auto unsupported = feedback;
    unsupported.topology = tabletfx::MultiDelayTopology::quad_tap;
    auto unsupported_base = unsupported;
    unsupported_base.master_comb_depth = 0.0F;
    require(render(unsupported) == render(unsupported_base),
            "Comb filters must remain inactive outside Quad Parallel and Quad Series");

    auto series = feedback;
    series.topology = tabletfx::MultiDelayTopology::quad_series;
    auto series_off = series;
    series_off.master_comb_depth = 0.0F;
    require(render(series) != render(series_off),
            "Quad Series must process the selected Comb type on its tap returns");

    auto isolated_outer_feedback = impulse_parameters();
    isolated_outer_feedback.level = {0.0F, 1.0F, 0.0F, 0.0F};
    isolated_outer_feedback.cross_feedback[0] = 0.45F;
    isolated_outer_feedback.comb_time_ms.fill(1.0F);
    isolated_outer_feedback.comb_feedback.fill(0.0F);
    isolated_outer_feedback.comb_feedback[0] = 0.5F;
    isolated_outer_feedback.master_comb_depth = 1.0F;
    auto isolated_outer_feedback_off = isolated_outer_feedback;
    isolated_outer_feedback_off.comb_feedback.fill(0.0F);
    const auto coupled_audio = render(isolated_outer_feedback);
    const auto uncoupled_audio = render(isolated_outer_feedback_off);
    require(std::abs(coupled_audio[24] - uncoupled_audio[24]) < 1e-6F &&
                std::abs(coupled_audio[32] - uncoupled_audio[32]) < 1e-6F,
            "Comb output must not feed the outer Multi-Delay feedback network");

    auto reenable_parameters = impulse_parameters();
    reenable_parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    reenable_parameters.comb_time_ms.fill(1.0F);
    reenable_parameters.comb_feedback = {0.5F, 0.5F, 0.0F, 0.0F};
    reenable_parameters.master_comb_depth = 1.0F;
    tabletfx::MultiDelay reenabled(8000.0F, 100.0F, reenable_parameters);
    std::array<float, 16> before_toggle{};
    before_toggle[0] = 1.0F;
    reenabled.process(before_toggle, 1U);
    auto disabled_line = reenable_parameters;
    disabled_line.comb_feedback[0] = 0.0F;
    reenabled.configure(disabled_line);
    reenabled.configure(reenable_parameters);
    std::array<float, 1> after_toggle{};
    reenabled.process(after_toggle, 1U);
    require(std::abs(after_toggle[0]) < 1e-6F,
            "re-enabled tap must not replay stale Comb history");

    auto invalid = feedback;
    invalid.comb_type = static_cast<tabletfx::MultiDelayCombType>(255U);
    invalid.comb_time_ms[0] = std::numeric_limits<float>::infinity();
    invalid.comb_feedback[1] = 100.0F;
    invalid.master_comb_time_scale = -5.0F;
    invalid.master_comb_depth = 10.0F;
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, invalid);
    const auto actual = bounded.parameters();
    require(actual.comb_type == tabletfx::MultiDelayCombType::feedback &&
                actual.comb_time_ms[0] == 2.0F &&
                actual.comb_feedback[1] == 1.0F &&
                actual.master_comb_time_scale == 0.25F &&
                actual.master_comb_depth == 1.0F,
            "project-authored Comb filter ranges and invalid type fallback must be enforced");

    auto stressed = feedback;
    stressed.time_ms.fill(1.0F);
    stressed.feedback.fill(0.45F);
    stressed.cross_feedback.fill(0.45F);
    stressed.comb_feedback.fill(1.0F);
    stressed.master_comb_depth = 1.0F;
    tabletfx::MultiDelay stable(8000.0F, 100.0F, stressed);
    std::array<float, 16000> tail{};
    tail[0] = 1.0F;
    stable.process(tail, 1U);
    require(std::all_of(tail.begin(), tail.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) <= 8.0F;
            }),
            "maximum project Comb and delay feedback must remain finite and bounded");
    float early_peak = 0.0F;
    float late_peak = 0.0F;
    for (std::size_t index = 0; index < 2048U; ++index) {
        early_peak = std::max(early_peak, std::abs(tail[index]));
    }
    for (std::size_t index = tail.size() - 2048U;
         index < tail.size(); ++index) {
        late_peak = std::max(late_peak, std::abs(tail[index]));
    }
    require(early_peak > 0.0F && late_peak < early_peak * 0.001F,
            "maximum Comb and outer feedback settings must produce a decaying tail");

    tabletfx::MultiDelay resettable(8000.0F, 100.0F, feedback);
    std::array<float, 48> before_reset{};
    std::array<float, 48> after_reset{};
    before_reset[0] = 1.0F;
    after_reset[0] = 1.0F;
    resettable.process(before_reset, 1U);
    resettable.reset();
    resettable.process(after_reset, 1U);
    require(before_reset == after_reset,
            "reset must restore deterministic per-tap Comb history");

    tabletfx::MultiDelay whole(8000.0F, 100.0F, feedback);
    tabletfx::MultiDelay partitioned(8000.0F, 100.0F, feedback);
    std::array<float, 256> whole_audio{};
    std::array<float, 256> partitioned_audio{};
    for (std::size_t index = 0; index < whole_audio.size(); ++index) {
        const float sample = 0.2F * std::sin(0.07F * static_cast<float>(index));
        whole_audio[index] = sample;
        partitioned_audio[index] = sample;
    }
    whole.process(whole_audio, 1U);
    partitioned.process(std::span<float>(partitioned_audio.data(), 73U), 1U);
    partitioned.process(std::span<float>(partitioned_audio.data() + 73U,
                                         partitioned_audio.size() - 73U), 1U);
    require(whole_audio == partitioned_audio,
            "Comb history must be invariant to audio callback partitioning");
}

void test_multi_delay_wet_ducker_and_project_bounds() {
    const auto source = [] {
        std::array<float, 1024> audio{};
        for (std::size_t frame = 0; frame < 160U; ++frame) {
            audio[frame] = 0.5F;
        }
        return audio;
    };
    const auto render = [&source](tabletfx::MultiDelayParameters parameters) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        auto audio = source();
        delay.process(audio, 1U);
        return audio;
    };

    auto baseline_parameters = impulse_parameters();
    baseline_parameters.time_ms.fill(5.0F);
    baseline_parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    baseline_parameters.feedback[0] = 0.8F;
    const auto baseline = render(baseline_parameters);

    auto disabled = baseline_parameters;
    disabled.ducker_threshold_db = -12.0F;
    disabled.ducker_attenuation_db = 0.0F;
    disabled.ducker_release_ms = 400.0F;
    require(render(disabled) == baseline,
            "zero attenuation must preserve legacy output exactly");

    auto below_threshold = disabled;
    below_threshold.ducker_threshold_db = -3.0F;
    below_threshold.ducker_attenuation_db = 18.0F;
    require(render(below_threshold) == baseline,
            "input below the Ducker threshold must leave wet output unchanged");

    auto active = baseline_parameters;
    active.ducker_threshold_db = -12.0F;
    active.ducker_attenuation_db = 18.0F;
    active.ducker_release_ms = 100.0F;
    const auto ducked = render(active);
    require(ducked[80] < baseline[80] * 0.5F,
            "input above threshold must attenuate the delayed wet output");

    auto dry_only = active;
    dry_only.mix = 0.0F;
    const auto dry_without_ducker = render([&] {
        auto parameters = dry_only;
        parameters.ducker_attenuation_db = 0.0F;
        return parameters;
    }());
    require(render(dry_only) == dry_without_ducker,
            "wet Ducker must not attenuate the immediate dry signal");

    auto shorter_release = active;
    shorter_release.ducker_release_ms = 40.0F;
    auto longer_release = active;
    longer_release.ducker_release_ms = 400.0F;
    const auto short_audio = render(shorter_release);
    const auto long_audio = render(longer_release);
    require(short_audio[640] > long_audio[640] * 1.5F,
            "shorter release must restore wet output faster after input stops");

    for (const auto topology : {
             tabletfx::MultiDelayTopology::quad_tap,
             tabletfx::MultiDelayTopology::quad_parallel,
             tabletfx::MultiDelayTopology::quad_series}) {
        auto supported = active;
        supported.topology = topology;
        auto un_ducked = supported;
        un_ducked.ducker_attenuation_db = 0.0F;
        const auto supported_output = render(supported);
        const auto un_ducked_output = render(un_ducked);
        require(supported_output[80] < un_ducked_output[80] * 0.5F,
                "Ducker must process each documented Multi-Delay topology");
    }

    for (const auto topology : {
             tabletfx::MultiDelayTopology::quad_diffusor,
             tabletfx::MultiDelayTopology::quad_tap_band,
             tabletfx::MultiDelayTopology::quad_tape}) {
        auto unsupported = active;
        unsupported.topology = topology;
        auto un_ducked = unsupported;
        un_ducked.ducker_attenuation_db = 0.0F;
        require(render(unsupported) == render(un_ducked),
                "Ducker must remain inactive in undocumented topologies");
    }

    auto invalid = active;
    invalid.ducker_threshold_db = -100.0F;
    invalid.ducker_attenuation_db = 100.0F;
    invalid.ducker_release_ms = 0.0F;
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, invalid);
    const auto bounded_parameters = bounded.parameters();
    require(bounded_parameters.ducker_threshold_db == -90.0F &&
                bounded_parameters.ducker_attenuation_db == 36.0F &&
                bounded_parameters.ducker_release_ms == 1.0F,
            "Ducker must clamp project threshold, attenuation, and release bounds");

    tabletfx::MultiDelay resettable(8000.0F, 100.0F, active);
    auto prefix = source();
    resettable.process(prefix, 1U);
    resettable.reset();
    auto after_reset = source();
    resettable.process(after_reset, 1U);
    require(prefix == after_reset,
            "reset must restore deterministic Ducker envelope and gain state");

    auto loop_active = active;
    tabletfx::MultiDelay loop_probe(8000.0F, 100.0F, loop_active);
    tabletfx::MultiDelay loop_reference(8000.0F, 100.0F, [&] {
        auto parameters = loop_active;
        parameters.ducker_attenuation_db = 0.0F;
        return parameters;
    }());
    auto input_probe = source();
    auto input_reference = input_probe;
    loop_probe.process(input_probe, 1U);
    loop_reference.process(input_reference, 1U);
    loop_active.ducker_attenuation_db = 0.0F;
    loop_probe.configure(loop_active);
    std::array<float, 512> silence_probe{};
    std::array<float, 512> silence_reference{};
    loop_probe.process(silence_probe, 1U);
    loop_reference.process(silence_reference, 1U);
    require(silence_probe == silence_reference,
            "wet Ducker gain must not alter the outer delay feedback loops");
}

void test_multi_delay_input_select_routes_wet_source_and_detectors() {
    using tabletfx::MultiDelayInputSelect;
    using tabletfx::MultiDelayTopology;

    const auto render_impulse = [](MultiDelayInputSelect input_select,
                                   float left, float right, float mix) {
        auto parameters = impulse_parameters();
        parameters.topology = MultiDelayTopology::quad_tap;
        parameters.time_ms.fill(1.0F);
        parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
        parameters.pan.fill(0.5F);
        parameters.input_select = input_select;
        parameters.mix = mix;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 128> audio{};
        audio[0] = left;
        audio[1] = right;
        delay.process(audio, 2U);
        return audio;
    };

    const auto left_only = render_impulse(
        MultiDelayInputSelect::left, 0.8F, 0.2F, 1.0F);
    const auto right_only = render_impulse(
        MultiDelayInputSelect::right, 0.8F, 0.2F, 1.0F);
    const auto sum = render_impulse(
        MultiDelayInputSelect::sum, 0.8F, 0.2F, 1.0F);
    const auto default_sum = [&] {
        auto parameters = impulse_parameters();
        parameters.topology = MultiDelayTopology::quad_tap;
        parameters.time_ms.fill(1.0F);
        parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
        parameters.pan.fill(0.5F);
        parameters.mix = 1.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 128> audio{};
        audio[0] = 0.8F;
        audio[1] = 0.2F;
        delay.process(audio, 2U);
        return audio;
    }();
    require(left_only[16] > right_only[16] * 3.9F &&
                std::abs(sum[16] - left_only[16] * 0.625F) < 1.0e-6F,
            "LEFT, RIGHT, and SUM input selection must route only the wet excitation");
    require(sum == default_sum,
            "default SUM L+R must preserve the current stereo wet signal exactly");

    auto invalid = impulse_parameters();
    invalid.input_select = static_cast<MultiDelayInputSelect>(99U);
    tabletfx::MultiDelay sanitized(8000.0F, 100.0F, invalid);
    require(sanitized.parameters().input_select == MultiDelayInputSelect::sum,
            "invalid input selection must fall back to the safe SUM default");

    const auto render_constant_stereo = [](MultiDelayTopology topology,
                                           MultiDelayInputSelect input_select,
                                           float left, float right,
                                           bool enable_ducker,
                                           bool enable_swell) {
        auto parameters = impulse_parameters();
        parameters.topology = topology;
        parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
        parameters.input_select = input_select;
        parameters.mix = 1.0F;
        parameters.master_feedback = 0.5F;
        parameters.ducker_threshold_db = -20.0F;
        parameters.ducker_attenuation_db = enable_ducker ? 30.0F : 0.0F;
        parameters.ducker_release_ms = 250.0F;
        parameters.diffusor_swell_enabled = enable_swell;
        parameters.diffusor_swell_threshold_db = -20.0F;
        parameters.diffusor_swell_attack_ms = 10.0F;
        parameters.diffusor_swell_release_ms = 50.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 1024> audio{};
        for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
            audio[frame * 2U] = left;
            audio[frame * 2U + 1U] = right;
        }
        delay.process(audio, 2U);
        return audio;
    };

    const auto left_detected = render_constant_stereo(
        MultiDelayTopology::quad_tap, MultiDelayInputSelect::left,
        0.05F, 0.8F, true, false);
    const auto left_detected_without_other_channel = render_constant_stereo(
        MultiDelayTopology::quad_tap, MultiDelayInputSelect::left,
        0.05F, 0.05F, true, false);
    require(left_detected == left_detected_without_other_channel,
            "the wet Ducker detector must follow the selected input, not the unused side");

    const auto swell_selected_left = render_constant_stereo(
        MultiDelayTopology::quad_diffusor, MultiDelayInputSelect::left,
        0.05F, 0.8F, false, true);
    const auto swell_selected_left_with_equal_sides = render_constant_stereo(
        MultiDelayTopology::quad_diffusor, MultiDelayInputSelect::left,
        0.05F, 0.05F, false, true);
    require(swell_selected_left == swell_selected_left_with_equal_sides,
            "the Diffusor input-envelope detector must follow the selected input");

    auto dry_parameters = impulse_parameters();
    dry_parameters.mix = 0.0F;
    for (const auto selection : {MultiDelayInputSelect::left,
                                 MultiDelayInputSelect::right,
                                 MultiDelayInputSelect::sum}) {
        auto parameters = dry_parameters;
        parameters.input_select = selection;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 64> audio{};
        for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
            audio[frame * 2U] = 0.01F * static_cast<float>(frame + 1U);
            audio[frame * 2U + 1U] = -0.02F * static_cast<float>(frame + 1U);
        }
        const auto original = audio;
        delay.process(audio, 2U);
        require(audio == original,
                "Multi-Delay input selection must keep the stereo dry path unchanged");
    }

    const auto render_mono = [](MultiDelayInputSelect input_select) {
        auto parameters = impulse_parameters();
        parameters.topology = MultiDelayTopology::quad_tap;
        parameters.time_ms.fill(1.0F);
        parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
        parameters.input_select = input_select;
        parameters.mix = 1.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 64> audio{};
        audio[0] = 0.5F;
        delay.process(audio, 1U);
        return audio;
    };
    require(render_mono(MultiDelayInputSelect::left) ==
                render_mono(MultiDelayInputSelect::right) &&
                render_mono(MultiDelayInputSelect::left) ==
                render_mono(MultiDelayInputSelect::sum),
            "mono input must remain usable for every stereo-source selection");

    auto realtime_parameters = impulse_parameters();
    realtime_parameters.topology = MultiDelayTopology::quad_tap;
    realtime_parameters.input_select = MultiDelayInputSelect::right;
    tabletfx::MultiDelay realtime(48000.0F, 1000.0F, realtime_parameters);
    std::array<float, 512> realtime_audio{};
    realtime_audio.fill(0.25F);
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    realtime.process(realtime_audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "stereo input selection must not allocate in process()");
}

void test_filter_lfo_modulates_feedback_repeats_not_first_echo() {
    const auto render = [](tabletfx::MultiDelayParameters parameters) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 640> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };
    auto static_filter = impulse_parameters();
    static_filter.topology = tabletfx::MultiDelayTopology::quad_tap;
    static_filter.time_ms = {20.0F, 100.0F, 100.0F, 100.0F};
    static_filter.level = {1.0F, 0.0F, 0.0F, 0.0F};
    static_filter.feedback = {0.5F, 0.0F, 0.0F, 0.0F};
    static_filter.master_feedback = 1.0F;
    static_filter.bandpass_frequency_hz[0] = 400.0F;
    static_filter.bandpass_q[0] = 1.0F;
    static_filter.master_filter_q_scale = 1.0F;

    const auto unmodulated = render(static_filter);
    auto modulated_parameters = static_filter;
    modulated_parameters.bandpass_lfo.rate_hz = 10.0F;
    modulated_parameters.bandpass_lfo.depth_octaves = 1.0F;
    const auto modulated = render(modulated_parameters);
    require(modulated[160] == unmodulated[160],
            "feedback Filter LFO must not alter the first audible echo");
    require(std::abs(modulated[320] - unmodulated[320]) > 1e-5F,
            "nonzero feedback Filter LFO depth must modulate later repeats");

    auto configured_but_off = static_filter;
    configured_but_off.bandpass_lfo.waveform =
        tabletfx::MultiDelayLfoWaveform::random;
    configured_but_off.bandpass_lfo.phase_degrees = 135.0F;
    configured_but_off.bandpass_lfo.rate_hz = 9.0F;
    configured_but_off.bandpass_lfo.depth_octaves = 0.0F;
    require(render(configured_but_off) == unmodulated,
            "zero Filter LFO depth must preserve the static filter output exactly");

    const auto render_tap = [&](std::size_t tap, float phase_degrees) {
        auto parameters = static_filter;
        parameters.time_ms.fill(20.0F);
        parameters.feedback.fill(0.0F);
        parameters.feedback[tap] = 0.5F;
        parameters.level.fill(0.0F);
        parameters.level[tap] = 1.0F;
        parameters.bandpass_lfo.phase_degrees = phase_degrees;
        parameters.bandpass_lfo.rate_hz = 10.0F;
        parameters.bandpass_lfo.depth_octaves = 1.0F;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 640> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };
    const auto tap_1_phase_0 = render_tap(0U, 0.0F);
    const auto tap_2_phase_0 = render_tap(1U, 0.0F);
    const auto tap_3_phase_0 = render_tap(2U, 0.0F);
    const auto tap_4_phase_0 = render_tap(3U, 0.0F);
    const auto tap_1_phase_90 = render_tap(0U, 90.0F);
    const auto tap_2_phase_90 = render_tap(1U, 90.0F);
    const auto tap_3_phase_90 = render_tap(2U, 90.0F);
    const auto tap_4_phase_90 = render_tap(3U, 90.0F);
    require(tap_1_phase_0 == tap_1_phase_90 &&
                tap_3_phase_0 == tap_3_phase_90 &&
                tap_2_phase_0 != tap_2_phase_90 &&
                tap_4_phase_0 != tap_4_phase_90,
            "phase selects tap 2 while taps 3 and 4 stay opposite taps 1 and 2");

    auto free_rate = static_filter;
    free_rate.bandpass_lfo.rate_hz = 2.0F;
    free_rate.bandpass_lfo.depth_octaves = 0.75F;
    auto tempo_rate = free_rate;
    tempo_rate.bandpass_lfo.tempo_sync = true;
    tempo_rate.bandpass_lfo.division = tabletfx::DelayDivision::quarter;
    tempo_rate.tempo_bpm = 120.0F;
    require(render(tempo_rate) == render(free_rate),
            "quarter-note Filter LFO at 120 BPM must equal free 2 Hz");

    auto bounded = static_filter;
    bounded.bandpass_lfo.waveform =
        static_cast<tabletfx::MultiDelayLfoWaveform>(99U);
    bounded.bandpass_lfo.phase_degrees =
        std::numeric_limits<float>::infinity();
    bounded.bandpass_lfo.rate_hz =
        std::numeric_limits<float>::infinity();
    bounded.bandpass_lfo.depth_octaves =
        std::numeric_limits<float>::infinity();
    tabletfx::MultiDelay normalized(8000.0F, 100.0F, bounded);
    require(normalized.parameters().bandpass_lfo.waveform ==
                tabletfx::MultiDelayLfoWaveform::sine &&
                normalized.parameters().bandpass_lfo.phase_degrees == 90.0F &&
                normalized.parameters().bandpass_lfo.rate_hz == 0.5F &&
                normalized.parameters().bandpass_lfo.depth_octaves == 0.0F,
            "invalid Filter LFO controls must fall back to bounded neutral defaults");

    auto random = static_filter;
    random.bandpass_lfo.waveform = tabletfx::MultiDelayLfoWaveform::random;
    random.bandpass_lfo.depth_octaves = 0.5F;
    tabletfx::MultiDelay repeatable(8000.0F, 100.0F, random);
    std::array<float, 640> first{};
    first[0] = 1.0F;
    repeatable.process(first, 1U);
    repeatable.reset();
    std::array<float, 640> after_reset{};
    after_reset[0] = 1.0F;
    repeatable.process(after_reset, 1U);
    require(after_reset == first,
            "reset must restore deterministic random Filter LFO phases and values");

    auto partitioned_parameters = random;
    tabletfx::MultiDelay whole(8000.0F, 100.0F, partitioned_parameters);
    tabletfx::MultiDelay partitioned(8000.0F, 100.0F,
                                     partitioned_parameters);
    std::array<float, 1024> whole_audio{};
    std::array<float, 1024> partitioned_audio{};
    for (std::size_t frame = 0; frame < whole_audio.size(); ++frame) {
        whole_audio[frame] = 0.25F * std::sin(
            0.041F * static_cast<float>(frame));
        partitioned_audio[frame] = whole_audio[frame];
    }
    whole.process(whole_audio, 1U);
    for (std::size_t offset = 0; offset < partitioned_audio.size();) {
        const std::size_t size = std::min<std::size_t>(73U,
            partitioned_audio.size() - offset);
        partitioned.process(std::span<float>(partitioned_audio.data() + offset,
                                             size), 1U);
        offset += size;
    }
    require(whole_audio == partitioned_audio,
            "Filter LFO phase and coefficient updates must be callback-partition invariant");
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

void test_disabled_global_mix_offset_is_identity_after_same_instance_reset() {
    auto parameters = impulse_parameters();
    parameters.global_mix_enabled = false;
    parameters.global_mix_offset = 0.0F;
    parameters.mix = 0.35F;
    tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);

    std::vector<float> input(4096U);
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        const float time = static_cast<float>(frame) / 8000.0F;
        input[frame * 2U] = 0.2F * std::sin(2.0F * 3.14159265358979323846F *
                                             223.0F * time);
        input[frame * 2U + 1U] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 337.0F * time);
    }
    auto baseline = input;
    delay.process(baseline, 2U);

    auto stored_offset = delay.parameters();
    stored_offset.global_mix_offset = 0.2F;
    delay.configure(stored_offset);
    delay.reset();
    auto with_disabled_offset = input;
    delay.process(with_disabled_offset, 2U);

    require(with_disabled_offset == baseline,
            "a disabled Global Mix offset must remain an exact identity after reconfiguring and resetting the same instance");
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

void test_quad_diffusor_input_envelope_swell_is_wet_only() {
    const auto render = [](tabletfx::MultiDelayParameters parameters,
                           std::size_t frames, float input) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::vector<float> audio(frames, input);
        delay.process(audio, 1U);
        return audio;
    };

    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.master_feedback = 0.5F;
    parameters.mix = 1.0F;
    const auto legacy = render(parameters, 4096U, 0.5F);

    auto disabled_controls = parameters;
    disabled_controls.diffusor_swell_threshold_db = -100.0F;
    disabled_controls.diffusor_swell_attack_ms = 1.0F;
    disabled_controls.diffusor_swell_release_ms = 5000.0F;
    require(legacy == render(disabled_controls, 4096U, 0.5F),
            "disabled Diffusor envelope settings must preserve legacy output exactly");

    auto fast = parameters;
    fast.diffusor_swell_enabled = true;
    fast.diffusor_swell_threshold_db = -70.0F;
    fast.diffusor_swell_attack_ms = 5.0F;
    fast.diffusor_swell_release_ms = 15.0F;
    auto slow = fast;
    slow.diffusor_swell_attack_ms = 400.0F;
    const auto fast_output = render(fast, 4096U, 0.5F);
    const auto slow_output = render(slow, 4096U, 0.5F);
    double fast_early_energy = 0.0;
    double slow_early_energy = 0.0;
    for (std::size_t frame = 0; frame < 1000U; ++frame) {
        fast_early_energy += static_cast<double>(fast_output[frame]) *
                             static_cast<double>(fast_output[frame]);
        slow_early_energy += static_cast<double>(slow_output[frame]) *
                             static_cast<double>(slow_output[frame]);
    }
    require(fast_early_energy > slow_early_energy * 1.05,
            "shorter input-envelope Attack must open the Diffusor send sooner");

    const auto render_release = [](float release_ms) {
        auto release_parameters = impulse_parameters();
        release_parameters.topology =
            tabletfx::MultiDelayTopology::quad_diffusor;
        release_parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
        release_parameters.master_feedback = 0.0F;
        release_parameters.mix = 1.0F;
        release_parameters.diffusor_swell_enabled = true;
        release_parameters.diffusor_swell_threshold_db = -60.0F;
        release_parameters.diffusor_swell_attack_ms = 1.0F;
        release_parameters.diffusor_swell_release_ms = release_ms;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, release_parameters);
        std::vector<float> audio(2048U, 0.0F);
        std::fill_n(audio.begin(), 256U, 0.5F);
        std::fill(audio.begin() + 1280, audio.end(), 0.01F);
        delay.process(audio, 1U);
        return audio;
    };
    const auto short_release = render_release(5.0F);
    const auto long_release = render_release(400.0F);
    double short_release_energy = 0.0;
    double long_release_energy = 0.0;
    for (std::size_t frame = 1280U; frame < 1792U; ++frame) {
        short_release_energy +=
            static_cast<double>(short_release[frame]) *
            static_cast<double>(short_release[frame]);
        long_release_energy +=
            static_cast<double>(long_release[frame]) *
            static_cast<double>(long_release[frame]);
    }
    require(long_release_energy > short_release_energy * 1.1,
            "longer input-envelope Release must preserve the swell on quieter notes (short=" +
                std::to_string(short_release_energy) + ", long=" +
                std::to_string(long_release_energy) + ")");

    auto blocked = fast;
    blocked.diffusor_swell_threshold_db = 0.0F;
    blocked.diffusor_swell_attack_ms = 1.0F;
    const auto below_threshold = render(blocked, 1024U, 0.5F);
    require(std::all_of(below_threshold.begin(), below_threshold.end(),
                        [](float sample) { return sample == 0.0F; }),
            "a signal below the envelope threshold must not feed the wet Diffusor");

    auto dry_only = fast;
    dry_only.mix = 0.0F;
    tabletfx::MultiDelay dry_delay(8000.0F, 100.0F, dry_only);
    std::array<float, 256> stereo{};
    for (std::size_t frame = 0; frame < stereo.size() / 2U; ++frame) {
        stereo[frame * 2U] = 0.4F;
        stereo[frame * 2U + 1U] = -0.2F;
    }
    const auto original_dry = stereo;
    dry_delay.process(stereo, 2U);
    require(stereo == original_dry,
            "Diffusor input-envelope swell must leave the stereo dry path unchanged");

    auto other_topology = parameters;
    other_topology.topology = tabletfx::MultiDelayTopology::quad_parallel;
    const auto parallel_disabled = render(other_topology, 1024U, 0.5F);
    other_topology.diffusor_swell_enabled = true;
    const auto parallel_enabled = render(other_topology, 1024U, 0.5F);
    require(parallel_disabled == parallel_enabled,
            "Diffusor input-envelope controls must not affect other topologies");

    auto invalid = fast;
    invalid.diffusor_swell_threshold_db = -120.0F;
    invalid.diffusor_swell_attack_ms = 0.0F;
    invalid.diffusor_swell_release_ms = 6000.0F;
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, invalid);
    const auto bounded_parameters = bounded.parameters();
    require(bounded_parameters.diffusor_swell_threshold_db == -100.0F &&
                bounded_parameters.diffusor_swell_attack_ms == 1.0F &&
                bounded_parameters.diffusor_swell_release_ms == 5000.0F,
            "Diffusor input-envelope settings must remain inside project bounds");

    tabletfx::MultiDelay realtime(8000.0F, 100.0F, fast);
    std::array<float, 512> active_audio{};
    active_audio.fill(0.5F);
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    realtime.process(active_audio, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "active Diffusor input-envelope processing must not allocate");

    realtime.reset();
    active_audio.fill(0.5F);
    realtime.process(active_audio, 1U);
    require(std::equal(active_audio.begin(), active_audio.end(),
                       fast_output.begin()),
            "reset must clear the active Diffusor envelope for repeatable output");
}

void test_quad_diffusor_stereo_filters_and_spread() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    parameters.master_feedback = 0.5F;
    parameters.diffusor_filter_frequency_hz = {300.0F, 3000.0F};
    parameters.diffusor_filter_q = {2.0F, 2.0F};
    parameters.diffusor_master_filter_frequency_scale = 1.0F;
    parameters.diffusor_master_filter_q_scale = 1.0F;
    parameters.mix = 1.0F;

    const auto render = [](tabletfx::MultiDelayParameters settings) {
        tabletfx::MultiDelay delay(8000.0F, 100.0F, settings);
        std::array<float, 512> stereo{};
        stereo[0] = 1.0F;
        stereo[1] = 1.0F;
        delay.process(stereo, 2U);
        return stereo;
    };

    parameters.diffusor_stereo_spread = 0.0F;
    const auto mono = render(parameters);
    for (std::size_t frame = 0; frame < mono.size(); frame += 2U) {
        require(std::abs(mono[frame] - mono[frame + 1U]) < 1.0e-6F,
                "zero Diffusor Stereo Spread must produce mono wet output");
    }

    parameters.diffusor_stereo_spread = 1.0F;
    const auto wide = render(parameters);
    bool separated = false;
    for (std::size_t frame = 0; frame < wide.size(); frame += 2U) {
        separated = separated || std::abs(wide[frame] - wide[frame + 1U]) > 1.0e-5F;
    }
    require(separated,
            "different left/right Diffusor filters must create stereo output at full spread");

    parameters.diffusor_stereo_spread = -1.0F;
    const auto reversed = render(parameters);
    for (std::size_t frame = 0; frame < wide.size(); ++frame) {
        require(std::abs(wide[frame] - reversed[frame ^ 1U]) < 1.0e-5F,
                "negative Diffusor spread must swap left and right output");
    }

    auto disabled = impulse_parameters();
    disabled.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    disabled.master_feedback = 0.5F;
    disabled.mix = 1.0F;
    const auto default_output = render(disabled);
    disabled.diffusor_filter_frequency_hz = {300.0F, 3000.0F};
    disabled.diffusor_filter_q = {8.0F, 8.0F};
    disabled.diffusor_master_filter_q_scale = 0.0F;
    const auto bypassed_output = render(disabled);
    require(default_output == bypassed_output,
            "zero master Diffusor filter Q must preserve the original path exactly");

    tabletfx::MultiDelay bounds(48000.0F, 100.0F, parameters);
    parameters.diffusor_filter_frequency_hz = {50.0F, 12000.0F};
    parameters.diffusor_filter_q = {-1.0F, 20.0F};
    parameters.diffusor_master_filter_frequency_scale = 10.0F;
    parameters.diffusor_master_filter_q_scale = 10.0F;
    parameters.diffusor_stereo_spread = 2.0F;
    bounds.configure(parameters);
    const auto bounded = bounds.parameters();
    require(bounded.diffusor_filter_frequency_hz[0] == 100.0F &&
                bounded.diffusor_filter_frequency_hz[1] == 10000.0F &&
                bounded.diffusor_filter_q[0] == 0.0F &&
                bounded.diffusor_filter_q[1] == 8.0F &&
                bounded.diffusor_master_filter_frequency_scale == 4.0F &&
                bounded.diffusor_master_filter_q_scale == 2.0F &&
                bounded.diffusor_stereo_spread == 1.0F,
            "project Diffusor filter and spread bounds must be enforced");

    parameters.diffusor_stereo_spread = 1.0F;
    tabletfx::MultiDelay realtime(8000.0F, 100.0F, parameters);
    std::array<float, 512> audio{};
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    realtime.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "active Diffusor output filters must not allocate in process()");

    realtime.reset();
    audio.fill(0.0F);
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    realtime.process(audio, 2U);
    const auto after_reset = audio;
    const auto fresh = render(parameters);
    require(after_reset == fresh,
            "reset must clear Diffusor filter state for repeatable output");
}

void test_quad_diffusor_uses_existing_project_time_lfo() {
    const auto render = [](float depth_ms) {
        auto parameters = impulse_parameters();
        parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
        parameters.master_feedback = 0.5F;
        parameters.mix = 1.0F;
        parameters.time_lfo[0].waveform =
            tabletfx::MultiDelayLfoWaveform::sine;
        parameters.time_lfo[0].phase_degrees = 90.0F;
        parameters.time_lfo[0].rate_hz = 3.0F;
        parameters.time_lfo[0].depth_ms = depth_ms;

        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::vector<float> audio(4096U);
        for (std::size_t frame = 0; frame < audio.size(); ++frame) {
            audio[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F * 220.0F *
                static_cast<float>(frame) / 8000.0F);
        }
        delay.process(audio, 1U);
        return audio;
    };

    const auto disabled = render(0.0F);
    const auto enabled = render(4.0F);
    double difference_energy = 0.0;
    for (std::size_t frame = 0; frame < disabled.size(); ++frame) {
        const double difference = static_cast<double>(enabled[frame]) -
            static_cast<double>(disabled[frame]);
        difference_energy += difference * difference;
    }
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(disabled.size()));
    require(difference_rms > 1.0e-4,
            "project Time LFO depth must modulate Diffusor stage delay reads");
}

void test_quad_diffusor_output_filter_lfo_is_independent() {
    const auto render = [](float depth_octaves, float q,
                           bool tempo_sync = false, float rate_hz = 3.0F) {
        auto parameters = impulse_parameters();
        parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
        parameters.master_feedback = 0.5F;
        parameters.mix = 1.0F;
        parameters.diffusor_filter_frequency_hz = {700.0F, 700.0F};
        parameters.diffusor_filter_q = {q, q};
        parameters.diffusor_filter_lfo.rate_hz = rate_hz;
        parameters.diffusor_filter_lfo.tempo_sync = tempo_sync;
        parameters.diffusor_filter_lfo.division =
            tabletfx::DelayDivision::quarter;
        parameters.diffusor_filter_lfo.depth_octaves = depth_octaves;

        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::vector<float> audio(4096U);
        for (std::size_t frame = 0; frame < audio.size(); ++frame) {
            audio[frame] = 0.5F * std::sin(
                2.0F * 3.14159265358979323846F * 700.0F *
                static_cast<float>(frame) / 8000.0F);
        }
        delay.process(audio, 1U);
        return audio;
    };

    const auto static_filters = render(0.0F, 2.0F);
    const auto modulated_filters = render(1.0F, 2.0F);
    double difference_energy = 0.0;
    for (std::size_t frame = 0; frame < static_filters.size(); ++frame) {
        const double difference = static_cast<double>(modulated_filters[frame]) -
            static_cast<double>(static_filters[frame]);
        difference_energy += difference * difference;
    }
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(static_filters.size()));
    require(difference_rms > 1.0e-4,
            "Diffusor output-filter LFO depth must sweep the L/R filter centers");

    require(render(0.0F, 0.0F) == render(1.0F, 0.0F),
            "zero Diffusor output-filter Q must gate its LFO and preserve identity");
    require(render(1.0F, 2.0F, true, 0.5F) == render(1.0F, 2.0F, false, 2.0F),
            "quarter-note output-filter LFO sync at 120 BPM must match 2 Hz free rate");

    auto bounded_parameters = impulse_parameters();
    bounded_parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    bounded_parameters.diffusor_filter_q = {2.0F, 2.0F};
    bounded_parameters.diffusor_filter_lfo.waveform =
        static_cast<tabletfx::MultiDelayLfoWaveform>(255U);
    bounded_parameters.diffusor_filter_lfo.phase_degrees = 270.0F;
    bounded_parameters.diffusor_filter_lfo.rate_hz = 100.0F;
    bounded_parameters.diffusor_filter_lfo.depth_octaves = 5.0F;
    bounded_parameters.diffusor_filter_lfo.division =
        static_cast<tabletfx::DelayDivision>(255U);
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, bounded_parameters);
    const auto sanitized = bounded.parameters().diffusor_filter_lfo;
    require(sanitized.waveform == tabletfx::MultiDelayLfoWaveform::sine &&
                sanitized.phase_degrees == 180.0F &&
                sanitized.rate_hz == 10.0F &&
                sanitized.depth_octaves == 1.0F &&
                sanitized.division == tabletfx::DelayDivision::quarter,
            "Diffusor output-filter LFO input must be sanitized to project bounds");

    auto tap_parameters = impulse_parameters();
    tap_parameters.topology = tabletfx::MultiDelayTopology::quad_tap_band;
    tap_parameters.mix = 1.0F;
    tap_parameters.master_filter_q_scale = 1.0F;
    tap_parameters.bandpass_lfo.depth_octaves = 0.0F;
    tabletfx::MultiDelay tap_without_diffusor_lfo(8000.0F, 100.0F,
                                                   tap_parameters);
    tap_parameters.diffusor_filter_lfo.depth_octaves = 1.0F;
    tabletfx::MultiDelay tap_with_diffusor_lfo(8000.0F, 100.0F,
                                                tap_parameters);
    std::array<float, 1024> tap_off{};
    std::array<float, 1024> tap_on{};
    for (std::size_t frame = 0; frame < tap_off.size(); ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 700.0F *
            static_cast<float>(frame) / 8000.0F);
        tap_off[frame] = sample;
        tap_on[frame] = sample;
    }
    tap_without_diffusor_lfo.process(tap_off, 1U);
    tap_with_diffusor_lfo.process(tap_on, 1U);
    require(tap_off == tap_on,
            "Diffusor output-filter LFO settings must not affect tap BPFs");

    auto realtime_parameters = impulse_parameters();
    realtime_parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    realtime_parameters.diffusor_filter_q = {2.0F, 2.0F};
    realtime_parameters.diffusor_filter_lfo.depth_octaves = 1.0F;
    tabletfx::MultiDelay realtime(8000.0F, 100.0F, realtime_parameters);
    std::array<float, 512> audio{};
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    realtime.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "active Diffusor output-filter LFO must not allocate in process()");
    realtime.reset();
    audio.fill(0.0F);
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    realtime.process(audio, 2U);
    const auto after_reset = audio;
    auto fresh_parameters = realtime_parameters;
    tabletfx::MultiDelay fresh(8000.0F, 100.0F, fresh_parameters);
    std::array<float, 512> fresh_audio{};
    fresh_audio[0] = 1.0F;
    fresh_audio[1] = 1.0F;
    fresh.process(fresh_audio, 2U);
    require(after_reset == fresh_audio,
            "reset must restart Diffusor output-filter LFO deterministically");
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

void test_ring_mod_defaults_and_disabled_path_preserve_legacy_output() {
    auto parameters = impulse_parameters();
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.level = {0.0F, 1.0F, 0.0F, 0.0F};
    parameters.pan.fill(0.5F);
    auto explicit_off = parameters;
    explicit_off.ring_mod_frequency_hz = {120.0F, 330.0F, 880.0F, 1760.0F};
    explicit_off.ring_mod_mix.fill(0.0F);
    require(parameters.ring_mod_mix ==
                std::array<float, tabletfx::multi_delay_line_count>{},
            "per-tap ring modulation must default to disabled");
    require(parameters.master_ring_mod_frequency_scale == 1.0F &&
                parameters.master_ring_mod_mix == 0.0F,
            "Master Ring Mod must default to neutral frequency and disabled Mix");

    tabletfx::MultiDelay defaults(8000.0F, 100.0F, parameters);
    tabletfx::MultiDelay disabled(8000.0F, 100.0F, explicit_off);
    std::array<float, 96> default_audio{};
    std::array<float, 96> explicit_audio{};
    default_audio[0] = 1.0F;
    explicit_audio[0] = 1.0F;
    defaults.process(default_audio, 1U);
    disabled.process(explicit_audio, 1U);
    require(default_audio == explicit_audio,
            "zero ring-mod mixes must preserve the prior output exactly");
}

void test_per_tap_ring_modulation_and_topology_scope() {
    auto off = impulse_parameters();
    off.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    off.level = {0.0F, 1.0F, 0.0F, 0.0F};
    off.pan.fill(0.5F);
    off.feedback.fill(0.0F);
    off.cross_feedback.fill(0.0F);
    off.ring_mod_mix.fill(0.0F);

    auto modulated = off;
    modulated.ring_mod_frequency_hz[1] = 440.0F;
    modulated.ring_mod_mix[1] = 1.0F;
    modulated.master_ring_mod_mix = 1.0F;

    tabletfx::MultiDelay dry_tap(8000.0F, 100.0F, off);
    tabletfx::MultiDelay ring_mod_tap(8000.0F, 100.0F, modulated);
    std::array<float, 64> dry_audio{};
    std::array<float, 64> ring_mod_audio{};
    dry_audio[0] = 1.0F;
    ring_mod_audio[0] = 1.0F;
    dry_tap.process(dry_audio, 1U);
    ring_mod_tap.process(ring_mod_audio, 1U);
    require(dry_audio[16] > 0.8F &&
                ring_mod_audio[16] < -0.5F,
            "Quad Parallel must apply the selected tap's oscillator and Mix");
    require(std::all_of(ring_mod_audio.begin(), ring_mod_audio.begin() + 16,
                        [](float sample) { return sample == 0.0F; }),
            "a later selected tap must not alter earlier tap output");

    auto series_off = off;
    series_off.topology = tabletfx::MultiDelayTopology::quad_series;
    series_off.time_ms.fill(1.0F);
    series_off.level.fill(0.0F);
    series_off.level[0] = 1.0F;
    auto series_on = series_off;
    series_on.ring_mod_mix[0] = 1.0F;
    series_on.master_ring_mod_mix = 1.0F;
    tabletfx::MultiDelay dry_series(8000.0F, 100.0F, series_off);
    tabletfx::MultiDelay ring_mod_series(8000.0F, 100.0F, series_on);
    std::array<float, 32> dry_series_audio{};
    std::array<float, 32> ring_mod_series_audio{};
    dry_series_audio[0] = 1.0F;
    ring_mod_series_audio[0] = 1.0F;
    dry_series.process(dry_series_audio, 1U);
    ring_mod_series.process(ring_mod_series_audio, 1U);
    require(dry_series_audio[8] > 0.8F &&
                std::abs(ring_mod_series_audio[8] - dry_series_audio[8]) > 0.5F,
            "Quad Series must apply its selected per-tap ring modulator");

    auto unsupported_on = off;
    unsupported_on.topology = tabletfx::MultiDelayTopology::quad_tap;
    unsupported_on.ring_mod_mix[1] = 1.0F;
    unsupported_on.master_ring_mod_mix = 1.0F;
    auto unsupported_off = unsupported_on;
    unsupported_off.ring_mod_mix.fill(0.0F);
    tabletfx::MultiDelay unsupported_reference(8000.0F, 100.0F,
                                                unsupported_off);
    tabletfx::MultiDelay unsupported_feature(8000.0F, 100.0F,
                                              unsupported_on);
    std::array<float, 64> reference_audio{};
    std::array<float, 64> feature_audio{};
    reference_audio[0] = 1.0F;
    feature_audio[0] = 1.0F;
    unsupported_reference.process(reference_audio, 1U);
    unsupported_feature.process(feature_audio, 1U);
    require(reference_audio == feature_audio,
            "tap ring modulation must remain inactive outside Quad Parallel/Series");
}

void test_master_ring_mod_frequency_and_mix_scale_per_tap_controls() {
    const auto render = [](float master_frequency_scale, float master_mix) {
        auto parameters = impulse_parameters();
        parameters.level = {0.0F, 1.0F, 0.0F, 0.0F};
        parameters.pan.fill(0.5F);
        parameters.feedback.fill(0.0F);
        parameters.ring_mod_frequency_hz[1] = 440.0F;
        parameters.ring_mod_mix[1] = 1.0F;
        parameters.master_ring_mod_frequency_scale = master_frequency_scale;
        parameters.master_ring_mod_mix = master_mix;
        tabletfx::MultiDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 64> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio[16];
    };

    const float master_mix_off = render(1.0F, 0.0F);
    const float half_master_mix = render(1.0F, 0.5F);
    const float full_master_mix = render(1.0F, 1.0F);
    require(master_mix_off > 0.8F && half_master_mix > full_master_mix &&
                full_master_mix < -0.5F,
            "Master Ring Mod Mix must scale each per-tap mix and default to off");

    const float base_frequency = render(1.0F, 1.0F);
    const float scaled_frequency = render(2.0F, 1.0F);
    require(scaled_frequency < base_frequency - 0.2F,
            "Master Ring Mod Frequency must scale per-tap oscillator rates");
}

void test_ring_mod_project_bounds_and_reset_continuity() {
    auto parameters = impulse_parameters();
    parameters.ring_mod_frequency_hz = {
        -10.0F, 50000.0F, std::numeric_limits<float>::quiet_NaN(), 880.0F};
    parameters.ring_mod_mix = {
        -1.0F, 2.0F, std::numeric_limits<float>::quiet_NaN(), 0.25F};
    tabletfx::MultiDelay bounded(8000.0F, 100.0F, parameters);
    const auto actual = bounded.parameters();
    require(actual.ring_mod_frequency_hz[0] == 20.0F &&
                actual.ring_mod_frequency_hz[1] == 3600.0F &&
                actual.ring_mod_frequency_hz[2] == 440.0F &&
                actual.ring_mod_mix[0] == 0.0F &&
                actual.ring_mod_mix[1] == 1.0F &&
                actual.ring_mod_mix[2] == 0.0F &&
                actual.ring_mod_mix[3] == 0.25F,
            "project-authored frequency/mix bounds must handle extreme and nonfinite values");

    auto master_parameters = impulse_parameters();
    master_parameters.master_ring_mod_frequency_scale = 100.0F;
    master_parameters.master_ring_mod_mix = 2.0F;
    tabletfx::MultiDelay bounded_master(8000.0F, 100.0F, master_parameters);
    auto bounded_master_parameters = bounded_master.parameters();
    require(bounded_master_parameters.master_ring_mod_frequency_scale == 4.0F &&
                bounded_master_parameters.master_ring_mod_mix == 1.0F,
            "project-authored master frequency and mix controls must clamp to their bounds");
    master_parameters = bounded_master_parameters;
    master_parameters.master_ring_mod_frequency_scale =
        std::numeric_limits<float>::quiet_NaN();
    master_parameters.master_ring_mod_mix =
        std::numeric_limits<float>::quiet_NaN();
    bounded_master.configure(master_parameters);
    bounded_master_parameters = bounded_master.parameters();
    require(bounded_master_parameters.master_ring_mod_frequency_scale == 4.0F &&
                bounded_master_parameters.master_ring_mod_mix == 1.0F,
            "nonfinite master controls must retain their previous finite values");

    parameters = impulse_parameters();
    parameters.ring_mod_mix[0] = 0.75F;
    parameters.master_ring_mod_mix = 1.0F;
    parameters.feedback[0] = 0.3F;
    tabletfx::MultiDelay whole(8000.0F, 100.0F, parameters);
    tabletfx::MultiDelay partitioned(8000.0F, 100.0F, parameters);
    std::array<float, 256> whole_audio{};
    std::array<float, 256> partitioned_audio{};
    for (std::size_t frame = 0; frame < whole_audio.size(); ++frame) {
        const float phase = 0.071F * static_cast<float>(frame);
        whole_audio[frame] = 0.4F * std::sin(phase);
        partitioned_audio[frame] = whole_audio[frame];
    }
    whole.process(whole_audio, 1U);
    partitioned.process(std::span<float>(partitioned_audio.data(), 73U), 1U);
    partitioned.process(std::span<float>(partitioned_audio.data() + 73U,
                                         partitioned_audio.size() - 73U), 1U);
    require(whole_audio == partitioned_audio,
            "per-tap ring-mod phase must remain continuous across process partitions");

    whole.reset();
    partitioned.reset();
    std::array<float, 96> after_reset_whole{};
    std::array<float, 96> after_reset_partitioned{};
    after_reset_whole[0] = 0.75F;
    after_reset_partitioned[0] = 0.75F;
    whole.process(after_reset_whole, 1U);
    partitioned.process(after_reset_partitioned, 1U);
    require(after_reset_whole == after_reset_partitioned,
            "reset must return ring-mod oscillator phases to a repeatable state");
}

void test_per_voice_chorus_lfos_are_independent_and_bounded() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_parallel;
    parameters.time_ms = {10.0F, 50.0F, 100.0F, 150.0F};
    parameters.level.fill(1.0F);
    parameters.pan.fill(0.5F);
    parameters.feedback.fill(0.0F);
    parameters.cross_feedback.fill(0.0F);

    for (const auto& lfo : parameters.chorus_lfo) {
        require(lfo.depth_ms == 0.0F,
                "per-voice Chorus LFO depth must default to zero");
    }

    const auto render = [](const tabletfx::MultiDelayParameters& configured) {
        tabletfx::MultiDelay delay(8000.0F, 200.0F, configured);
        std::array<float, 2048> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };

    const auto dry = render(parameters);
    auto rate_only = parameters;
    for (std::size_t voice = 0;
         voice < tabletfx::multi_delay_line_count; ++voice) {
        rate_only.chorus_lfo[voice].rate_hz =
            1.0F + 0.5F * static_cast<float>(voice);
    }
    require(render(rate_only) == dry,
            "zero-depth chorus LFOs must preserve the legacy samples exactly");
    auto master_depth_off = parameters;
    master_depth_off.master_chorus_depth_scale = 0.0F;
    master_depth_off.chorus_lfo[0].depth_ms = 4.0F;
    require(render(master_depth_off) == dry,
            "Master Chorus Depth at zero must disable every voice LFO");
    for (std::size_t voice = 0;
         voice < tabletfx::multi_delay_line_count; ++voice) {
        auto active = parameters;
        active.chorus_lfo[voice].rate_hz = 0.7F +
            0.2F * static_cast<float>(voice);
        active.chorus_lfo[voice].depth_ms = 4.0F;
        const auto wet = render(active);
        require(wet != dry,
                "each configured Multi-Delay chorus voice must modulate its delay read");

        const std::size_t next_voice =
            (voice + 1U) % tabletfx::multi_delay_line_count;
        const std::size_t unaffected_frame = static_cast<std::size_t>(
            parameters.time_ms[next_voice] * 8.0F);
        require(wet[unaffected_frame] == dry[unaffected_frame],
                "one chorus LFO must not modulate another delay voice");
    }

    auto bounded = parameters;
    bounded.chorus_lfo[0].rate_hz = -1.0F;
    bounded.chorus_lfo[1].rate_hz = 100.0F;
    bounded.chorus_lfo[2].depth_ms = -1.0F;
    bounded.chorus_lfo[3].depth_ms = 100.0F;
    bounded.master_chorus_rate_scale = 100.0F;
    bounded.master_chorus_depth_scale = -1.0F;
    tabletfx::MultiDelay limited(8000.0F, 200.0F, bounded);
    const auto actual = limited.parameters();
    require(actual.chorus_lfo[0].rate_hz == 0.05F &&
                actual.chorus_lfo[1].rate_hz == 10.0F &&
                actual.chorus_lfo[2].depth_ms == 0.0F &&
                actual.chorus_lfo[3].depth_ms == 5.0F &&
                actual.master_chorus_rate_scale == 4.0F &&
                actual.master_chorus_depth_scale == 0.0F,
            "project-authored chorus rate/depth bounds must be enforced");

    auto master_scaled = parameters;
    master_scaled.chorus_lfo[0].rate_hz = 0.8F;
    master_scaled.chorus_lfo[0].depth_ms = 2.0F;
    const auto master_unity = render(master_scaled);
    master_scaled.master_chorus_rate_scale = 2.0F;
    const auto master_rate_scaled = render(master_scaled);
    master_scaled.master_chorus_rate_scale = 1.0F;
    master_scaled.master_chorus_depth_scale = 2.0F;
    const auto master_depth_scaled = render(master_scaled);
    require(master_rate_scaled != master_unity &&
                master_depth_scaled != master_unity,
            "Master Chorus Rate and Depth must scale the four voice LFO settings");

    auto tape_off = parameters;
    tape_off.topology = tabletfx::MultiDelayTopology::quad_tape;
    auto tape_on = tape_off;
    tape_on.chorus_lfo[0].depth_ms = 4.0F;
    require(render(tape_off) == render(tape_on),
            "Multi-Delay chorus controls must remain inactive on Quad Tape");

    auto continuity = parameters;
    for (std::size_t voice = 0;
         voice < tabletfx::multi_delay_line_count; ++voice) {
        continuity.chorus_lfo[voice].rate_hz =
            0.6F + 0.15F * static_cast<float>(voice);
        continuity.chorus_lfo[voice].depth_ms = 2.0F;
    }
    tabletfx::MultiDelay whole(8000.0F, 200.0F, continuity);
    tabletfx::MultiDelay partitioned(8000.0F, 200.0F, continuity);
    std::array<float, 1024> source{};
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        source[frame] = 0.3F * std::sin(0.031F * static_cast<float>(frame));
    }
    const auto render_partitioned = [&](auto& delay,
                                        std::array<float, 1024>& audio) {
        for (std::size_t offset = 0; offset < audio.size(); offset += 64U) {
            delay.process(std::span<float>(audio.data() + offset, 64U), 1U);
        }
    };
    auto whole_audio = source;
    auto partitioned_audio = source;
    whole.process(whole_audio, 1U);
    render_partitioned(partitioned, partitioned_audio);
    require(whole_audio == partitioned_audio,
            "independent chorus LFOs must be sample-continuous across callback partitions");

    tabletfx::MultiDelay uninterrupted(8000.0F, 200.0F, continuity);
    tabletfx::MultiDelay reconfigured(8000.0F, 200.0F, continuity);
    std::array<float, 256> prefix{};
    for (std::size_t frame = 0; frame < prefix.size(); ++frame) {
        prefix[frame] = 0.2F * std::sin(0.047F * static_cast<float>(frame));
    }
    auto uninterrupted_prefix = prefix;
    auto reconfigured_prefix = prefix;
    uninterrupted.process(uninterrupted_prefix, 1U);
    reconfigured.process(reconfigured_prefix, 1U);
    reconfigured.configure(continuity);
    std::array<float, 128> after_update{};
    for (std::size_t frame = 0; frame < after_update.size(); ++frame) {
        after_update[frame] = 0.2F * std::sin(
            0.047F * static_cast<float>(frame + prefix.size()));
    }
    auto uninterrupted_after_update = after_update;
    auto reconfigured_after_update = after_update;
    uninterrupted.process(uninterrupted_after_update, 1U);
    reconfigured.process(reconfigured_after_update, 1U);
    require(uninterrupted_after_update == reconfigured_after_update,
            "ordinary parameter reconfiguration must preserve chorus LFO phase");

    whole.reset();
    partitioned.reset();
    whole_audio = source;
    partitioned_audio = source;
    whole.process(whole_audio, 1U);
    render_partitioned(partitioned, partitioned_audio);
    require(whole_audio == partitioned_audio,
            "reset must restore deterministic per-voice chorus LFO phases");
}

void test_quad_diffusor_supports_four_full_two_second_stages() {
    auto parameters = impulse_parameters();
    parameters.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    parameters.time_ms.fill(2000.0F);
    parameters.master_time = 1.0F;
    parameters.master_feedback = 0.5F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mix = 1.0F;

    tabletfx::MultiDelay diffusor(48000.0F, 2000.0F, parameters);
    constexpr std::size_t expected_48k_ring_bytes =
        tabletfx::multi_delay_line_count * (96000U + 1U) * sizeof(float);
    require(diffusor.maximum_delay_ms() >= 1999.9F &&
                diffusor.delay_samples(0U) == 96000U &&
                diffusor.delay_samples(1U) == 96000U &&
                diffusor.delay_samples(2U) == 96000U &&
                diffusor.delay_samples(3U) == 96000U &&
                diffusor.memory_bytes() >= sizeof(diffusor) +
                    expected_48k_ring_bytes &&
                diffusor.memory_bytes() <= sizeof(diffusor) +
                    expected_48k_ring_bytes +
                    tabletfx::multi_delay_comb_storage_limit_bytes,
            "Quad Diffusor must retain four independent 2,000 ms stages within the measured 48 kHz memory bound");

    constexpr std::size_t frames = 8U * 48000U + 1U;
    std::vector<float> audio(frames * 2U, 0.0F);
    audio[0] = 0.5F;
    audio[1] = 0.5F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    diffusor.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "full-length Diffusor processing must not allocate");
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return std::isfinite(sample);
            }) && std::any_of(audio.end() - 2U, audio.end(), [](float sample) {
                return std::abs(sample) > 1.0e-6F;
            }),
            "the four serial two-second Diffusor stages must return finite audio through the eight-second path");
}

void test_memory_cap_reset_and_process_no_allocations() {
    auto full_rate_parameters = impulse_parameters();
    full_rate_parameters.time_ms.fill(2000.0F);
    tabletfx::MultiDelay capped(384000.0F, 2000.0F, full_rate_parameters);
    require(capped.maximum_delay_ms() >= 1999.9F &&
                capped.delay_samples(0U) == 768000U &&
                capped.delay_samples(1U) == 768000U &&
                capped.delay_samples(2U) == 768000U &&
                capped.delay_samples(3U) == 768000U &&
                capped.memory_bytes() <= sizeof(capped) +
                    tabletfx::multi_delay_storage_limit_bytes +
                    tabletfx::multi_delay_comb_storage_limit_bytes,
            "the fixed delay and Comb history caps must bound high-rate memory while retaining 2 s");

    auto parameters = impulse_parameters();
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    parameters.cross_feedback[0] = 0.2F;
    parameters.time_lfo[0].waveform =
        tabletfx::MultiDelayLfoWaveform::random;
    parameters.time_lfo[0].depth_ms = 4.0F;
    parameters.chorus_lfo[0].depth_ms = 2.0F;
    parameters.ring_mod_mix[0] = 0.35F;
    parameters.master_ring_mod_mix = 1.0F;
    parameters.master_filter_q_scale = 0.75F;
    parameters.low_cut_hz = 120.0F;
    parameters.high_cut_hz = 12000.0F;
    parameters.low_cut_slope_db_per_octave = 36U;
    parameters.high_cut_slope_db_per_octave = 36U;
    parameters.bandpass_lfo.depth_octaves = 0.75F;
    parameters.master_comb_depth = 1.0F;
    parameters.ducker_threshold_db = -45.0F;
    parameters.ducker_attenuation_db = 12.0F;
    parameters.ducker_release_ms = 350.0F;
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
            "Multi-Delay process() with wet Ducker must not allocate");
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

void test_echo_drive_is_default_off_wet_only_and_feedback_preserving() {
    const tabletfx::MultiDelayParameters defaults{};
    require(!defaults.echo_drive_enabled && defaults.echo_drive_db == 6.0F,
            "Echo Drive must default off with its neutral stored amount");

    auto parameters = impulse_parameters();
    parameters.time_ms.fill(1.0F);
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.feedback = {0.65F, 0.0F, 0.0F, 0.0F};
    parameters.master_feedback = 1.0F;
    parameters.mix = 1.0F;
    parameters.echo_drive_db = 24.0F;
    parameters.echo_drive_enabled = false;

    tabletfx::MultiDelay default_off(8000.0F, 100.0F, parameters);
    tabletfx::MultiDelay explicit_off(8000.0F, 100.0F, parameters);
    std::array<float, 256U> input{};
    input[0] = 0.8F;
    auto default_audio = input;
    auto explicit_audio = input;
    default_off.process(default_audio, 1U);
    explicit_off.process(explicit_audio, 1U);
    require(default_audio == explicit_audio &&
                !default_off.parameters().echo_drive_enabled,
            "Multi-Delay Echo Drive must default off and preserve the legacy output exactly");

    auto latency_parameters = parameters;
    latency_parameters.feedback.fill(0.0F);
    latency_parameters.echo_drive_enabled = false;
    tabletfx::MultiDelay undriven(8000.0F, 100.0F, latency_parameters);
    latency_parameters.echo_drive_enabled = true;
    tabletfx::MultiDelay driven_from_start(8000.0F, 100.0F,
                                          latency_parameters);
    std::array<float, 16U> undriven_audio{};
    std::array<float, 16U> driven_from_start_audio{};
    undriven_audio[0] = 0.8F;
    driven_from_start_audio[0] = 0.8F;
    undriven.process(undriven_audio, 1U);
    driven_from_start.process(driven_from_start_audio, 1U);
    const auto first_audible_frame = [](const auto& audio) {
        for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
            if (std::abs(audio[frame]) > 1.0e-6F) return frame;
        }
        return audio.size();
    };
    require(first_audible_frame(undriven_audio) == 8U &&
                first_audible_frame(driven_from_start_audio) == 8U,
            "Echo Drive must not add fixed latency to the first wet echo");

    auto driven_parameters = parameters;
    driven_parameters.time_ms.fill(8.0F);
    driven_parameters.feedback[0] = 0.45F;
    driven_parameters.echo_drive_enabled = true;
    auto disabled_tail_parameters = driven_parameters;
    disabled_tail_parameters.echo_drive_enabled = false;
    tabletfx::MultiDelay driven(8000.0F, 100.0F,
                                disabled_tail_parameters);
    std::array<float, 64U> driven_prefix{};
    std::array<float, 64U> reference_prefix{};
    driven_prefix[0] = 0.8F;
    reference_prefix[0] = 0.8F;
    tabletfx::MultiDelay reference(8000.0F, 100.0F,
                                   disabled_tail_parameters);
    driven.process(driven_prefix, 1U);
    reference.process(reference_prefix, 1U);
    require(driven_prefix == reference_prefix,
            "disabled Echo Drive must leave delay history identical before activation");

    driven.configure(driven_parameters);
    std::array<float, 256U> silence{};
    auto reference_tail = silence;
    auto driven_tail = silence;
    reference.process(reference_tail, 1U);
    driven.process(driven_tail, 1U);
    bool audible_difference = false;
    for (std::size_t index = 0U; index < driven_tail.size(); ++index) {
        audible_difference = audible_difference ||
                             std::abs(driven_tail[index] - reference_tail[index]) >
                                 1.0e-4F;
    }
    require(audible_difference,
            "Echo Drive must color audible repeats during its smooth activation");

    driven_parameters.echo_drive_enabled = false;
    driven.configure(driven_parameters);
    std::array<float, 256U> fade_off_reference{};
    std::array<float, 256U> fade_off_driven{};
    reference.process(fade_off_reference, 1U);
    driven.process(fade_off_driven, 1U);
    std::array<float, 64U> settled_reference{};
    std::array<float, 64U> settled_driven{};
    reference.process(settled_reference, 1U);
    driven.process(settled_driven, 1U);
    require(settled_driven == settled_reference,
            "Echo Drive must not alter stored feedback history after its wet-only fade-out");

    auto dry_parameters = parameters;
    dry_parameters.echo_drive_enabled = true;
    dry_parameters.mix = 0.25F;
    tabletfx::MultiDelay dry_only(8000.0F, 100.0F, dry_parameters);
    std::array<float, 8U> dry_probe{};
    dry_probe[0] = 0.8F;
    dry_only.process(dry_probe, 1U);
    require(std::abs(dry_probe[0] - 0.6F) < 1.0e-6F,
            "Echo Drive must preserve the immediate dry contribution exactly");

    driven_parameters.echo_drive_enabled = true;
    driven_parameters.echo_drive_db = 100.0F;
    driven.configure(driven_parameters);
    require(driven.parameters().echo_drive_db == 24.0F,
            "Echo Drive must clamp its project-authored maximum to 24 dB");
    driven_parameters.echo_drive_db = -100.0F;
    driven.configure(driven_parameters);
    require(driven.parameters().echo_drive_db == 0.0F,
            "Echo Drive must clamp its project-authored minimum to 0 dB");

    driven_parameters.echo_drive_db = 18.0F;
    driven_parameters.echo_drive_enabled = true;
    driven.configure(driven_parameters);
    std::array<float, 128U> allocation_probe{};
    allocation_probe[0] = 0.3F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    driven.process(allocation_probe, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U &&
                std::all_of(allocation_probe.begin(), allocation_probe.end(),
                            [](float sample) { return std::isfinite(sample); }),
            "active Echo Drive must remain finite and allocation-free");
}

void test_kill_dry_is_default_off_and_fades_without_a_click() {
    require(!tabletfx::MultiDelayParameters{}.kill_dry,
            "Kill Dry must default off");

    auto parameters = impulse_parameters();
    parameters.time_ms.fill(1.0F);
    parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    parameters.mix = 0.5F;
    std::array<float, 32U> input{};
    input.fill(0.25F);

    tabletfx::MultiDelay default_off(8000.0F, 100.0F, parameters);
    tabletfx::MultiDelay explicit_off(8000.0F, 100.0F, parameters);
    auto default_output = input;
    auto explicit_output = input;
    default_off.process(default_output, 1U);
    explicit_off.process(explicit_output, 1U);
    require(default_output == explicit_output,
            "default-off Kill Dry must preserve the existing output exactly");

    parameters.kill_dry = true;
    tabletfx::MultiDelay wet_only(8000.0F, 100.0F, parameters);
    auto wet_only_output = input;
    wet_only.process(wet_only_output, 1U);
    require(wet_only_output[0] == 0.0F &&
                std::abs(wet_only_output[8] -
                         (default_output[8] - default_output[0])) < 1.0e-6F,
            "Kill Dry must remove the direct path while keeping the delayed wet return (first=" +
                std::to_string(wet_only_output[0]) + ", delayed=" +
                std::to_string(wet_only_output[8]) + ")");

    parameters.kill_dry = false;
    tabletfx::MultiDelay live(8000.0F, 100.0F, parameters);
    std::array<float, 512U> warmup{};
    warmup.fill(0.25F);
    live.process(warmup, 1U);
    const std::size_t memory_before = live.memory_bytes();
    parameters.kill_dry = true;
    tabletfx::MultiDelay wet_reference(8000.0F, 100.0F, parameters);
    std::array<float, 512U> wet_warmup{};
    wet_warmup.fill(0.25F);
    wet_reference.process(wet_warmup, 1U);
    const float expected_wet_only = wet_warmup.back();
    const float expected_mixed = warmup.back();

    parameters.kill_dry = true;
    live.configure(parameters);
    std::array<float, 256U> enable_fade{};
    enable_fade.fill(0.25F);
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    live.process(enable_fade, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    float largest_step = 0.0F;
    float previous = expected_mixed;
    for (float sample : enable_fade) {
        require(sample > expected_wet_only * 0.95F && std::isfinite(sample),
                "Kill Dry activation must retain the established wet signal");
        largest_step = std::max(largest_step, std::abs(sample - previous));
        previous = sample;
    }
    require(std::abs(enable_fade.back() - expected_wet_only) < 1.0e-5F &&
                largest_step <= 0.001F,
            "Kill Dry activation must reach wet-only output without a click");
    require(allocation_count.load(std::memory_order_relaxed) == 0U &&
                live.memory_bytes() == memory_before,
            "Kill Dry activation must not allocate or grow effect state");

    parameters.kill_dry = false;
    live.configure(parameters);
    std::array<float, 256U> disable_fade{};
    disable_fade.fill(0.25F);
    live.process(disable_fade, 1U);
    largest_step = 0.0F;
    previous = expected_wet_only;
    for (float sample : disable_fade) {
        require(sample > expected_wet_only * 0.95F && std::isfinite(sample),
                "Kill Dry bypass must retain a continuous signal");
        largest_step = std::max(largest_step, std::abs(sample - previous));
        previous = sample;
    }
    require(std::abs(disable_fade.back() - expected_mixed) < 1.0e-5F &&
                largest_step <= 0.001F,
            "Kill Dry bypass must return to the dry/wet mix without a click");
}

} // namespace

int main() {
    try {
        test_four_independent_times_and_pans();
        test_cyclic_cross_feedback_routes_between_lines();
        test_quad_tap_keeps_four_feedback_lines_independent();
        test_quad_tap_band_places_filters_outside_feedback_loop();
        test_per_tap_bandpass_filters_only_feedback_returns();
        test_multitap_cut_slopes_and_project_bounds();
        test_multi_delay_comb_filter_modes_and_project_bounds();
        test_multi_delay_wet_ducker_and_project_bounds();
        test_multi_delay_input_select_routes_wet_source_and_detectors();
        test_filter_lfo_modulates_feedback_repeats_not_first_echo();
        test_quad_tape_motor_speed_scales_times_and_bends_echo_pitch();
        test_self_feedback_and_negative_phase();
        test_tempo_sync_and_project_bounds();
        test_global_mix_defaults_disabled_identity_and_base_mix_storage();
        test_disabled_global_mix_offset_is_identity_after_same_instance_reset();
        test_global_mix_offsets_adjust_final_wet_dry_mix();
        test_global_mix_clamps_offset_and_effective_mix_endpoints();
        test_global_mix_nonfinite_offsets_fall_back_to_zero();
        test_quad_series_compounds_delays_and_routes_selected_feedback();
        test_quad_diffusor_input_envelope_swell_is_wet_only();
        test_quad_diffusor_allpass_chain_and_project_master_controls();
        test_quad_diffusor_stereo_filters_and_spread();
        test_quad_diffusor_uses_existing_project_time_lfo();
        test_quad_diffusor_output_filter_lfo_is_independent();
        test_time_lfo_zero_depth_bounds_and_all_waveforms();
        test_time_lfo_phase_tempo_sync_fast_sync_and_random_reset();
        test_ring_mod_defaults_and_disabled_path_preserve_legacy_output();
        test_per_tap_ring_modulation_and_topology_scope();
        test_master_ring_mod_frequency_and_mix_scale_per_tap_controls();
        test_ring_mod_project_bounds_and_reset_continuity();
        test_per_voice_chorus_lfos_are_independent_and_bounded();
        test_quad_diffusor_supports_four_full_two_second_stages();
        test_memory_cap_reset_and_process_no_allocations();
        test_echo_drive_is_default_off_wet_only_and_feedback_preserving();
        test_kill_dry_is_default_off_and_fades_without_a_click();
        std::cout << "Multi-Delay tests passed\n";
    } catch (const std::exception& exception) {
        std::cerr << "Multi-Delay tests failed: " << exception.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
