#include "tabletfx/effects/flanger.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {

namespace {

float triangle_lfo_value(float phase_cycles) noexcept {
    // The caller supplies one normalized phase, or the sum of two normalized
    // channel phases. Reduce with bounded branches instead of a per-sample
    // modulo operation.
    if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
    if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
    else if (phase_cycles < 0.0F) phase_cycles += 1.0F;
    float shifted = phase_cycles + 0.25F;
    if (shifted >= 1.0F) shifted -= 1.0F;
    return 1.0F - 4.0F * std::abs(shifted - 0.5F);
}

float saw_lfo_value(FlangerLfoWaveform waveform, float phase_cycles) noexcept {
    // The left/right sum spans less than two cycles, so one wrap is sufficient.
    if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
    else if (phase_cycles < 0.0F) phase_cycles += 1.0F;
    return waveform == FlangerLfoWaveform::SawUp
        ? (2.0F * phase_cycles - 1.0F)
        : (1.0F - 2.0F * phase_cycles);
}

bool is_phase_cycle_waveform(FlangerLfoWaveform waveform) noexcept {
    return waveform == FlangerLfoWaveform::Triangle ||
        waveform == FlangerLfoWaveform::SawUp ||
        waveform == FlangerLfoWaveform::SawDown;
}

float next_random_lfo_value(std::uint32_t& state) noexcept {
    // Xorshift32 is deterministic, has no setup or allocation cost, and only
    // runs when this sample-and-hold LFO crosses a cycle boundary.
    state ^= state << 13U;
    state ^= state >> 17U;
    state ^= state << 5U;
    return static_cast<float>(state >> 8U) * (2.0F / 16777216.0F) - 1.0F;
}

bool is_random_lfo(FlangerLfoWaveform waveform) noexcept {
    return waveform == FlangerLfoWaveform::Random;
}

bool flanger_lfo_uses_phase_cycles(const FlangerParameters& parameters) noexcept {
    return is_phase_cycle_waveform(parameters.lfo_waveform) ||
        is_random_lfo(parameters.lfo_waveform) ||
        (parameters.lfo_waveform == FlangerLfoWaveform::Sine &&
         parameters.lfo_quantize_steps >= 2U);
}

} // namespace

float flanger_auto_depth_scale(const FlangerAutoDepth auto_depth,
                               const float rate_hz) noexcept {
    float exponent = 0.0F;
    switch (auto_depth) {
    case FlangerAutoDepth::Off:
        return 1.0F;
    case FlangerAutoDepth::Low:
        exponent = 0.15F;
        break;
    case FlangerAutoDepth::Medium:
        exponent = 0.30F;
        break;
    case FlangerAutoDepth::High:
        exponent = 0.45F;
        break;
    default:
        return 1.0F;
    }

    // Project-authored curve: keep the depth-to-rate relationship mild for
    // LOW, MEDIUM, and HIGH, with a one-Hz reference and bounded extremes.
    // Fractal publishes the control purpose, not this equation.
    const float rate = std::isfinite(rate_hz)
        ? std::clamp(rate_hz, 0.05F, 80.0F)
        : 1.0F;
    const float scale = std::exp2(exponent * std::log2(1.0F / rate));
    return std::clamp(scale, 0.125F, 2.0F);
}

Flanger::Flanger(float sample_rate, std::uint16_t channels,
                 FlangerParameters parameters, const bool allow_extended_rate)
    : sample_rate_(sample_rate), channels_(channels),
      allow_extended_rate_(allow_extended_rate) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0 || channels_ > 2) {
        throw std::invalid_argument("Flanger requires 8–384 kHz and mono or stereo channels");
    }
    const double frames = std::ceil(static_cast<double>(sample_rate_) *
                                    static_cast<double>(kStorageDelayMs) / 1000.0);
    if (frames > static_cast<double>(std::numeric_limits<std::size_t>::max() - 2)) {
        throw std::length_error("Flanger delay buffer is too large");
    }
    capacity_frames_ = static_cast<std::size_t>(frames) + 2;
    storage_.assign(capacity_frames_ * channels_, 0.0F);
    reset_lfo_random_state();
    set_parameters(parameters);
    retarget(true);
}

void Flanger::set_parameters(FlangerParameters parameters) noexcept {
    const bool lfo_high_cut_was_unfiltered = lfo_high_cut_alpha_ >= 1.0F;
    const bool was_filter_mode = parameters_.mode == FlangerMode::Filter;
    parameters.rate_hz = bounded(parameters.rate_hz, 0.25F, 0.05F,
                                 allow_extended_rate_
                                     ? kMaximumExtendedRateHz : kMaximumRateHz);
    parameters.mode = sanitize_mode(parameters.mode);
    parameters.lfo_waveform = sanitize_lfo_waveform(parameters.lfo_waveform);
    parameters.auto_depth = sanitize_auto_depth(parameters.auto_depth);
    parameters.color = bounded(parameters.color, 0.35F, 0.0F,
                               kFilterMaximumColor);
    parameters.tempo_bpm = bounded(parameters.tempo_bpm, 120.0F,
                                   kMinimumTempoBpm, kMaximumTempoBpm);
    if (!valid_tap_division(parameters.tap_division)) {
        parameters.tap_division = DelayDivision::quarter;
    }
    parameters.base_delay_ms = bounded(parameters.base_delay_ms, 2.0F,
                                       kMinimumDelayMs, kMaximumDelayMs);
    const float maximum_depth = std::max(
        0.0F, std::min({4.5F, parameters.base_delay_ms - 0.25F,
                        kStorageDelayMs - parameters.base_delay_ms}));
    parameters.depth_ms = bounded(parameters.depth_ms,
                                   std::min(1.0F, maximum_depth), 0.0F,
                                   maximum_depth);
    parameters.feedback = bounded(parameters.feedback, 0.35F, 0.0F, 0.9F);
    switch (parameters.feedback_polarity) {
    case FlangerFeedbackPolarity::Positive:
    case FlangerFeedbackPolarity::Negative:
        break;
    default:
        parameters.feedback_polarity = FlangerFeedbackPolarity::Positive;
        break;
    }
    parameters.mix = bounded(parameters.mix, 0.35F, 0.0F, 1.0F);
    parameters.right_channel_phase_degrees = bounded(
        parameters.right_channel_phase_degrees, 180.0F, 0.0F, 360.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms, 10.0F, 0.0F,
                                      1000.0F);
    parameters.global_mix_offset = bounded(parameters.global_mix_offset, 0.0F,
                                            -0.5F, 0.5F);
    if (parameters.lfo_quantize_steps == 1U) {
        parameters.lfo_quantize_steps = 0U;
    } else if (parameters.lfo_quantize_steps > 16U) {
        parameters.lfo_quantize_steps = 16U;
    }
    parameters.lfo_high_cut_hz = bounded(
        parameters.lfo_high_cut_hz, 50.0F, 1.0F, 50.0F);
    const bool phase_cycles_were_active =
        flanger_lfo_uses_phase_cycles(parameters_);
    const bool phase_cycles_are_active =
        flanger_lfo_uses_phase_cycles(parameters);
    if (!phase_cycles_were_active && phase_cycles_are_active) {
        lfo_phase_cycles_ = phase_cycles_from_sine_cosine(
            sine_phase_, cosine_phase_);
        right_phase_cycles_ = phase_cycles_from_sine_cosine(
            right_phase_sine_, right_phase_cosine_);
    }
    if (phase_cycles_were_active && !phase_cycles_are_active) {
        const float phase_radians = lfo_phase_cycles_ * kTwoPi;
        sine_phase_ = std::sin(phase_radians);
        cosine_phase_ = std::cos(phase_radians);
    }
    if (parameters_.lfo_quantize_steps != parameters.lfo_quantize_steps ||
        parameters_.lfo_waveform != parameters.lfo_waveform) {
        reset_lfo_quantize_state();
    }
    parameters_ = parameters;
    if (parameters_.lfo_high_cut_hz >= 50.0F) {
        // At 50 Hz the project control bypasses smoothing, preserving the
        // pre-control Flanger output and callback path.
        lfo_high_cut_alpha_ = 1.0F;
    } else {
        const float exponent = -kTwoPi * parameters_.lfo_high_cut_hz /
                               sample_rate_;
        lfo_high_cut_alpha_ = -std::expm1(exponent);
    }
    if (lfo_high_cut_alpha_ < 1.0F &&
        (lfo_high_cut_was_unfiltered ||
         (was_filter_mode && parameters_.mode == FlangerMode::Flanger))) {
        reset_lfo_high_cut_state();
    }
    target_right_phase_cycles_ =
        parameters_.right_channel_phase_degrees >= 360.0F
            ? 0.0F
            : parameters_.right_channel_phase_degrees / 360.0F;
    if (parameters_.right_channel_phase_degrees == 180.0F) {
        target_right_phase_sine_ = 0.0F;
        target_right_phase_cosine_ = -1.0F;
    } else if (parameters_.right_channel_phase_degrees == 0.0F ||
               parameters_.right_channel_phase_degrees == 360.0F) {
        target_right_phase_sine_ = 0.0F;
        target_right_phase_cosine_ = 1.0F;
    } else {
        const float phase_radians = parameters_.right_channel_phase_degrees *
                                    (kPi / 180.0F);
        target_right_phase_sine_ = std::sin(phase_radians);
        target_right_phase_cosine_ = std::cos(phase_radians);
    }
    const bool filter_mode = parameters_.mode == FlangerMode::Filter;
    target_base_delay_ms_ = filter_mode
                                ? filter_delay_ms(parameters_.rate_hz)
                                : parameters_.base_delay_ms;
    const float scaled_depth_ms = parameters_.depth_ms *
        flanger_auto_depth_scale(parameters_.auto_depth, effective_rate_hz());
    target_depth_ms_ = filter_mode
                           ? 0.0F
                           : std::min(scaled_depth_ms, maximum_depth);
    if (filter_mode) {
        // The project-authored static comb interprets Color as positive
        // feedback/intensity. Tap Division and tempo sync intentionally do
        // not affect this fixed spectral response.
        target_feedback_ = parameters_.color;
    } else {
        const float polarity = parameters_.feedback_polarity == FlangerFeedbackPolarity::Negative
                                   ? -1.0F
                                   : 1.0F;
        target_feedback_ = parameters_.feedback * polarity;
    }
    target_mix_ = parameters_.mix;
    if (parameters_.global_mix_enabled &&
        parameters_.mode == FlangerMode::Flanger) {
        // Fractal documents a global ±50% offset but not its equation. This
        // project uses an additive percentage-point interpretation.
        target_mix_ = std::clamp(target_mix_ + parameters_.global_mix_offset,
                                 0.0F, 1.0F);
    }
    prepare_rate();
    retarget(false);
}

bool Flanger::valid_tap_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole:
    case DelayDivision::dotted_half:
    case DelayDivision::half:
    case DelayDivision::dotted_quarter:
    case DelayDivision::quarter:
    case DelayDivision::quarter_triplet:
    case DelayDivision::dotted_eighth:
    case DelayDivision::eighth:
    case DelayDivision::eighth_triplet:
    case DelayDivision::dotted_sixteenth:
    case DelayDivision::sixteenth:
    case DelayDivision::sixteenth_triplet:
    case DelayDivision::thirty_second:
    case DelayDivision::sixty_fourth:
        return true;
    default:
        return false;
    }
}

FlangerMode Flanger::sanitize_mode(FlangerMode mode) noexcept {
    switch (mode) {
    case FlangerMode::Flanger:
    case FlangerMode::Filter:
        return mode;
    }
    return FlangerMode::Flanger;
}

FlangerLfoWaveform Flanger::sanitize_lfo_waveform(
    FlangerLfoWaveform waveform) noexcept {
    switch (waveform) {
    case FlangerLfoWaveform::Sine:
    case FlangerLfoWaveform::Square:
    case FlangerLfoWaveform::Triangle:
    case FlangerLfoWaveform::SawUp:
    case FlangerLfoWaveform::SawDown:
    case FlangerLfoWaveform::Random:
        return waveform;
    }
    return FlangerLfoWaveform::Sine;
}

FlangerAutoDepth Flanger::sanitize_auto_depth(
    FlangerAutoDepth auto_depth) noexcept {
    switch (auto_depth) {
    case FlangerAutoDepth::Off:
    case FlangerAutoDepth::Low:
    case FlangerAutoDepth::Medium:
    case FlangerAutoDepth::High:
        return auto_depth;
    }
    return FlangerAutoDepth::Off;
}

float Flanger::phase_cycles_from_sine_cosine(float sine,
                                             float cosine) noexcept {
    float cycles = std::atan2(sine, cosine) / kTwoPi;
    if (cycles < 0.0F) cycles += 1.0F;
    if (cycles >= 1.0F) cycles -= 1.0F;
    return cycles;
}

float Flanger::cached_quantized_lfo_value(std::uint16_t channel,
                                          float phase_cycles) noexcept {
    if (channel >= lfo_quantize_bins_.size() ||
        parameters_.lfo_quantize_steps < 2U) {
        return sine_phase_;
    }
    if (phase_cycles >= 1.0F) {
        phase_cycles -= 1.0F;
    } else if (phase_cycles < 0.0F) {
        phase_cycles += 1.0F;
    }
    const int steps = static_cast<int>(parameters_.lfo_quantize_steps);
    int bin = static_cast<int>(phase_cycles * static_cast<float>(steps));
    if (bin < 0 || bin >= steps) bin = 0;
    if (lfo_quantize_bins_[channel] != static_cast<std::int8_t>(bin)) {
        lfo_quantize_bins_[channel] = static_cast<std::int8_t>(bin);
        const float center_phase =
            (static_cast<float>(bin) + 0.5F) / static_cast<float>(steps);
        switch (parameters_.lfo_waveform) {
        case FlangerLfoWaveform::Triangle:
            lfo_quantize_values_[channel] = triangle_lfo_value(center_phase);
            break;
        case FlangerLfoWaveform::SawUp:
        case FlangerLfoWaveform::SawDown:
            lfo_quantize_values_[channel] =
                saw_lfo_value(parameters_.lfo_waveform, center_phase);
            break;
        case FlangerLfoWaveform::Square:
            lfo_quantize_values_[channel] = center_phase < 0.5F ? 1.0F : -1.0F;
            break;
        case FlangerLfoWaveform::Sine:
        default:
            lfo_quantize_values_[channel] = std::sin(center_phase * kTwoPi);
            break;
        }
    }
    return lfo_quantize_values_[channel];
}

float Flanger::filter_delay_ms(float rate_setting) noexcept {
    // The guide describes different static tonalities at different Rate
    // positions but publishes no mapping. This linear 0.5..10 ms mapping is a
    // project choice that reuses the existing short delay line.
    const float rate = bounded(rate_setting, 0.25F, kFilterMinimumRate,
                               kFilterMaximumRate);
    const float position = (rate - kFilterMinimumRate) /
                           (kFilterMaximumRate - kFilterMinimumRate);
    return kMinimumDelayMs + position * (kMaximumDelayMs - kMinimumDelayMs);
}

float Flanger::beats_for_tap_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole: return 4.0F;
    case DelayDivision::dotted_half: return 3.0F;
    case DelayDivision::half: return 2.0F;
    case DelayDivision::dotted_quarter: return 1.5F;
    case DelayDivision::quarter: return 1.0F;
    case DelayDivision::quarter_triplet: return 2.0F / 3.0F;
    case DelayDivision::dotted_eighth: return 0.75F;
    case DelayDivision::eighth: return 0.5F;
    case DelayDivision::eighth_triplet: return 1.0F / 3.0F;
    case DelayDivision::dotted_sixteenth: return 0.375F;
    case DelayDivision::sixteenth: return 0.25F;
    case DelayDivision::sixteenth_triplet: return 1.0F / 6.0F;
    case DelayDivision::thirty_second: return 0.125F;
    case DelayDivision::sixty_fourth: return 0.0625F;
    default: return 1.0F;
    }
}

float Flanger::effective_rate_hz() const noexcept {
    if (!parameters_.tempo_sync) {
        return parameters_.rate_hz;
    }
    const float rate_hz = (parameters_.tempo_bpm / 60.0F) /
                          beats_for_tap_division(parameters_.tap_division);
    return bounded(rate_hz, parameters_.rate_hz, 0.05F,
                   kMaximumSynchronizedRateHz);
}

void Flanger::process(std::span<float> interleaved,
                      std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels_;
    const float samples_per_ms = sample_rate_ * 0.001F;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (ramp_remaining_ > 0) {
            current_base_delay_ms_ += base_delay_step_;
            current_depth_ms_ += depth_step_;
            current_feedback_ += feedback_step_;
            current_mix_ += mix_step_;
            const float old_right_phase_sine = right_phase_sine_;
            right_phase_sine_ = old_right_phase_sine * right_phase_cosine_step_ +
                                right_phase_cosine_ * right_phase_sine_step_;
            right_phase_cosine_ = right_phase_cosine_ * right_phase_cosine_step_ -
                                  old_right_phase_sine * right_phase_sine_step_;
            right_phase_cycles_ += right_phase_cycles_step_;
            if (right_phase_cycles_ >= 1.0F) {
                right_phase_cycles_ -= 1.0F;
            } else if (right_phase_cycles_ < 0.0F) {
                right_phase_cycles_ += 1.0F;
            }
            --ramp_remaining_;
            if (ramp_remaining_ == 0) {
                current_base_delay_ms_ = target_base_delay_ms_;
                current_depth_ms_ = target_depth_ms_;
                current_feedback_ = target_feedback_;
                current_mix_ = target_mix_;
                right_phase_sine_ = target_right_phase_sine_;
                right_phase_cosine_ = target_right_phase_cosine_;
                right_phase_cycles_ = target_right_phase_cycles_;
                base_delay_step_ = 0.0F;
                depth_step_ = 0.0F;
                feedback_step_ = 0.0F;
                mix_step_ = 0.0F;
                right_phase_sine_step_ = 0.0F;
                right_phase_cosine_step_ = 1.0F;
                right_phase_cycles_step_ = 0.0F;
            }
        }

        const float base_delay = current_base_delay_ms_ * samples_per_ms;
        const float modulation_depth = current_depth_ms_ * samples_per_ms;
        const bool quantize_lfo =
            parameters_.lfo_quantize_steps >= 2U &&
            parameters_.lfo_waveform != FlangerLfoWaveform::Square &&
            !is_random_lfo(parameters_.lfo_waveform) &&
            parameters_.mode == FlangerMode::Flanger;
        const bool square_lfo =
            parameters_.lfo_waveform == FlangerLfoWaveform::Square &&
            parameters_.mode == FlangerMode::Flanger;
        const bool random_lfo = is_random_lfo(parameters_.lfo_waveform) &&
                                parameters_.mode == FlangerMode::Flanger;
        const bool phase_cycle_lfo =
            is_phase_cycle_waveform(parameters_.lfo_waveform) &&
            parameters_.mode == FlangerMode::Flanger;
        float left_modulation = random_lfo
            ? lfo_random_value_
            : quantize_lfo
            ? cached_quantized_lfo_value(0U, lfo_phase_cycles_)
            : phase_cycle_lfo
                ? parameters_.lfo_waveform == FlangerLfoWaveform::Triangle
                    ? triangle_lfo_value(lfo_phase_cycles_)
                    : saw_lfo_value(parameters_.lfo_waveform, lfo_phase_cycles_)
            : square_lfo ? (sine_phase_ >= 0.0F ? 1.0F : -1.0F)
                         : sine_phase_;
        float right_modulation = phase_cycle_lfo || square_lfo || random_lfo
            ? left_modulation
            : sine_phase_;
        if (parameters_.mode == FlangerMode::Flanger && channels_ > 1) {
            right_modulation = random_lfo
                ? lfo_random_value_
                : quantize_lfo
                ? cached_quantized_lfo_value(
                    1U, lfo_phase_cycles_ + right_phase_cycles_)
                : phase_cycle_lfo
                    ? parameters_.lfo_waveform == FlangerLfoWaveform::Triangle
                        ? triangle_lfo_value(lfo_phase_cycles_ + right_phase_cycles_)
                        : saw_lfo_value(parameters_.lfo_waveform,
                                        lfo_phase_cycles_ + right_phase_cycles_)
                : square_lfo
                    ? (sine_phase_ * right_phase_cosine_ +
                       cosine_phase_ * right_phase_sine_ >= 0.0F ? 1.0F : -1.0F)
                    : sine_phase_ * right_phase_cosine_ +
                          cosine_phase_ * right_phase_sine_;
        }
        if (parameters_.mode == FlangerMode::Flanger &&
            lfo_high_cut_alpha_ < 1.0F) {
            lfo_high_cut_state_[0] += lfo_high_cut_alpha_ *
                (left_modulation - lfo_high_cut_state_[0]);
            left_modulation = lfo_high_cut_state_[0];
            if (channels_ > 1) {
                lfo_high_cut_state_[1] += lfo_high_cut_alpha_ *
                    (right_modulation - lfo_high_cut_state_[1]);
                right_modulation = lfo_high_cut_state_[1];
            }
        }
        const std::size_t write_offset = write_frame_ * channels_;
        const std::size_t input_offset = frame * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t index = input_offset + channel;
            const float input = std::isfinite(interleaved[index])
                                    ? interleaved[index]
                                    : 0.0F;
            float delay = base_delay;
            if (parameters_.mode == FlangerMode::Flanger) {
                const float modulation = channel == 0
                    ? left_modulation
                    : right_modulation;
                delay = std::clamp(base_delay + modulation_depth * modulation,
                                   1.0F,
                                   static_cast<float>(capacity_frames_ - 2));
            } else {
                delay = std::clamp(base_delay, 1.0F,
                                   static_cast<float>(capacity_frames_ - 2));
            }
            const std::size_t whole_delay = static_cast<std::size_t>(delay);
            const float fraction = delay - static_cast<float>(whole_delay);
            std::size_t read_frame = write_frame_ + capacity_frames_ - whole_delay;
            if (read_frame >= capacity_frames_) {
                read_frame -= capacity_frames_;
            }
            const std::size_t older_frame = read_frame == 0
                                                ? capacity_frames_ - 1
                                                : read_frame - 1;
            const float newer = storage_[read_frame * channels_ + channel];
            const float older = storage_[older_frame * channels_ + channel];
            const float wet = newer * (1.0F - fraction) + older * fraction;
            float feedback_sample = input + wet * current_feedback_;
            if (!std::isfinite(feedback_sample)) {
                feedback_sample = 0.0F;
            }
            storage_[write_offset + channel] = feedback_sample;
            const float output = input * (1.0F - current_mix_) + wet * current_mix_;
            interleaved[index] = std::isfinite(output) ? output : 0.0F;
        }

        ++write_frame_;
        if (write_frame_ == capacity_frames_) {
            write_frame_ = 0;
        }
        if (parameters_.mode == FlangerMode::Flanger) {
            advance_modulator();
        }
    }
}

void Flanger::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    write_frame_ = 0;
    reset_modulation_phase();
    retarget(true);
}

void Flanger::reset_modulation_phase() noexcept {
    sine_phase_ = 0.0F;
    cosine_phase_ = 1.0F;
    lfo_phase_cycles_ = 0.0F;
    reset_lfo_quantize_state();
    reset_lfo_random_state();
    reset_lfo_high_cut_state();
    normalization_counter_ = 0;
}

float Flanger::bounded(float value, float fallback,
                       float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

void Flanger::prepare_rate() noexcept {
    const float step = kTwoPi * effective_rate_hz() / sample_rate_;
    sine_increment_ = std::sin(step);
    cosine_increment_ = std::cos(step);
    lfo_phase_cycles_step_ = step / kTwoPi;
}

void Flanger::retarget(bool immediate) noexcept {
    if (immediate) {
        current_base_delay_ms_ = target_base_delay_ms_;
        current_depth_ms_ = target_depth_ms_;
        current_feedback_ = target_feedback_;
        current_mix_ = target_mix_;
        right_phase_sine_ = target_right_phase_sine_;
        right_phase_cosine_ = target_right_phase_cosine_;
        right_phase_cycles_ = target_right_phase_cycles_;
        base_delay_step_ = 0.0F;
        depth_step_ = 0.0F;
        feedback_step_ = 0.0F;
        mix_step_ = 0.0F;
        right_phase_sine_step_ = 0.0F;
        right_phase_cosine_step_ = 1.0F;
        right_phase_cycles_step_ = 0.0F;
        ramp_remaining_ = 0;
        return;
    }
    const double requested_frames = static_cast<double>(sample_rate_) *
                                    static_cast<double>(parameters_.smoothing_ms) / 1000.0;
    ramp_remaining_ = static_cast<std::size_t>(std::llround(requested_frames));
    if (ramp_remaining_ == 0) {
        retarget(true);
        return;
    }
    const float denominator = static_cast<float>(ramp_remaining_);
    base_delay_step_ = (target_base_delay_ms_ - current_base_delay_ms_) / denominator;
    depth_step_ = (target_depth_ms_ - current_depth_ms_) / denominator;
    feedback_step_ = (target_feedback_ - current_feedback_) / denominator;
    mix_step_ = (target_mix_ - current_mix_) / denominator;
    const float phase_cross =
        target_right_phase_sine_ * right_phase_cosine_ -
        target_right_phase_cosine_ * right_phase_sine_;
    const float phase_dot =
        target_right_phase_cosine_ * right_phase_cosine_ +
        target_right_phase_sine_ * right_phase_sine_;
    const float phase_step = std::atan2(phase_cross, phase_dot) / denominator;
    right_phase_sine_step_ = std::sin(phase_step);
    right_phase_cosine_step_ = std::cos(phase_step);
    right_phase_cycles_step_ = phase_step / (kTwoPi * denominator);
}

void Flanger::advance_modulator() noexcept {
    const bool phase_cycle_lfo = is_phase_cycle_waveform(parameters_.lfo_waveform);
    const bool random_lfo = is_random_lfo(parameters_.lfo_waveform);
    if (phase_cycle_lfo || random_lfo ||
        (parameters_.lfo_quantize_steps >= 2U &&
                            parameters_.lfo_waveform == FlangerLfoWaveform::Sine)) {
        lfo_phase_cycles_ += lfo_phase_cycles_step_;
        if (lfo_phase_cycles_ >= 1.0F) {
            lfo_phase_cycles_ -= 1.0F;
            if (random_lfo) {
                lfo_random_value_ = next_random_lfo_value(lfo_random_state_);
            }
        }
    }
    if (phase_cycle_lfo || random_lfo) return;
    const float old_sine = sine_phase_;
    sine_phase_ = old_sine * cosine_increment_ +
                  cosine_phase_ * sine_increment_;
    cosine_phase_ = cosine_phase_ * cosine_increment_ -
                    old_sine * sine_increment_;
    if (++normalization_counter_ == 4096U) {
        const float magnitude_squared = sine_phase_ * sine_phase_ +
                                        cosine_phase_ * cosine_phase_;
        if (std::isfinite(magnitude_squared) && magnitude_squared > 0.0F) {
            const float inverse_magnitude = 1.0F / std::sqrt(magnitude_squared);
            sine_phase_ *= inverse_magnitude;
            cosine_phase_ *= inverse_magnitude;
        } else {
            sine_phase_ = 0.0F;
            cosine_phase_ = 1.0F;
        }
        normalization_counter_ = 0;
    }
}

void Flanger::reset_lfo_quantize_state() noexcept {
    lfo_quantize_bins_.fill(-1);
    lfo_quantize_values_.fill(0.0F);
}

void Flanger::reset_lfo_random_state() noexcept {
    lfo_random_state_ = 0x6D2B79F5U;
    lfo_random_value_ = next_random_lfo_value(lfo_random_state_);
}

void Flanger::reset_lfo_high_cut_state() noexcept {
    const bool quantize_lfo = parameters_.lfo_quantize_steps >= 2U &&
                              parameters_.lfo_waveform != FlangerLfoWaveform::Square &&
                              !is_random_lfo(parameters_.lfo_waveform) &&
                              parameters_.mode == FlangerMode::Flanger;
    const bool square_lfo = parameters_.lfo_waveform == FlangerLfoWaveform::Square &&
                            parameters_.mode == FlangerMode::Flanger;
    const bool random_lfo = is_random_lfo(parameters_.lfo_waveform) &&
                            parameters_.mode == FlangerMode::Flanger;
    const bool phase_cycle_lfo =
        is_phase_cycle_waveform(parameters_.lfo_waveform) &&
        parameters_.mode == FlangerMode::Flanger;
    lfo_high_cut_state_[0] = random_lfo
        ? lfo_random_value_
        : quantize_lfo
        ? cached_quantized_lfo_value(0U, lfo_phase_cycles_)
        : phase_cycle_lfo
            ? parameters_.lfo_waveform == FlangerLfoWaveform::Triangle
                ? triangle_lfo_value(lfo_phase_cycles_)
                : saw_lfo_value(parameters_.lfo_waveform, lfo_phase_cycles_)
        : square_lfo ? (sine_phase_ >= 0.0F ? 1.0F : -1.0F) : sine_phase_;
    if (channels_ > 1) {
        lfo_high_cut_state_[1] = random_lfo
            ? lfo_random_value_
            : quantize_lfo
            ? cached_quantized_lfo_value(
                  1U, lfo_phase_cycles_ + right_phase_cycles_)
            : phase_cycle_lfo
                ? parameters_.lfo_waveform == FlangerLfoWaveform::Triangle
                    ? triangle_lfo_value(lfo_phase_cycles_ + right_phase_cycles_)
                    : saw_lfo_value(parameters_.lfo_waveform,
                                    lfo_phase_cycles_ + right_phase_cycles_)
            : square_lfo
                ? (sine_phase_ * right_phase_cosine_ +
                   cosine_phase_ * right_phase_sine_ >= 0.0F ? 1.0F : -1.0F)
                : sine_phase_ * right_phase_cosine_ +
                      cosine_phase_ * right_phase_sine_;
    } else {
        lfo_high_cut_state_[1] = 0.0F;
    }
}

} // namespace tabletfx
