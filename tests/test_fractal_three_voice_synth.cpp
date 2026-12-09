#include "tabletfx/effects/fractal_three_voice_synth.hpp"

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

using tabletfx::effects::FractalSynthTracking;
using tabletfx::effects::FractalSynthTrackingMode;
using tabletfx::effects::FractalSynthVoiceParameters;
using tabletfx::effects::FractalSynthWaveform;
using tabletfx::effects::DiatonicHarmonizer;
using tabletfx::effects::DiatonicHarmonizerConfig;
using tabletfx::effects::FractalSynthBypassMode;
using tabletfx::effects::FractalThreeVoiceSynth;
using tabletfx::effects::FractalThreeVoiceSynthConfig;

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
constexpr float kPi = 3.14159265358979323846F;
constexpr std::size_t kAnalysisFrames = 16384U;

FractalThreeVoiceSynth synth_a(kSampleRate, {}, 0x12345678U);
FractalThreeVoiceSynth synth_b(kSampleRate, {}, 0x12345678U);
FractalThreeVoiceSynth low_rate_synth(8000.0F);

FractalThreeVoiceSynthConfig single_voice(
    const FractalSynthWaveform waveform,
    const FractalSynthTracking tracking = FractalSynthTracking::Off,
    const float frequency_hz = 440.0F) {
    FractalThreeVoiceSynthConfig config;
    config.voices[0] = FractalSynthVoiceParameters{};
    config.voices[0].waveform = waveform;
    config.voices[0].tracking = tracking;
    config.voices[0].frequency_hz = frequency_hz;
    config.voices[0].level = 0.4F;
    config.voices[1].waveform = FractalSynthWaveform::Off;
    config.voices[1].tracking = FractalSynthTracking::Off;
    config.voices[2].waveform = FractalSynthWaveform::Off;
    config.voices[2].tracking = FractalSynthTracking::Off;
    return config;
}

std::array<float, 512> render_mono(
    const FractalThreeVoiceSynthConfig& config,
    const std::uint32_t seed = 0x13572468U) {
    FractalThreeVoiceSynth synth(kSampleRate, config, seed);
    std::array<float, 512> audio{};
    audio.fill(0.125F);
    synth.process(audio, 1U);
    return audio;
}

void fill_sine(std::span<float> samples, const float frequency_hz,
               const float amplitude) {
    for (std::size_t i = 0U; i < samples.size(); ++i) {
        const float phase = kPi * 2.0F * frequency_hz *
            static_cast<float>(i) / kSampleRate;
        samples[i] = amplitude * std::sin(phase);
    }
}

float estimate_positive_crossing_hz(std::span<const float> samples) {
    double first = -1.0;
    double last = -1.0;
    std::size_t count = 0U;
    for (std::size_t i = 1U; i < samples.size(); ++i) {
        const float before = samples[i - 1U];
        const float after = samples[i];
        if (before <= 0.0F && after > 0.0F) {
            const double fraction = -static_cast<double>(before) /
                static_cast<double>(after - before);
            const double crossing = static_cast<double>(i - 1U) + fraction;
            if (count == 0U) {
                first = crossing;
            }
            last = crossing;
            ++count;
        }
    }
    if (count < 2U || !(last > first)) {
        return 0.0F;
    }
    return static_cast<float>(static_cast<double>(count - 1U) * kSampleRate /
                              (last - first));
}

float rms(std::span<const float> samples) {
    double energy = 0.0;
    for (const float sample : samples) {
        energy += static_cast<double>(sample) * sample;
    }
    return static_cast<float>(std::sqrt(energy / samples.size()));
}

void test_manual_frequency_shift_tuning_and_waveforms() {
    const std::array<FractalSynthWaveform, 4> waveforms{
        FractalSynthWaveform::Sine,
        FractalSynthWaveform::Triangle,
        FractalSynthWaveform::Square,
        FractalSynthWaveform::Sawtooth,
    };
    for (const auto waveform : waveforms) {
        synth_a.reset();
        auto config = single_voice(waveform);
        synth_a.configure(config);
        std::array<float, kAnalysisFrames> audio{};
        synth_a.process(audio, 1U);
        const float measured_hz = estimate_positive_crossing_hz(audio);
        assert(measured_hz > 0.0F);
        assert(std::abs(measured_hz - 440.0F) < 1.0F);
    }

    auto config = single_voice(FractalSynthWaveform::Sine);
    config.voices[0].shift_semitones = 12;
    config.voices[0].tune_cents = 50.0F;
    synth_a.configure(config);
    assert(std::abs(synth_a.voice_frequency_hz(0U) -
                    (440.0F * std::exp2(12.5F / 12.0F))) < 0.1F);
    assert(synth_a.voice_frequency_hz(3U) == 0.0F);
}

void test_tracker_pitch_env_only_and_quantize() {
    auto config = single_voice(FractalSynthWaveform::Sine,
                               FractalSynthTracking::PitchAndEnvelope);
    config.voices[0].attack_ms = 0.0F;
    config.voices[0].shift_semitones = 12;
    synth_a.reset();
    synth_a.configure(config);
    std::array<float, kAnalysisFrames> audio{};
    fill_sine(audio, 440.0F, 0.5F);
    synth_a.process(audio, 1U);
    assert(synth_a.detected_input_frequency_hz() > 430.0F);
    assert(synth_a.detected_input_frequency_hz() < 450.0F);
    assert(std::abs(synth_a.voice_frequency_hz(0U) - 880.0F) < 3.0F);
    assert(synth_a.voice_envelope(0U) > 0.35F);

    config = single_voice(FractalSynthWaveform::Sine,
                          FractalSynthTracking::Quantize);
    config.voices[0].attack_ms = 0.0F;
    synth_a.reset();
    synth_a.configure(config);
    audio.fill(0.0F);
    fill_sine(audio, 450.0F, 0.5F);
    synth_a.process(audio, 1U);
    assert(synth_a.detected_input_frequency_hz() > 440.0F);
    assert(std::abs(synth_a.voice_frequency_hz(0U) - 440.0F) < 2.0F);

    config = single_voice(FractalSynthWaveform::Sine,
                          FractalSynthTracking::EnvelopeOnly, 330.0F);
    config.voices[0].attack_ms = 0.0F;
    synth_a.reset();
    synth_a.configure(config);
    audio.fill(0.5F);
    synth_a.process(audio, 1U);
    assert(synth_a.voice_frequency_hz(0U) == 330.0F);
    assert(std::abs(synth_a.voice_envelope(0U) - 0.5F) < 0.02F);
    audio.fill(0.0F);
    synth_a.process(audio, 1U);
    assert(synth_a.voice_envelope(0U) < 0.01F);
}

void test_guitar_default_and_bass_tracking_range() {
    auto config = single_voice(FractalSynthWaveform::Sine,
                               FractalSynthTracking::PitchAndEnvelope);
    config.voices[0].attack_ms = 0.0F;
    assert(config.tracking_mode == FractalSynthTrackingMode::Guitar);

    synth_a.reset();
    synth_a.configure(config);
    std::array<float, 24000> guitar_low_audio{};
    fill_sine(guitar_low_audio, 30.0F, 0.5F);
    auto tracker_input = guitar_low_audio;
    DiatonicHarmonizer existing_guitar_tracker(kSampleRate);
    DiatonicHarmonizerConfig tracker_config;
    tracker_config.mix = 0.0F;
    tracker_config.pitch_interval = 0;
    tracker_config.delay_ms = 0.0F;
    tracker_config.feedback = 0.0F;
    existing_guitar_tracker.configure(tracker_config);
    existing_guitar_tracker.set_enabled(false);
    existing_guitar_tracker.process(tracker_input, 1U);
    synth_a.process(guitar_low_audio, 1U);
    assert(synth_a.detected_input_frequency_hz() ==
           existing_guitar_tracker.detected_input_frequency_hz());

    config.tracking_mode = FractalSynthTrackingMode::Bass;
    synth_a.reset();
    synth_a.configure(config);
    std::array<float, 24000> bass_audio{};
    fill_sine(bass_audio, 23.125F, 0.5F); // F#0, approximately.
    synth_a.process(bass_audio, 1U);
    const float detected_hz = synth_a.detected_input_frequency_hz();
    assert(detected_hz > 22.8F);
    assert(detected_hz < 23.5F);
    assert(std::abs(synth_a.voice_frequency_hz(0U) - detected_hz) < 0.05F);
}

void test_bass_detector_initial_onset_latency() {
    auto config = single_voice(FractalSynthWaveform::Sine,
                               FractalSynthTracking::PitchAndEnvelope);
    config.tracking_mode = FractalSynthTrackingMode::Bass;
    config.voices[0].attack_ms = 0.0F;
    FractalThreeVoiceSynth synth(kSampleRate, config);

    constexpr float frequency_hz = 23.125F;
    constexpr std::size_t kMaximumOnsetFrames = 768U * 6U;
    std::size_t onset_frames = 0U;
    for (std::size_t frame = 0U; frame < 24000U; ++frame) {
        const float phase = 2.0F * 3.14159265358979323846F * frequency_hz *
                            static_cast<float>(frame) / kSampleRate;
        std::array<float, 1> sample{0.5F * std::sin(phase)};
        synth.process(sample, 1U);
        const float detected_hz = synth.detected_input_frequency_hz();
        if (detected_hz > 22.8F && detected_hz < 23.5F) {
            onset_frames = frame + 1U;
            break;
        }
    }
    std::fprintf(stderr,
                 "F#0 bass tracker first valid pitch at %zu frames (%.3f ms)\n",
                 onset_frames,
                 static_cast<double>(onset_frames) * 1000.0 / kSampleRate);
    assert(onset_frames > 0U);
    assert(onset_frames == kMaximumOnsetFrames);
}

void test_bass_short_frame_low_notes_attack_and_chord_behavior() {
    constexpr std::array low_notes_hz{
        23.125F, 27.5F, 30.8677F, 36.7081F, 41.2034F, 46.2493F};
    constexpr std::size_t kFirstFrameInputFrames = 768U * 6U;
    for (const float frequency_hz : low_notes_hz) {
        auto config = single_voice(FractalSynthWaveform::Sine,
                                   FractalSynthTracking::PitchAndEnvelope);
        config.tracking_mode = FractalSynthTrackingMode::Bass;
        config.voices[0].attack_ms = 0.0F;
        FractalThreeVoiceSynth synth(kSampleRate, config);
        std::array<float, kFirstFrameInputFrames> audio{};
        for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
            const float phase = 2.0F * 3.14159265358979323846F * frequency_hz *
                                static_cast<float>(frame) / kSampleRate;
            const float attack = std::min(1.0F, static_cast<float>(frame) / 240.0F);
            audio[frame] = 0.45F * attack * std::sin(phase);
        }
        synth.process(audio, 1U);
        const float detected_hz = synth.detected_input_frequency_hz();
        assert(detected_hz >= 23.125F && detected_hz <= 55.0F);
        assert(std::abs(detected_hz - frequency_hz) <
               std::max(0.5F, frequency_hz * 0.025F));
    }

    // A transient and second harmonic should not cause a persistent octave-up
    // estimate for the lowest supported note.
    auto harmonic_config = single_voice(FractalSynthWaveform::Sine,
                                        FractalSynthTracking::PitchAndEnvelope);
    harmonic_config.tracking_mode = FractalSynthTrackingMode::Bass;
    harmonic_config.voices[0].attack_ms = 0.0F;
    FractalThreeVoiceSynth harmonic_synth(kSampleRate, harmonic_config);
    std::array<float, kFirstFrameInputFrames> harmonic_audio{};
    for (std::size_t frame = 0U; frame < harmonic_audio.size(); ++frame) {
        const float phase = 2.0F * 3.14159265358979323846F * 23.125F *
                            static_cast<float>(frame) / kSampleRate;
        harmonic_audio[frame] = 0.4F * std::sin(phase) +
                                0.2F * std::sin(2.0F * phase);
    }
    harmonic_audio[0] += 1.0F;
    harmonic_synth.process(harmonic_audio, 1U);
    const float harmonic_detected_hz = harmonic_synth.detected_input_frequency_hz();
    assert(harmonic_detected_hz > 22.8F && harmonic_detected_hz < 23.5F);

    // Chords are not a supported polyphonic tracking claim; this checks that a
    // two-note low input is rejected or reduced to one plausible monophonic note.
    auto chord_config = single_voice(FractalSynthWaveform::Sine,
                                     FractalSynthTracking::PitchAndEnvelope);
    chord_config.tracking_mode = FractalSynthTrackingMode::Bass;
    chord_config.voices[0].attack_ms = 0.0F;
    FractalThreeVoiceSynth chord_synth(kSampleRate, chord_config);
    std::array<float, kFirstFrameInputFrames> chord_audio{};
    for (std::size_t frame = 0U; frame < chord_audio.size(); ++frame) {
        const float phase = 2.0F * 3.14159265358979323846F *
                            static_cast<float>(frame) / kSampleRate;
        chord_audio[frame] = 0.4F * std::sin(23.125F * phase) +
                             0.25F * std::sin(30.8677F * phase);
    }
    chord_synth.process(chord_audio, 1U);
    const float chord_detected_hz = chord_synth.detected_input_frequency_hz();
    assert(chord_detected_hz == 0.0F ||
           std::abs(chord_detected_hz - 23.125F) < 0.8F ||
           std::abs(chord_detected_hz - 30.8677F) < 0.8F);
    if (chord_detected_hz > 0.0F) {
        assert(std::abs(chord_synth.voice_frequency_hz(0U) - chord_detected_hz) <
               0.05F);
    }
}

void test_off_waveform_skips_voice_work_and_keeps_shared_tracking() {
    FractalThreeVoiceSynthConfig config;
    config.voices[0].waveform = FractalSynthWaveform::Off;
    config.voices[0].tracking = FractalSynthTracking::EnvelopeOnly;
    config.voices[1].waveform = FractalSynthWaveform::Sine;
    config.voices[1].tracking = FractalSynthTracking::PitchAndEnvelope;
    config.voices[1].attack_ms = 0.0F;
    config.voices[1].level = 0.5F;
    config.voices[2].waveform = FractalSynthWaveform::Off;
    config.voices[2].tracking = FractalSynthTracking::Quantize;

    FractalThreeVoiceSynth synth(kSampleRate, config, 0x2468ace0U);
    std::array<float, kAnalysisFrames> audio{};
    fill_sine(audio, 440.0F, 0.5F);
    synth.process(audio, 1U);

    assert(synth.detected_input_frequency_hz() > 430.0F);
    assert(synth.detected_input_frequency_hz() < 450.0F);
    assert(synth.voice_frequency_hz(1U) > 430.0F);
    assert(synth.voice_frequency_hz(1U) < 450.0F);
    assert(synth.voice_envelope(1U) > 0.35F);
    assert(synth.voice_envelope(0U) == 0.0F);
    assert(synth.voice_envelope(2U) == 0.0F);

    config.voices[0].waveform = FractalSynthWaveform::Sine;
    config.voices[0].tracking = FractalSynthTracking::EnvelopeOnly;
    config.voices[0].attack_ms = 0.0F;
    synth.reset();
    synth.configure(config);
    audio.fill(1.0F);
    synth.process(audio, 1U);
    assert(synth.voice_envelope(0U) > 0.9F);

    config.voices[0].waveform = FractalSynthWaveform::Off;
    synth.configure(config);
    assert(synth.voice_envelope(0U) == 0.0F);
    fill_sine(audio, 440.0F, 0.5F);
    synth.process(audio, 1U);
    assert(synth.voice_envelope(0U) == 0.0F);
    // Disabling another voice must not interrupt the active voice's shared
    // pitch tracker or envelope follower.
    assert(synth.detected_input_frequency_hz() > 430.0F);
    assert(synth.detected_input_frequency_hz() < 450.0F);
    assert(synth.voice_envelope(1U) > 0.35F);
}

void test_pitch_diagnostics_idle_without_pitch_tracking_voices() {
    FractalThreeVoiceSynthConfig config;
    for (auto& voice : config.voices) {
        voice.waveform = FractalSynthWaveform::Off;
    }
    FractalThreeVoiceSynth synth(kSampleRate, config, 0x2468ace0U);
    std::array<float, kAnalysisFrames> audio{};
    fill_sine(audio, 330.0F, 0.5F);
    synth.process(audio, 1U);
    assert(synth.detected_input_frequency_hz() == 0.0F);

    config = single_voice(FractalSynthWaveform::Sine,
                          FractalSynthTracking::EnvelopeOnly, 330.0F);
    config.voices[0].attack_ms = 0.0F;
    synth.configure(config);
    fill_sine(audio, 330.0F, 0.5F);
    synth.process(audio, 1U);
    assert(synth.detected_input_frequency_hz() == 0.0F);
    assert(synth.voice_frequency_hz(0U) == 330.0F);
    assert(synth.voice_envelope(0U) > 0.4F);

    // Enabling pitch tracking after an idle interval must not expose a stale
    // estimate. A short prefix is shorter than the Guitar detector's frame.
    config.voices[0].tracking = FractalSynthTracking::PitchAndEnvelope;
    synth.configure(config);
    assert(synth.detected_input_frequency_hz() == 0.0F);
    std::array<float, 512> short_audio{};
    fill_sine(short_audio, 440.0F, 0.5F);
    synth.process(short_audio, 1U);
    assert(synth.detected_input_frequency_hz() == 0.0F);

    fill_sine(audio, 440.0F, 0.5F);
    synth.process(audio, 1U);
    assert(synth.detected_input_frequency_hz() > 430.0F);
    assert(synth.detected_input_frequency_hz() < 450.0F);
    assert(synth.voice_frequency_hz(0U) > 430.0F);
    assert(synth.voice_frequency_hz(0U) < 450.0F);

    // Bass analysis also stays idle for an active EnvelopeOnly voice. After
    // pitch tracking is enabled again, it must fill a fresh low-note window
    // rather than reusing a previous estimate.
    config.tracking_mode = FractalSynthTrackingMode::Bass;
    config.voices[0].tracking = FractalSynthTracking::EnvelopeOnly;
    synth.configure(config);
    std::array<float, kAnalysisFrames> bass_idle_audio{};
    fill_sine(bass_idle_audio, 23.125F, 0.5F);
    synth.process(bass_idle_audio, 1U);
    assert(synth.detected_input_frequency_hz() == 0.0F);

    config.voices[0].tracking = FractalSynthTracking::PitchAndEnvelope;
    synth.configure(config);
    assert(synth.detected_input_frequency_hz() == 0.0F);
    std::array<float, 4096> bass_short_audio{};
    fill_sine(bass_short_audio, 23.125F, 0.5F);
    synth.process(bass_short_audio, 1U);
    assert(synth.detected_input_frequency_hz() == 0.0F);

    std::array<float, 8192> bass_audio{};
    fill_sine(bass_audio, 23.125F, 0.5F);
    synth.process(bass_audio, 1U);
    assert(synth.detected_input_frequency_hz() > 22.8F);
    assert(synth.detected_input_frequency_hz() < 23.5F);
}

void test_filter_and_stereo_pan() {
    auto high = single_voice(FractalSynthWaveform::Sine,
                             FractalSynthTracking::Off, 2000.0F);
    high.voices[0].level = 0.5F;
    high.voices[0].filter_frequency_hz = 18000.0F;
    synth_a.reset();
    synth_a.configure(high);
    std::array<float, 8192> high_audio{};
    synth_a.process(high_audio, 1U);
    const float high_rms = rms(high_audio);

    high.voices[0].filter_frequency_hz = 500.0F;
    synth_a.reset();
    synth_a.configure(high);
    std::array<float, 8192> low_audio{};
    synth_a.process(low_audio, 1U);
    assert(rms(low_audio) < high_rms * 0.2F);

    FractalThreeVoiceSynthConfig stereo_config;
    stereo_config.voices[0] = FractalSynthVoiceParameters{};
    stereo_config.voices[0].tracking = FractalSynthTracking::Off;
    stereo_config.voices[0].waveform = FractalSynthWaveform::Sine;
    stereo_config.voices[0].frequency_hz = 440.0F;
    stereo_config.voices[0].level = 0.5F;
    stereo_config.voices[0].pan = -1.0F;
    stereo_config.voices[1] = stereo_config.voices[0];
    stereo_config.voices[1].frequency_hz = 660.0F;
    stereo_config.voices[1].pan = 1.0F;
    stereo_config.voices[2].waveform = FractalSynthWaveform::Off;
    stereo_config.voices[2].tracking = FractalSynthTracking::Off;
    synth_a.reset();
    synth_a.configure(stereo_config);
    std::array<float, 4096> stereo{};
    synth_a.process(stereo, 2U);
    float left_energy = 0.0F;
    float right_energy = 0.0F;
    for (std::size_t frame = 0U; frame < stereo.size() / 2U; ++frame) {
        left_energy += std::abs(stereo[frame * 2U]);
        right_energy += std::abs(stereo[frame * 2U + 1U]);
    }
    assert(left_energy > 10.0F);
    assert(right_energy > 10.0F);
}

void test_noise_waveforms_are_finite_and_repeatable_after_reset() {
    for (const auto waveform : {FractalSynthWaveform::Random,
                                FractalSynthWaveform::WhiteNoise,
                                FractalSynthWaveform::PinkNoise}) {
        auto config = single_voice(waveform,
                                   FractalSynthTracking::Off, 220.0F);
        synth_a.reset();
        synth_b.reset();
        synth_a.configure(config);
        synth_b.configure(config);
        std::array<float, 2048> first{};
        std::array<float, 2048> second{};
        synth_a.process(first, 1U);
        synth_b.process(second, 1U);
        assert(first == second);
        for (const float sample : first) {
            assert(std::isfinite(sample));
        }
    }
}

void test_bounds_invalid_values_and_safe_layouts() {
    auto config = single_voice(FractalSynthWaveform::Sine);
    config.voices[0].tracking = static_cast<FractalSynthTracking>(99U);
    config.tracking_mode = static_cast<FractalSynthTrackingMode>(99U);
    config.voices[0].waveform = static_cast<FractalSynthWaveform>(99U);
    config.voices[0].frequency_hz = std::numeric_limits<float>::infinity();
    config.voices[0].shift_semitones = 99;
    config.voices[0].tune_cents = 1000.0F;
    config.voices[0].duty_cycle = std::numeric_limits<float>::quiet_NaN();
    config.voices[0].pan = -5.0F;
    config.voices[0].filter_frequency_hz = 500000.0F;
    config.voices[0].filter_q = -5.0F;
    config.voices[0].attack_ms = -10.0F;
    config.voices[0].level = 4.0F;
    synth_a.configure(config);
    const auto& bounded = synth_a.config().voices[0];
    assert(synth_a.config().tracking_mode == FractalSynthTrackingMode::Guitar);
    assert(bounded.tracking == FractalSynthTracking::Off);
    assert(bounded.waveform == FractalSynthWaveform::Off);
    assert(bounded.frequency_hz == 440.0F);
    assert(bounded.shift_semitones == 24);
    assert(bounded.tune_cents == 50.0F);
    assert(bounded.duty_cycle == 0.5F);
    assert(bounded.pan == -1.0F);
    assert(bounded.filter_frequency_hz <= kSampleRate * 0.45F);
    assert(bounded.filter_q == 0.25F);
    assert(bounded.attack_ms == 0.0F);
    assert(bounded.level == 1.0F);

    std::array<float, 32> unsupported{};
    unsupported.fill(0.25F);
    const auto original = unsupported;
    synth_a.process(unsupported, 3U);
    assert(unsupported == original);

    std::array<float, 32> invalid_audio{};
    invalid_audio.fill(std::numeric_limits<float>::quiet_NaN());
    synth_a.process(invalid_audio, 1U);
    for (const float sample : invalid_audio) {
        assert(std::isfinite(sample));
    }

    assert(low_rate_synth.memory_bytes() >= sizeof(low_rate_synth));
}

void test_block_output_level_bounds_smoothing_and_partitioning() {
    auto config = single_voice(FractalSynthWaveform::Sine,
                               FractalSynthTracking::Off);
    config.voices[0].level = 0.0F;
    config.voices[1].waveform = FractalSynthWaveform::Off;
    config.voices[2].waveform = FractalSynthWaveform::Off;

    std::array<float, 1200> unity_audio{};
    unity_audio.fill(0.25F);
    FractalThreeVoiceSynth unity(kSampleRate, config, 0x87654321U);
    unity.process(unity_audio, 1U);
    for (const float sample : unity_audio) {
        assert(sample == 0.25F);
    }

    constexpr float kTargetDb = -12.0F;
    constexpr std::size_t kRampFrames = 480U;
    const float expected_gain = std::pow(10.0F, kTargetDb / 20.0F);
    config.output_level_db = kTargetDb;
    std::array<float, 1200> whole_audio{};
    whole_audio.fill(0.25F);
    auto partitioned_audio = whole_audio;
    FractalThreeVoiceSynth whole(kSampleRate, config, 0x87654321U);
    FractalThreeVoiceSynth partitioned(kSampleRate, config, 0x87654321U);
    assert(whole.config().output_level_db == kTargetDb);
    whole.process(whole_audio, 1U);

    std::size_t offset = 0U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t frames = std::min(
            block_frames, partitioned_audio.size() - offset);
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset, frames), 1U);
        offset += frames;
        if (offset == partitioned_audio.size()) break;
    }
    if (offset < partitioned_audio.size()) {
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset,
                             partitioned_audio.size() - offset),
            1U);
    }
    assert(whole_audio == partitioned_audio);

    const float first_gain = 1.0F + (expected_gain - 1.0F) /
        static_cast<float>(kRampFrames);
    assert(std::abs(whole_audio[0] - 0.25F * first_gain) < 1.0e-6F);
    assert(std::abs(whole_audio[kRampFrames - 1U] -
                    0.25F * expected_gain) < 1.0e-6F);
    assert(std::abs(whole_audio.back() - 0.25F * expected_gain) < 1.0e-6F);

    config.output_level_db = 99.0F;
    whole.configure(config);
    assert(whole.config().output_level_db == 12.0F);
    config.output_level_db = -99.0F;
    whole.configure(config);
    assert(whole.config().output_level_db == -24.0F);
    config.output_level_db = std::numeric_limits<float>::quiet_NaN();
    whole.configure(config);
    assert(whole.config().output_level_db == 0.0F);
}

void test_project_mix_law_and_global_mix_offsets() {
    FractalThreeVoiceSynth default_configured(kSampleRate);
    assert(default_configured.config().mix == 0.5F);
    assert(default_configured.config().global_mix_enabled == false);
    assert(default_configured.config().global_mix_offset_percentage_points ==
           0.0F);

    auto base = single_voice(FractalSynthWaveform::Sawtooth,
                             FractalSynthTracking::Off, 330.0F);
    const auto dry_config = [&] {
        auto config = base;
        config.mix = 0.0F;
        return config;
    }();
    const auto wet_config = [&] {
        auto config = base;
        config.mix = 1.0F;
        return config;
    }();
    const auto midpoint_config = [&] {
        auto config = base;
        config.mix = 0.5F;
        return config;
    }();
    const auto quarter_config = [&] {
        auto config = base;
        config.mix = 0.25F;
        return config;
    }();
    const auto three_quarter_config = [&] {
        auto config = base;
        config.mix = 0.75F;
        return config;
    }();

    const auto dry = render_mono(dry_config);
    const auto wet = render_mono(wet_config);
    const auto midpoint = render_mono(midpoint_config);
    const auto quarter = render_mono(quarter_config);
    const auto three_quarter = render_mono(three_quarter_config);
    for (std::size_t i = 0U; i < midpoint.size(); ++i) {
        const double dry_sample = static_cast<double>(dry[i]);
        const double wet_sample = static_cast<double>(wet[i]);
        const float expected_midpoint = static_cast<float>(dry_sample + wet_sample);
        const float expected_quarter = static_cast<float>(dry_sample +
                                                          wet_sample * 0.5);
        const float expected_three_quarter = static_cast<float>(
            dry_sample * 0.5 + wet_sample);
        assert(std::abs(midpoint[i] - expected_midpoint) < 2.0e-7F);
        assert(std::abs(quarter[i] - expected_quarter) < 2.0e-7F);
        assert(std::abs(three_quarter[i] - expected_three_quarter) < 2.0e-7F);
    }

    // Global Mix is opt-in. A stored offset has no audible effect until enabled.
    auto disabled_offset = midpoint_config;
    disabled_offset.global_mix_offset_percentage_points = 21.0F;
    const auto disabled_output = render_mono(disabled_offset);
    assert(disabled_offset.global_mix_enabled == false);
    assert(disabled_offset.global_mix_offset_percentage_points == 21.0F);
    assert(disabled_output == midpoint);

    auto positive_offset = midpoint_config;
    positive_offset.global_mix_enabled = true;
    positive_offset.global_mix_offset_percentage_points = 20.0F;
    auto positive_equivalent = midpoint_config;
    positive_equivalent.mix = 0.7F;
    assert(render_mono(positive_offset) == render_mono(positive_equivalent));

    auto negative_offset = midpoint_config;
    negative_offset.global_mix_enabled = true;
    negative_offset.global_mix_offset_percentage_points = -20.0F;
    auto negative_equivalent = midpoint_config;
    negative_equivalent.mix = 0.3F;
    assert(render_mono(negative_offset) == render_mono(negative_equivalent));

    auto upper_clamp = midpoint_config;
    upper_clamp.mix = 0.8F;
    upper_clamp.global_mix_enabled = true;
    upper_clamp.global_mix_offset_percentage_points = 50.0F;
    auto wet_endpoint = midpoint_config;
    wet_endpoint.mix = 1.0F;
    assert(render_mono(upper_clamp) == render_mono(wet_endpoint));

    auto lower_clamp = midpoint_config;
    lower_clamp.mix = 0.2F;
    lower_clamp.global_mix_enabled = true;
    lower_clamp.global_mix_offset_percentage_points = -50.0F;
    auto dry_endpoint = midpoint_config;
    dry_endpoint.mix = 0.0F;
    assert(render_mono(lower_clamp) == render_mono(dry_endpoint));

    FractalThreeVoiceSynth normalized(kSampleRate);
    auto invalid = midpoint_config;
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.global_mix_enabled = true;
    invalid.global_mix_offset_percentage_points =
        std::numeric_limits<float>::quiet_NaN();
    normalized.configure(invalid);
    assert(normalized.config().mix == 0.5F);
    assert(normalized.config().global_mix_offset_percentage_points == 0.0F);
    assert(render_mono(invalid) == midpoint);

    invalid.mix = std::numeric_limits<float>::infinity();
    invalid.global_mix_offset_percentage_points =
        std::numeric_limits<float>::infinity();
    normalized.configure(invalid);
    assert(normalized.config().mix == 0.5F);
    assert(normalized.config().global_mix_offset_percentage_points == 0.0F);
    assert(render_mono(invalid) == midpoint);
    invalid.mix = -std::numeric_limits<float>::infinity();
    invalid.global_mix_offset_percentage_points =
        -std::numeric_limits<float>::infinity();
    normalized.configure(invalid);
    assert(normalized.config().mix == 0.5F);
    assert(normalized.config().global_mix_offset_percentage_points == 0.0F);
    assert(render_mono(invalid) == midpoint);

    invalid = midpoint_config;
    invalid.mix = 4.0F;
    normalized.configure(invalid);
    assert(normalized.config().mix == 1.0F);
    invalid.mix = -4.0F;
    normalized.configure(invalid);
    assert(normalized.config().mix == 0.0F);

    auto over_range = midpoint_config;
    over_range.global_mix_enabled = true;
    over_range.global_mix_offset_percentage_points = 90.0F;
    normalized.configure(over_range);
    assert(normalized.config().global_mix_offset_percentage_points == 50.0F);
    auto under_range = midpoint_config;
    under_range.global_mix_enabled = true;
    under_range.global_mix_offset_percentage_points = -90.0F;
    normalized.configure(under_range);
    assert(normalized.config().global_mix_offset_percentage_points == -50.0F);

    // The same midpoint law holds for the original stereo path.
    std::array<float, 512> stereo_input{};
    for (std::size_t frame = 0U; frame < stereo_input.size() / 2U; ++frame) {
        stereo_input[frame * 2U] = 0.1F;
        stereo_input[frame * 2U + 1U] = -0.08F;
    }
    auto stereo_midpoint_config = midpoint_config;
    auto stereo_dry_config = midpoint_config;
    auto stereo_wet_config = midpoint_config;
    stereo_dry_config.mix = 0.0F;
    stereo_wet_config.mix = 1.0F;
    FractalThreeVoiceSynth stereo_midpoint(kSampleRate, stereo_midpoint_config,
                                           0x24681357U);
    FractalThreeVoiceSynth stereo_dry(kSampleRate, stereo_dry_config,
                                      0x24681357U);
    FractalThreeVoiceSynth stereo_wet(kSampleRate, stereo_wet_config,
                                      0x24681357U);
    auto stereo = stereo_input;
    auto stereo_dry_audio = stereo_input;
    auto stereo_wet_audio = stereo_input;
    stereo_midpoint.process(stereo, 2U);
    stereo_dry.process(stereo_dry_audio, 2U);
    stereo_wet.process(stereo_wet_audio, 2U);
    for (std::size_t i = 0U; i < stereo.size(); ++i) {
        const float expected = static_cast<float>(
            static_cast<double>(stereo_dry_audio[i]) +
            static_cast<double>(stereo_wet_audio[i]));
        assert(std::abs(stereo[i] - expected) < 2.0e-7F);
    }
}

void test_mix_reset_partition_continuity() {
    auto config = single_voice(FractalSynthWaveform::Square,
                               FractalSynthTracking::Off);
    config.voices[0].attack_ms = 2.0F;
    config.mix = 0.36F;
    config.global_mix_enabled = true;
    config.global_mix_offset_percentage_points = 17.0F;

    std::array<float, 2400> input{};
    fill_sine(input, 220.0F, 0.4F);
    auto whole_audio = input;
    auto partitioned_audio = input;
    FractalThreeVoiceSynth whole(kSampleRate, config, 0x55aa33ccU);
    FractalThreeVoiceSynth partitioned(kSampleRate, config, 0x55aa33ccU);
    whole.process(whole_audio, 1U);

    std::size_t offset = 0U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t frames = std::min(
            block_frames, partitioned_audio.size() - offset);
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset, frames), 1U);
        offset += frames;
        if (offset == partitioned_audio.size()) break;
    }
    if (offset < partitioned_audio.size()) {
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset,
                             partitioned_audio.size() - offset),
            1U);
    }
    assert(whole_audio == partitioned_audio);

    whole.reset();
    auto reset_audio = input;
    whole.process(reset_audio, 1U);
    assert(whole_audio == reset_audio);
}

void test_balance_center_hard_edges_mono_and_bounds() {
    FractalThreeVoiceSynth default_synth(kSampleRate);
    assert(default_synth.config().balance == 0.0F);

    FractalThreeVoiceSynthConfig dry_config;
    dry_config.voices[0].waveform = FractalSynthWaveform::Off;
    dry_config.voices[1].waveform = FractalSynthWaveform::Off;
    dry_config.voices[2].waveform = FractalSynthWaveform::Off;
    dry_config.mix = 0.5F;

    std::array<float, 2048> stereo_input{};
    for (std::size_t frame = 0U; frame < stereo_input.size() / 2U; ++frame) {
        stereo_input[frame * 2U] = 0.2F * std::sin(
            kPi * 2.0F * 220.0F * static_cast<float>(frame) / kSampleRate);
        stereo_input[frame * 2U + 1U] = -0.15F * std::sin(
            kPi * 2.0F * 330.0F * static_cast<float>(frame) / kSampleRate);
    }

    auto centered_audio = stereo_input;
    FractalThreeVoiceSynth centered(kSampleRate, dry_config);
    centered.process(centered_audio, 2U);
    // At center, the new control preserves the old dry output exactly.
    assert(centered_audio == stereo_input);

    auto left_config = dry_config;
    left_config.balance = -100.0F;
    FractalThreeVoiceSynth left(kSampleRate, left_config);
    auto left_audio = stereo_input;
    left.process(left_audio, 2U);
    auto right_config = dry_config;
    right_config.balance = 100.0F;
    FractalThreeVoiceSynth right(kSampleRate, right_config);
    auto right_audio = stereo_input;
    right.process(right_audio, 2U);
    for (std::size_t frame = 0U; frame < stereo_input.size() / 2U; ++frame) {
        const std::size_t index = frame * 2U;
        assert(left_audio[index] == centered_audio[index]);
        assert(left_audio[index + 1U] == 0.0F);
        assert(right_audio[index] == 0.0F);
        assert(right_audio[index + 1U] == centered_audio[index + 1U]);
    }

    auto mono_center_config = dry_config;
    auto mono_left_config = dry_config;
    mono_left_config.balance = -100.0F;
    std::array<float, 512> mono_center{};
    mono_center.fill(0.25F);
    auto mono_left = mono_center;
    FractalThreeVoiceSynth mono_center_synth(kSampleRate, mono_center_config);
    FractalThreeVoiceSynth mono_left_synth(kSampleRate, mono_left_config);
    mono_center_synth.process(mono_center, 1U);
    mono_left_synth.process(mono_left, 1U);
    assert(mono_left == mono_center);

    auto normalized = dry_config;
    normalized.balance = 150.0F;
    FractalThreeVoiceSynth bounded_synth(kSampleRate, normalized);
    assert(bounded_synth.config().balance == 100.0F);
    normalized.balance = -150.0F;
    bounded_synth.configure(normalized);
    assert(bounded_synth.config().balance == -100.0F);
    normalized.balance = std::numeric_limits<float>::quiet_NaN();
    bounded_synth.configure(normalized);
    assert(bounded_synth.config().balance == 0.0F);
    normalized.balance = std::numeric_limits<float>::infinity();
    bounded_synth.configure(normalized);
    assert(bounded_synth.config().balance == 0.0F);
}

void test_balance_affects_wet_stereo_and_partition_reset_continuity() {
    auto wet_config = single_voice(FractalSynthWaveform::Sawtooth,
                                   FractalSynthTracking::Off, 330.0F);
    wet_config.mix = 1.0F;
    std::array<float, 2048> silence{};

    FractalThreeVoiceSynth centered(kSampleRate, wet_config, 0x4a71c2d3U);
    auto center_audio = silence;
    centered.process(center_audio, 2U);

    auto right_balance_config = wet_config;
    right_balance_config.balance = 100.0F;
    FractalThreeVoiceSynth right_balance(
        kSampleRate, right_balance_config, 0x4a71c2d3U);
    auto right_audio = silence;
    right_balance.process(right_audio, 2U);

    auto left_balance_config = wet_config;
    left_balance_config.balance = -100.0F;
    FractalThreeVoiceSynth left_balance(
        kSampleRate, left_balance_config, 0x4a71c2d3U);
    auto left_audio = silence;
    left_balance.process(left_audio, 2U);
    for (std::size_t frame = 0U; frame < center_audio.size() / 2U; ++frame) {
        const std::size_t index = frame * 2U;
        assert(right_audio[index] == 0.0F);
        assert(right_audio[index + 1U] == center_audio[index + 1U]);
        assert(left_audio[index] == center_audio[index]);
        assert(left_audio[index + 1U] == 0.0F);
    }

    auto partition_config = single_voice(FractalSynthWaveform::Square,
                                         FractalSynthTracking::Off, 110.0F);
    partition_config.mix = 0.37F;
    partition_config.balance = -42.5F;
    std::array<float, 4096> whole_audio{};
    for (std::size_t frame = 0U; frame < whole_audio.size() / 2U; ++frame) {
        whole_audio[frame * 2U] = 0.3F * std::sin(
            kPi * 2.0F * 165.0F * static_cast<float>(frame) / kSampleRate);
        whole_audio[frame * 2U + 1U] = 0.2F * std::sin(
            kPi * 2.0F * 220.0F * static_cast<float>(frame) / kSampleRate);
    }
    auto partitioned_audio = whole_audio;
    FractalThreeVoiceSynth whole(kSampleRate, partition_config, 0x0badc0deU);
    FractalThreeVoiceSynth partitioned(kSampleRate, partition_config,
                                       0x0badc0deU);
    whole.process(whole_audio, 2U);

    std::size_t offset_frames = 0U;
    const std::size_t total_frames = partitioned_audio.size() / 2U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t frames = std::min(
            block_frames, total_frames - offset_frames);
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset_frames * 2U,
                             frames * 2U),
            2U);
        offset_frames += frames;
        if (offset_frames == total_frames) break;
    }
    if (offset_frames < total_frames) {
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset_frames * 2U,
                             (total_frames - offset_frames) * 2U),
            2U);
    }
    assert(whole_audio == partitioned_audio);

    whole.reset();
    auto reset_audio = std::array<float, 4096>{};
    for (std::size_t frame = 0U; frame < reset_audio.size() / 2U; ++frame) {
        reset_audio[frame * 2U] = 0.3F * std::sin(
            kPi * 2.0F * 165.0F * static_cast<float>(frame) / kSampleRate);
        reset_audio[frame * 2U + 1U] = 0.2F * std::sin(
            kPi * 2.0F * 220.0F * static_cast<float>(frame) / kSampleRate);
    }
    whole.process(reset_audio, 2U);
    assert(whole_audio == reset_audio);
}

void test_process_does_not_allocate() {
    auto config = single_voice(FractalSynthWaveform::Sawtooth,
                               FractalSynthTracking::PitchAndEnvelope);
    config.output_level_db = -6.0F;
    config.mix = 0.42F;
    config.global_mix_enabled = true;
    config.global_mix_offset_percentage_points = -12.0F;
    synth_a.reset();
    synth_a.configure(config);
    std::array<float, 4096> audio{};
    fill_sine(audio, 220.0F, 0.5F);
    allocation_count.store(0U, std::memory_order_relaxed);
    synth_a.process(audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    for (const float sample : audio) {
        assert(std::isfinite(sample));
    }

    config.tracking_mode = FractalSynthTrackingMode::Guitar;
    config.balance = -63.5F;
    synth_a.reset();
    synth_a.configure(config);
    std::array<float, 2048> stereo_audio{};
    for (std::size_t frame = 0U; frame < stereo_audio.size() / 2U; ++frame) {
        const float sample = 0.4F * std::sin(
            kPi * 2.0F * 220.0F * static_cast<float>(frame) / kSampleRate);
        stereo_audio[frame * 2U] = sample;
        stereo_audio[frame * 2U + 1U] = sample;
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    synth_a.process(stereo_audio, 2U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    for (const float sample : stereo_audio) {
        assert(std::isfinite(sample));
    }

    config.tracking_mode = FractalSynthTrackingMode::Bass;
    synth_a.reset();
    synth_a.configure(config);
    fill_sine(audio, 23.125F, 0.5F);
    allocation_count.store(0U, std::memory_order_relaxed);
    synth_a.process(audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    for (const float sample : audio) {
        assert(std::isfinite(sample));
    }
}

void test_bypass_mode_thru_and_mute() {
    FractalThreeVoiceSynthConfig config;
    FractalThreeVoiceSynth synth(kSampleRate, config);
    const std::array<float, 8> original{
        0.25F, -0.5F, 0.75F, -1.0F, 0.125F, -0.25F, 0.375F, -0.625F};

    auto audio = original;
    synth.process_bypassed(audio, 2U);
    assert(audio == original);

    config.bypass_mode = FractalSynthBypassMode::Mute;
    synth.configure(config);
    audio = original;
    allocation_count.store(0U, std::memory_order_relaxed);
    synth.process_bypassed(audio, 2U);
    assert(std::all_of(audio.begin(), audio.end(), [](const float sample) {
        return sample == 0.0F;
    }));
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);

    audio = original;
    synth.process_bypassed(audio, 3U);
    assert(audio == original);

    config.bypass_mode = static_cast<FractalSynthBypassMode>(99U);
    synth.configure(config);
    assert(synth.config().bypass_mode == FractalSynthBypassMode::Thru);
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
    test_manual_frequency_shift_tuning_and_waveforms();
    test_tracker_pitch_env_only_and_quantize();
    test_guitar_default_and_bass_tracking_range();
    test_bass_detector_initial_onset_latency();
    test_bass_short_frame_low_notes_attack_and_chord_behavior();
    test_off_waveform_skips_voice_work_and_keeps_shared_tracking();
    test_pitch_diagnostics_idle_without_pitch_tracking_voices();
    test_filter_and_stereo_pan();
    test_noise_waveforms_are_finite_and_repeatable_after_reset();
    test_bounds_invalid_values_and_safe_layouts();
    test_block_output_level_bounds_smoothing_and_partitioning();
    test_project_mix_law_and_global_mix_offsets();
    test_mix_reset_partition_continuity();
    test_balance_center_hard_edges_mono_and_bounds();
    test_balance_affects_wet_stereo_and_partition_reset_continuity();
    test_process_does_not_allocate();
    test_bypass_mode_thru_and_mute();
    std::fprintf(stdout, "All TabletFX three-voice synth tests passed.\n");
    return 0;
}
