#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {


float safe_sample(float sample) noexcept {
    return std::isfinite(sample) ? std::clamp(sample, -16.0F, 16.0F) : 0.0F;
}

} // namespace

StereoHarmonicTremolo::StereoHarmonicTremolo(
    float sample_rate, StereoHarmonicTremoloParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

float StereoHarmonicTremolo::bounded(float value, float fallback,
                                     float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

std::size_t StereoHarmonicTremolo::smoothing_frames() const noexcept {
    const double frames = static_cast<double>(sample_rate_) *
                          static_cast<double>(parameters_.smoothing_ms) / 1000.0;
    return static_cast<std::size_t>(std::llround(frames));
}

void StereoHarmonicTremolo::ramp_to(float target, float& current,
                                    float& ramp_step,
                                    std::size_t& remaining) noexcept {
    const std::size_t frames = smoothing_frames();
    if (frames == 0U) {
        current = target;
        ramp_step = 0.0F;
        remaining = 0U;
        return;
    }
    ramp_step = (target - current) / static_cast<float>(frames);
    remaining = frames;
}

void StereoHarmonicTremolo::configure(
    float sample_rate, StereoHarmonicTremoloParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    parameters.rate_hz = bounded(parameters.rate_hz, 3.0F,
                                 kMinimumRateHz, kMaximumRateHz);
    parameters.depth = bounded(parameters.depth, 0.55F, 0.0F, 1.0F);
    parameters.crossover_hz = bounded(
        parameters.crossover_hz, 800.0F, kMinimumCrossoverHz,
        std::min(kMaximumCrossoverHz, sample_rate_ * 0.45F));
    parameters.stereo_width = bounded(parameters.stereo_width, 0.7F, 0.0F, 1.0F);
    parameters.mix = bounded(parameters.mix, 0.65F, 0.0F, 1.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms, 10.0F,
                                      0.0F, 100.0F);
    parameters_ = parameters;

    depth_current_ = parameters_.depth;
    depth_step_ = 0.0F;
    depth_ramp_remaining_ = 0U;
    width_current_ = parameters_.stereo_width;
    width_step_ = 0.0F;
    width_ramp_remaining_ = 0U;
    mix_current_ = parameters_.mix;
    mix_step_ = 0.0F;
    mix_ramp_remaining_ = 0U;
    update_filter_target(parameters_.crossover_hz);
    lowpass_coefficient_ = lowpass_target_;
    lowpass_step_ = 0.0F;
    lowpass_ramp_remaining_ = 0U;

    const float phase_step = kTwoPi * parameters_.rate_hz / sample_rate_;
    sine_increment_ = std::sin(phase_step);
    cosine_increment_ = std::cos(phase_step);
    reset();
}

void StereoHarmonicTremolo::update_filter_target(float crossover_hz) noexcept {
    const float nyquist_limited = std::min(kMaximumCrossoverHz,
                                           sample_rate_ * 0.45F);
    const float bounded_crossover = bounded(crossover_hz, 800.0F,
                                            kMinimumCrossoverHz,
                                            nyquist_limited);
    parameters_.crossover_hz = bounded_crossover;
    lowpass_target_ = 1.0F - std::exp(
        -kTwoPi * bounded_crossover / sample_rate_);
}

void StereoHarmonicTremolo::set_rate_hz(float rate_hz) noexcept {
    parameters_.rate_hz = bounded(rate_hz, parameters_.rate_hz,
                                  kMinimumRateHz, kMaximumRateHz);
    const float phase_step = kTwoPi * parameters_.rate_hz / sample_rate_;
    sine_increment_ = std::sin(phase_step);
    cosine_increment_ = std::cos(phase_step);
}

void StereoHarmonicTremolo::set_depth(float depth) noexcept {
    parameters_.depth = bounded(depth, parameters_.depth, 0.0F, 1.0F);
    ramp_to(parameters_.depth, depth_current_, depth_step_,
            depth_ramp_remaining_);
}

void StereoHarmonicTremolo::set_crossover_hz(float crossover_hz) noexcept {
    const float previous = parameters_.crossover_hz;
    update_filter_target(bounded(
        crossover_hz, previous, kMinimumCrossoverHz,
        std::min(kMaximumCrossoverHz, sample_rate_ * 0.45F)));
    ramp_to(lowpass_target_, lowpass_coefficient_, lowpass_step_,
            lowpass_ramp_remaining_);
}

void StereoHarmonicTremolo::set_stereo_width(float stereo_width) noexcept {
    parameters_.stereo_width = bounded(stereo_width, parameters_.stereo_width,
                                       0.0F, 1.0F);
    ramp_to(parameters_.stereo_width, width_current_, width_step_,
            width_ramp_remaining_);
}

void StereoHarmonicTremolo::set_mix(float mix) noexcept {
    parameters_.mix = bounded(mix, parameters_.mix, 0.0F, 1.0F);
    ramp_to(parameters_.mix, mix_current_, mix_step_, mix_ramp_remaining_);
}

void StereoHarmonicTremolo::set_smoothing_ms(float smoothing_ms) noexcept {
    parameters_.smoothing_ms = bounded(smoothing_ms, 10.0F, 0.0F, 100.0F);
}

void StereoHarmonicTremolo::advance_ramps() noexcept {
    if (depth_ramp_remaining_ > 0U) {
        depth_current_ += depth_step_;
        if (--depth_ramp_remaining_ == 0U) {
            depth_current_ = parameters_.depth;
            depth_step_ = 0.0F;
        }
    }
    if (width_ramp_remaining_ > 0U) {
        width_current_ += width_step_;
        if (--width_ramp_remaining_ == 0U) {
            width_current_ = parameters_.stereo_width;
            width_step_ = 0.0F;
        }
    }
    if (mix_ramp_remaining_ > 0U) {
        mix_current_ += mix_step_;
        if (--mix_ramp_remaining_ == 0U) {
            mix_current_ = parameters_.mix;
            mix_step_ = 0.0F;
        }
    }
    if (lowpass_ramp_remaining_ > 0U) {
        lowpass_coefficient_ += lowpass_step_;
        if (--lowpass_ramp_remaining_ == 0U) {
            lowpass_coefficient_ = lowpass_target_;
            lowpass_step_ = 0.0F;
        }
    }
}

void StereoHarmonicTremolo::advance_lfo() noexcept {
    const float next_sine = sine_phase_ * cosine_increment_ +
                            cosine_phase_ * sine_increment_;
    const float next_cosine = cosine_phase_ * cosine_increment_ -
                              sine_phase_ * sine_increment_;
    sine_phase_ = next_sine;
    cosine_phase_ = next_cosine;

    // Correct small recurrence drift infrequently, keeping process() free of
    // per-sample trigonometric calls.
    if (++normalization_counter_ == 4096U) {
        const float magnitude_squared = sine_phase_ * sine_phase_ +
                                        cosine_phase_ * cosine_phase_;
        const float correction = 1.0F / std::sqrt(magnitude_squared);
        sine_phase_ *= correction;
        cosine_phase_ *= correction;
        normalization_counter_ = 0U;
    }
}

void StereoHarmonicTremolo::process(std::span<float> interleaved,
                                    std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_ramps();
        const std::size_t offset = frame * channels;
        const float dry_left = safe_sample(interleaved[offset]);
        const float dry_right = channels == 2U
                                    ? safe_sample(interleaved[offset + 1U])
                                    : dry_left;

        low_state_left_ += lowpass_coefficient_ *
                           (dry_left - low_state_left_);
        const float low_left = low_state_left_;
        const float high_left = dry_left - low_left;

        float low_right = low_left;
        float high_right = high_left;
        if (channels == 2U) {
            low_state_right_ += lowpass_coefficient_ *
                                (dry_right - low_state_right_);
            low_right = low_state_right_;
            high_right = dry_right - low_right;
        }

        const float lfo = sine_phase_;
        const float low_gain = 1.0F - depth_current_ * 0.5F * (1.0F + lfo);
        const float high_gain = 1.0F - depth_current_ * 0.5F * (1.0F - lfo);
        float wet_left = low_left * low_gain + high_left * high_gain;
        float wet_right = low_right * low_gain + high_right * high_gain;

        if (channels == 2U && depth_current_ > 0.0F && width_current_ > 0.0F) {
            const float low_cross = std::clamp(
                width_current_ * depth_current_ * 0.5F * (1.0F - lfo),
                0.0F, 1.0F);
            const float high_cross = std::clamp(
                width_current_ * depth_current_ * 0.5F * (1.0F + lfo),
                0.0F, 1.0F);
            const float routed_low_left = low_left +
                low_cross * (low_right - low_left);
            const float routed_low_right = low_right +
                low_cross * (low_left - low_right);
            const float routed_high_left = high_left +
                high_cross * (high_right - high_left);
            const float routed_high_right = high_right +
                high_cross * (high_left - high_right);
            wet_left = routed_low_left * low_gain +
                       routed_high_left * high_gain;
            wet_right = routed_low_right * low_gain +
                        routed_high_right * high_gain;
        }

        const float mix = mix_current_;
        interleaved[offset] = safe_sample(
            dry_left * (1.0F - mix) + wet_left * mix);
        if (channels == 2U) {
            interleaved[offset + 1U] = safe_sample(
                dry_right * (1.0F - mix) + wet_right * mix);
        }
        advance_lfo();
    }
}

void StereoHarmonicTremolo::reset_modulation_phase() noexcept {
    sine_phase_ = 0.0F;
    cosine_phase_ = 1.0F;
    normalization_counter_ = 0U;
}

void StereoHarmonicTremolo::reset() noexcept {
    low_state_left_ = 0.0F;
    low_state_right_ = 0.0F;
    reset_modulation_phase();
}

} // namespace tabletfx
