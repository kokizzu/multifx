#include "tabletfx/effects/fractal_custom_shifter.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx::effects {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 192000.0F;
constexpr float kMinimumTrackedPitchHz = 55.0F;
constexpr float kMaximumTrackedPitchHz = 1100.0F;
constexpr float kPitchConfirmationCents = 55.0F;
constexpr std::uint8_t kRequiredPitchObservations = 2U;
constexpr int kAReferencePitchClass = 9;

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate < kMinimumSampleRate ||
        sample_rate > kMaximumSampleRate) {
        throw std::invalid_argument(
            "FractalCustomShifter sample rate must be 8-192 kHz");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels != 1U && channels != 2U) {
        throw std::invalid_argument(
            "FractalCustomShifter supports one or two channels");
    }
    return channels;
}

int positive_modulo(int value, int modulus) noexcept {
    const int remainder = value % modulus;
    return remainder < 0 ? remainder + modulus : remainder;
}

}  // namespace

FractalChromaticPitchParameters FractalCustomShifter::reserve_shifter_state(
    float /*sample_rate*/) noexcept {
    FractalChromaticPitchParameters parameters;
    parameters.mode = FractalChromaticPitchMode::Dual;
    parameters.stereo_input = false;
    parameters.mix = 0.35F;
    parameters.master_level_db = 0.0F;
    parameters.lfo_tempo_beats = 0.0F;
    parameters.lfo_depth_cents = 0.0F;
    for (auto& voice : parameters.voices) {
        voice.enabled = false;
        voice.feedback = 0.0F;
        voice.delay_tempo_beats = 0.0F;
    }
    for (std::size_t voice = 0; voice < 2U; ++voice) {
        parameters.voices[voice].enabled = false;
        parameters.voices[voice].delay_ms = 0.0F;
        parameters.voices[voice].level_db = -9.0F;
        parameters.voices[voice].pan_percent = 0.0F;
    }
    return parameters;
}

FractalCustomShifter::FractalCustomShifter(float sample_rate,
                                           std::uint16_t channels)
    : sample_rate_(checked_sample_rate(sample_rate)),
      channels_(checked_channels(channels)),
      tracker_(sample_rate_),
      shifter_(sample_rate_, reserve_shifter_state(sample_rate_), 2U, false) {
    config_ = sanitize(config_);
    glide_alpha_per_sample_ = 1.0F;
    if (!configure(config_)) {
        throw std::runtime_error(
            "FractalCustomShifter could not apply its reserved defaults");
    }
}

FractalCustomShifterConfig FractalCustomShifter::sanitize(
    FractalCustomShifterConfig config) noexcept {
    config.key = std::clamp(config.key, 0, 11);
    if (!std::isfinite(config.glide_ms)) config.glide_ms = 0.0F;
    config.glide_ms = std::clamp(config.glide_ms, 0.0F, 500.0F);
    if (!std::isfinite(config.mix)) config.mix = 0.35F;
    config.mix = std::clamp(config.mix, 0.0F, 1.0F);
    if (!std::isfinite(config.master_level_db)) {
        config.master_level_db = 0.0F;
    }
    config.master_level_db = std::clamp(config.master_level_db, -60.0F, 12.0F);
    if (!std::isfinite(config.formant_shift_semitones)) {
        config.formant_shift_semitones = 0.0F;
    }
    config.formant_shift_semitones = std::clamp(
        config.formant_shift_semitones, -12.0F, 12.0F);
    for (auto& voice : config.voices) {
        for (auto& shift : voice.note_shift_semitones) {
            shift = static_cast<std::int8_t>(std::clamp<int>(shift, -24, 24));
        }
        if (!std::isfinite(voice.detune_cents)) voice.detune_cents = 0.0F;
        voice.detune_cents = std::clamp(voice.detune_cents, -50.0F, 50.0F);
        if (!std::isfinite(voice.delay_ms)) voice.delay_ms = 0.0F;
        voice.delay_ms = std::clamp(voice.delay_ms, 0.0F, 2000.0F);
        if (!std::isfinite(voice.level_db)) voice.level_db = -9.0F;
        voice.level_db = std::clamp(voice.level_db, -60.0F, 12.0F);
        if (!std::isfinite(voice.pan_percent)) voice.pan_percent = 0.0F;
        voice.pan_percent = std::clamp(voice.pan_percent, -100.0F, 100.0F);
    }
    return config;
}

bool FractalCustomShifter::configure(
    const FractalCustomShifterConfig& requested) noexcept {
    const auto next = sanitize(requested);
    auto parameters = shifter_.parameters();
    parameters.mode = FractalChromaticPitchMode::Dual;
    parameters.stereo_input = false;
    parameters.mix = next.mix;
    parameters.master_level_db = next.master_level_db;
    parameters.master_pitch_scale = 1.0F;
    parameters.master_delay_scale = 1.0F;
    parameters.master_feedback_scale = 0.0F;
    parameters.lfo_depth_cents = 0.0F;
    parameters.lfo_tempo_beats = 0.0F;
    parameters.voices[2].enabled = false;
    parameters.voices[3].enabled = false;
    for (std::size_t voice = 0; voice < next.voices.size(); ++voice) {
        auto& destination = parameters.voices[voice];
        const auto& source = next.voices[voice];
        // Apply requested delays to storage prepared during effect setup.
        // Disable the voices again below until a note is confirmed. The browser
        // adapter calls configure from the worklet message handler, never from
        // the render callback, so a first use of Delay cannot allocate in audio.
        destination.enabled = true;
        destination.shift_semitones = current_shift_semitones_[voice];
        destination.detune_cents = source.detune_cents;
        destination.delay_ms = source.delay_ms;
        destination.level_db = source.level_db;
        destination.pan_percent = source.pan_percent;
        destination.feedback = 0.0F;
        destination.delay_tempo_beats = 0.0F;
    }
    shifter_.set_parameters(parameters);
    for (std::size_t voice = 0; voice < next.voices.size(); ++voice) {
        (void)shifter_.set_voice_formant_controls_realtime(
            voice, next.formant_correction_enabled,
            next.formant_shift_semitones);
        (void)shifter_.set_voice_enabled_realtime(
            voice, enabled_ && has_valid_pitch_);
    }

    config_ = next;
    glide_alpha_per_sample_ = config_.glide_ms <= 0.0F
        ? 1.0F
        : 1.0F - std::exp(-1000.0F /
                          (config_.glide_ms * sample_rate_));
    if (has_valid_pitch_) update_voice_shifts(detected_input_midi_note_);
    return true;
}

void FractalCustomShifter::set_enabled(bool enabled) noexcept {
    if (enabled_ == enabled) return;
    enabled_ = enabled;
    reset();
}

void FractalCustomShifter::reset() noexcept {
    tracker_.reset();
    shifter_.reset();
    detected_input_frequency_hz_ = 0.0F;
    pending_input_frequency_hz_ = 0.0F;
    detected_input_midi_note_ = 0;
    pending_pitch_observations_ = 0U;
    has_valid_pitch_ = false;
    current_shift_semitones_.fill(0.0F);
    target_shift_semitones_.fill(0.0F);
    for (std::size_t voice = 0; voice < current_shift_semitones_.size(); ++voice) {
        (void)shifter_.set_voice_pitch_realtime(voice, 0.0F);
        (void)shifter_.set_voice_enabled_realtime(voice, false);
    }
}

void FractalCustomShifter::process(std::span<float> interleaved,
                                   std::uint16_t channels) noexcept {
    if (!enabled_ || channels != channels_ || channels == 0U) return;
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels_;
        const float left = interleaved[offset];
        const float right = channels_ == 2U ? interleaved[offset + 1U] : left;
        float frequency_hz = 0.0F;
        std::uint32_t window_samples = 0U;
        if (tracker_.process_sample(left, right, frequency_hz, window_samples,
                                   tracker_frame_scratch_,
                                   tracker_difference_scratch_)) {
            (void)window_samples;
            accept_pitch(frequency_hz);
        }

        if (has_valid_pitch_ && config_.glide_ms > 0.0F) {
            for (std::size_t voice = 0; voice < current_shift_semitones_.size();
                 ++voice) {
                const float before = current_shift_semitones_[voice];
                current_shift_semitones_[voice] += glide_alpha_per_sample_ *
                    (target_shift_semitones_[voice] - before);
                if (std::abs(current_shift_semitones_[voice] - before) > 1.0e-5F) {
                    (void)shifter_.set_voice_pitch_realtime(
                        voice, current_shift_semitones_[voice]);
                }
            }
        }
        shifter_.process(
            std::span<float>(interleaved.data() + offset, channels_), channels_);
    }
}

std::size_t FractalCustomShifter::memory_bytes() const noexcept {
    return sizeof(*this) + shifter_.memory_bytes() - sizeof(shifter_);
}

int FractalCustomShifter::shift_for_note(
    const FractalCustomShifterConfig& config, std::size_t voice,
    int input_midi_note) noexcept {
    if (voice >= config.voices.size()) return 0;
    const int pitch_class = positive_modulo(input_midi_note, 12);
    const int map_index = positive_modulo(
        pitch_class - (std::clamp(config.key, 0, 11) - kAReferencePitchClass),
        12);
    return static_cast<int>(config.voices[voice].note_shift_semitones[
        static_cast<std::size_t>(map_index)]);
}

void FractalCustomShifter::accept_pitch(float frequency_hz) noexcept {
    if (!std::isfinite(frequency_hz) ||
        frequency_hz < kMinimumTrackedPitchHz ||
        frequency_hz > kMaximumTrackedPitchHz) {
        pending_input_frequency_hz_ = 0.0F;
        pending_pitch_observations_ = 0U;
        return;
    }

    if (has_valid_pitch_ && detected_input_frequency_hz_ > 0.0F) {
        const float deviation_cents = std::abs(
            1200.0F * std::log2(frequency_hz / detected_input_frequency_hz_));
        if (std::isfinite(deviation_cents) && deviation_cents <=
                                                   kPitchConfirmationCents) {
            detected_input_frequency_hz_ = frequency_hz;
            return;
        }
    }

    const bool matches_pending = pending_input_frequency_hz_ > 0.0F &&
        std::abs(1200.0F * std::log2(
            frequency_hz / pending_input_frequency_hz_)) <=
            kPitchConfirmationCents;
    if (matches_pending) {
        pending_input_frequency_hz_ = frequency_hz;
        pending_pitch_observations_ = static_cast<std::uint8_t>(
            std::min<unsigned>(kRequiredPitchObservations,
                static_cast<unsigned>(pending_pitch_observations_) + 1U));
    } else {
        pending_input_frequency_hz_ = frequency_hz;
        pending_pitch_observations_ = 1U;
    }
    if (pending_pitch_observations_ < kRequiredPitchObservations) return;

    const float midi_value = 69.0F + 12.0F * std::log2(frequency_hz / 440.0F);
    if (!std::isfinite(midi_value)) return;
    const int midi_note = static_cast<int>(std::floor(midi_value + 0.5F));
    detected_input_frequency_hz_ = frequency_hz;
    pending_input_frequency_hz_ = 0.0F;
    pending_pitch_observations_ = 0U;
    has_valid_pitch_ = true;
    if (midi_note != detected_input_midi_note_ || current_shift_semitones_[0] == 0.0F) {
        detected_input_midi_note_ = midi_note;
        update_voice_shifts(midi_note);
    }
    for (std::size_t voice = 0; voice < 2U; ++voice) {
        (void)shifter_.set_voice_enabled_realtime(voice, true);
    }
}

void FractalCustomShifter::update_voice_shifts(int input_midi_note) noexcept {
    for (std::size_t voice = 0; voice < target_shift_semitones_.size(); ++voice) {
        target_shift_semitones_[voice] = static_cast<float>(
            shift_for_note(config_, voice, input_midi_note));
        if (config_.glide_ms <= 0.0F) {
            current_shift_semitones_[voice] = target_shift_semitones_[voice];
            (void)shifter_.set_voice_pitch_realtime(
                voice, current_shift_semitones_[voice]);
        }
    }
}

}  // namespace tabletfx::effects
