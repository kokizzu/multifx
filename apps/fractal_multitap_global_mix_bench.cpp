#include "tabletfx/effects/multi_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackDeadlineNs =
    1'000'000'000.0 * static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate);

double percentile(std::vector<double> values, double fraction) {
    std::sort(values.begin(), values.end());
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size() - 1U)));
    return values[std::min(index, values.size() - 1U)];
}

double percent_of_deadline(double nanoseconds) {
    return 100.0 * nanoseconds / kCallbackDeadlineNs;
}

void run_profile(std::string_view label,
                 tabletfx::MultiDelayParameters parameters,
                 std::uint16_t channels) {
    tabletfx::MultiDelay delay(kSampleRate, 2000.0F, parameters);
    std::array<float, kFramesPerCallback * 2U> block{};
    for (std::size_t frame = 0; frame < kFramesPerCallback; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        block[frame * 2U] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * 110.0F * time);
        block[frame * 2U + 1U] = 0.16F * std::sin(
            2.0F * 3.14159265358979323846F * 165.0F * time);
    }

    const std::size_t sample_count = kFramesPerCallback * channels;
    for (std::size_t callback = 0; callback < kWarmupCallbacks; ++callback) {
        delay.process(std::span<float>(block.data(), sample_count), channels);
    }

    std::vector<double> timings;
    timings.reserve(kMeasuredCallbacks);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0; callback < kMeasuredCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        delay.process(std::span<float>(block.data(), sample_count), channels);
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ns =
            std::chrono::duration<double, std::nano>(end - start).count();
        timings.push_back(elapsed_ns);
        if (elapsed_ns > kCallbackDeadlineNs) ++deadline_misses;
    }

    std::cout << label << " channels=" << channels
              << " memory_bytes=" << delay.memory_bytes()
              << " global_mix_enabled=" << parameters.global_mix_enabled
              << " offset_pp=" << parameters.global_mix_offset * 100.0F
              << " low_cut_hz=" << parameters.low_cut_hz
              << " high_cut_hz=" << parameters.high_cut_hz
              << " low_cut_slope_db_per_octave="
              << parameters.low_cut_slope_db_per_octave
              << " high_cut_slope_db_per_octave="
              << parameters.high_cut_slope_db_per_octave
              << " input_select="
              << static_cast<std::uint32_t>(parameters.input_select)
              << " ring_mod_master_mix=" << parameters.master_ring_mod_mix
              << " ring_mod_master_frequency_scale="
              << parameters.master_ring_mod_frequency_scale
              << " master_chorus_rate_scale="
              << parameters.master_chorus_rate_scale
              << " master_chorus_depth_scale="
              << parameters.master_chorus_depth_scale
              << " master_filter_frequency_scale="
              << parameters.master_filter_frequency_scale
              << " master_filter_q_scale="
              << parameters.master_filter_q_scale
              << " filter_lfo_rate_hz="
              << parameters.bandpass_lfo.rate_hz
              << " filter_lfo_depth_octaves="
              << parameters.bandpass_lfo.depth_octaves
              << " ducker_threshold_db=" << parameters.ducker_threshold_db
              << " ducker_attenuation_db="
              << parameters.ducker_attenuation_db
              << " ducker_release_ms=" << parameters.ducker_release_ms
              << " diffusor_master_filter_frequency_scale="
              << parameters.diffusor_master_filter_frequency_scale
              << " diffusor_master_filter_q_scale="
              << parameters.diffusor_master_filter_q_scale
              << " diffusor_stereo_spread="
              << parameters.diffusor_stereo_spread
              << " diffusor_filter_lfo_rate_hz="
              << parameters.diffusor_filter_lfo.rate_hz
              << " diffusor_filter_lfo_depth_octaves="
              << parameters.diffusor_filter_lfo.depth_octaves
              << " diffusor_swell_enabled="
              << parameters.diffusor_swell_enabled
              << " diffusor_swell_threshold_db="
              << parameters.diffusor_swell_threshold_db
              << " diffusor_swell_attack_ms="
              << parameters.diffusor_swell_attack_ms
              << " diffusor_swell_release_ms="
              << parameters.diffusor_swell_release_ms
              << " diffusor_filters_hz_q=[";
    for (std::size_t side = 0; side < 2U; ++side) {
        if (side != 0U) std::cout << ',';
        std::cout << parameters.diffusor_filter_frequency_hz[side] << '/'
                  << parameters.diffusor_filter_q[side];
    }
    std::cout << ']';
    std::cout << " chorus_lfo_rate_depth=[";
    for (std::size_t line = 0; line < tabletfx::multi_delay_line_count; ++line) {
        if (line != 0U) std::cout << ',';
        const auto& chorus = parameters.chorus_lfo[line];
        std::cout << chorus.rate_hz << '/' << chorus.depth_ms;
    }
    std::cout << "] delay_max_ms=" << delay.maximum_delay_ms()
              << " stage_delay_samples=[";
    for (std::size_t line = 0; line < tabletfx::multi_delay_line_count; ++line) {
        if (line != 0U) std::cout << ',';
        std::cout << delay.delay_samples(line);
    }
    std::cout << "] p50="
              << percent_of_deadline(percentile(timings, 0.50))
              << "% p95=" << percent_of_deadline(percentile(timings, 0.95))
              << "% p99=" << percent_of_deadline(percentile(timings, 0.99))
              << "% p99.9=" << percent_of_deadline(percentile(timings, 0.999))
              << "% max=" << percent_of_deadline(*std::max_element(
                     timings.begin(), timings.end()))
              << "% deadline_misses=" << deadline_misses << "/"
              << kMeasuredCallbacks << '\n';
}

} // namespace

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Multi-Delay cut slopes, Global Mix, per-tap Ring Mod, "
              << "Chorus, Comb, wet Ducker, and Diffusor input-envelope "
              << "swell and Fractal-style input-select benchmark; 48 kHz, "
              << "128-frame callbacks (2.6667 ms deadline), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. Percentages are isolated processor-call "
              << "cost, not total-chain or device latency.\n";

    run_profile("default-stereo", {}, 2U);

    tabletfx::MultiDelayParameters input_select{};
    input_select.topology = tabletfx::MultiDelayTopology::quad_tap;
    input_select.time_ms = {45.0F, 90.0F, 135.0F, 180.0F};
    input_select.mix = 1.0F;
    input_select.input_select = tabletfx::MultiDelayInputSelect::sum;
    run_profile("quad-tap-input-select-sum", input_select, 2U);
    input_select.input_select = tabletfx::MultiDelayInputSelect::left;
    run_profile("quad-tap-input-select-left", input_select, 2U);
    input_select.input_select = tabletfx::MultiDelayInputSelect::right;
    run_profile("quad-tap-input-select-right", input_select, 2U);

    tabletfx::MultiDelayParameters offset{};
    offset.global_mix_offset = 0.2F;
    run_profile("global-mix-stored-disabled", offset, 2U);
    offset.global_mix_enabled = true;
    run_profile("global-mix-enabled-plus-20pp", offset, 2U);

    tabletfx::MultiDelayParameters ring_mod{};
    ring_mod.ring_mod_frequency_hz = {713.0F, 887.0F, 1109.0F, 1427.0F};
    ring_mod.ring_mod_mix.fill(1.0F);
    ring_mod.master_ring_mod_frequency_scale = 1.25F;
    ring_mod.master_ring_mod_mix = 1.0F;
    run_profile("quad-parallel-ring-mod-all-lines", ring_mod, 2U);
    ring_mod.topology = tabletfx::MultiDelayTopology::quad_series;
    run_profile("quad-series-ring-mod-all-lines", ring_mod, 2U);

    tabletfx::MultiDelayParameters chorus{};
    chorus.time_ms.fill(10.0F);
    chorus.chorus_lfo = {{{0.7F, 4.0F}, {0.9F, 4.0F},
                          {1.1F, 4.0F}, {1.3F, 4.0F}}};
    chorus.master_chorus_rate_scale = 1.5F;
    chorus.master_chorus_depth_scale = 1.25F;
    auto chorus_zero_depth = chorus;
    for (auto& lfo : chorus_zero_depth.chorus_lfo) {
        lfo.depth_ms = 0.0F;
    }
    run_profile("quad-parallel-chorus-zero-depth-baseline", chorus_zero_depth, 2U);
    run_profile("quad-parallel-chorus-all-four-voices", chorus, 2U);

    tabletfx::MultiDelayParameters bandpass{};
    bandpass.time_ms.fill(12.0F);
    bandpass.feedback.fill(0.35F);
    bandpass.bandpass_frequency_hz = {330.0F, 587.0F, 880.0F, 1320.0F};
    bandpass.bandpass_q = {2.0F, 2.5F, 3.0F, 3.5F};
    run_profile("quad-parallel-feedback-bandpass-disabled", bandpass, 2U);
    bandpass.master_filter_q_scale = 1.0F;
    run_profile("quad-parallel-feedback-bandpass-all-four", bandpass, 2U);
    bandpass.bandpass_lfo.rate_hz = 10.0F;
    bandpass.bandpass_lfo.depth_octaves = 1.0F;
    run_profile("quad-parallel-feedback-bandpass-filter-lfo-all-four",
                bandpass, 2U);

    tabletfx::MultiDelayParameters comb{};
    comb.time_ms.fill(12.0F);
    comb.feedback.fill(0.35F);
    comb.cross_feedback.fill(0.1F);
    comb.comb_time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    comb.comb_feedback = {0.8F, -0.7F, 0.6F, -0.5F};
    comb.master_comb_time_scale = 1.25F;
    run_profile("quad-parallel-comb-zero-depth-baseline", comb, 2U);
    comb.master_comb_depth = 1.0F;
    run_profile("quad-parallel-feedback-comb-all-four", comb, 2U);
    comb.comb_type = tabletfx::MultiDelayCombType::feedforward;
    run_profile("quad-parallel-feedforward-comb-all-four", comb, 2U);
    comb.topology = tabletfx::MultiDelayTopology::quad_series;
    comb.comb_type = tabletfx::MultiDelayCombType::feedback;
    comb.master_comb_depth = 0.0F;
    run_profile("quad-series-comb-zero-depth-baseline", comb, 2U);
    comb.master_comb_depth = 1.0F;
    run_profile("quad-series-feedback-comb-all-four", comb, 2U);
    comb.comb_type = tabletfx::MultiDelayCombType::feedforward;
    run_profile("quad-series-feedforward-comb-all-four", comb, 2U);

    tabletfx::MultiDelayParameters ducker{};
    ducker.time_ms.fill(12.0F);
    ducker.feedback.fill(0.35F);
    ducker.ducker_threshold_db = -30.0F;
    ducker.ducker_release_ms = 250.0F;
    run_profile("quad-parallel-wet-ducker-off", ducker, 2U);
    ducker.ducker_attenuation_db = 12.0F;
    run_profile("quad-parallel-wet-ducker-12db", ducker, 2U);
    ducker.topology = tabletfx::MultiDelayTopology::quad_series;
    ducker.ducker_attenuation_db = 0.0F;
    run_profile("quad-series-wet-ducker-off", ducker, 2U);
    ducker.ducker_attenuation_db = 12.0F;
    run_profile("quad-series-wet-ducker-12db", ducker, 2U);
    ducker.topology = tabletfx::MultiDelayTopology::quad_tap;
    ducker.ducker_attenuation_db = 0.0F;
    run_profile("quad-tap-wet-ducker-off", ducker, 2U);
    ducker.ducker_attenuation_db = 12.0F;
    run_profile("quad-tap-wet-ducker-12db", ducker, 2U);

    tabletfx::MultiDelayParameters diffusor{};
    diffusor.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    diffusor.time_ms = {45.0F, 90.0F, 135.0F, 180.0F};
    diffusor.master_feedback = 0.5F;
    run_profile("quad-diffusor-stereo-filter-off", diffusor, 2U);
    auto full_diffusor = diffusor;
    full_diffusor.time_ms.fill(2000.0F);
    run_profile("quad-diffusor-four-two-second-stages", full_diffusor, 2U);
    diffusor.diffusor_filter_frequency_hz = {350.0F, 2800.0F};
    diffusor.diffusor_filter_q = {1.5F, 2.5F};
    run_profile("quad-diffusor-stereo-filters-mono-spread", diffusor, 2U);
    diffusor.diffusor_stereo_spread = 1.0F;
    run_profile("quad-diffusor-stereo-filters-full-spread", diffusor, 2U);
    run_profile("quad-diffusor-stereo-filter-lfo-zero-depth", diffusor, 2U);
    diffusor.diffusor_filter_lfo.rate_hz = 10.0F;
    diffusor.diffusor_filter_lfo.depth_octaves = 1.0F;
    run_profile("quad-diffusor-stereo-filter-lfo-full-depth", diffusor, 2U);

    tabletfx::MultiDelayParameters diffusor_swell{};
    diffusor_swell.topology = tabletfx::MultiDelayTopology::quad_diffusor;
    diffusor_swell.time_ms = {45.0F, 90.0F, 135.0F, 180.0F};
    diffusor_swell.master_feedback = 0.5F;
    run_profile("quad-diffusor-input-swell-off", diffusor_swell, 2U);
    diffusor_swell.diffusor_swell_enabled = true;
    run_profile("quad-diffusor-input-swell-on", diffusor_swell, 2U);

    tabletfx::MultiDelayParameters cut_slopes{};
    cut_slopes.topology = tabletfx::MultiDelayTopology::quad_parallel;
    cut_slopes.time_ms.fill(45.0F);
    cut_slopes.feedback.fill(0.25F);
    cut_slopes.low_cut_hz = 180.0F;
    cut_slopes.high_cut_hz = 6000.0F;
    run_profile("quad-parallel-cut-slopes-6db-baseline", cut_slopes, 2U);
    cut_slopes.low_cut_slope_db_per_octave = 36U;
    cut_slopes.high_cut_slope_db_per_octave = 36U;
    run_profile("quad-parallel-cut-slopes-36db", cut_slopes, 2U);
    cut_slopes.topology = tabletfx::MultiDelayTopology::quad_series;
    cut_slopes.low_cut_slope_db_per_octave = 6U;
    cut_slopes.high_cut_slope_db_per_octave = 6U;
    run_profile("quad-series-cut-slopes-6db-baseline", cut_slopes, 2U);
    cut_slopes.low_cut_slope_db_per_octave = 36U;
    cut_slopes.high_cut_slope_db_per_octave = 36U;
    run_profile("quad-series-cut-slopes-36db", cut_slopes, 2U);

    run_profile("default-mono", {}, 1U);
    return 0;
}
