#include "tabletfx/effects/mono_guitar_synth.hpp"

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

using tabletfx::effects::MonoGuitarSynth;
using tabletfx::effects::MonoGuitarSynthConfig;
using tabletfx::effects::MonoGuitarSynthWaveform;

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

std::atomic<std::size_t> allocation_count{0};

constexpr float kSampleRate = 48000.0F;
constexpr float kPi = 3.14159265358979323846F;

// Keep the fixed-size pitch trackers out of the comparatively small test stack.
MonoGuitarSynth oscillator_test(kSampleRate);
MonoGuitarSynth envelope_test(kSampleRate);
MonoGuitarSynth whole_block(kSampleRate);
MonoGuitarSynth split_blocks(kSampleRate);
MonoGuitarSynth configuration_transition_test(kSampleRate);
MonoGuitarSynth low_sample_rate_test(8000.0F);

void require_finite(const std::span<const float> samples) {
    for (const float sample : samples) {
        assert(std::isfinite(sample));
    }
}

void fill_sine(std::span<float> samples, float frequency_hz,
               float amplitude, float start_frame = 0.0F) {
    for (std::size_t i = 0; i < samples.size(); ++i) {
        const float phase = 2.0F * kPi * frequency_hz *
                            (start_frame + static_cast<float>(i)) /
                            kSampleRate;
        samples[i] = amplitude * std::sin(phase);
    }
}

float estimate_positive_crossing_hz(std::span<const float> samples,
                                    float sample_rate) {
    double first_crossing = -1.0;
    double last_crossing = -1.0;
    std::size_t crossings = 0;
    for (std::size_t i = 1; i < samples.size(); ++i) {
        const float before = samples[i - 1U];
        const float after = samples[i];
        if (before <= 0.0F && after > 0.0F) {
            const double fraction = -static_cast<double>(before) /
                static_cast<double>(after - before);
            const double crossing = static_cast<double>(i - 1U) + fraction;
            if (crossings == 0U) {
                first_crossing = crossing;
            }
            last_crossing = crossing;
            ++crossings;
        }
    }
    if (crossings < 2U || !(last_crossing > first_crossing)) {
        return 0.0F;
    }
    return static_cast<float>(
        static_cast<double>(crossings - 1U) * sample_rate /
        (last_crossing - first_crossing));
}

float estimate_harmonic_amplitude(std::span<const float> samples,
                                  float sample_rate, float frequency_hz) {
    double in_phase = 0.0;
    double quadrature = 0.0;
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        const double angle = 2.0 * static_cast<double>(kPi) *
            static_cast<double>(frequency_hz) *
            static_cast<double>(index) / static_cast<double>(sample_rate);
        in_phase += static_cast<double>(samples[index]) * std::cos(angle);
        quadrature -= static_cast<double>(samples[index]) * std::sin(angle);
    }
    return static_cast<float>(2.0 * std::hypot(in_phase, quadrature) /
                              static_cast<double>(samples.size()));
}

float positive_fraction(std::span<const float> samples) {
    std::size_t positive = 0U;
    for (const float sample : samples) {
        positive += sample > 0.0F ? 1U : 0U;
    }
    return static_cast<float>(positive) /
           static_cast<float>(samples.size());
}

struct WaveStats {
    float peak = 0.0F;
    float rms = 0.0F;
};

WaveStats wave_stats(std::span<const float> samples) {
    double squares = 0.0;
    float peak = 0.0F;
    for (const float sample : samples) {
        peak = std::max(peak, std::abs(sample));
        squares += static_cast<double>(sample) * sample;
    }
    return {peak, static_cast<float>(std::sqrt(
        squares / static_cast<double>(samples.size())))};
}

MonoGuitarSynthConfig clean_synth_config() {
    MonoGuitarSynthConfig config;
    config.waveform = MonoGuitarSynthWaveform::Sine;
    config.mix = 1.0F;
    config.level = 0.8F;
    config.gate_threshold_db = -60.0F;
    config.attack_ms = 0.0F;
    config.release_ms = 100.0F;
    config.portamento_ms = 0.0F;
    return config;
}

void test_oscillator_waveforms_and_tuning() {
    constexpr std::size_t kFrames = 16384;
    constexpr std::size_t kAnalysisStart = 4096;
    constexpr std::size_t kAnalysisFrames = 8192;
    constexpr float kInputFrequency = 220.0F;
    std::array<float, kFrames> guitar{};
    std::array<float, kFrames> audio{};
    fill_sine(guitar, kInputFrequency, 0.25F);

    const std::array<MonoGuitarSynthWaveform, 4> waveforms{
        MonoGuitarSynthWaveform::Sine,
        MonoGuitarSynthWaveform::Triangle,
        MonoGuitarSynthWaveform::Sawtooth,
        MonoGuitarSynthWaveform::Square,
    };
    std::array<WaveStats, 4> stats{};
    for (std::size_t index = 0; index < waveforms.size(); ++index) {
        auto config = clean_synth_config();
        config.waveform = waveforms[index];
        oscillator_test.configure(config);
        oscillator_test.reset();
        audio = guitar;
        oscillator_test.process(audio, 1U);
        require_finite(audio);

        const std::span<const float> steady(
            audio.data() + kAnalysisStart, kAnalysisFrames);
        const float measured_hz = estimate_positive_crossing_hz(
            steady, kSampleRate);
        assert(measured_hz > 0.0F);
        assert(std::abs(measured_hz - kInputFrequency) < 3.0F);
        stats[index] = wave_stats(steady);
        assert(stats[index].rms > 0.2F);
        assert(stats[index].peak > 0.35F);
    }

    const float sine_crest = stats[0].peak / stats[0].rms;
    const float triangle_crest = stats[1].peak / stats[1].rms;
    const float square_crest = stats[3].peak / stats[3].rms;
    assert(sine_crest > 1.3F && sine_crest < 1.5F);
    assert(triangle_crest > 1.6F && triangle_crest < 1.85F);
    assert(square_crest > 0.9F && square_crest < 1.2F);
    assert(stats[2].peak / stats[2].rms > 1.35F);
    assert(oscillator_test.detected_input_frequency_hz() > 0.0F);
    assert(oscillator_test.pitch_response_latency_samples() == 1024U);
    assert(std::abs(oscillator_test.pitch_response_latency_ms() - 21.3333F) <
           0.02F);
}

void test_pwm_waveform_modulates_pulse_width_without_changing_tuning() {
    constexpr std::size_t kFrames = 48000U;
    constexpr std::size_t kEarlyStart = 4800U;
    constexpr std::size_t kLateStart = 36000U;
    constexpr std::size_t kWindowFrames = 7200U;
    constexpr float kInputFrequency = 220.0F;
    std::array<float, kFrames> guitar{};
    std::array<float, kFrames> audio{};
    fill_sine(guitar, kInputFrequency, 0.25F);

    auto config = clean_synth_config();
    config.waveform = MonoGuitarSynthWaveform::Square;
    oscillator_test.configure(config);
    oscillator_test.reset();
    audio = guitar;
    oscillator_test.process(audio, 1U);
    const float square_early = positive_fraction(
        std::span<const float>(audio).subspan(kEarlyStart, kWindowFrames));
    const float square_late = positive_fraction(
        std::span<const float>(audio).subspan(kLateStart, kWindowFrames));
    assert(square_early > 0.47F && square_early < 0.53F);
    assert(square_late > 0.47F && square_late < 0.53F);
    assert(std::abs(square_early - square_late) < 0.025F);

    config.waveform = MonoGuitarSynthWaveform::PulseWidthModulated;
    oscillator_test.configure(config);
    oscillator_test.reset();
    audio = guitar;
    oscillator_test.process(audio, 1U);
    require_finite(audio);
    const float pwm_early = positive_fraction(
        std::span<const float>(audio).subspan(kEarlyStart, kWindowFrames));
    const float pwm_late = positive_fraction(
        std::span<const float>(audio).subspan(kLateStart, kWindowFrames));
    assert(pwm_early > 0.27F && pwm_early < 0.46F);
    assert(pwm_late > 0.54F && pwm_late < 0.73F);
    assert(pwm_late - pwm_early > 0.15F);
    assert(std::abs(estimate_positive_crossing_hz(
        std::span<const float>(audio).subspan(12000U, 24000U), kSampleRate) -
        kInputFrequency) < 3.0F);
}

void test_four_operator_voices() {
    std::array<float, 16384> input{}, previous{};
    fill_sine(input, 220.0F, 0.25F);
    auto config = clean_synth_config();
    const auto bytes = oscillator_test.memory_bytes();
    for (const auto voice : {MonoGuitarSynthWaveform::FmKeys,
                             MonoGuitarSynthWaveform::FmBass,
                             MonoGuitarSynthWaveform::FmBell}) {
        config.waveform = voice;
        oscillator_test.configure(config);
        oscillator_test.reset();
        auto audio = input;
        allocation_count.store(0U, std::memory_order_relaxed);
        oscillator_test.process(audio, 1U);
        assert(allocation_count.load(std::memory_order_relaxed) == 0U);
        require_finite(audio);
        const auto steady = std::span<const float>(audio).subspan(8192);
        const auto stats = wave_stats(steady);
        assert(stats.peak <= 0.81F && stats.rms > 0.1F);
        assert(estimate_harmonic_amplitude(steady, kSampleRate, 220.0F) > 0.12F);
        assert(oscillator_test.memory_bytes() == bytes);
        assert(audio != previous);
        previous = audio;
        config.waveform = MonoGuitarSynthWaveform::Sine;
        oscillator_test.configure(config);
        std::array<float, 256> transition{};
        fill_sine(transition, 220.0F, 0.25F, static_cast<float>(input.size()));
        oscillator_test.process(transition, 1U);
        assert(std::abs(transition.front() - audio.back()) < 0.05F);
    }
    std::printf("Tracked FM state: %zu bytes\n", bytes);
}

void test_configurable_four_operator_mode() {
    constexpr std::size_t kFrames = 8192U;
    std::array<float, kFrames> guitar{};
    std::array<float, kFrames> reference{};
    fill_sine(guitar, 220.0F, 0.25F);
    auto config = clean_synth_config();
    config.waveform = MonoGuitarSynthWaveform::FmFourOperator;
    config.fm_index = 2.25F;
    config.fm_operator_ratios = {1.0F, 1.5F, 2.0F, 3.0F};
    config.fm_operator_levels = {1.0F, 0.75F, 0.5F, 0.25F};
    config.fm_operator_feedback = {0.1F, 0.2F, 0.3F, 0.4F};
    const std::size_t bytes = oscillator_test.memory_bytes();
    std::array<float, 12U> signatures{};
    for (std::uint8_t algorithm = 0U; algorithm < signatures.size(); ++algorithm) {
        config.fm_algorithm = algorithm;
        oscillator_test.configure(config);
        oscillator_test.reset();
        auto audio = guitar;
        allocation_count.store(0U, std::memory_order_relaxed);
        oscillator_test.process(audio, 1U);
        assert(allocation_count.load(std::memory_order_relaxed) == 0U);
        require_finite(audio);
        const auto steady = std::span<const float>(audio).subspan(4096U);
        const auto stats = wave_stats(steady);
        assert(stats.rms > 0.01F && stats.peak <= 0.81F);
        signatures[algorithm] = estimate_harmonic_amplitude(
            steady, kSampleRate, 220.0F) +
            0.7F * estimate_harmonic_amplitude(
                steady, kSampleRate, 440.0F) +
            0.4F * estimate_harmonic_amplitude(
                steady, kSampleRate, 660.0F) +
            0.2F * estimate_harmonic_amplitude(
                steady, kSampleRate, 880.0F);
        assert(oscillator_test.memory_bytes() == bytes);
        if (algorithm == 0U) {
            reference = audio;
        } else {
            double difference = 0.0;
            for (std::size_t frame = 4096U; frame < kFrames; ++frame) {
                const double delta = static_cast<double>(audio[frame]) -
                                     static_cast<double>(reference[frame]);
                difference += std::abs(delta);
            }
            assert(difference > 1.0);
        }
    }
    for (std::size_t left = 0U; left < signatures.size(); ++left) {
        for (std::size_t right = left + 1U; right < signatures.size(); ++right) {
            assert(std::abs(signatures[left] - signatures[right]) > 1.0e-5F);
        }
    }

    config.fm_algorithm = 255U;
    config.fm_index = 20.0F;
    config.fm_operator_ratios = {-1.0F, 0.0F, 100.0F, 1.0F};
    config.fm_operator_levels = {-1.0F, 0.5F, 1.5F, 0.25F};
    config.fm_operator_feedback = {-1.0F, 0.5F, 1.0F, 0.75F};
    oscillator_test.configure(config);
    assert(oscillator_test.config().fm_algorithm == 11U);
    assert(oscillator_test.config().fm_index == 4.0F);
    assert((oscillator_test.config().fm_operator_ratios ==
            std::array<float, 4U>{0.25F, 0.25F, 8.0F, 1.0F}));
    assert((oscillator_test.config().fm_operator_levels ==
            std::array<float, 4U>{0.0F, 0.5F, 1.0F, 0.25F}));
    assert((oscillator_test.config().fm_operator_feedback ==
            std::array<float, 4U>{0.0F, 0.5F, 0.75F, 0.75F}));

    config.fm_algorithm = 4U;
    config.fm_index = 1.5F;
    config.fm_operator_ratios = {1.0F, 2.0F, 3.0F, 4.0F};
    config.fm_operator_levels = {1.0F, 0.75F, 0.5F, 0.25F};
    config.fm_operator_feedback = {0.0F, 0.0F, 0.0F, 0.0F};
    oscillator_test.configure(config);
    oscillator_test.reset();
    auto first = guitar;
    oscillator_test.process(first, 1U);
    oscillator_test.reset();
    auto repeated = guitar;
    oscillator_test.process(repeated, 1U);
    assert(first == repeated);
    std::printf("Configurable four-operator state: %zu bytes\n", bytes);
}

void test_organ_partial_mode_and_nyquist_bounds() {
    constexpr std::size_t kFrames = 48000U;
    constexpr std::size_t kAnalysisStart = 24000U;
    constexpr float kInputFrequency = 220.0F;
    std::array<float, kFrames> guitar{};
    std::array<float, kFrames> audio{};
    fill_sine(guitar, kInputFrequency, 0.25F);

    auto config = clean_synth_config();
    config.waveform = MonoGuitarSynthWaveform::AdditiveOrgan;
    oscillator_test.configure(config);
    oscillator_test.reset();
    audio = guitar;
    allocation_count.store(0U, std::memory_order_relaxed);
    oscillator_test.process(audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    require_finite(audio);
    const float tracked_frequency =
        oscillator_test.detected_input_frequency_hz();
    assert(tracked_frequency > 215.0F && tracked_frequency < 225.0F);
    const auto steady = std::span<const float>(audio).subspan(kAnalysisStart);
    const float fundamental = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency);
    const float second = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency * 2.0F);
    const float third = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency * 3.0F);
    const float fourth = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency * 4.0F);
    const float sixth = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency * 6.0F);
    const float eighth = estimate_harmonic_amplitude(
        steady, kSampleRate, tracked_frequency * 8.0F);
    assert(fundamental > 0.2F);
    assert(second / fundamental > 0.30F && second / fundamental < 0.50F);
    assert(third / fundamental > 0.16F && third / fundamental < 0.30F);
    assert(fourth / fundamental > 0.09F && fourth / fundamental < 0.20F);
    assert(sixth / fundamental > 0.06F && sixth / fundamental < 0.13F);
    assert(eighth / fundamental > 0.03F && eighth / fundamental < 0.09F);
    assert(wave_stats(steady).peak <= 0.81F);

    constexpr float kLowRate = 8000.0F;
    constexpr float kLowRateInput = 900.0F;
    constexpr std::size_t kLowRateFrames = 16384U;
    constexpr std::size_t kLowRateAnalysisFrames = 7200U;
    std::array<float, kLowRateFrames> low_rate_guitar{};
    std::array<float, kLowRateFrames> low_rate_audio{};
    for (std::size_t index = 0U; index < low_rate_guitar.size(); ++index) {
        const float phase = 2.0F * kPi * kLowRateInput *
                            static_cast<float>(index) / kLowRate;
        low_rate_guitar[index] = 0.25F * std::sin(phase);
    }
    low_sample_rate_test.configure(config);
    low_sample_rate_test.reset();
    low_rate_audio = low_rate_guitar;
    low_sample_rate_test.process(low_rate_audio, 1U);
    require_finite(low_rate_audio);
    const float low_rate_frequency =
        low_sample_rate_test.detected_input_frequency_hz();
    assert(low_rate_frequency > 890.0F && low_rate_frequency < 910.0F);
    const auto low_rate_steady = std::span<const float>(low_rate_audio).subspan(
        low_rate_audio.size() - kLowRateAnalysisFrames);
    const float aliased_sixth = estimate_harmonic_amplitude(
        low_rate_steady, kLowRate,
        kLowRate - low_rate_frequency * 6.0F);
    const float aliased_eighth = estimate_harmonic_amplitude(
        low_rate_steady, kLowRate,
        kLowRate - low_rate_frequency * 8.0F);
    assert(aliased_sixth < 0.02F && aliased_eighth < 0.02F);
}

void test_envelope_gate_attack_and_release() {
    constexpr std::size_t kFrames = 8192;
    constexpr std::size_t kFirstChunk = 4096;
    std::array<float, kFrames> guitar{};
    std::array<float, kFrames> audio{};
    std::array<float, kFrames> silence{};
    fill_sine(guitar, 220.0F, 0.25F);

    auto config = clean_synth_config();
    config.attack_ms = 60.0F;
    config.release_ms = 120.0F;
    envelope_test.configure(config);
    envelope_test.reset();
    audio = guitar;
    envelope_test.process(std::span<float>(audio.data(), kFirstChunk), 1U);
    const float attack_level = envelope_test.envelope();
    assert(attack_level > 0.2F && attack_level < 0.85F);

    std::copy(guitar.begin() + static_cast<std::ptrdiff_t>(kFirstChunk),
              guitar.end(), audio.begin());
    envelope_test.process(std::span<float>(audio.data(), kFrames - kFirstChunk),
                          1U);
    const float sustained_level = envelope_test.envelope();
    assert(sustained_level > attack_level);
    assert(sustained_level > 0.8F);

    envelope_test.process(silence, 1U);
    const float early_release = envelope_test.envelope();
    assert(early_release < sustained_level);
    assert(early_release > 0.1F);
    silence.fill(0.0F);
    envelope_test.process(silence, 1U);
    const float late_release = envelope_test.envelope();
    assert(late_release < early_release);
    assert(late_release < 0.1F);
    require_finite(silence);
}

void test_silence_noise_and_finite_recovery() {
    constexpr std::size_t kFrames = 8192;
    std::array<float, kFrames> audio{};
    std::array<float, kFrames> noise{};

    auto config = clean_synth_config();
    config.attack_ms = 0.0F;
    config.release_ms = 0.0F;
    oscillator_test.configure(config);
    oscillator_test.reset();
    oscillator_test.process(audio, 1U);
    assert(oscillator_test.envelope() == 0.0F);
    for (float sample : audio) {
        assert(std::abs(sample) < 1.0e-7F);
    }

    std::uint32_t state = 0x91e10da5U;
    for (float& sample : noise) {
        state = state * 1664525U + 1013904223U;
        const float unit = static_cast<float>((state >> 8U) & 0x00ffffffU) /
                           16777215.0F;
        sample = (2.0F * unit - 1.0F) * 0.05F;
    }
    oscillator_test.reset();
    oscillator_test.process(noise, 1U);
    assert(oscillator_test.detected_input_frequency_hz() == 0.0F);
    assert(oscillator_test.envelope() == 0.0F);
    for (float sample : noise) {
        assert(std::abs(sample) < 1.0e-7F);
    }

    config.mix = 0.0F;
    oscillator_test.configure(config);
    oscillator_test.reset();
    std::array<float, 64> exceptional{};
    exceptional.fill(1.0e30F);
    exceptional[3] = std::numeric_limits<float>::quiet_NaN();
    exceptional[9] = std::numeric_limits<float>::infinity();
    exceptional[17] = -std::numeric_limits<float>::infinity();
    oscillator_test.process(exceptional, 1U);
    require_finite(exceptional);
    for (float sample : exceptional) {
        assert(std::abs(sample) <= 1000000.0F);
    }
}

void test_block_partition_invariance() {
    constexpr std::size_t kFrames = 4096;
    constexpr std::array<std::size_t, 7> chunks{
        1U, 17U, 127U, 3U, 256U, 61U, 5U};
    std::array<float, kFrames> input{};
    std::array<float, kFrames> whole{};
    std::array<float, kFrames> split{};
    fill_sine(input, 220.0F, 0.2F);

    auto config = clean_synth_config();
    config.portamento_ms = 15.0F;
    whole_block.configure(config);
    split_blocks.configure(config);
    whole_block.reset();
    split_blocks.reset();
    whole = input;
    split = input;
    whole_block.process(whole, 1U);

    std::size_t offset = 0;
    std::size_t chunk_index = 0;
    while (offset < kFrames) {
        const std::size_t count = std::min(
            chunks[chunk_index++ % chunks.size()], kFrames - offset);
        split_blocks.process(
            std::span<float>(split.data() + offset, count), 1U);
        offset += count;
    }

    require_finite(whole);
    require_finite(split);
    for (std::size_t i = 0; i < kFrames; ++i) {
        assert(std::abs(whole[i] - split[i]) < 1.0e-6F);
    }
    assert(whole_block.detected_input_frequency_hz() > 0.0F);
    assert(split_blocks.detected_input_frequency_hz() > 0.0F);
}

void test_stereo_linked_pitch_and_invalid_channel_counts() {
    constexpr std::size_t kFrames = 4096;
    std::array<float, kFrames * 2U> audio{};
    std::array<float, kFrames * 3U> unsupported{};
    std::array<float, kFrames> mono{};
    fill_sine(mono, 220.0F, 0.25F);
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        // Opposite-polarity stereo input checks that pitch and gate detection
        // use linked energy/peak rather than summing channels and cancelling.
        audio[frame * 2U] = mono[frame];
        audio[frame * 2U + 1U] = -mono[frame];
    }

    auto config = clean_synth_config();
    oscillator_test.configure(config);
    oscillator_test.reset();
    oscillator_test.process(audio, 2U);
    require_finite(audio);
    assert(std::abs(oscillator_test.detected_input_frequency_hz() - 220.0F) <
           4.0F);
    // The generated oscillator is mono and is added equally to both channels.
    // Since the wet mix is 100%, the opposite-polarity guitar input is absent.
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        assert(audio[frame * 2U] == audio[frame * 2U + 1U]);
    }

    unsupported.fill(0.125F);
    const auto before = unsupported;
    oscillator_test.process(unsupported, 3U);
    assert(unsupported == before);
    std::array<float, 8> no_channels{1.0F, -1.0F, 0.5F, -0.5F,
                                     0.25F, -0.25F, 0.0F, 0.0F};
    const auto before_no_channels = no_channels;
    oscillator_test.process(no_channels, 0U);
    assert(no_channels == before_no_channels);
}

void test_configuration_bounds() {
    auto config = clean_synth_config();
    config.waveform = static_cast<MonoGuitarSynthWaveform>(255U);
    config.mix = std::numeric_limits<float>::quiet_NaN();
    config.level = std::numeric_limits<float>::infinity();
    config.gate_threshold_db = -120.0F;
    config.attack_ms = -5.0F;
    config.release_ms = 9000.0F;
    config.portamento_ms = std::numeric_limits<float>::quiet_NaN();
    config.arpeggiator_enabled = true;
    config.arpeggiator_steps = 0U;
    config.arpeggiator_division =
        static_cast<tabletfx::effects::MonoGuitarSynthDivision>(255U);
    config.arpeggiator_tempo_bpm = 500.0F;
    config.arpeggiator_gate_percent = 0.0F;
    config.arpeggiator_release_ms = 0.0F;
    config.arpeggiator_free_step_ms = 4000.0F;
    config.arpeggiator_semitone_steps[0] = 100;
    oscillator_test.configure(config);

    const auto& safe = oscillator_test.config();
    assert(safe.waveform == MonoGuitarSynthWaveform::Sawtooth);
    assert(safe.mix == 0.75F);
    assert(safe.level == 0.6F);
    assert(safe.gate_threshold_db == -90.0F);
    assert(safe.attack_ms == 0.0F);
    assert(safe.release_ms == 5000.0F);
    assert(safe.portamento_ms == 8.0F);
    assert(safe.arpeggiator_enabled);
    assert(safe.arpeggiator_steps == 1U);
    assert(safe.arpeggiator_division ==
           tabletfx::effects::MonoGuitarSynthDivision::Eighth);
    assert(safe.arpeggiator_tempo_bpm == 300.0F);
    assert(safe.arpeggiator_gate_percent == 5.0F);
    assert(safe.arpeggiator_release_ms == 1.0F);
    assert(safe.arpeggiator_free_step_ms == 2000.0F);
    assert(safe.arpeggiator_semitone_steps[0] == 24);
    assert(oscillator_test.memory_bytes() >= sizeof(oscillator_test));
}

void test_arpeggiator_pitch_steps_tempo_gate_and_note_off() {
    constexpr std::size_t kFrames = 20000U;
    constexpr std::size_t kSilenceFrames = 65536U;
    constexpr std::size_t kToneWindow = 5000U;
    std::array<float, kFrames> audio{};
    std::array<float, kSilenceFrames> silence{};
    fill_sine(audio, 220.0F, 0.25F);

    auto config = clean_synth_config();
    config.arpeggiator_enabled = true;
    config.arpeggiator_steps = 4U;
    config.arpeggiator_semitone_steps = {
        0, 12, 7, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    config.arpeggiator_division =
        tabletfx::effects::MonoGuitarSynthDivision::Free;
    config.arpeggiator_free_step_ms = 250.0F;
    config.arpeggiator_gate_percent = 80.0F;
    config.arpeggiator_release_ms = 5.0F;
    config.attack_ms = 0.0F;
    config.release_ms = 180.0F;
    oscillator_test.configure(config);
    oscillator_test.reset();
    oscillator_test.process(audio, 1U);
    require_finite(audio);

    const float root_hz = estimate_positive_crossing_hz(
        std::span<const float>(audio.data() + 3000U, kToneWindow),
        kSampleRate);
    const float octave_hz = estimate_positive_crossing_hz(
        std::span<const float>(audio.data() + 14000U, kToneWindow),
        kSampleRate);
    assert(root_hz > 0.0F && std::abs(root_hz - 220.0F) < 4.0F);
    assert(octave_hz > 0.0F && std::abs(octave_hz - 440.0F) < 5.0F);
    assert(oscillator_test.arpeggiator_running());
    assert(oscillator_test.arpeggiator_step() == 1U);
    assert(oscillator_test.arpeggiator_note_gate_open());

    const WaveStats step_off = wave_stats(
        std::span<const float>(audio.data() + 12000U, 1000U));
    assert(step_off.rms < 0.002F);

    oscillator_test.process(silence, 1U);
    require_finite(silence);
    assert(!oscillator_test.arpeggiator_running());
    assert(!oscillator_test.arpeggiator_note_gate_open());
    assert(oscillator_test.arpeggiator_step() == 0U);
    assert(oscillator_test.envelope() < 0.001F);
    const WaveStats released = wave_stats(
        std::span<const float>(silence.data() + silence.size() - 8192U,
                               8192U));
    assert(released.rms < 0.001F);
}

void test_arpeggiator_block_partition_and_no_allocation() {
    constexpr std::size_t kFrames = 32768U;
    constexpr std::array<std::size_t, 8> chunks{
        1U, 17U, 127U, 3U, 256U, 61U, 5U, 1024U};
    std::array<float, kFrames> input{};
    std::array<float, kFrames> whole{};
    std::array<float, kFrames> split{};
    fill_sine(input, 146.832F, 0.2F);

    auto config = clean_synth_config();
    config.arpeggiator_enabled = true;
    config.arpeggiator_steps = 5U;
    config.arpeggiator_semitone_steps = {
        0, 3, 7, 10, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    config.arpeggiator_division =
        tabletfx::effects::MonoGuitarSynthDivision::Sixteenth;
    config.arpeggiator_tempo_bpm = 137.0F;
    whole_block.configure(config);
    split_blocks.configure(config);
    whole_block.reset();
    split_blocks.reset();
    whole = input;
    split = input;

    allocation_count.store(0U, std::memory_order_relaxed);
    whole_block.process(whole, 1U);
    std::size_t offset = 0U;
    std::size_t chunk_index = 0U;
    while (offset < split.size()) {
        const std::size_t count = std::min(
            chunks[chunk_index++ % chunks.size()], split.size() - offset);
        split_blocks.process(
            std::span<float>(split.data() + offset, count), 1U);
        offset += count;
    }
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    require_finite(whole);
    require_finite(split);
    for (std::size_t index = 0U; index < whole.size(); ++index) {
        assert(std::abs(whole[index] - split[index]) < 1.0e-6F);
    }
    assert(whole_block.arpeggiator_step() == split_blocks.arpeggiator_step());
    assert(whole_block.arpeggiator_running() ==
           split_blocks.arpeggiator_running());
    assert(whole_block.arpeggiator_note_gate_open() ==
           split_blocks.arpeggiator_note_gate_open());
}

void test_process_does_not_allocate() {
    std::array<float, 2048> audio{};
    fill_sine(audio, 220.0F, 0.2F);
    auto config = clean_synth_config();
    oscillator_test.configure(config);
    oscillator_test.reset();

    allocation_count.store(0U, std::memory_order_relaxed);
    oscillator_test.process(audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
}

void test_configuration_change_is_crossfaded_without_a_sample_jump() {
    constexpr float kFrequency = 146.832F;
    constexpr std::size_t kWarmFrames = 16384U;
    constexpr std::size_t kMaximumPhaseOffset = 256U;
    std::array<float, kWarmFrames + kMaximumPhaseOffset> warm{};

    auto old_config = clean_synth_config();
    old_config.waveform = MonoGuitarSynthWaveform::Square;
    old_config.mix = 1.0F;
    old_config.level = 1.0F;
    auto new_config = old_config;
    new_config.waveform = MonoGuitarSynthWaveform::AdditiveOrgan;

    allocation_count.store(0U, std::memory_order_relaxed);
    float maximum_boundary_excess = 0.0F;
    for (std::size_t phase_offset = 0U;
         phase_offset <= kMaximumPhaseOffset; phase_offset += 2U) {
        const std::size_t warm_frames = kWarmFrames + phase_offset;
        auto warm_audio = std::span<float>(warm.data(), warm_frames);
        fill_sine(warm_audio, kFrequency, 0.2F);
        configuration_transition_test.reset();
        configuration_transition_test.configure(old_config);
        configuration_transition_test.process(warm_audio, 1U);
        const float previous_output = warm_audio.back();
        const float input_phase_previous = static_cast<float>(
            2.0 * static_cast<double>(kPi) * kFrequency *
            static_cast<double>(warm_frames - 1U) / kSampleRate);
        const float input_phase_current = static_cast<float>(
            2.0 * static_cast<double>(kPi) * kFrequency *
            static_cast<double>(warm_frames) / kSampleRate);
        const float raw_input_step = std::abs(
            0.2F * std::sin(input_phase_current) -
            0.2F * std::sin(input_phase_previous));

        configuration_transition_test.configure(new_config);
        std::array<float, 1U> next_sample{
            0.2F * std::sin(input_phase_current)};
        configuration_transition_test.process(next_sample, 1U);
        const float boundary_step = std::abs(
            next_sample[0] - previous_output);
        maximum_boundary_excess = std::max(
            maximum_boundary_excess, boundary_step - raw_input_step);
    }
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    assert(maximum_boundary_excess <= 0.02F);
}

}  // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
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
    test_oscillator_waveforms_and_tuning();
    test_pwm_waveform_modulates_pulse_width_without_changing_tuning();
    test_four_operator_voices();
    test_configurable_four_operator_mode();
    test_organ_partial_mode_and_nyquist_bounds();
    test_envelope_gate_attack_and_release();
    test_silence_noise_and_finite_recovery();
    test_block_partition_invariance();
    test_stereo_linked_pitch_and_invalid_channel_counts();
    test_configuration_bounds();
    test_arpeggiator_pitch_steps_tempo_gate_and_note_off();
    test_arpeggiator_block_partition_and_no_allocation();
    test_process_does_not_allocate();
    test_configuration_change_is_crossfaded_without_a_sample_jump();
    return 0;
}
