#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <span>
#include <string_view>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kCallbacks = 20000U;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr float kPi = 3.14159265358979323846F;

struct Measurement {
    std::size_t memory_bytes = 0U;
    std::vector<double> callback_percent;
    std::size_t deadline_misses = 0U;
};

struct PairedMeasurement {
    Measurement bypassed;
    Measurement filtered;
    std::vector<double> filtered_minus_bypassed_percent;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    const auto position = static_cast<std::size_t>(
        fraction * static_cast<double>(sorted.size() - 1U));
    return sorted[position];
}

tabletfx::FractalChromaticPitchParameters make_parameters(
    tabletfx::FractalChromaticPitchMode mode, float low_cut_hz,
    float high_cut_hz, bool formant_correction_enabled = false,
    float formant_shift_semitones = 0.0F, float mix = 1.0F,
    bool kill_dry = false, float input_gain_db = 0.0F,
    float voice_mix = 1.0F, float balance_percent = 0.0F,
    float block_level_db = 0.0F, bool global_mix_enabled = false,
    float global_mix_offset_percentage_points = 0.0F) {
    tabletfx::FractalChromaticPitchParameters parameters{};
    parameters.mode = mode;
    parameters.profile = tabletfx::PolyPitchShifterProfile::BalancedV1;
    parameters.stereo_input = true;
    parameters.mix = mix;
    parameters.balance_percent = balance_percent;
    parameters.block_level_db = block_level_db;
    parameters.global_mix_enabled = global_mix_enabled;
    parameters.global_mix_offset_percentage_points =
        global_mix_offset_percentage_points;
    parameters.kill_dry = kill_dry;
    parameters.input_gain_db = input_gain_db;
    parameters.lfo_rate_hz = 10.0F;
    parameters.lfo_depth_cents = 50.0F;
    parameters.low_cut_hz = low_cut_hz;
    parameters.high_cut_hz = high_cut_hz;
    parameters.formant_correction_enabled = formant_correction_enabled;
    parameters.formant_shift_semitones = formant_shift_semitones;
    const std::size_t voices = mode == tabletfx::FractalChromaticPitchMode::Dual
                                   ? 2U
                                   : 4U;
    for (std::size_t voice = 0U; voice < voices; ++voice) {
        parameters.voices[voice].enabled = true;
        parameters.voices[voice].shift_semitones =
            voice % 2U == 0U ? 7.0F : -12.0F;
        parameters.voices[voice].detune_cents =
            voice % 2U == 0U ? 5.0F : -5.0F;
        parameters.voices[voice].level_db = -6.0F;
        parameters.voices[voice].mix = voice_mix;
        parameters.voices[voice].pan_percent =
            static_cast<float>(voice) * 50.0F - 75.0F;
        if (mode == tabletfx::FractalChromaticPitchMode::QuadDelay) {
            parameters.voices[voice].delay_ms = 60.0F;
            parameters.voices[voice].feedback = 0.65F;
        }
    }
    if (mode == tabletfx::FractalChromaticPitchMode::Dual) {
        parameters.voices[0].feedback = 0.9F;
        parameters.voices[1].feedback = 0.9F;
    }
    return parameters;
}

PairedMeasurement measure_pair(tabletfx::FractalChromaticPitchMode mode,
                               float low_cut_hz, float high_cut_hz,
                               double budget_microseconds,
                               bool formant_correction_enabled = false,
                               float formant_shift_semitones = 0.0F,
                               float mix = 1.0F, bool kill_dry = false,
                               float input_gain_db = 0.0F,
                               float voice_mix = 1.0F,
                               float balance_percent = 0.0F,
                               float block_level_db = 0.0F,
                               bool global_mix_enabled = false,
                               float global_mix_offset_percentage_points = 0.0F) {
    tabletfx::FractalChromaticPitch bypassed_effect(
        kSampleRate, make_parameters(mode, 0.0F, 0.0F, false, 0.0F, mix));
    tabletfx::FractalChromaticPitch filtered_effect(
        kSampleRate, make_parameters(mode, low_cut_hz, high_cut_hz,
                                     formant_correction_enabled,
                                     formant_shift_semitones, mix, kill_dry,
                                     input_gain_db, voice_mix,
                                     balance_percent, block_level_db,
                                     global_mix_enabled,
                                     global_mix_offset_percentage_points));
    const std::size_t channels = 2U;
    const std::size_t sample_count = kFramesPerCallback * channels;
    std::vector<float> input(sample_count);
    std::vector<float> bypassed_audio(sample_count);
    std::vector<float> filtered_audio(sample_count);
    std::size_t input_frame = 0U;
    const auto prepare_input = [&] {
        for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
            const float left = std::sin(2.0F * kPi * 110.0F *
                                        static_cast<float>(input_frame) /
                                            kSampleRate);
            const float right = std::sin(2.0F * kPi * 164.81F *
                                         static_cast<float>(input_frame) /
                                             kSampleRate);
            input[frame * channels] = left;
            input[frame * channels + 1U] = right;
            ++input_frame;
        }
    };

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_input();
        std::copy(input.begin(), input.end(), bypassed_audio.begin());
        std::copy(input.begin(), input.end(), filtered_audio.begin());
        if (callback % 2U == 0U) {
            bypassed_effect.process(std::span<float>(bypassed_audio), 2U);
            filtered_effect.process(std::span<float>(filtered_audio), 2U);
        } else {
            filtered_effect.process(std::span<float>(filtered_audio), 2U);
            bypassed_effect.process(std::span<float>(bypassed_audio), 2U);
        }
    }

    PairedMeasurement result;
    result.bypassed.memory_bytes = bypassed_effect.memory_bytes();
    result.filtered.memory_bytes = filtered_effect.memory_bytes();
    result.bypassed.callback_percent.reserve(kCallbacks);
    result.filtered.callback_percent.reserve(kCallbacks);
    result.filtered_minus_bypassed_percent.reserve(kCallbacks);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        prepare_input();
        std::copy(input.begin(), input.end(), bypassed_audio.begin());
        std::copy(input.begin(), input.end(), filtered_audio.begin());
        double bypassed_microseconds = 0.0;
        double filtered_microseconds = 0.0;
        const auto run_bypassed = [&] {
            const auto cpu_begin = std::clock();
            const auto wall_begin = Clock::now();
            bypassed_effect.process(std::span<float>(bypassed_audio), 2U);
            const auto wall_end = Clock::now();
            const auto cpu_end = std::clock();
            bypassed_microseconds =
                static_cast<double>(cpu_end - cpu_begin) * 1.0e6 /
                static_cast<double>(CLOCKS_PER_SEC);
            const double elapsed_wall_microseconds =
                std::chrono::duration<double, std::micro>(
                    wall_end - wall_begin).count();
            if (elapsed_wall_microseconds > budget_microseconds) {
                ++result.bypassed.deadline_misses;
            }
        };
        const auto run_filtered = [&] {
            const auto cpu_begin = std::clock();
            const auto wall_begin = Clock::now();
            filtered_effect.process(std::span<float>(filtered_audio), 2U);
            const auto wall_end = Clock::now();
            const auto cpu_end = std::clock();
            filtered_microseconds =
                static_cast<double>(cpu_end - cpu_begin) * 1.0e6 /
                static_cast<double>(CLOCKS_PER_SEC);
            const double elapsed_wall_microseconds =
                std::chrono::duration<double, std::micro>(
                    wall_end - wall_begin).count();
            if (elapsed_wall_microseconds > budget_microseconds) {
                ++result.filtered.deadline_misses;
            }
        };
        if (callback % 2U == 0U) {
            run_bypassed();
            run_filtered();
        } else {
            run_filtered();
            run_bypassed();
        }
        const double bypassed_percent =
            bypassed_microseconds * 100.0 / budget_microseconds;
        const double filtered_percent =
            filtered_microseconds * 100.0 / budget_microseconds;
        result.bypassed.callback_percent.push_back(bypassed_percent);
        result.filtered.callback_percent.push_back(filtered_percent);
        result.filtered_minus_bypassed_percent.push_back(
            filtered_percent - bypassed_percent);
    }
    std::sort(result.bypassed.callback_percent.begin(),
              result.bypassed.callback_percent.end());
    std::sort(result.filtered.callback_percent.begin(),
              result.filtered.callback_percent.end());
    std::sort(result.filtered_minus_bypassed_percent.begin(),
              result.filtered_minus_bypassed_percent.end());

    return result;
}

void print_measurement(const char* mode_name, const char* profile_name,
                       float low_cut_hz, float high_cut_hz,
                       const Measurement& measurement,
                       bool formant_correction_enabled = false,
                       float formant_shift_semitones = 0.0F,
                       float input_gain_db = 0.0F,
                       float block_level_db = 0.0F) {
    std::cout << "mode=" << mode_name << " profile=" << profile_name
              << " low_cut_hz=" << low_cut_hz
              << " high_cut_hz=" << high_cut_hz
              << " formant_correction="
              << (formant_correction_enabled ? "on" : "off")
              << " formant_shift_semitones=" << formant_shift_semitones
              << " input_gain_db=" << input_gain_db
              << " block_level_db=" << block_level_db
              << " memory_bytes=" << measurement.memory_bytes
              << " cpu_p50_pct=" << percentile(measurement.callback_percent, 0.50)
              << " cpu_p95_pct=" << percentile(measurement.callback_percent, 0.95)
              << " cpu_p99_pct=" << percentile(measurement.callback_percent, 0.99)
              << " cpu_p99_9_pct=" << percentile(measurement.callback_percent, 0.999)
              << " cpu_max_pct=" << measurement.callback_percent.back()
              << " deadline_misses=" << measurement.deadline_misses << '/'
              << kCallbacks << '\n';
}

void print_delta(const char* mode_name, const char* profile_name,
                 const std::vector<double>& paired_delta) {
    std::cout << "mode=" << mode_name << " profile=" << profile_name
              << " paired_cpu_p50_pct_points=" << percentile(paired_delta, 0.50)
              << " paired_cpu_p95_pct_points=" << percentile(paired_delta, 0.95)
              << '\n';
}

void run_quality_profile_case(tabletfx::PolyPitchShifterProfile profile) {
    constexpr double kCallbackBudgetUs =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    constexpr std::size_t kChannels = 1U;
    const auto info = tabletfx::PolyPitchShifter::profile_info(profile);
    tabletfx::FractalChromaticPitchParameters parameters{};
    parameters.mode = tabletfx::FractalChromaticPitchMode::Quad;
    parameters.profile = profile;
    parameters.mix = 1.0F;
    for (auto& voice : parameters.voices) {
        voice.enabled = true;
        voice.shift_semitones = 7.0F;
        voice.level_db = -6.0F;
        voice.mix = 1.0F;
    }
    tabletfx::FractalChromaticPitch effect(kSampleRate, parameters, 4U, false);
    std::vector<float> block(kFramesPerCallback * kChannels, 0.0F);
    std::vector<double> cpu_percent;
    cpu_percent.reserve(kCallbacks);
    std::size_t deadline_misses = 0U;
    std::size_t frame_cursor = 0U;
    const auto prepare_block = [&] {
        for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
            block[frame] = std::sin(
                2.0F * kPi * 110.0F *
                static_cast<float>(frame_cursor + frame) / kSampleRate);
        }
        frame_cursor += kFramesPerCallback;
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_block();
        effect.process(block, kChannels);
    }
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        prepare_block();
        const auto cpu_begin = std::clock();
        const auto wall_begin = Clock::now();
        effect.process(block, kChannels);
        const auto wall_end = Clock::now();
        const auto cpu_end = std::clock();
        const double cpu_us = static_cast<double>(cpu_end - cpu_begin) *
                              1.0e6 / static_cast<double>(CLOCKS_PER_SEC);
        const double wall_us = std::chrono::duration<double, std::micro>(
                                   wall_end - wall_begin).count();
        cpu_percent.push_back(cpu_us * 100.0 / kCallbackBudgetUs);
        if (wall_us > kCallbackBudgetUs) ++deadline_misses;
    }
    std::sort(cpu_percent.begin(), cpu_percent.end());
    tabletfx::PolyPitchShifter memory_reference(kSampleRate, 1U, 60.0F,
                                                profile);
    std::cout << "profile=" << info.profile_id
              << " backend=" << info.backend_id
              << " version=" << info.backend_version
              << " voices=4 sample_rate_hz=" << kSampleRate
              << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << kCallbackBudgetUs << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kCallbacks
              << " analysis_window_samples=" << info.analysis_window_samples
              << " block_samples=" << info.processing_block_samples
              << " hop_samples=" << info.analysis_hop_samples
              << " reported_wet_latency_ms="
              << memory_reference.algorithmic_latency_ms()
              << " one_voice_memory_bytes=" << memory_reference.memory_bytes()
              << " four_voice_effect_memory_bytes=" << effect.memory_bytes()
              << " cpu_p50_pct=" << percentile(cpu_percent, 0.50)
              << " cpu_p95_pct=" << percentile(cpu_percent, 0.95)
              << " cpu_p99_pct=" << percentile(cpu_percent, 0.99)
              << " cpu_p99_9_pct=" << percentile(cpu_percent, 0.999)
              << " cpu_max_pct=" << cpu_percent.back()
              << " deadline_misses=" << deadline_misses << '/' << kCallbacks
              << '\n';
}

void run_case(tabletfx::FractalChromaticPitchMode mode) {
    constexpr float kRepresentativeLowCutHz = 200.0F;
    constexpr float kRepresentativeHighCutHz = 8000.0F;
    const double budget_microseconds =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    const std::size_t voices = mode == tabletfx::FractalChromaticPitchMode::Dual
                                   ? 2U
                                   : 4U;
    const tabletfx::PolyPitchShifter pitch_reference(kSampleRate, 1U, 60.0F);
    const double analysis_window_ms =
        static_cast<double>(pitch_reference.analysis_block_samples()) *
        1000.0 / kSampleRate;
    const char* mode_name = mode == tabletfx::FractalChromaticPitchMode::Dual
                                ? "dual"
                            : mode == tabletfx::FractalChromaticPitchMode::Quad
                                ? "quad"
                                : "quad-delay";
    const PairedMeasurement measurement = measure_pair(
        mode, kRepresentativeLowCutHz, kRepresentativeHighCutHz,
        budget_microseconds);
    const char* name = mode == tabletfx::FractalChromaticPitchMode::Dual
                           ? "Dual Chromatic Pitch"
                       : mode == tabletfx::FractalChromaticPitchMode::Quad
                           ? "Quad Chromatic Pitch"
                           : "Quad Chromatic Delay";
    std::cout << "mode=" << mode_name << " description=\"" << name << "\""
              << " voices=" << voices << " sample_rate_hz=" << kSampleRate
              << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << budget_microseconds << " warmup_callbacks="
              << kWarmupCallbacks << " measured_callbacks=" << kCallbacks
              << " stft_analysis_window_ms=" << std::setprecision(3)
              << analysis_window_ms << " reported_wet_latency_ms="
              << pitch_reference.algorithmic_latency_ms()
              << '\n';
    print_measurement(mode_name, "bypassed", 0.0F, 0.0F,
                      measurement.bypassed);
    print_measurement(mode_name, "low200_high8000", kRepresentativeLowCutHz,
                      kRepresentativeHighCutHz, measurement.filtered);
    print_delta(mode_name, "filtered_minus_bypassed",
                measurement.filtered_minus_bypassed_percent);

    const PairedMeasurement disabled_shift_measurement = measure_pair(
        mode, 0.0F, 0.0F, budget_microseconds, false, 12.0F);
    print_measurement(mode_name, "formant_off_shift12_noop", 0.0F, 0.0F,
                      disabled_shift_measurement.filtered, false, 12.0F);
    print_delta(mode_name, "formant_off_shift12_minus_off",
                disabled_shift_measurement.filtered_minus_bypassed_percent);

    for (const float formant_shift_semitones : {0.0F, 12.0F}) {
        const PairedMeasurement formant_measurement = measure_pair(
            mode, 0.0F, 0.0F, budget_microseconds, true,
            formant_shift_semitones);
        const char* formant_profile = formant_shift_semitones == 0.0F
                                          ? "formant_on_neutral"
                                          : "formant_on_shift12";
        print_measurement(mode_name, "formant_off", 0.0F, 0.0F,
                          formant_measurement.bypassed);
        print_measurement(mode_name, formant_profile, 0.0F, 0.0F,
                          formant_measurement.filtered, true,
                          formant_shift_semitones);
        print_delta(mode_name, "formant_on_minus_off",
                    formant_measurement.filtered_minus_bypassed_percent);
    }

    const PairedMeasurement kill_dry_measurement = measure_pair(
        mode, 0.0F, 0.0F, budget_microseconds, false, 0.0F, 0.5F, true);
    print_measurement(mode_name, "kill_dry_off_mix50", 0.0F, 0.0F,
                      kill_dry_measurement.bypassed);
    print_measurement(mode_name, "kill_dry_on_mix50", 0.0F, 0.0F,
                      kill_dry_measurement.filtered);
    print_delta(mode_name, "kill_dry_on_minus_off_mix50",
                kill_dry_measurement.filtered_minus_bypassed_percent);

    constexpr float kInputGainMeasurementDb = 6.0206F;
    const PairedMeasurement input_gain_measurement = measure_pair(
        mode, 0.0F, 0.0F, budget_microseconds, false, 0.0F, 0.5F, false,
        kInputGainMeasurementDb);
    print_measurement(mode_name, "input_gain_0db_mix50", 0.0F, 0.0F,
                      input_gain_measurement.bypassed);
    print_measurement(mode_name, "input_gain_plus6db_mix50", 0.0F, 0.0F,
                      input_gain_measurement.filtered, false, 0.0F,
                      kInputGainMeasurementDb);
    print_delta(mode_name, "input_gain_plus6db_minus_0db_mix50",
                input_gain_measurement.filtered_minus_bypassed_percent);

    const PairedMeasurement voice_mix_measurement = measure_pair(
        mode, 0.0F, 0.0F, budget_microseconds, false, 0.0F, 1.0F,
        false, 0.0F, 0.5F);
    print_measurement(mode_name, "voice_mix_100", 0.0F, 0.0F,
                      voice_mix_measurement.bypassed);
    print_measurement(mode_name, "voice_mix_50", 0.0F, 0.0F,
                      voice_mix_measurement.filtered);
    print_delta(mode_name, "voice_mix_50_minus_100",
                voice_mix_measurement.filtered_minus_bypassed_percent);
}

void run_balance_case() {
    constexpr double kCallbackBudgetUs =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    const auto measurement = measure_pair(
        tabletfx::FractalChromaticPitchMode::Quad, 0.0F, 0.0F,
        kCallbackBudgetUs, false, 0.0F, 1.0F, false, 0.0F, 1.0F, 100.0F);
    const tabletfx::PolyPitchShifter pitch_reference(
        kSampleRate, 1U, 60.0F,
        tabletfx::PolyPitchShifterProfile::BalancedV1);
    std::cout << "mode=quad description=\"Quad Chromatic Pitch\""
              << " profile=balance_endpoints sample_rate_hz=" << kSampleRate
              << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << kCallbackBudgetUs << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kCallbacks
              << " reported_wet_latency_ms="
              << pitch_reference.algorithmic_latency_ms()
              << " balance_percent=0/100"
              << " memory_bytes_center=" << measurement.bypassed.memory_bytes
              << " memory_bytes_right=" << measurement.filtered.memory_bytes
              << " cpu_center_p50_pct="
              << percentile(measurement.bypassed.callback_percent, 0.50)
              << " cpu_center_p95_pct="
              << percentile(measurement.bypassed.callback_percent, 0.95)
              << " cpu_right_p50_pct="
              << percentile(measurement.filtered.callback_percent, 0.50)
              << " cpu_right_p95_pct="
              << percentile(measurement.filtered.callback_percent, 0.95)
              << " paired_cpu_p50_pct_points="
              << percentile(measurement.filtered_minus_bypassed_percent, 0.50)
              << " paired_cpu_p95_pct_points="
              << percentile(measurement.filtered_minus_bypassed_percent, 0.95)
              << " deadline_misses_center="
              << measurement.bypassed.deadline_misses << '/' << kCallbacks
              << " deadline_misses_right="
              << measurement.filtered.deadline_misses << '/' << kCallbacks
              << '\n';

    constexpr float kBlockLevelMeasurementDb = -6.0F;
    const auto block_level_measurement = measure_pair(
        tabletfx::FractalChromaticPitchMode::Quad, 0.0F, 0.0F,
        kCallbackBudgetUs, false, 0.0F, 1.0F, false, 0.0F, 1.0F, 0.0F,
        kBlockLevelMeasurementDb);
    std::cout << "mode=quad description=\"Quad Chromatic Pitch\""
              << " profile=block_level_output_gain sample_rate_hz="
              << kSampleRate << " frames_per_callback="
              << kFramesPerCallback << " callback_budget_us="
              << std::fixed << std::setprecision(2) << kCallbackBudgetUs
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kCallbacks
              << " reported_wet_latency_ms="
              << pitch_reference.algorithmic_latency_ms()
              << " level_db_unity/attenuated=0/-6"
              << " memory_bytes_unity="
              << block_level_measurement.bypassed.memory_bytes
              << " memory_bytes_minus6="
              << block_level_measurement.filtered.memory_bytes
              << " cpu_unity_p95_pct="
              << percentile(block_level_measurement.bypassed.callback_percent,
                            0.95)
              << " cpu_minus6_p95_pct="
              << percentile(block_level_measurement.filtered.callback_percent,
                            0.95)
              << " paired_cpu_p95_pct_points="
              << percentile(
                     block_level_measurement.filtered_minus_bypassed_percent,
                     0.95)
              << " deadline_misses_unity="
              << block_level_measurement.bypassed.deadline_misses << '/'
              << kCallbacks << " deadline_misses_minus6="
              << block_level_measurement.filtered.deadline_misses << '/'
              << kCallbacks << '\n';
}

void run_global_mix_case() {
    constexpr double kCallbackBudgetUs =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    constexpr float kBaseMix = 0.35F;
    constexpr float kOffsetPercentagePoints = 20.0F;
    const auto measurement = measure_pair(
        tabletfx::FractalChromaticPitchMode::Quad, 0.0F, 0.0F,
        kCallbackBudgetUs, false, 0.0F, kBaseMix, false, 0.0F, 1.0F,
        0.0F, 0.0F, true, kOffsetPercentagePoints);
    const tabletfx::PolyPitchShifter pitch_reference(
        kSampleRate, 1U, 60.0F,
        tabletfx::PolyPitchShifterProfile::BalancedV1);
    std::cout << "mode=quad description=\"Quad Chromatic Pitch\""
              << " profile=project_global_mix sample_rate_hz=" << kSampleRate
              << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << kCallbackBudgetUs << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kCallbacks
              << " reported_wet_latency_ms="
              << pitch_reference.algorithmic_latency_ms()
              << " base_mix=" << kBaseMix
              << " global_mix_enabled_offset_pp=0/"
              << kOffsetPercentagePoints
              << " memory_bytes_off=" << measurement.bypassed.memory_bytes
              << " memory_bytes_on=" << measurement.filtered.memory_bytes
              << " memory_delta_bytes="
              << static_cast<std::int64_t>(measurement.filtered.memory_bytes) -
                     static_cast<std::int64_t>(measurement.bypassed.memory_bytes)
              << " cpu_off_p50_pct="
              << percentile(measurement.bypassed.callback_percent, 0.50)
              << " cpu_off_p95_pct="
              << percentile(measurement.bypassed.callback_percent, 0.95)
              << " cpu_off_p99_pct="
              << percentile(measurement.bypassed.callback_percent, 0.99)
              << " cpu_off_p99_9_pct="
              << percentile(measurement.bypassed.callback_percent, 0.999)
              << " cpu_off_max_pct="
              << measurement.bypassed.callback_percent.back()
              << " cpu_on_p50_pct="
              << percentile(measurement.filtered.callback_percent, 0.50)
              << " cpu_on_p95_pct="
              << percentile(measurement.filtered.callback_percent, 0.95)
              << " cpu_on_p99_pct="
              << percentile(measurement.filtered.callback_percent, 0.99)
              << " cpu_on_p99_9_pct="
              << percentile(measurement.filtered.callback_percent, 0.999)
              << " cpu_on_max_pct="
              << measurement.filtered.callback_percent.back()
              << " paired_cpu_p50_pct_points="
              << percentile(measurement.filtered_minus_bypassed_percent, 0.50)
              << " paired_cpu_p95_pct_points="
              << percentile(measurement.filtered_minus_bypassed_percent, 0.95)
              << " deadline_misses_off="
              << measurement.bypassed.deadline_misses << '/' << kCallbacks
              << " deadline_misses_on="
              << measurement.filtered.deadline_misses << '/' << kCallbacks
              << '\n';
}

void run_bypass_mode_case() {
    constexpr double kCallbackBudgetUs =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    constexpr float kMix = 0.35F;
    constexpr tabletfx::FractalChromaticPitchMode kMode =
        tabletfx::FractalChromaticPitchMode::QuadDelay;
    const tabletfx::PolyPitchShifter pitch_reference(
        kSampleRate, 1U, 60.0F,
        tabletfx::PolyPitchShifterProfile::BalancedV1);
    std::cout << "mode=quad-delay description=\"Quad Chromatic Delay\""
              << " profile=bypass_comparison voices=4 sample_rate_hz="
              << kSampleRate << " frames_per_callback=" << kFramesPerCallback
              << " callback_budget_us=" << std::fixed << std::setprecision(2)
              << kCallbackBudgetUs << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kCallbacks
              << " mix=" << kMix << " delay_ms_per_voice=60 feedback=0.65"
              << " reported_wet_latency_ms="
              << pitch_reference.algorithmic_latency_ms() << '\n';

    const auto measure = [&](const char* label,
                             const tabletfx::FractalChromaticPitchBypassMode
                                 bypass_mode,
                             const bool call_active) {
        auto parameters = make_parameters(kMode, 0.0F, 0.0F, false, 0.0F,
                                          kMix);
        parameters.bypass_mode = bypass_mode;
        tabletfx::FractalChromaticPitch effect(kSampleRate, parameters);
        constexpr std::size_t kChannels = 2U;
        constexpr std::size_t kSamples = kFramesPerCallback * kChannels;
        std::vector<float> block(kSamples, 0.0F);
        std::vector<double> cpu_percent;
        cpu_percent.reserve(kCallbacks);
        std::size_t frame_cursor = 0U;
        const auto prepare_block = [&] {
            for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
                const float left = std::sin(
                    2.0F * kPi * 110.0F *
                    static_cast<float>(frame_cursor) / kSampleRate);
                const float right = std::sin(
                    2.0F * kPi * 164.81F *
                    static_cast<float>(frame_cursor) / kSampleRate);
                block[frame * 2U] = left;
                block[frame * 2U + 1U] = right;
                ++frame_cursor;
            }
        };
        for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
            prepare_block();
            effect.process(block, 2U);
        }
        const std::size_t memory_before = effect.memory_bytes();
        std::size_t deadline_misses = 0U;
        for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
            prepare_block();
            const auto cpu_begin = std::clock();
            const auto wall_begin = Clock::now();
            if (call_active) {
                effect.process(block, 2U);
            } else {
                effect.process_bypassed(block, 2U);
            }
            const auto wall_end = Clock::now();
            const auto cpu_end = std::clock();
            const double cpu_us = static_cast<double>(cpu_end - cpu_begin) *
                                  1.0e6 /
                                  static_cast<double>(CLOCKS_PER_SEC);
            const double wall_us = std::chrono::duration<double, std::micro>(
                                       wall_end - wall_begin).count();
            cpu_percent.push_back(cpu_us * 100.0 / kCallbackBudgetUs);
            if (wall_us > kCallbackBudgetUs) ++deadline_misses;
        }
        const std::size_t memory_after = effect.memory_bytes();
        std::sort(cpu_percent.begin(), cpu_percent.end());
        std::cout << "mode=quad-delay bypass=" << label
                  << " memory_bytes=" << memory_before
                  << " memory_delta_bytes="
                  << static_cast<std::int64_t>(memory_after) -
                         static_cast<std::int64_t>(memory_before)
                  << " cpu_p50_pct=" << percentile(cpu_percent, 0.50)
                  << " cpu_p95_pct=" << percentile(cpu_percent, 0.95)
                  << " cpu_p99_pct=" << percentile(cpu_percent, 0.99)
                  << " cpu_p99_9_pct=" << percentile(cpu_percent, 0.999)
                  << " cpu_max_pct=" << cpu_percent.back()
                  << " deadline_misses=" << deadline_misses << '/' << kCallbacks
                  << '\n';
    };

    measure("active", tabletfx::FractalChromaticPitchBypassMode::Thru, true);
    measure("mute-fx-in", tabletfx::FractalChromaticPitchBypassMode::MuteFxIn,
            false);
    measure("thru", tabletfx::FractalChromaticPitchBypassMode::Thru, false);
}

} // namespace

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--balance-only") {
        run_balance_case();
        return 0;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--global-mix-only") {
        run_global_mix_case();
        return 0;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--bypass-only") {
        run_bypass_mode_case();
        return 0;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--profiles-only") {
        run_quality_profile_case(tabletfx::PolyPitchShifterProfile::EcoV1);
        run_quality_profile_case(tabletfx::PolyPitchShifterProfile::BalancedV1);
        run_quality_profile_case(tabletfx::PolyPitchShifterProfile::HighQualityV1);
        return 0;
    }
    run_quality_profile_case(tabletfx::PolyPitchShifterProfile::EcoV1);
    run_quality_profile_case(tabletfx::PolyPitchShifterProfile::BalancedV1);
    run_quality_profile_case(tabletfx::PolyPitchShifterProfile::HighQualityV1);
    run_case(tabletfx::FractalChromaticPitchMode::Dual);
    run_case(tabletfx::FractalChromaticPitchMode::Quad);
    run_case(tabletfx::FractalChromaticPitchMode::QuadDelay);
    return 0;
}
