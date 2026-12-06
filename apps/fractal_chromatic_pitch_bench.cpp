#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kCallbacks = 20000U;
constexpr float kPi = 3.14159265358979323846F;

double percentile(std::vector<double>& sorted, double fraction) {
    const auto position = static_cast<std::size_t>(
        fraction * static_cast<double>(sorted.size() - 1U));
    return sorted[position];
}

void run_case(tabletfx::FractalChromaticPitchMode mode) {
    tabletfx::FractalChromaticPitchParameters parameters{};
    parameters.mode = mode;
    parameters.stereo_input = true;
    parameters.mix = 1.0F;
    parameters.lfo_rate_hz = 10.0F;
    parameters.lfo_depth_cents = 50.0F;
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

    tabletfx::FractalChromaticPitch effect(kSampleRate, parameters);
    const tabletfx::PolyPitchShifter pitch_reference(kSampleRate, 1U, 60.0F);
    std::vector<float> audio(kFramesPerCallback * 2U);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float left = std::sin(2.0F * kPi * 110.0F *
                                    static_cast<float>(frame) / kSampleRate);
        const float right = std::sin(2.0F * kPi * 164.81F *
                                     static_cast<float>(frame) / kSampleRate);
        audio[frame * 2U] = left;
        audio[frame * 2U + 1U] = right;
    }

    std::vector<double> elapsed_microseconds;
    elapsed_microseconds.reserve(kCallbacks);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const auto begin = Clock::now();
        effect.process(std::span<float>(audio), 2U);
        const auto end = Clock::now();
        elapsed_microseconds.push_back(
            std::chrono::duration<double, std::micro>(end - begin).count());
    }
    std::sort(elapsed_microseconds.begin(), elapsed_microseconds.end());
    const double budget_microseconds =
        static_cast<double>(kFramesPerCallback) * 1.0e6 / kSampleRate;
    const double analysis_window_ms =
        static_cast<double>(pitch_reference.analysis_block_samples()) *
        1000.0 / kSampleRate;
    const auto budget_percent = [budget_microseconds](double micros) {
        return micros * 100.0 / budget_microseconds;
    };
    const char* name = mode == tabletfx::FractalChromaticPitchMode::Dual
                           ? "Dual Chromatic Pitch"
                       : mode == tabletfx::FractalChromaticPitchMode::Quad
                           ? "Quad Chromatic Pitch"
                           : "Quad Chromatic Delay";
    std::cout << name << ", " << voices << " voices, "
              << kFramesPerCallback << " stereo frames, " << kSampleRate
              << " Hz\n"
              << "  LFO: " << parameters.lfo_rate_hz << " Hz, ±"
              << parameters.lfo_depth_cents << " cents\n"
               << (mode == tabletfx::FractalChromaticPitchMode::Dual
                       ? "  cross-feedback: 0.9 per voice (project maximum)\n"
                   : mode == tabletfx::FractalChromaticPitchMode::Quad
                       ? "  feedback: unavailable in plain Quad mode\n"
                       : "  post-shifter delay: 60 ms, feedback: 0.65 per voice\n")
              << "  state bytes: " << effect.memory_bytes() << "\n"
              << "  reported wet algorithmic latency: " << std::fixed
              << std::setprecision(3)
              << pitch_reference.algorithmic_latency_ms() << " ms\n"
              << "  STFT analysis window: " << analysis_window_ms << " ms\n"
              << "  callback budget: " << std::fixed << std::setprecision(2)
              << budget_microseconds << " us\n"
              << "  p50: " << percentile(elapsed_microseconds, 0.50)
              << " us (" << budget_percent(percentile(elapsed_microseconds, 0.50))
              << "%), p95: " << percentile(elapsed_microseconds, 0.95)
              << " us (" << budget_percent(percentile(elapsed_microseconds, 0.95))
              << "%), p99: " << percentile(elapsed_microseconds, 0.99)
              << " us (" << budget_percent(percentile(elapsed_microseconds, 0.99))
              << "%), p99.9: " << percentile(elapsed_microseconds, 0.999)
              << " us (" << budget_percent(percentile(elapsed_microseconds, 0.999))
              << "%), max: " << elapsed_microseconds.back() << " us ("
              << budget_percent(elapsed_microseconds.back()) << "%)\n";
}

} // namespace

int main() {
    run_case(tabletfx::FractalChromaticPitchMode::Dual);
    run_case(tabletfx::FractalChromaticPitchMode::Quad);
    run_case(tabletfx::FractalChromaticPitchMode::QuadDelay);
    return 0;
}
