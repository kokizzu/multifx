#include "tabletfx/effects/crystal_echoes.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr float kMinimumTempoBpm = 30.0F;
constexpr float kMaximumTempoBpm = 300.0F;
constexpr float kMinimumBeats = 0.0625F;
constexpr float kMaximumBeats = 16.0F;
constexpr float kMinimumShiftSemitones = -24.0F;
constexpr float kMaximumShiftSemitones = 24.0F;
constexpr float kMinimumDetuneCents = -50.0F;
constexpr float kMaximumDetuneCents = 50.0F;
constexpr float kMinimumFeedback = 0.0F;
constexpr float kMaximumVoiceLevel = 1.5F;
constexpr float kMaximumOutputLevel = 2.0F;
constexpr float kMaximumDiffusion = 1.0F;
constexpr float kMinimumDiffusionMs = 1.0F;
constexpr float kMinimumCrossfadeMs = 1.0F;
constexpr float kMaximumCrossfadeMs = 60.0F;
constexpr float kMaximumPan = 1.0F;
constexpr float kHistoryMarginMs = 10.0F;
constexpr float kMaximumPitchRatio = 4.1F;
constexpr float kDiffuserCoefficient = 0.62F;
constexpr float kMaximumInternalSample = 4.0F;

} // namespace

CrystalEchoes::CrystalEchoes(float sample_rate,
                             CrystalEchoesParameters parameters) {
    configure(sample_rate, parameters);
}

std::size_t CrystalEchoes::memory_bytes() const noexcept {
    std::size_t owned_samples = input_history_.capacity();
    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        owned_samples += feedback_history_[voice].capacity();
        owned_samples += delay_history_[voice].capacity();
        owned_samples += diffuser_input_history_[voice].capacity();
        owned_samples += diffuser_output_history_[voice].capacity();
    }
    return sizeof(*this) + owned_samples * sizeof(float);
}

void CrystalEchoes::configure(float sample_rate,
                              CrystalEchoesParameters parameters) {
    sample_rate_ = clamp_finite(sample_rate, 48000.0F,
                                kMinimumSampleRate, kMaximumSampleRate);
    parameters_ = sanitize(parameters);

    // The grain-history ring is sized for a 120 ms splice at the largest
    // documented shift plus reverse playback. Delay storage is separate, so
    // long echo times do not multiply the per-voice grain memory.
    const float maximum_grain_history_ms =
        kMaximumSpliceMs * (kMaximumPitchRatio + 1.0F) +
        kHistoryMarginMs;
    const std::size_t grain_capacity = std::max<std::size_t>(
        8U, frames_from_ms(maximum_grain_history_ms) + 4U);
    const std::size_t delay_capacity = std::max<std::size_t>(
        8U, frames_from_ms(kMaximumDelayMs) + 4U);
    const std::size_t diffuser_capacity = std::max<std::size_t>(
        8U, frames_from_ms(kMaximumDiffusionMs) + 4U);

    input_history_.assign(grain_capacity, 0.0F);
    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        feedback_history_[voice].assign(grain_capacity, 0.0F);
        delay_history_[voice].assign(delay_capacity, 0.0F);
        diffuser_input_history_[voice].assign(diffuser_capacity, 0.0F);
        diffuser_output_history_[voice].assign(diffuser_capacity, 0.0F);
    }

    history_write_frame_ = 0U;
    delay_write_frame_ = 0U;
    diffuser_write_frame_ = 0U;
    prepare_parameters();
}

void CrystalEchoes::set_parameters(
    CrystalEchoesParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    prepare_parameters();
}

void CrystalEchoes::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U || input_history_.empty()) {
        return;
    }

    const std::size_t frames = frame_count(interleaved, channels);
    const float wet_mix = parameters_.mix;
    const float dry_mix = 1.0F - wet_mix;
    const float output_level = parameters_.output_level;

    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const float dry_left = safe_sample(interleaved[offset]);
        const float dry_right = channels == 2U
            ? safe_sample(interleaved[offset + 1U])
            : dry_left;
        const float mono_input = channels == 1U
            ? dry_left
            : safe_sample(0.5F * (dry_left + dry_right));

        input_history_[history_write_frame_] = mono_input;

        // Read the previous delay outputs before writing this frame. Even with
        // a zero-ms user delay, feedback uses at least one sample of history to
        // prevent an algebraic loop.
        std::array<float, kVoiceCount> delayed_feedback{};
        for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
            delayed_feedback[voice] = read_delay_line(
                voice, delay_write_frame_,
                std::max<std::size_t>(1U, voices_[voice].delay_frames));
        }

        std::array<float, kVoiceCount> feedback_input{};
        switch (parameters_.feedback_mode) {
        case CrystalFeedbackMode::Dual:
            feedback_input[0] = delayed_feedback[0] * voices_[0].feedback_gain;
            feedback_input[1] = delayed_feedback[1] * voices_[1].feedback_gain;
            break;
        case CrystalFeedbackMode::Both: {
            const float shared = 0.5F *
                (delayed_feedback[0] + delayed_feedback[1]);
            feedback_input[0] = shared * voices_[0].feedback_gain;
            feedback_input[1] = shared * voices_[1].feedback_gain;
            break;
        }
        case CrystalFeedbackMode::PingPong:
            feedback_input[0] = delayed_feedback[1] * voices_[0].feedback_gain;
            feedback_input[1] = delayed_feedback[0] * voices_[1].feedback_gain;
            break;
        }
        feedback_history_[0][history_write_frame_] =
            safe_sample(feedback_input[0]);
        feedback_history_[1][history_write_frame_] =
            safe_sample(feedback_input[1]);

        std::array<float, kVoiceCount> shifted{};
        std::array<float, kVoiceCount> delayed_output{};
        for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
            const float granular = process_voice(voice);
            shifted[voice] = safe_sample(diffuse(voice, granular));
            delay_history_[voice][delay_write_frame_] = shifted[voice];
            delayed_output[voice] = voices_[voice].delay_frames == 0U
                ? shifted[voice]
                : read_delay_line(voice, delay_write_frame_,
                                  voices_[voice].delay_frames);
        }

        const float wet_left = safe_sample(
            delayed_output[0] * voices_[0].voice_gain * voices_[0].left_gain +
            delayed_output[1] * voices_[1].voice_gain * voices_[1].left_gain);
        const float wet_right = safe_sample(
            delayed_output[0] * voices_[0].voice_gain * voices_[0].right_gain +
            delayed_output[1] * voices_[1].voice_gain * voices_[1].right_gain);

        if (channels == 1U) {
            const float wet_mono = 0.5F * (wet_left + wet_right);
            interleaved[offset] = safe_sample(
                dry_left * dry_mix + wet_mono * wet_mix * output_level);
        } else {
            interleaved[offset] = safe_sample(
                dry_left * dry_mix + wet_left * wet_mix * output_level);
            interleaved[offset + 1U] = safe_sample(
                dry_right * dry_mix + wet_right * wet_mix * output_level);
        }

        history_write_frame_ =
            (history_write_frame_ + 1U) % input_history_.size();
        delay_write_frame_ =
            (delay_write_frame_ + 1U) % delay_history_[0].size();
        diffuser_write_frame_ =
            (diffuser_write_frame_ + 1U) %
            diffuser_input_history_[0].size();
        for (auto& voice : voices_) {
            voice.grain_phase = (voice.grain_phase + 1U) % voice.hop_frames;
        }
    }
}

void CrystalEchoes::reset() noexcept {
    std::fill(input_history_.begin(), input_history_.end(), 0.0F);
    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        std::fill(feedback_history_[voice].begin(),
                  feedback_history_[voice].end(), 0.0F);
        std::fill(delay_history_[voice].begin(), delay_history_[voice].end(),
                  0.0F);
        std::fill(diffuser_input_history_[voice].begin(),
                  diffuser_input_history_[voice].end(), 0.0F);
        std::fill(diffuser_output_history_[voice].begin(),
                  diffuser_output_history_[voice].end(), 0.0F);
        voices_[voice].grain_phase = 0U;
    }
    history_write_frame_ = 0U;
    delay_write_frame_ = 0U;
    diffuser_write_frame_ = 0U;
}

float CrystalEchoes::finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float CrystalEchoes::clamp_finite(float value, float fallback,
                                  float minimum,
                                  float maximum) noexcept {
    return std::clamp(finite_or(value, fallback), minimum, maximum);
}

CrystalEchoesParameters CrystalEchoes::sanitize(
    CrystalEchoesParameters parameters) noexcept {
    parameters.tempo_bpm = clamp_finite(
        parameters.tempo_bpm, 120.0F, kMinimumTempoBpm, kMaximumTempoBpm);
    parameters.crossfade_time_ms = clamp_finite(
        parameters.crossfade_time_ms, 20.0F,
        kMinimumCrossfadeMs, kMaximumCrossfadeMs);
    parameters.diffusion = clamp_finite(
        parameters.diffusion, 0.0F, 0.0F, kMaximumDiffusion);
    parameters.diffusion_time_ms = clamp_finite(
        parameters.diffusion_time_ms, 8.0F,
        kMinimumDiffusionMs, kMaximumDiffusionMs);
    parameters.mix = clamp_finite(parameters.mix, 0.30F, 0.0F, 1.0F);
    parameters.output_level = clamp_finite(
        parameters.output_level, 1.0F, 0.0F, kMaximumOutputLevel);
    if (parameters.feedback_mode != CrystalFeedbackMode::Dual &&
        parameters.feedback_mode != CrystalFeedbackMode::Both &&
        parameters.feedback_mode != CrystalFeedbackMode::PingPong) {
        parameters.feedback_mode = CrystalFeedbackMode::Dual;
    }
    if (parameters.direction != CrystalDirection::Forward &&
        parameters.direction != CrystalDirection::Reverse) {
        parameters.direction = CrystalDirection::Forward;
    }

    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        parameters.shift_semitones[voice] = clamp_finite(
            parameters.shift_semitones[voice], 0.0F,
            kMinimumShiftSemitones, kMaximumShiftSemitones);
        parameters.detune_cents[voice] = clamp_finite(
            parameters.detune_cents[voice], 0.0F,
            kMinimumDetuneCents, kMaximumDetuneCents);
        parameters.delay_ms[voice] = clamp_finite(
            parameters.delay_ms[voice], 350.0F, 0.0F, kMaximumDelayMs);
        parameters.splice_time_ms[voice] = clamp_finite(
            parameters.splice_time_ms[voice], 80.0F,
            20.0F, kMaximumSpliceMs);
        parameters.delay_beats[voice] = clamp_finite(
            parameters.delay_beats[voice], 1.0F,
            kMinimumBeats, kMaximumBeats);
        parameters.splice_beats[voice] = clamp_finite(
            parameters.splice_beats[voice], 0.5F,
            kMinimumBeats, kMaximumBeats);
        parameters.feedback[voice] = clamp_finite(
            parameters.feedback[voice], 0.25F,
            kMinimumFeedback, kMaximumFeedback);
        parameters.voice_level[voice] = clamp_finite(
            parameters.voice_level[voice], 0.55F,
            0.0F, kMaximumVoiceLevel);
        parameters.pan[voice] = clamp_finite(
            parameters.pan[voice], 0.0F, -kMaximumPan, kMaximumPan);
    }
    return parameters;
}

std::size_t CrystalEchoes::frames_from_ms(float milliseconds) const noexcept {
    const double frames = static_cast<double>(sample_rate_) *
                          static_cast<double>(milliseconds) / 1000.0;
    if (!std::isfinite(frames) || frames <= 0.0) {
        return 0U;
    }
    const double bounded = std::min(
        frames, static_cast<double>(std::numeric_limits<std::size_t>::max() / 2U));
    return static_cast<std::size_t>(std::llround(bounded));
}

void CrystalEchoes::prepare_parameters() noexcept {
    const std::size_t capacity = delay_history_[0].size();
    const std::size_t max_delay = capacity > 0U ? capacity - 1U : 1U;
    const std::size_t crossfade_limit = frames_from_ms(
        std::min(kMaximumCrossfadeMs, parameters_.crossfade_time_ms));
    const std::size_t diffusion_delay = std::clamp<std::size_t>(
        frames_from_ms(parameters_.diffusion_time_ms), 1U,
        diffuser_input_history_[0].empty()
            ? 1U
            : diffuser_input_history_[0].size() - 1U);
    for (std::size_t voice = 0; voice < kVoiceCount; ++voice) {
        const float total_semitones = parameters_.shift_semitones[voice] +
                                      parameters_.detune_cents[voice] / 100.0F;
        const float ratio = std::pow(2.0F, total_semitones / 12.0F);
        const float bounded_ratio = std::clamp(
            finite_or(ratio, 1.0F), 0.25F, kMaximumPitchRatio);
        const float time_ms = parameters_.delay_tempo_sync[voice]
            ? 60000.0F * parameters_.delay_beats[voice] /
                  parameters_.tempo_bpm
            : parameters_.delay_ms[voice];
        const float splice_ms = parameters_.splice_tempo_sync[voice]
            ? 60000.0F * parameters_.splice_beats[voice] /
                  parameters_.tempo_bpm
            : parameters_.splice_time_ms[voice];
        const std::size_t delay_frames = std::min(
            frames_from_ms(std::clamp(time_ms, 0.0F, kMaximumDelayMs)),
            max_delay);
        const std::size_t splice_frames = std::clamp<std::size_t>(
            frames_from_ms(std::clamp(splice_ms, 20.0F, kMaximumSpliceMs)),
            16U, std::max<std::size_t>(16U, frames_from_ms(kMaximumSpliceMs)));
        const std::size_t max_crossfade = std::max<std::size_t>(
            1U, splice_frames / 2U);
        const std::size_t crossfade = std::clamp<std::size_t>(
            crossfade_limit, 1U, max_crossfade);
        const std::size_t hop = std::max<std::size_t>(
            1U, splice_frames - crossfade);
        const float pan = parameters_.pan[voice];

        voices_[voice].ratio = bounded_ratio;
        voices_[voice].left_gain = std::sqrt(0.5F * (1.0F - pan));
        voices_[voice].right_gain = std::sqrt(0.5F * (1.0F + pan));
        voices_[voice].delay_frames = delay_frames;
        voices_[voice].splice_frames = splice_frames;
        voices_[voice].hop_frames = hop;
        voices_[voice].crossfade_frames = crossfade;
        voices_[voice].grain_phase %= hop;
        voices_[voice].feedback_gain = std::clamp(
            parameters_.feedback[voice], 0.0F, kMaximumFeedback);
        voices_[voice].voice_gain = parameters_.voice_level[voice];
        diffusers_[voice].delay_frames = diffusion_delay;
        diffusers_[voice].coefficient = kDiffuserCoefficient;
    }
}

float CrystalEchoes::read_history(const std::vector<float>& history,
                                  std::size_t write_frame,
                                  float delay_frames) const noexcept {
    if (history.empty()) {
        return 0.0F;
    }
    const float bounded_delay = std::clamp(
        finite_or(delay_frames, 1.0F), 0.0F,
        static_cast<float>(history.size() - 1U));
    const std::size_t whole = static_cast<std::size_t>(bounded_delay);
    const float fraction = bounded_delay - static_cast<float>(whole);
    const std::size_t near_index =
        (write_frame + history.size() - (whole % history.size())) % history.size();
    const std::size_t farther_delay = std::min(whole + 1U, history.size() - 1U);
    const std::size_t far_index =
        (write_frame + history.size() - (farther_delay % history.size())) %
        history.size();
    const float near_sample = history[near_index];
    const float far_sample = history[far_index];
    return safe_sample(near_sample + fraction * (far_sample - near_sample));
}

float CrystalEchoes::read_delay_line(std::size_t voice,
                                     std::size_t write_frame,
                                     std::size_t delay_frames) const noexcept {
    if (voice >= kVoiceCount || delay_history_[voice].empty()) {
        return 0.0F;
    }
    return read_history(delay_history_[voice], write_frame,
                        static_cast<float>(delay_frames));
}

float CrystalEchoes::read_grain(const std::vector<float>& history,
                                std::size_t write_frame,
                                const VoiceRuntime& voice,
                                std::size_t age) const noexcept {
    const float ratio = voice.ratio;
    const float age_frames = static_cast<float>(age);
    float delay = 1.0F;
    if (parameters_.direction == CrystalDirection::Reverse) {
        // Reverse each granule without reversing the order of granules. The
        // forward source position moves backward at the selected pitch ratio.
        delay += (ratio + 1.0F) * age_frames;
    } else {
        const float shift_span = (ratio - 1.0F) *
                                 static_cast<float>(voice.splice_frames);
        delay += std::max(0.0F, shift_span) -
                 (ratio - 1.0F) * age_frames;
    }
    return read_history(history, write_frame, delay);
}

float CrystalEchoes::grain_window(const VoiceRuntime& voice,
                                  std::size_t age) const noexcept {
    if (age >= voice.splice_frames) {
        return 0.0F;
    }
    const std::size_t crossfade = std::max<std::size_t>(
        1U, voice.crossfade_frames);
    if (age < crossfade) {
        return smoothstep(static_cast<float>(age) /
                          static_cast<float>(crossfade));
    }
    const std::size_t fade_start = voice.splice_frames - crossfade;
    if (age >= fade_start) {
        const float progress = static_cast<float>(age - fade_start) /
                               static_cast<float>(crossfade);
        return 1.0F - smoothstep(progress);
    }
    return 1.0F;
}

float CrystalEchoes::diffuse(std::size_t voice, float input) noexcept {
    if (voice >= kVoiceCount) {
        return input;
    }
    const auto delay = diffusers_[voice].delay_frames;
    const float delayed_input = read_history(
        diffuser_input_history_[voice], diffuser_write_frame_,
        static_cast<float>(delay));
    const float delayed_output = read_history(
        diffuser_output_history_[voice], diffuser_write_frame_,
        static_cast<float>(delay));
    const float coefficient = diffusers_[voice].coefficient;
    const float allpass = safe_sample(-coefficient * input + delayed_input +
                                      coefficient * delayed_output);
    diffuser_input_history_[voice][diffuser_write_frame_] = input;
    diffuser_output_history_[voice][diffuser_write_frame_] = allpass;
    if (parameters_.diffusion <= 0.0F) {
        return input;
    }
    return safe_sample(input * (1.0F - parameters_.diffusion) +
                       allpass * parameters_.diffusion);
}

float CrystalEchoes::process_voice(std::size_t voice) noexcept {
    if (voice >= kVoiceCount) {
        return 0.0F;
    }
    const auto& runtime = voices_[voice];
    const std::size_t age0 = runtime.grain_phase;
    const std::size_t age1 = age0 + runtime.hop_frames;
    const float weight0 = grain_window(runtime, age0);
    const float weight1 = grain_window(runtime, age1);
    const float denominator = weight0 + weight1;
    if (denominator <= 1.0e-6F) {
        return 0.0F;
    }

    const float input0 = read_grain(input_history_, history_write_frame_,
                                    runtime, age0);
    const float feedback0 = read_grain(feedback_history_[voice],
                                       history_write_frame_, runtime, age0);
    const float sample0 = input0 + feedback0;
    float weighted = sample0 * weight0;
    if (weight1 > 0.0F) {
        const float input1 = read_grain(input_history_, history_write_frame_,
                                        runtime, age1);
        const float feedback1 = read_grain(feedback_history_[voice],
                                           history_write_frame_, runtime, age1);
        weighted += (input1 + feedback1) * weight1;
    }
    return safe_sample(weighted / denominator);
}

float CrystalEchoes::safe_sample(float value) noexcept {
    if (!std::isfinite(value)) {
        return 0.0F;
    }
    return std::clamp(value, -kMaximumInternalSample, kMaximumInternalSample);
}

float CrystalEchoes::smoothstep(float value) noexcept {
    const float bounded = std::clamp(value, 0.0F, 1.0F);
    return bounded * bounded * (3.0F - 2.0F * bounded);
}

} // namespace tabletfx
