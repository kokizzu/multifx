#include "tabletfx/effects/fractal_chromatic_pitch.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <new>

namespace tabletfx {
namespace {

constexpr float kMinSampleRate = 8000.0F;
constexpr float kMaxSampleRate = 384000.0F;
constexpr float kMinDelayMs = 0.0F;
constexpr float kMaxDelayMs = 2000.0F;
constexpr float kMinShift = -24.0F;
constexpr float kMaxShift = 24.0F;
constexpr float kMinDetune = -50.0F;
constexpr float kMaxDetune = 50.0F;
constexpr float kMinLevelDb = -60.0F;
constexpr float kMaxLevelDb = 12.0F;
constexpr float kMinMix = 0.0F;
constexpr float kMaxMix = 1.0F;
// One sample is the minimum safe delay because the current input frame has
// already been written before a voice reads from the circular history.
constexpr float kBaseLookbackFrames = 1.0F;
constexpr float kPi = 3.14159265358979323846F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float clamp_finite(float value, float fallback, float minimum,
                   float maximum) noexcept {
    return std::clamp(finite_or(value, fallback), minimum, maximum);
}

float db_to_linear(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

float safe_signal(float value) noexcept {
    if (!std::isfinite(value)) {
        return 0.0F;
    }
    constexpr float kSignalLimit = 16.0F;
    return std::clamp(value, -kSignalLimit, kSignalLimit);
}

} // namespace

FractalChromaticPitch::FractalChromaticPitch(
    float sample_rate, FractalChromaticPitchParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void FractalChromaticPitch::configure(
    float sample_rate, FractalChromaticPitchParameters parameters) noexcept {
    sample_rate_ = clamp_finite(sample_rate, 48000.0F, kMinSampleRate,
                                kMaxSampleRate);
    parameters_ = sanitize(parameters);

    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>((kMaxDelayMs + kPitchWindowMs) / 1000.0F)) +
        static_cast<double>(kBaseLookbackFrames) + 4.0;
    const auto maximum_frames = static_cast<std::size_t>(
        std::min(requested_frames,
                 static_cast<double>(std::numeric_limits<std::size_t>::max() / 2U)));
    try {
        history_.assign(maximum_frames * 2U, 0.0F);
        capacity_frames_ = maximum_frames;
    } catch (...) {
        history_.clear();
        capacity_frames_ = 0U;
    }
    write_frame_ = 0U;
    rebuild_voice_states();
}

void FractalChromaticPitch::set_parameters(
    FractalChromaticPitchParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    rebuild_voice_states();
}

bool FractalChromaticPitch::can_rebuild_voice_states_realtime(
    const FractalChromaticPitchParameters& parameters) const noexcept {
    const std::size_t active_voices = parameters.mode ==
                                              FractalChromaticPitchMode::Dual
                                          ? 2U
                                          : 4U;
    for (std::size_t voice = 0; voice < parameters.voices.size(); ++voice) {
        const auto& requested = parameters.voices[voice];
        if (voice >= active_voices || !requested.enabled) continue;
        const float delay_ms = requested.delay_tempo_beats > 0.0F
            ? 60000.0F * requested.delay_tempo_beats /
                  parameters.lfo_tempo_bpm
            : requested.delay_ms;
        const float bounded_ms = std::clamp(
            delay_ms * parameters.master_delay_scale,
            kMinDelayMs, kMaxDelayMs);
        if (bounded_ms <= 0.0F) continue;
        const std::size_t required_frames = static_cast<std::size_t>(
            std::ceil(sample_rate_ * bounded_ms / 1000.0F)) + 2U;
        if (voice >= post_delay_history_.size() ||
            post_delay_history_[voice].size() < required_frames) {
            return false;
        }
    }
    return true;
}

void FractalChromaticPitch::rebuild_voice_state_realtime(
    std::size_t index) noexcept {
    if (index >= voice_state_.size()) return;
    const auto& parameters = parameters_.voices[index];
    auto& state = voice_state_[index];
    const float shift = std::clamp(
        parameters.shift_semitones * parameters_.master_pitch_scale,
        kMinShift, kMaxShift);
    state.ratio = std::exp2(
        (shift * 100.0F + parameters.detune_cents) / 1200.0F);
    state.window_frames = std::max(
        1.0F, sample_rate_ * (kPitchWindowMs / 1000.0F));
    const float delay_ms = parameters.delay_tempo_beats > 0.0F
        ? 60000.0F * parameters.delay_tempo_beats /
              parameters_.lfo_tempo_bpm
        : parameters.delay_ms;
    const float delay_frames = sample_rate_ * std::clamp(
        delay_ms * parameters_.master_delay_scale,
        kMinDelayMs, kMaxDelayMs) / 1000.0F;
    state.post_delay_frames = delay_frames;
    state.level = db_to_linear(parameters.level_db);
    const float pan_percent = std::clamp(
        parameters.pan_percent * parameters_.master_pan_scale,
        -100.0F, 100.0F);
    const float pan = (pan_percent + 100.0F) * 0.005F;
    state.pan_left = std::cos(pan * kPi * 0.5F);
    state.pan_right = std::sin(pan * kPi * 0.5F);
    state.enabled = parameters.enabled;
}

bool FractalChromaticPitch::set_parameters_realtime(
    FractalChromaticPitchParameters parameters) noexcept {
    parameters = sanitize(parameters);
    if (!can_rebuild_voice_states_realtime(parameters)) return false;
    parameters_ = parameters;
    for (std::size_t voice = 0; voice < voice_state_.size(); ++voice) {
        rebuild_voice_state_realtime(voice);
    }
    master_level_ = db_to_linear(parameters_.master_level_db);
    update_lfo_rate();
    return true;
}

bool FractalChromaticPitch::set_voice_pitch_realtime(
    std::size_t voice, float shift_semitones) noexcept {
    if (voice >= voice_state_.size() || !std::isfinite(shift_semitones)) {
        return false;
    }
    auto& parameters = parameters_.voices[voice];
    parameters.shift_semitones = std::clamp(
        shift_semitones, kMinShift, kMaxShift);
    const float shift = std::clamp(
        parameters.shift_semitones * parameters_.master_pitch_scale,
        kMinShift, kMaxShift);
    voice_state_[voice].ratio = std::exp2(
        (shift * 100.0F + parameters.detune_cents) / 1200.0F);
    return true;
}

bool FractalChromaticPitch::set_voice_enabled_realtime(
    std::size_t voice, bool enabled) noexcept {
    if (voice >= voice_state_.size()) return false;
    parameters_.voices[voice].enabled = enabled;
    voice_state_[voice].enabled = enabled;
    return true;
}

FractalChromaticPitchParameters FractalChromaticPitch::sanitize(
    FractalChromaticPitchParameters parameters) noexcept {
    if (parameters.mode != FractalChromaticPitchMode::Dual &&
        parameters.mode != FractalChromaticPitchMode::Quad &&
        parameters.mode != FractalChromaticPitchMode::QuadDelay) {
        parameters.mode = FractalChromaticPitchMode::Dual;
    }
    for (auto& voice : parameters.voices) {
        voice.shift_semitones = clamp_finite(voice.shift_semitones, 0.0F,
                                             kMinShift, kMaxShift);
        voice.detune_cents = clamp_finite(voice.detune_cents, 0.0F,
                                          kMinDetune, kMaxDetune);
        voice.delay_ms = clamp_finite(voice.delay_ms, 0.0F,
                                      kMinDelayMs, kMaxDelayMs);
        voice.level_db = clamp_finite(voice.level_db, 0.0F,
                                      kMinLevelDb, kMaxLevelDb);
        voice.pan_percent = clamp_finite(voice.pan_percent, 0.0F,
                                         -100.0F, 100.0F);
        voice.feedback = clamp_finite(voice.feedback, 0.0F, 0.0F, 0.9F);
        voice.delay_tempo_beats = clamp_finite(
            voice.delay_tempo_beats, 0.0F, 0.0F, 16.0F);
    }
    parameters.mix = clamp_finite(parameters.mix, 0.35F, kMinMix, kMaxMix);
    parameters.master_level_db = clamp_finite(parameters.master_level_db, 0.0F,
                                              kMinLevelDb, kMaxLevelDb);
    parameters.master_pan_scale = clamp_finite(
        parameters.master_pan_scale, 1.0F, -2.0F, 2.0F);
    parameters.master_feedback_scale = clamp_finite(
        parameters.master_feedback_scale, 1.0F, 0.0F, 2.0F);
    parameters.master_pitch_scale = clamp_finite(
        parameters.master_pitch_scale, 1.0F, -2.0F, 2.0F);
    parameters.master_delay_scale = clamp_finite(
        parameters.master_delay_scale, 1.0F, 0.0F, 2.0F);
    parameters.lfo_rate_hz = clamp_finite(parameters.lfo_rate_hz, 0.5F,
                                          0.05F, 10.0F);
    parameters.lfo_tempo_bpm = clamp_finite(parameters.lfo_tempo_bpm, 120.0F,
                                             20.0F, 300.0F);
    parameters.lfo_tempo_beats = clamp_finite(parameters.lfo_tempo_beats, 0.0F,
                                              0.0F, 16.0F);
    parameters.lfo_depth_cents = clamp_finite(parameters.lfo_depth_cents, 0.0F,
                                              0.0F, 50.0F);
    return parameters;
}

std::size_t FractalChromaticPitch::memory_bytes() const noexcept {
    std::size_t bytes = sizeof(*this) + history_.capacity() * sizeof(float);
    for (const auto& line : post_delay_history_) {
        bytes += line.capacity() * sizeof(float);
    }
    return bytes;
}

void FractalChromaticPitch::rebuild_voice_states() noexcept {
    const float window = sample_rate_ * (kPitchWindowMs / 1000.0F);
    for (std::size_t index = 0; index < voice_state_.size(); ++index) {
        const auto& parameters = parameters_.voices[index];
        auto& state = voice_state_[index];
        const float shift = std::clamp(
            parameters.shift_semitones * parameters_.master_pitch_scale,
            kMinShift, kMaxShift);
        const float cents = shift * 100.0F +
                            parameters.detune_cents;
        state.ratio = std::exp2(cents / 1200.0F);
        state.window_frames = std::max(1.0F, window);
        const float tempo_delay_ms = parameters.delay_tempo_beats > 0.0F
            ? 60000.0F * parameters.delay_tempo_beats /
                  parameters_.lfo_tempo_bpm
            : parameters.delay_ms;
        const float delay_ms = std::clamp(
            tempo_delay_ms * parameters_.master_delay_scale,
            kMinDelayMs, kMaxDelayMs);
        const float delay_frames = sample_rate_ * delay_ms / 1000.0F;
        state.post_delay_frames = delay_frames;
        state.level = db_to_linear(parameters.level_db);
        const float pan_percent = std::clamp(
            parameters.pan_percent * parameters_.master_pan_scale,
            -100.0F, 100.0F);
        const float pan = (pan_percent + 100.0F) * 0.005F;
        state.pan_left = std::cos(pan * kPi * 0.5F);
        state.pan_right = std::sin(pan * kPi * 0.5F);
        state.phase = 0.0F;
        state.enabled = parameters.enabled;
        state.post_delay_write_frame = 0U;
        state.post_delay_valid_frames = 0U;
        const std::size_t active_voices = parameters_.mode ==
                                                  FractalChromaticPitchMode::Dual
                                              ? 2U
                                              : 4U;
        if (index < active_voices && state.enabled &&
            state.post_delay_frames > 0.0F) {
            const std::size_t required_frames = static_cast<std::size_t>(
                std::ceil(std::max(1.0F, state.post_delay_frames))) + 2U;
            rebuild_post_delay_line(index, required_frames);
        }
    }
    master_level_ = db_to_linear(parameters_.master_level_db);
    feedback_last_.fill(0.0F);
    update_lfo_rate();
}

void FractalChromaticPitch::rebuild_post_delay_line(
    std::size_t voice, std::size_t required_frames) noexcept {
    if (voice >= post_delay_history_.size()) return;
    auto& line = post_delay_history_[voice];
    try {
        if (line.size() < required_frames) {
            line.resize(required_frames, 0.0F);
        }
        std::fill(line.begin(), line.end(), 0.0F);
    } catch (...) {
        line.clear();
        voice_state_[voice].enabled = false;
        voice_state_[voice].post_delay_frames = 0.0F;
    }
}

float FractalChromaticPitch::process_voice_delay(
    std::size_t voice, float input) noexcept {
    auto& state = voice_state_[voice];
    auto& line = post_delay_history_[voice];
    if (line.size() < 3U) {
        return input;
    }

    // Keep a reserved line warm while the visible delay is zero. This allows
    // realtime parameter changes to enable a delay without allocation, a bulk
    // clear, or replaying stale samples.
    if (state.post_delay_frames <= 0.0F) {
        line[state.post_delay_write_frame] = safe_signal(input);
        if (++state.post_delay_write_frame == line.size()) {
            state.post_delay_write_frame = 0U;
        }
        state.post_delay_valid_frames = std::min(
            state.post_delay_valid_frames + 1U, line.size());
        return input;
    }

    const float delay = std::clamp(
        state.post_delay_frames, 1.0F,
        static_cast<float>(line.size() - 2U));
    const float write_position = static_cast<float>(state.post_delay_write_frame);
    float read_position = write_position - delay;
    if (read_position < 0.0F) {
        read_position += static_cast<float>(line.size());
    }
    float delayed = 0.0F;
    if (state.post_delay_valid_frames >=
        static_cast<std::size_t>(std::ceil(delay))) {
        const auto first_index = static_cast<std::size_t>(read_position);
        const auto second_index = first_index + 1U == line.size()
            ? 0U
            : first_index + 1U;
        const float fraction = read_position - static_cast<float>(first_index);
        delayed = line[first_index] +
            fraction * (line[second_index] - line[first_index]);
    }
    const float feedback = parameters_.mode ==
                                   FractalChromaticPitchMode::QuadDelay
                               ? std::clamp(
                                     parameters_.voices[voice].feedback *
                                         parameters_.master_feedback_scale,
                                     0.0F, 0.9F)
                               : 0.0F;
    line[state.post_delay_write_frame] = safe_signal(input + delayed * feedback);
    if (++state.post_delay_write_frame == line.size()) {
        state.post_delay_write_frame = 0U;
    }
    state.post_delay_valid_frames = std::min(
        state.post_delay_valid_frames + 1U, line.size());
    return safe_signal(delayed);
}

void FractalChromaticPitch::update_lfo_rate() noexcept {
    float rate_hz = parameters_.lfo_rate_hz;
    if (parameters_.lfo_tempo_beats > 0.0F) {
        rate_hz = parameters_.lfo_tempo_bpm /
                  (60.0F * parameters_.lfo_tempo_beats);
    }
    rate_hz = std::clamp(rate_hz, 0.0F, kMaximumLfoRateHz);
    const float angle = 2.0F * kPi * rate_hz / sample_rate_;
    lfo_step_sine_ = std::sin(angle);
    lfo_step_cosine_ = std::cos(angle);
    lfo_sine_ = 0.0F;
    lfo_cosine_ = 1.0F;
    lfo_normalize_counter_ = 0U;
}

float FractalChromaticPitch::read_interpolated(
    float delay_frames, std::size_t channel) const noexcept {
    if (capacity_frames_ < 2U || history_.empty()) {
        return 0.0F;
    }
    const float bounded = std::clamp(delay_frames, 1.0F,
                                     static_cast<float>(capacity_frames_ - 1U));
    const auto whole = static_cast<std::size_t>(bounded);
    const float fraction = bounded - static_cast<float>(whole);
    const auto frame_for = [this](std::size_t delay) noexcept {
        return write_frame_ >= delay ? write_frame_ - delay
                                     : write_frame_ + capacity_frames_ - delay;
    };
    const auto base = channel * capacity_frames_;
    const float nearer = history_[base + frame_for(whole)];
    const float farther = history_[base + frame_for(whole + 1U)];
    return nearer + fraction * (farther - nearer);
}

float FractalChromaticPitch::process_voice(
    std::size_t voice_index, std::size_t source_channel,
    float lfo_cents) noexcept {
    const auto& parameters = parameters_.voices[voice_index];
    auto& state = voice_state_[voice_index];
    if (!state.enabled) {
        return 0.0F;
    }
    float ratio = state.ratio;
    if (parameters_.lfo_depth_cents > 0.0F) {
        const float shift = std::clamp(
            parameters.shift_semitones * parameters_.master_pitch_scale,
            kMinShift, kMaxShift);
        const float cents = shift * 100.0F +
                            parameters.detune_cents + lfo_cents;
        ratio = std::exp2(cents / 1200.0F);
    }
    if (std::abs(ratio - 1.0F) < 0.00001F) {
        return read_interpolated(kBaseLookbackFrames, source_channel);
    }

    float phase_a = state.phase;
    if (phase_a >= 1.0F) {
        phase_a -= std::floor(phase_a);
    }
    float phase_b = phase_a + 0.5F;
    if (phase_b >= 1.0F) {
        phase_b -= 1.0F;
    }
    const float direction = ratio > 1.0F ? -1.0F : 1.0F;
    const float delay_a = direction < 0.0F ? (1.0F - phase_a) * state.window_frames
                                           : phase_a * state.window_frames;
    const float delay_b = direction < 0.0F ? (1.0F - phase_b) * state.window_frames
                                           : phase_b * state.window_frames;
    const float ramp = phase_a < 0.5F ? phase_a * 2.0F
                                      : (1.0F - phase_a) * 2.0F;
    const float weight_a = ramp * ramp * (3.0F - 2.0F * ramp);
    const float weight_b = 1.0F - weight_a;
    const float fixed_delay = kBaseLookbackFrames;
    const float first = read_interpolated(fixed_delay + delay_a, source_channel);
    const float second = read_interpolated(fixed_delay + delay_b, source_channel);
    const float output = first * weight_a + second * weight_b;

    state.phase += std::abs(ratio - 1.0F) / state.window_frames;
    if (state.phase >= 1.0F) {
        state.phase -= std::floor(state.phase);
    }
    return output;
}

void FractalChromaticPitch::process(std::span<float> interleaved,
                                    std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U || interleaved.size() < channels ||
        capacity_frames_ < 2U || history_.empty()) {
        return;
    }
    const float mix = parameters_.mix;
    const float dry_gain = 1.0F - mix;
    const bool stereo_input = parameters_.stereo_input && channels == 2U;
    const std::size_t active_voices = parameters_.mode ==
                                              FractalChromaticPitchMode::Dual
                                          ? 2U
                                          : 4U;

    for (std::size_t offset = 0; offset + channels <= interleaved.size();
         offset += channels) {
        const float dry_left = safe_signal(interleaved[offset]);
        const float dry_right = channels == 2U
                                    ? safe_signal(interleaved[offset + 1U])
                                    : dry_left;
        float source_left = dry_left;
        float source_right = dry_right;
        if (!stereo_input && channels == 2U) {
            source_left = source_right = 0.5F * (dry_left + dry_right);
        }
        float feedback_input_left = 0.0F;
        float feedback_input_right = 0.0F;
        if (parameters_.mode == FractalChromaticPitchMode::Dual) {
            const float feedback_one = std::clamp(
                parameters_.voices[0].feedback *
                    parameters_.master_feedback_scale,
                0.0F, 0.9F);
            const float feedback_two = std::clamp(
                parameters_.voices[1].feedback *
                    parameters_.master_feedback_scale,
                0.0F, 0.9F);
            feedback_input_left = feedback_last_[1] *
                                  feedback_two;
            feedback_input_right = feedback_last_[0] *
                                   feedback_one;
        }
        const float write_left = safe_signal(source_left + feedback_input_left);
        const float write_right = safe_signal(source_right + feedback_input_right);
        const std::size_t left_index = write_frame_;
        const std::size_t right_index = capacity_frames_ + write_frame_;
        history_[left_index] = write_left;
        history_[right_index] = write_right;

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        float wet_mono = 0.0F;
        std::array<float, 2> dual_voice_outputs{};
        const float lfo_offsets[4] = {
            lfo_sine_ * parameters_.lfo_depth_cents,
            lfo_cosine_ * parameters_.lfo_depth_cents,
            -lfo_sine_ * parameters_.lfo_depth_cents,
            -lfo_cosine_ * parameters_.lfo_depth_cents,
        };
        for (std::size_t voice = 0; voice < active_voices; ++voice) {
            const auto& voice_parameters = parameters_.voices[voice];
            if (!voice_parameters.enabled) {
                continue;
            }
            std::size_t source_channel = 0U;
            if (parameters_.mode == FractalChromaticPitchMode::Dual) {
                // Dual voices keep separate histories even for a mono-summed
                // input so each cross-fed return reaches the other shifter.
                source_channel = voice;
            } else if (stereo_input) {
                source_channel = voice % 2U;
            }
            float raw_shifted = safe_signal(process_voice(
                voice, source_channel, lfo_offsets[voice]));
            raw_shifted = process_voice_delay(voice, raw_shifted);
            if (voice < dual_voice_outputs.size()) {
                // Dual feedback taps follow each voice's delay but remain
                // before voice/master output gain. The return is cross-fed to
                // the other shifter on the next frame.
                dual_voice_outputs[voice] = raw_shifted;
            }
            const float shifted = safe_signal(raw_shifted *
                                              voice_state_[voice].level *
                                              master_level_);
            if (channels == 1U) {
                wet_mono += shifted * 0.5F *
                            (voice_state_[voice].pan_left +
                             voice_state_[voice].pan_right);
            } else {
                wet_left += shifted * voice_state_[voice].pan_left;
                wet_right += shifted * voice_state_[voice].pan_right;
            }
        }

        if (parameters_.mode == FractalChromaticPitchMode::Dual) {
            feedback_last_ = dual_voice_outputs;
        } else {
            feedback_last_.fill(0.0F);
        }

        write_frame_ = (write_frame_ + 1U) % capacity_frames_;
        const float next_sine = lfo_sine_ * lfo_step_cosine_ +
                                lfo_cosine_ * lfo_step_sine_;
        const float next_cosine = lfo_cosine_ * lfo_step_cosine_ -
                                  lfo_sine_ * lfo_step_sine_;
        lfo_sine_ = next_sine;
        lfo_cosine_ = next_cosine;
        if (++lfo_normalize_counter_ == 2048U) {
            const float magnitude = std::sqrt(lfo_sine_ * lfo_sine_ +
                                              lfo_cosine_ * lfo_cosine_);
            if (magnitude > 0.0F) {
                lfo_sine_ /= magnitude;
                lfo_cosine_ /= magnitude;
            }
            lfo_normalize_counter_ = 0U;
        }
        if (channels == 1U) {
            interleaved[offset] = safe_signal(dry_left * dry_gain +
                                               wet_mono * mix);
        } else {
            interleaved[offset] = safe_signal(dry_left * dry_gain +
                                               wet_left * mix);
            interleaved[offset + 1U] = safe_signal(dry_right * dry_gain +
                                                    wet_right * mix);
        }
    }
}

void FractalChromaticPitch::reset() noexcept {
    std::fill(history_.begin(), history_.end(), 0.0F);
    write_frame_ = 0U;
    for (auto& state : voice_state_) {
        state.phase = 0.0F;
        state.post_delay_write_frame = 0U;
        state.post_delay_valid_frames = 0U;
    }
    feedback_last_.fill(0.0F);
    for (auto& line : post_delay_history_) {
        std::fill(line.begin(), line.end(), 0.0F);
    }
    lfo_sine_ = 0.0F;
    lfo_cosine_ = 1.0F;
    lfo_normalize_counter_ = 0U;
}

} // namespace tabletfx
