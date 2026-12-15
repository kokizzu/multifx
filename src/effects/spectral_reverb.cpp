#include "tabletfx/effects/spectral_reverb.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx::effects {
namespace {

constexpr float kTwoPi = 6.28318530718F;
constexpr float kControlRampMs = 20.0F;
constexpr float kMaximumOutput = 16.0F;
constexpr float kPitchWindowMs = 20.0F;
constexpr float kBaseDelayMs = 3.0F;
constexpr float kStereoDelayOffsetMs = 0.19F;
constexpr float kMaximumPitchFeedback = 0.42F;

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate < 8000.0F ||
        sample_rate > 192000.0F) {
        throw std::invalid_argument(
            "Spectral reverb sample rate must be between 8 kHz and 192 kHz");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels != 1U && channels != 2U) {
        throw std::invalid_argument(
            "Spectral reverb supports mono or stereo only");
    }
    return channels;
}

std::size_t frames_for_ms(float sample_rate, float milliseconds) noexcept {
    return std::max<std::size_t>(
        2U, static_cast<std::size_t>(std::llround(
                static_cast<double>(sample_rate) * milliseconds / 1000.0)));
}

tabletfx::PlateReverbParameters plate_parameters(
    const SpectralReverbParameters& parameters) noexcept {
    tabletfx::PlateReverbParameters result;
    result.decay_seconds = parameters.decay_seconds;
    result.pre_delay_ms = 0.0F;
    result.damping_hz = 14000.0F;
    result.diffusion = 0.82F;
    result.balance = 1.0F;
    result.mix = 1.0F;
    result.level_db = 0.0F;
    result.spillover = true;
    return result;
}

float finite_sample(float value) noexcept {
    return std::isfinite(value)
        ? std::clamp(value, -kMaximumOutput, kMaximumOutput)
        : 0.0F;
}

}  // namespace

SpectralReverb::SpectralReverb(float sample_rate, std::uint16_t channels,
                               SpectralReverbParameters parameters)
    : sample_rate_(checked_sample_rate(sample_rate)),
      channels_(checked_channels(channels)),
      pitch_window_frames_(frames_for_ms(sample_rate_, kPitchWindowMs)),
      base_delay_frames_(frames_for_ms(sample_rate_, kBaseDelayMs)),
      ring_frames_(base_delay_frames_ + pitch_window_frames_ +
                   frames_for_ms(sample_rate_, kStereoDelayOffsetMs) + 2U),
      reverb_(sample_rate_, channels_, plate_parameters(parameters)),
      pitch_history_(ring_frames_ * channels_, 0.0F) {
    const double samples = static_cast<double>(sample_rate_) *
                           static_cast<double>(kControlRampMs) / 1000.0;
    ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::llround(samples)));
    configure(parameters);
    reset();
}

std::size_t SpectralReverb::memory_bytes() const noexcept {
    return sizeof(*this) +
           (reverb_.memory_bytes() - sizeof(reverb_)) +
           pitch_history_.capacity() * sizeof(float);
}

void SpectralReverb::configure(SpectralReverbParameters parameters) noexcept {
    const SpectralReverbParameters defaults{};
    const float maximum_tone = std::min(20000.0F, sample_rate_ * 0.45F);
    parameters.decay_seconds = bounded(
        parameters.decay_seconds, defaults.decay_seconds, 0.2F, 12.0F);
    parameters.tone_hz = bounded(
        parameters.tone_hz, defaults.tone_hz, 500.0F, maximum_tone);
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.spectrum = bounded(
        parameters.spectrum, defaults.spectrum, 0.0F, 1.0F);
    parameters.pitch_semitones = bounded(
        parameters.pitch_semitones, defaults.pitch_semitones, 1.0F, 12.0F);
    parameters_ = parameters;

    const float previous_mix = mix_;
    const float previous_spectrum = spectrum_;
    const float previous_tone_alpha = tone_alpha_;
    const double previous_pitch_increment = pitch_phase_increment_;
    target_mix_ = parameters_.mix;
    target_spectrum_ = parameters_.spectrum;
    target_tone_alpha_ = 1.0F - std::exp(
        -kTwoPi * parameters_.tone_hz / sample_rate_);
    const double pitch_ratio = std::exp2(
        static_cast<double>(parameters_.pitch_semitones) / 12.0);
    target_pitch_phase_increment_ =
        (1.0 - pitch_ratio) / static_cast<double>(pitch_window_frames_);

    reverb_.configure(plate_parameters(parameters_));
    const float ramp = static_cast<float>(ramp_total_);
    mix_step_ = (target_mix_ - previous_mix) / ramp;
    spectrum_step_ = (target_spectrum_ - previous_spectrum) / ramp;
    tone_alpha_step_ = (target_tone_alpha_ - previous_tone_alpha) / ramp;
    pitch_phase_increment_step_ =
        (target_pitch_phase_increment_ - previous_pitch_increment) /
        static_cast<double>(ramp);
    ramp_remaining_ = ramp_total_;
}

void SpectralReverb::process(std::span<float> interleaved,
                             std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U || interleaved.empty()) return;
    bypassed_cleared_ = false;
    has_enabled_history_ = true;
    process_internal(interleaved, false);
}

void SpectralReverb::process_bypassed(std::span<float> interleaved,
                                      std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U) return;
    if (!parameters_.spillover) {
        if (!bypassed_cleared_) {
            reset();
            bypassed_cleared_ = true;
        }
        return;
    }
    if (!has_enabled_history_) return;
    process_internal(interleaved, true);
}

void SpectralReverb::reset() noexcept {
    reverb_.reset();
    std::fill(pitch_history_.begin(), pitch_history_.end(), 0.0F);
    tone_state_.fill(0.0F);
    feedback_state_.fill(0.0F);
    pitch_write_frame_ = 0U;
    pitch_phase_ = 0.5;
    mix_ = target_mix_;
    spectrum_ = target_spectrum_;
    tone_alpha_ = target_tone_alpha_;
    pitch_phase_increment_ = target_pitch_phase_increment_;
    mix_step_ = 0.0F;
    spectrum_step_ = 0.0F;
    tone_alpha_step_ = 0.0F;
    pitch_phase_increment_step_ = 0.0;
    ramp_remaining_ = 0U;
    bypassed_cleared_ = false;
    has_enabled_history_ = false;
}

float SpectralReverb::bounded(float value, float fallback,
                              float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

void SpectralReverb::advance_controls() noexcept {
    if (ramp_remaining_ == 0U) return;
    mix_ += mix_step_;
    spectrum_ += spectrum_step_;
    tone_alpha_ += tone_alpha_step_;
    pitch_phase_increment_ += pitch_phase_increment_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) {
        mix_ = target_mix_;
        spectrum_ = target_spectrum_;
        tone_alpha_ = target_tone_alpha_;
        pitch_phase_increment_ = target_pitch_phase_increment_;
        mix_step_ = 0.0F;
        spectrum_step_ = 0.0F;
        tone_alpha_step_ = 0.0F;
        pitch_phase_increment_step_ = 0.0;
    }
}

float SpectralReverb::read_pitch_history(std::size_t channel,
                                        float delay_frames) const noexcept {
    const double newest = static_cast<double>(pitch_write_frame_);
    double position = newest - static_cast<double>(delay_frames);
    const double capacity = static_cast<double>(ring_frames_);
    while (position < 0.0) position += capacity;
    while (position >= capacity) position -= capacity;
    const std::size_t first = static_cast<std::size_t>(position);
    const std::size_t second = first + 1U == ring_frames_ ? 0U : first + 1U;
    const float fraction = static_cast<float>(position - static_cast<double>(first));
    const float a = pitch_history_[first * channels_ + channel];
    const float b = pitch_history_[second * channels_ + channel];
    return a + fraction * (b - a);
}

void SpectralReverb::process_internal(std::span<float> interleaved,
                                      bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    std::array<float, kMaximumChannels> dry{};
    std::array<float, kMaximumChannels> reverb_input{};
    const float window = static_cast<float>(pitch_window_frames_);
    const float base_delay = static_cast<float>(base_delay_frames_);
    const float stereo_offset = static_cast<float>(
        frames_for_ms(sample_rate_, kStereoDelayOffsetMs));

    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_controls();
        const std::size_t offset = frame * channels_;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float input = finite_sample(interleaved[offset + channel]);
            dry[channel] = input;
            reverb_input[channel] = finite_sample(
                (bypassed ? 0.0F : dry[channel]) +
                feedback_state_[channel]);
            interleaved[offset + channel] = reverb_input[channel];
        }

        reverb_.process(interleaved.subspan(offset, channels_), channels_);
        const double phase_b = pitch_phase_ >= 0.5
            ? pitch_phase_ - 0.5
            : pitch_phase_ + 0.5;
        const float weight_a = static_cast<float>(
            0.5 - 0.5 * std::cos(6.28318530717958647692 * pitch_phase_));
        const float weight_b = 1.0F - weight_a;

        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float plate_wet = finite_sample(interleaved[offset + channel]);
            pitch_history_[pitch_write_frame_ * channels_ + channel] = plate_wet;
            const float channel_base = base_delay +
                (channel == 0U ? 0.0F : stereo_offset);
            const float delay_a = channel_base +
                static_cast<float>(pitch_phase_) * window;
            const float delay_b = channel_base +
                static_cast<float>(phase_b) * window;
            const float shifted = finite_sample(
                weight_a * read_pitch_history(channel, delay_a) +
                weight_b * read_pitch_history(channel, delay_b));
            const float spectral_wet = finite_sample(
                plate_wet * (1.0F - spectrum_) + shifted * spectrum_);
            tone_state_[channel] += tone_alpha_ *
                (spectral_wet - tone_state_[channel]);
            if (!std::isfinite(tone_state_[channel])) tone_state_[channel] = 0.0F;
            feedback_state_[channel] = finite_sample(
                shifted * (kMaximumPitchFeedback * spectrum_));
            const float direct = bypassed
                ? dry[channel]
                : dry[channel] * (1.0F - mix_);
            interleaved[offset + channel] = finite_sample(
                direct + tone_state_[channel] * mix_);
        }

        pitch_write_frame_ = pitch_write_frame_ + 1U == ring_frames_
            ? 0U
            : pitch_write_frame_ + 1U;
        pitch_phase_ += pitch_phase_increment_;
        while (pitch_phase_ < 0.0) pitch_phase_ += 1.0;
        while (pitch_phase_ >= 1.0) pitch_phase_ -= 1.0;
    }
}

}  // namespace tabletfx::effects
