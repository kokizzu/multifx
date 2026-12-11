#include "tabletfx/effects/manual_thru_zero_flanger.hpp"

#include <cstdint>

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetUs =
    static_cast<double>(kBlockFrames) * 1000000.0 / kSampleRate;

struct Percentiles {
    double p50_us = 0.0;
    double p95_us = 0.0;
    double p99_us = 0.0;
    double p999_us = 0.0;
    double max_us = 0.0;
};

double percentile(const std::vector<double>& sorted, double p) {
    const double rank = std::ceil(p * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

Percentiles summarize(const std::vector<double>& sorted) {
    return {percentile(sorted, 0.50), percentile(sorted, 0.95),
            percentile(sorted, 0.99), percentile(sorted, 0.999), sorted.back()};
}

double budget_percent(double microseconds) {
    return microseconds * 100.0 / kCallbackBudgetUs;
}

bool run_profile(std::string_view name,
                 tabletfx::FlangerVcoResponse response,
                 float exponent, float lfo_high_cut_hz = 50.0F,
                 tabletfx::FlangerAutoDepth auto_depth =
                     tabletfx::FlangerAutoDepth::Off,
                  float lfo_rate_hz = 0.8F, float lfo_depth = 10.0F,
                   std::uint8_t lfo_quantize_steps = 0U,
                   float bass_focus_amount = 0.0F,
                   float mix = 0.5F, bool tempo_sync = false,
                   float tempo_bpm = 120.0F,
                   tabletfx::DelayDivision tap_division =
                       tabletfx::DelayDivision::quarter,
                   tabletfx::ThruZeroLfoWaveform lfo_waveform =
                       tabletfx::ThruZeroLfoWaveform::Triangle) {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_waveform = lfo_waveform;
    parameters.lfo_rate_hz = lfo_rate_hz;
    parameters.tempo_sync = tempo_sync;
    parameters.tempo_bpm = tempo_bpm;
    parameters.tap_division = tap_division;
    parameters.lfo_depth = lfo_depth;
    parameters.lfo_quantize_steps = lfo_quantize_steps;
    parameters.lfo_phase_degrees = 180.0F;
    parameters.lfo_high_cut_hz = lfo_high_cut_hz;
    parameters.auto_depth = auto_depth;
    parameters.vco_response = response;
    parameters.vco_exponent = exponent;
    parameters.smoothing_ms = 0.0F;
    parameters.mix = mix;
    parameters.bass_focus_amount = bass_focus_amount;
    tabletfx::ManualThruZeroFlanger flanger(kSampleRate, kChannels, parameters);

    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    for (std::size_t frame = 0; frame < kBlockFrames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F *
                            3.14159265358979323846F * 110.0F / kSampleRate;
        const float left = 0.30F * std::sin(phase) + 0.10F * std::sin(3.0F * phase);
        const float right = 0.27F * std::sin(phase + 0.12F) +
                            0.08F * std::sin(3.0F * phase + 0.12F);
        source[frame * kChannels] = left;
        source[frame * kChannels + 1U] = right;
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    double measured_square_sum = 0.0;
    double measured_sample_count = 0.0;
    float measured_peak = 0.0F;
    bool finite = true;
    for (std::size_t callback = 0;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        std::copy(source.begin(), source.end(), block.begin());
        const auto start = std::chrono::steady_clock::now();
        flanger.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        for (float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
            if (callback >= kWarmupCallbacks) {
                measured_square_sum += static_cast<double>(sample) * sample;
                measured_sample_count += 1.0;
                measured_peak = std::max(measured_peak, std::abs(sample));
            }
        }
        if (callback >= kWarmupCallbacks) {
            durations.push_back(
                std::chrono::duration<double, std::micro>(finish - start).count());
        }
    }

    std::sort(durations.begin(), durations.end());
    const auto stats = summarize(durations);
    const char* waveform_name =
        lfo_waveform == tabletfx::ThruZeroLfoWaveform::Square ? "square"
        : lfo_waveform == tabletfx::ThruZeroLfoWaveform::Sine ? "sine"
                                                               : "triangle";
    std::cout << "profile=" << name
              << " callbacks=" << kMeasuredCallbacks
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kCallbackBudgetUs
              << " vco_response=" << static_cast<unsigned int>(response)
              << " vco_exponent=" << exponent
              << " lfo_high_cut_hz=" << lfo_high_cut_hz
              << " lfo_waveform=" << waveform_name
              << " lfo_rate_hz=" << lfo_rate_hz
              << " tempo_sync=" << (tempo_sync ? "true" : "false")
              << " tempo_bpm=" << tempo_bpm
              << " tap_division=" << static_cast<unsigned int>(tap_division)
              << " lfo_depth=" << lfo_depth
              << " auto_depth=" << static_cast<unsigned int>(auto_depth)
              << " lfo_quantize_steps="
              << static_cast<unsigned int>(lfo_quantize_steps)
              << " bass_focus_amount=" << bass_focus_amount
              << " mix=" << mix
              << " memory_bytes=" << flanger.memory_bytes()
              << " configured_max_path_latency_frames="
              << flanger.maximum_path_latency_frames()
              << " p50_us=" << stats.p50_us
              << " p50_percent=" << budget_percent(stats.p50_us)
              << " p95_us=" << stats.p95_us
              << " p95_percent=" << budget_percent(stats.p95_us)
              << " p99_us=" << stats.p99_us
              << " p99_percent=" << budget_percent(stats.p99_us)
              << " p99_9_us=" << stats.p999_us
              << " p99_9_percent=" << budget_percent(stats.p999_us)
              << " max_us=" << stats.max_us
              << " max_percent=" << budget_percent(stats.max_us)
              << " output_peak=" << measured_peak
              << " output_rms=" << std::sqrt(
                     measured_square_sum / measured_sample_count)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite;
}

} // namespace

int main() {
    const bool passed =
        run_profile("high_cut_bypassed", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F) &&
        run_profile("high_cut_2hz", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 2.0F) &&
        run_profile("square_high_cut_2hz",
                    tabletfx::FlangerVcoResponse::Linear, 1.0F, 2.0F,
                    tabletfx::FlangerAutoDepth::Off, 0.8F, 10.0F, 0U,
                    0.0F, 0.5F, false, 120.0F,
                    tabletfx::DelayDivision::quarter,
                    tabletfx::ThruZeroLfoWaveform::Square) &&
        run_profile("exponential_1_5", tabletfx::FlangerVcoResponse::Exponential, 1.5F) &&
        run_profile("exponential_4", tabletfx::FlangerVcoResponse::Exponential, 4.0F) &&
        run_profile("square_law", tabletfx::FlangerVcoResponse::SquareLaw, 1.0F);
    const bool auto_depth_profiles =
        run_profile("auto_depth_off", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    4.0F, 8.0F) &&
        run_profile("auto_depth_high", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::High,
                    4.0F, 8.0F);
    const bool quantize_off =
        run_profile("quantize_off", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 0U);
    const bool quantize_8_steps =
        run_profile("quantize_8_steps", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 8U);
    const bool quantize_16_steps =
        run_profile("quantize_16_steps", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 16U);
    const bool quantize_profiles =
        quantize_off && quantize_8_steps && quantize_16_steps;
    const bool bass_focus_profiles =
        run_profile("bass_focus_off", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 0U, 0.0F) &&
        run_profile("bass_focus_100_percent", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 0U, 1.0F) &&
        run_profile("bass_focus_off_100_percent_wet", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 0U, 0.0F, 1.0F) &&
        run_profile("bass_focus_100_percent_wet", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.8F, 10.0F, 0U, 1.0F, 1.0F);
    const bool tempo_sync_profiles =
        run_profile("tempo_free_2hz", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    2.0F, 10.0F) &&
        run_profile("tempo_sync_quarter_120", tabletfx::FlangerVcoResponse::Linear,
                    1.0F, 50.0F, tabletfx::FlangerAutoDepth::Off,
                    0.25F, 10.0F, 0U, 0.0F, 0.5F, true, 120.0F,
                    tabletfx::DelayDivision::quarter);
    if (!passed || !auto_depth_profiles || !quantize_profiles ||
        !bass_focus_profiles || !tempo_sync_profiles) {
        std::cerr << "Flanger VCO response benchmark produced non-finite output.\n";
        return 1;
    }
    return 0;
}
