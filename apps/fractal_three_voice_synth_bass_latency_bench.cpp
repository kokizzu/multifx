#include "tabletfx/effects/fractal_three_voice_synth.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>

namespace {

using tabletfx::effects::FractalSynthTracking;
using tabletfx::effects::FractalSynthTrackingMode;
using tabletfx::effects::FractalSynthWaveform;
using tabletfx::effects::FractalThreeVoiceSynth;
using tabletfx::effects::FractalThreeVoiceSynthConfig;

constexpr double kSampleRate = 48'000.0;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSamplesPerCallback =
    kFramesPerCallback * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr std::size_t kMaximumOnsetCallbacks = 512U;
constexpr float kBassNoteHz = 23.125F;  // F#0.
constexpr double kPi = 3.14159265358979323846;
constexpr std::uint32_t kRandomSeed = 0x13579bdfU;
constexpr double kCallbackBudgetNs =
    1.0e9 * static_cast<double>(kFramesPerCallback) / kSampleRate;
constexpr std::size_t kBassFrameSamples = 768U;
constexpr std::size_t kBassDecimation = 6U;
constexpr std::size_t kExpectedFirstPitchFrames =
    kBassFrameSamples * kBassDecimation;
constexpr std::size_t kDetectorScratchArrays = 2U;

std::atomic<std::size_t> process_allocations{0U};

double percentile(const std::array<double, kMeasuredCallbacks>& sorted,
                  const double fraction) noexcept {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double dsp_percentage(const double elapsed_ns) noexcept {
    return elapsed_ns * 100.0 / kCallbackBudgetNs;
}

FractalThreeVoiceSynthConfig make_bass_config() {
    FractalThreeVoiceSynthConfig config;
    config.tracking_mode = FractalSynthTrackingMode::Bass;
    for (auto& voice : config.voices) {
        voice.waveform = FractalSynthWaveform::Sawtooth;
        voice.tracking = FractalSynthTracking::PitchAndEnvelope;
        voice.attack_ms = 0.0F;
    }
    return config;
}

void fill_input(std::array<float, kSamplesPerCallback>& block,
                const std::size_t callback) noexcept {
    const std::size_t first_frame = callback * kFramesPerCallback;
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const double sample_index =
            static_cast<double>(first_frame + frame);
        const float sample = static_cast<float>(
            0.5 * std::sin(2.0 * kPi * static_cast<double>(kBassNoteHz) *
                           sample_index / kSampleRate));
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample;
    }
}

struct TrackingResponse {
    std::size_t first_nonzero_report_frames = 0U;
    std::size_t first_target_pitch_frames = 0U;
    std::size_t first_voice_within_one_percent_frames = 0U;
    float first_nonzero_report_hz = 0.0F;
    float final_detected_hz = 0.0F;
};

TrackingResponse measure_tracking_response(
    const FractalThreeVoiceSynthConfig& config) {
    FractalThreeVoiceSynth synth(
        static_cast<float>(kSampleRate), config, kRandomSeed);
    std::array<float, kSamplesPerCallback> block{};
    TrackingResponse response;

    for (std::size_t callback = 0U;
         callback < kMaximumOnsetCallbacks; ++callback) {
        fill_input(block, callback);
        synth.process(block, kChannels);
        const std::size_t processed_frames =
            (callback + 1U) * kFramesPerCallback;
        const float detected_hz = synth.detected_input_frequency_hz();
        response.final_detected_hz = detected_hz;
        if (response.first_nonzero_report_frames == 0U && detected_hz > 0.0F) {
            response.first_nonzero_report_frames = processed_frames;
            response.first_nonzero_report_hz = detected_hz;
        }
        if (response.first_target_pitch_frames == 0U &&
            std::abs(detected_hz - kBassNoteHz) <= kBassNoteHz * 0.02F) {
            response.first_target_pitch_frames = processed_frames;
        }
        if (response.first_voice_within_one_percent_frames == 0U &&
            std::abs(synth.voice_frequency_hz(0U) - kBassNoteHz) <=
                kBassNoteHz * 0.01F) {
            response.first_voice_within_one_percent_frames = processed_frames;
        }
        if (response.first_target_pitch_frames != 0U &&
            response.first_voice_within_one_percent_frames != 0U) {
            break;
        }
    }
    return response;
}

bool run_benchmark(const FractalThreeVoiceSynthConfig& config) {
    FractalThreeVoiceSynth synth(
        static_cast<float>(kSampleRate), config, kRandomSeed);
    std::array<float, kSamplesPerCallback> block{};
    std::array<double, kMeasuredCallbacks> elapsed_ns{};
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite_output = true;

    process_allocations.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        fill_input(block, callback);
        synth.process(block, kChannels);
    }

    for (std::size_t callback = 0U;
         callback < kMeasuredCallbacks; ++callback) {
        fill_input(block, callback + kWarmupCallbacks);
        const auto start = std::chrono::steady_clock::now();
        synth.process(block, kChannels);
        const auto stop = std::chrono::steady_clock::now();

        const double callback_ns =
            std::chrono::duration<double, std::nano>(stop - start).count();
        elapsed_ns[callback] = callback_ns;
        deadline_misses += callback_ns > kCallbackBudgetNs ? 1U : 0U;
        for (const float sample : block) {
            finite_output = finite_output && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
    }
    const std::size_t allocations =
        process_allocations.load(std::memory_order_relaxed);

    std::sort(elapsed_ns.begin(), elapsed_ns.end());
    const auto tracking = measure_tracking_response(config);
    const std::size_t detector_frame_bytes =
        kBassFrameSamples * sizeof(float);
    const std::size_t detector_scratch_bytes =
        kDetectorScratchArrays * detector_frame_bytes;

    std::cout << "bass_full_three_voice"
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " note_hz=" << kBassNoteHz
              << " channels=" << kChannels
              << " block_frames=" << kFramesPerCallback
              << " callback_budget_us=" << kCallbackBudgetNs / 1.0e3
              << " analysis_rate_hz=8000"
              << " analysis_frame_samples=" << kBassFrameSamples
              << " analysis_window_ms=" <<
                     static_cast<double>(kBassFrameSamples) * 1000.0 / 8000.0
              << " fixed_path_delay_frames=0"
              << " fixed_path_delay_ms=0.0000"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " sizeof_object_bytes=" << sizeof(FractalThreeVoiceSynth)
              << " reported_memory_bytes=" << synth.memory_bytes()
              << " bass_detector_frame_bytes=" << detector_frame_bytes
              << " detector_scratch_array_storage_bytes="
              << detector_scratch_bytes
              << " caller_stereo_block_bytes=" << sizeof(block)
              << " process_allocations=" << allocations
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " p50_us=" << percentile(elapsed_ns, 0.50) / 1.0e3
              << " p95_us=" << percentile(elapsed_ns, 0.95) / 1.0e3
              << " p95_dsp_percent=" << dsp_percentage(
                     percentile(elapsed_ns, 0.95))
              << " p99_us=" << percentile(elapsed_ns, 0.99) / 1.0e3
              << " p99_dsp_percent=" << dsp_percentage(
                     percentile(elapsed_ns, 0.99))
              << " p99_9_us=" << percentile(elapsed_ns, 0.999) / 1.0e3
              << " p99_9_dsp_percent=" << dsp_percentage(
                     percentile(elapsed_ns, 0.999))
              << " max_us=" << elapsed_ns.back() / 1.0e3
              << " max_dsp_percent=" << dsp_percentage(elapsed_ns.back())
              << " first_nonzero_pitch_report_frames="
              << tracking.first_nonzero_report_frames
              << " first_nonzero_pitch_report_hz="
              << tracking.first_nonzero_report_hz
              << " first_target_pitch_frames="
              << tracking.first_target_pitch_frames
              << " first_target_pitch_ms="
              << static_cast<double>(tracking.first_target_pitch_frames) *
                     1000.0 / kSampleRate
              << " expected_first_target_pitch_frames="
              << kExpectedFirstPitchFrames
              << " first_voice_within_1pct_frames="
              << tracking.first_voice_within_one_percent_frames
              << " first_voice_within_1pct_ms="
              << static_cast<double>(
                     tracking.first_voice_within_one_percent_frames) *
                     1000.0 / kSampleRate
              << " final_reported_pitch_hz=" << tracking.final_detected_hz
              << " finite_output=" << (finite_output ? "true" : "false")
              << " checksum=" << checksum << '\n';

    return finite_output && allocations == 0U &&
           tracking.first_target_pitch_frames == kExpectedFirstPitchFrames &&
           tracking.first_voice_within_one_percent_frames != 0U &&
           std::abs(tracking.final_detected_hz - kBassNoteHz) <=
               kBassNoteHz * 0.02F;
}

}  // namespace

void* operator new(const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    process_allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored FractalThreeVoiceSynth Bass benchmark; "
                 "isolated processor-call timing, not Fractal hardware or "
                 "audio-device timing. DSP percentages compare one callback "
                 "with its 2.6667 ms 48 kHz/128-frame deadline. The generated "
                 "voice has no explicit fixed audio FIFO; pitch-tracking "
                 "response is measured through the first accurate target-pitch "
                 "report; an earlier nonzero estimate is reported separately. "
                 "Fixed-path delay is zero inside this processor; host or "
                 "device buffering is not included. "
                 "Input is a deterministic stereo F#0 sine.\n";
    const auto config = make_bass_config();
    return run_benchmark(config) ? 0 : 1;
}
