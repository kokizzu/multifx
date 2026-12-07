#include "tabletfx/effects/crystal_echoes.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kMaximumHistoryMs = 2700.0F;
constexpr float kMinimumBpm = 20.0F;
constexpr float kMaximumBpm = 300.0F;
constexpr float kMinimumDelayMs = 0.0F;
constexpr float kMinimumDetuneCents = -50.0F;
constexpr float kMaximumDetuneCents = 50.0F;
constexpr float kMinimumShiftSemitones = -24.0F;
constexpr float kMaximumShiftSemitones = 24.0F;
constexpr float kMinimumFeedback = 0.0F;
constexpr float kMaximumFeedback = 0.85F;
constexpr float kMinimumCrossfadeMs = 1.0F;
constexpr float kMaximumCrossfadeMs = 60.0F;
constexpr float kMinimumDiffusionMs = 1.0F;
constexpr float kMaximumDiffusion = 1.0F;
constexpr float kMaximumFeedbackWrite = 4.0F;
constexpr std::array<float, 4> kDiffusionTapFractions{
    0.23F, 0.37F, 0.53F, 0.71F,
};

[[nodiscard]] std::size_t rounded_samples(float milliseconds,
                                          float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) *
                           static_cast<double>(sample_rate) / 1000.0;
    if (!std::isfinite(samples) || samples <= 0.0) {
        return 0;
    }
    return static_cast<std::size_t>(samples + 0.5);
}

[[nodiscard]] float raw_crossfade(float phase, float fraction) noexcept {
    if (phase < fraction) {
        const float position = std::clamp(phase / fraction, 0.0F, 1.0F);
        const float sine = std::sin(position * kPi * 0.5F);
        return sine * sine;
    }
    if (phase > 1.0F - fraction) {
        const float position = std::clamp(
            (phase - (1.0F - fraction)) / fraction, 0.0F, 1.0F);
        const float cosine = std::cos(position * kPi * 0.5F);
        return cosine * cosine;
    }
    return 1.0F;
}

} // namespace

CrystalEchoes::CrystalEchoes(float sample_rate,
                             CrystalEchoesParameters parameters)
    : CrystalEchoes(sample_rate, 2U, parameters) {}

CrystalEchoes::CrystalEchoes(float sample_rate, std::uint16_t channels,
                             CrystalEchoesParameters parameters)
    : sample_rate_(bounded(sample_rate, 48000.0F, kMinimumSampleRate,
                           kMaximumSampleRate)),
      channels_(channels == 1U ? 1U : 2U) {
    delay_capacity_ = rounded_samples(kMaximumHistoryMs, sample_rate_) + 4U;
    diffusion_capacity_ = rounded_samples(kMaximumDiffusionTimeMs,
                                          sample_rate_) + 4U;
    delay_ring_.assign(kVoiceCount * static_cast<std::size_t>(channels_) *
                           delay_capacity_,
                       0.0F);
    diffusion_ring_.assign(kVoiceCount * static_cast<std::size_t>(channels_) *
                               kDiffuserStages * diffusion_capacity_,
                           0.0F);
    configure(parameters);
}

std::size_t CrystalEchoes::memory_bytes() const noexcept {
    return sizeof(*this) +
           (delay_ring_.capacity() + diffusion_ring_.capacity()) *
               sizeof(float);
}

std::size_t CrystalEchoes::maximum_wet_read_lookback_samples() const noexcept {
    std::size_t maximum = 0;
    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        const double extra =
            std::max(0.0, runtime_[voice].pitch_ratio - 1.0) *
            static_cast<double>(runtime_[voice].splice_samples);
        if (std::isfinite(extra) && extra > static_cast<double>(maximum)) {
            maximum = static_cast<std::size_t>(extra + 0.5);
        }
    }
    return maximum;
}

float CrystalEchoes::bounded(float value, float fallback, float minimum,
                             float maximum) noexcept {
    if (!std::isfinite(value)) {
        value = fallback;
    }
    return std::clamp(value, minimum, maximum);
}

CrystalDirection CrystalEchoes::sanitize_direction(
    CrystalDirection value, CrystalDirection fallback) noexcept {
    switch (value) {
    case CrystalDirection::Forward:
    case CrystalDirection::Reverse:
        return value;
    }
    return fallback;
}

void CrystalEchoes::configure(CrystalEchoesParameters parameters) noexcept {
    parameters.feedback_mode =
        parameters.feedback_mode == CrystalFeedbackMode::Dual ||
                parameters.feedback_mode == CrystalFeedbackMode::Both ||
                parameters.feedback_mode == CrystalFeedbackMode::PingPong
            ? parameters.feedback_mode
            : CrystalFeedbackMode::Dual;
    parameters.direction = sanitize_direction(
        parameters.direction, CrystalDirection::Forward);
    parameters.input_gain = bounded(parameters.input_gain, 1.0F, 0.0F, 4.0F);
    parameters.mix = bounded(parameters.mix, 0.3F, 0.0F, 1.0F);
    parameters.output_level = bounded(parameters.output_level, 1.0F, 0.0F, 2.0F);
    parameters.tempo_bpm = bounded(parameters.tempo_bpm, 120.0F,
                                   kMinimumBpm, kMaximumBpm);
    parameters.diffusion = bounded(parameters.diffusion, 0.0F,
                                   0.0F, kMaximumDiffusion);
    parameters.diffusion_time_ms = bounded(parameters.diffusion_time_ms, 20.0F,
                                           kMinimumDiffusionMs,
                                           kMaximumDiffusionTimeMs);

    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        parameters.shift_semitones[voice] = bounded(
            parameters.shift_semitones[voice], voice == 0U ? 12.0F : 7.0F,
            kMinimumShiftSemitones, kMaximumShiftSemitones);
        parameters.detune_cents[voice] = bounded(
            parameters.detune_cents[voice], 0.0F,
            kMinimumDetuneCents, kMaximumDetuneCents);
        parameters.delay_ms[voice] = bounded(
            parameters.delay_ms[voice], voice == 0U ? 350.0F : 525.0F,
            kMinimumDelayMs, kMaximumDelayMs);
        parameters.delay_beats[voice] = bounded(
            parameters.delay_beats[voice], voice == 0U ? 1.0F : 1.5F,
            0.0625F, 16.0F);
        parameters.feedback[voice] = bounded(
            parameters.feedback[voice], voice == 0U ? 0.28F : 0.24F,
            kMinimumFeedback, kMaximumFeedback);
        parameters.splice_time_ms[voice] = bounded(
            parameters.splice_time_ms[voice], 80.0F,
            kMinimumSpliceMs, kMaximumSpliceMs);
        parameters.splice_beats[voice] = bounded(
            parameters.splice_beats[voice], 0.5F,
            0.015625F, 1.0F);
        parameters.voice_level[voice] = bounded(
            parameters.voice_level[voice], 0.55F, 0.0F, 1.0F);
        parameters.pan[voice] = bounded(
            parameters.pan[voice], voice == 0U ? -0.65F : 0.65F,
            -1.0F, 1.0F);
    }
    parameters.crossfade_time_ms = bounded(
        parameters.crossfade_time_ms, 8.0F,
        kMinimumCrossfadeMs, kMaximumCrossfadeMs);
    parameters_ = parameters;
    prepare_runtime();
}

void CrystalEchoes::prepare_runtime() noexcept {
    const std::size_t diffusion_samples = std::max<std::size_t>(
        1U, rounded_samples(parameters_.diffusion_time_ms, sample_rate_));

    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        auto& runtime = runtime_[voice];
        const float semitones = parameters_.shift_semitones[voice] +
                                parameters_.detune_cents[voice] / 100.0F;
        runtime.pitch_ratio = std::pow(2.0, static_cast<double>(semitones) / 12.0);
        const float delay_ms = parameters_.delay_tempo_sync[voice]
            ? 60000.0F * parameters_.delay_beats[voice] /
                  parameters_.tempo_bpm
            : parameters_.delay_ms[voice];
        runtime.delay_samples = std::min(
            rounded_samples(bounded(delay_ms, parameters_.delay_ms[voice],
                                    kMinimumDelayMs, kMaximumDelayMs),
                            sample_rate_),
            delay_capacity_ - 1U);

        const float splice_ms = parameters_.splice_tempo_sync[voice]
            ? 60000.0F * parameters_.splice_beats[voice] /
                  parameters_.tempo_bpm
            : parameters_.splice_time_ms[voice];
        runtime.effective_splice_ms = bounded(splice_ms,
                                              parameters_.splice_time_ms[voice],
                                              kMinimumSpliceMs,
                                              kMaximumSpliceMs);
        runtime.splice_samples = std::max<std::size_t>(
            4U, std::min(rounded_samples(runtime.effective_splice_ms,
                                         sample_rate_),
                         delay_capacity_ / 4U));
        runtime.phase_increment = 1.0F /
                                  static_cast<float>(runtime.splice_samples);
        runtime.left_gain = parameters_.pan[voice] > 0.0F
            ? 1.0F - parameters_.pan[voice]
            : 1.0F;
        runtime.right_gain = parameters_.pan[voice] < 0.0F
            ? 1.0F + parameters_.pan[voice]
            : 1.0F;
        prepare_crossfade(runtime, parameters_.crossfade_time_ms);

        for (std::size_t stage = 0; stage < kDiffuserStages; ++stage) {
            const float delay = static_cast<float>(diffusion_samples) *
                                kDiffusionTapFractions[stage];
            runtime.diffusion_delays[stage] = std::clamp<std::size_t>(
                static_cast<std::size_t>(delay + 0.5F), 1U,
                diffusion_capacity_ - 1U);
        }
    }
}

void CrystalEchoes::prepare_crossfade(RuntimeVoice& runtime,
                                      float crossfade_time_ms) noexcept {
    const float crossfade_ms = bounded(crossfade_time_ms, 8.0F,
                                       kMinimumCrossfadeMs,
                                       kMaximumCrossfadeMs);
    const float fraction = std::clamp(
        crossfade_ms / runtime.effective_splice_ms, 0.05F, 0.5F);
    std::array<float, kWindowTableSize> raw{};
    for (std::size_t i = 0; i < kWindowTableSize; ++i) {
        const float phase = static_cast<float>(i) /
                            static_cast<float>(kWindowTableSize);
        raw[i] = raw_crossfade(phase, fraction);
    }
    constexpr std::size_t half = kWindowTableSize / 2U;
    for (std::size_t i = 0; i < kWindowTableSize; ++i) {
        const float first = raw[i];
        const float second = raw[(i + half) % kWindowTableSize];
        const float total = first + second;
        runtime.crossfade_window[i] = total > 1.0e-12F
            ? first / total
            : 0.5F;
    }
}

float CrystalEchoes::feedback_source(std::size_t voice,
                                    std::size_t channel) const noexcept {
    switch (parameters_.feedback_mode) {
    case CrystalFeedbackMode::Dual:
        return previous_voice_output_[voice][channel];
    case CrystalFeedbackMode::Both:
        return 0.5F * (previous_voice_output_[0][channel] +
                       previous_voice_output_[1][channel]);
    case CrystalFeedbackMode::PingPong:
        return previous_voice_output_[1U - voice][channel];
    }
    return 0.0F;
}

float CrystalEchoes::read_delay(std::size_t voice, std::size_t channel,
                                float age_samples) const noexcept {
    const std::size_t offset =
        (voice * static_cast<std::size_t>(channels_) + channel) *
        delay_capacity_;
    const double age = std::clamp(static_cast<double>(age_samples),
                                  0.0,
                                  static_cast<double>(delay_capacity_ - 2U));
    double position = static_cast<double>(write_index_) - age;
    if (position < 0.0) {
        position += static_cast<double>(delay_capacity_);
    }
    if (position >= static_cast<double>(delay_capacity_)) {
        position -= static_cast<double>(delay_capacity_);
    }
    const auto first = static_cast<std::size_t>(position);
    const auto second = first + 1U == delay_capacity_ ? 0U : first + 1U;
    const float fraction = static_cast<float>(position -
                                             static_cast<double>(first));
    const float a = delay_ring_[offset + first];
    const float b = delay_ring_[offset + second];
    return a + (b - a) * fraction;
}

float CrystalEchoes::diffuse(std::size_t voice, std::size_t channel,
                             float input) noexcept {
    if (parameters_.diffusion <= 0.0F) {
        return input;
    }
    const float coefficient = 0.72F * parameters_.diffusion;
    const std::size_t base =
        (voice * static_cast<std::size_t>(channels_) + channel) *
        kDiffuserStages * diffusion_capacity_;
    float value = input;
    for (std::size_t stage = 0; stage < kDiffuserStages; ++stage) {
        const std::size_t delay = runtime_[voice].diffusion_delays[stage];
        const std::size_t read = diffusion_write_index_ >= delay
            ? diffusion_write_index_ - delay
            : diffusion_capacity_ - (delay - diffusion_write_index_);
        const std::size_t stage_offset = base + stage * diffusion_capacity_;
        const float delayed = diffusion_ring_[stage_offset + read];
        const float output = delayed - coefficient * value;
        diffusion_ring_[stage_offset + diffusion_write_index_] =
            value + coefficient * output;
        value = output;
    }
    return value;
}

float CrystalEchoes::lookup_crossfade(const RuntimeVoice& runtime,
                                      float phase) const noexcept {
    float wrapped = phase;
    if (wrapped < 0.0F) {
        wrapped += 1.0F;
    } else if (wrapped >= 1.0F) {
        wrapped -= 1.0F;
    }
    const float position = wrapped * static_cast<float>(kWindowTableSize);
    const auto first = static_cast<std::size_t>(position);
    const auto second = (first + 1U) % kWindowTableSize;
    const float fraction = position - static_cast<float>(first);
    const float a = runtime.crossfade_window[first];
    const float b = runtime.crossfade_window[second];
    return a + (b - a) * fraction;
}

void CrystalEchoes::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, false);
}

void CrystalEchoes::process_bypassed(std::span<float> interleaved,
                                     std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, true);
}

void CrystalEchoes::process_impl(std::span<float> interleaved,
                                 std::uint16_t channels,
                                 bool bypassed) noexcept {
    if (channels != channels_ || channels == 0U || channels > 2U) {
        return;
    }
    const std::size_t frame_count = interleaved.size() / channels;
    for (std::size_t frame = 0; frame < frame_count; ++frame) {
        std::array<float, 2> dry{};
        std::array<std::array<float, 2>, kVoiceCount> voice_output{};
        for (std::size_t channel = 0; channel < channels_; ++channel) {
            const float input = interleaved[frame * channels_ + channel];
            dry[channel] = std::isfinite(input) ? input : 0.0F;
        }

        for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
            const std::size_t base =
                (voice * static_cast<std::size_t>(channels_)) * delay_capacity_;
            for (std::size_t channel = 0; channel < channels_; ++channel) {
                const float feedback = feedback_source(voice, channel) *
                                       parameters_.feedback[voice];
                const float input = bypassed ? 0.0F :
                    dry[channel] * parameters_.input_gain;
                const float write = std::clamp(input + feedback,
                                               -kMaximumFeedbackWrite,
                                               kMaximumFeedbackWrite);
                delay_ring_[base + channel * delay_capacity_ + write_index_] =
                    std::isfinite(write) ? write : 0.0F;
            }
        }

        for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
            auto& runtime = runtime_[voice];
            const float phase_a = phase_[voice];
            float phase_b = phase_a + 0.5F;
            if (phase_b >= 1.0F) {
                phase_b -= 1.0F;
            }
            const float weight_a = lookup_crossfade(runtime, phase_a);
            const float weight_b = lookup_crossfade(runtime, phase_b);
            const float grain_length = static_cast<float>(runtime.splice_samples);
            const float ratio = static_cast<float>(runtime.pitch_ratio);

            for (std::size_t channel = 0; channel < channels_; ++channel) {
                const float delay = static_cast<float>(runtime.delay_samples);
                const auto age_for_phase = [&](float phase) noexcept {
                    if (parameters_.direction == CrystalDirection::Reverse) {
                        return delay + (ratio + 1.0F) * phase * grain_length;
                    }
                    if (ratio >= 1.0F) {
                        return delay + (ratio - 1.0F) *
                                           (1.0F - phase) * grain_length;
                    }
                    return delay + (1.0F - ratio) * phase * grain_length;
                };
                const float first = read_delay(voice, channel,
                                               age_for_phase(phase_a));
                const float second = read_delay(voice, channel,
                                                age_for_phase(phase_b));
                float wet = (first * weight_a + second * weight_b) *
                            parameters_.voice_level[voice];
                wet = diffuse(voice, channel, wet);
                voice_output[voice][channel] = std::isfinite(wet) ? wet : 0.0F;
            }
        }

        for (std::size_t channel = 0; channel < channels_; ++channel) {
            float wet = 0.0F;
            if (channels_ == 1U) {
                wet = voice_output[0][channel] + voice_output[1][channel];
            } else if (channel == 0U) {
                wet = voice_output[0][channel] * runtime_[0].left_gain +
                      voice_output[1][channel] * runtime_[1].left_gain;
            } else {
                wet = voice_output[0][channel] * runtime_[0].right_gain +
                      voice_output[1][channel] * runtime_[1].right_gain;
            }
            wet *= parameters_.output_level;
            const float output = bypassed
                ? dry[channel] + wet
                : dry[channel] * (1.0F - parameters_.mix) +
                      wet * parameters_.mix;
            interleaved[frame * channels_ + channel] =
                std::isfinite(output) ? output : 0.0F;
        }

        previous_voice_output_ = voice_output;
        for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
            phase_[voice] += runtime_[voice].phase_increment;
            if (phase_[voice] >= 1.0F) {
                phase_[voice] -= 1.0F;
            }
        }
        write_index_ = write_index_ + 1U == delay_capacity_
            ? 0U
            : write_index_ + 1U;
        diffusion_write_index_ = diffusion_write_index_ + 1U ==
                                         diffusion_capacity_
            ? 0U
            : diffusion_write_index_ + 1U;
    }
}

void CrystalEchoes::reset() noexcept {
    std::fill(delay_ring_.begin(), delay_ring_.end(), 0.0F);
    std::fill(diffusion_ring_.begin(), diffusion_ring_.end(), 0.0F);
    phase_.fill(0.0F);
    for (auto& voice : previous_voice_output_) {
        voice.fill(0.0F);
    }
    write_index_ = 0;
    diffusion_write_index_ = 0;
}

} // namespace tabletfx
