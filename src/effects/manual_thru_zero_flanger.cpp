#include "tabletfx/effects/manual_thru_zero_flanger.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {

ManualThruZeroFlanger::ManualThruZeroFlanger(
    float sample_rate, std::uint16_t channels,
    ManualThruZeroFlangerParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0 || channels_ > 2) {
        throw std::invalid_argument(
            "Manual through-zero flanger requires 8–384 kHz and mono or stereo channels");
    }

    constexpr float kBassFocusCutoffHz = 120.0F;
    bass_focus_lowpass_alpha_ = static_cast<float>(
        1.0 - std::exp(-2.0 * 3.14159265358979323846 * kBassFocusCutoffHz /
                       static_cast<double>(sample_rate_)));

    const double frames = std::ceil(
        static_cast<double>(sample_rate_) * static_cast<double>(kMaximumTimeMs) /
        1000.0);
    if (frames > static_cast<double>(std::numeric_limits<std::size_t>::max() - 2)) {
        throw std::length_error("Manual through-zero flanger delay buffer is too large");
    }
    capacity_frames_ = static_cast<std::size_t>(frames) + 2;
    wet_storage_.assign(capacity_frames_ * channels_, 0.0F);
    dry_storage_.assign(capacity_frames_ * channels_, 0.0F);
    set_parameters(parameters);
    retarget(true);
    reset_lfo_high_cut_state();
}

void ManualThruZeroFlanger::set_parameters(
    ManualThruZeroFlangerParameters parameters) noexcept {
    const bool was_lfo_inactive =
        parameters_.mode == ThruZeroMode::Manual || parameters_.lfo_depth <= 0.0F;
    parameters.minimum_time_ms = bounded(
        parameters.minimum_time_ms, 0.34F, kMinimumTimeMs,
        kMaximumTimeMs - kMinimumTimeSpanMs);
    parameters.maximum_time_ms = bounded(
        parameters.maximum_time_ms, 8.0F,
        parameters.minimum_time_ms + kMinimumTimeSpanMs, kMaximumTimeMs);
    parameters.manual = bounded(parameters.manual, 5.0F, 0.0F, 10.0F);
    parameters.dry_delay_position = bounded(
        parameters.dry_delay_position, 0.5F, 0.0F, 1.0F);
    parameters.feedback_percent = bounded(
        parameters.feedback_percent, 0.0F, -100.0F, 100.0F);
    switch (parameters.phase_reverse) {
    case FlangerPhaseReverse::None:
    case FlangerPhaseReverse::Left:
    case FlangerPhaseReverse::Right:
    case FlangerPhaseReverse::Both:
        break;
    default:
        parameters.phase_reverse = FlangerPhaseReverse::Both;
        break;
    }
    switch (parameters.mode) {
    case ThruZeroMode::Off:
    case ThruZeroMode::Auto:
    case ThruZeroMode::Manual:
        break;
    default:
        parameters.mode = ThruZeroMode::Manual;
        break;
    }
    switch (parameters.lfo_waveform) {
    case ThruZeroLfoWaveform::Sine:
    case ThruZeroLfoWaveform::Triangle:
    case ThruZeroLfoWaveform::Square:
        break;
    default:
        parameters.lfo_waveform = ThruZeroLfoWaveform::Sine;
        break;
    }
    switch (parameters.vco_response) {
    case FlangerVcoResponse::Linear:
    case FlangerVcoResponse::Exponential:
    case FlangerVcoResponse::SquareLaw:
        break;
    default:
        parameters.vco_response = FlangerVcoResponse::Linear;
        break;
    }
    switch (parameters.auto_depth) {
    case FlangerAutoDepth::Off:
    case FlangerAutoDepth::Low:
    case FlangerAutoDepth::Medium:
    case FlangerAutoDepth::High:
        break;
    default:
        parameters.auto_depth = FlangerAutoDepth::Off;
        break;
    }
    parameters.lfo_rate_hz = bounded(parameters.lfo_rate_hz, 0.25F, 0.05F, 8.0F);
    parameters.tempo_bpm = bounded(parameters.tempo_bpm, 120.0F,
                                   kMinimumTempoBpm, kMaximumTempoBpm);
    if (!valid_tap_division(parameters.tap_division)) {
        parameters.tap_division = DelayDivision::quarter;
    }
    parameters.lfo_depth = bounded(parameters.lfo_depth, 5.0F, 0.0F, 10.0F);
    if (parameters.lfo_quantize_steps == 1U) {
        parameters.lfo_quantize_steps = 0U;
    } else if (parameters.lfo_quantize_steps > 16U) {
        parameters.lfo_quantize_steps = 16U;
    }
    parameters.lfo_high_cut_hz = bounded(
        parameters.lfo_high_cut_hz, 50.0F, 1.0F, 50.0F);
    parameters.lfo_phase_degrees = bounded(
        parameters.lfo_phase_degrees, 180.0F, 0.0F, 360.0F);
    parameters.vco_exponent = bounded(parameters.vco_exponent, 1.0F, 0.25F, 4.0F);
    parameters.mix = bounded(parameters.mix, 0.5F, 0.0F, 1.0F);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms, 10.0F, 0.0F, 1000.0F);
    parameters.bass_focus_amount = bounded(
        parameters.bass_focus_amount, 0.0F, 0.0F, 1.0F);

    const bool quantize_state_changed =
        parameters_.lfo_quantize_steps != parameters.lfo_quantize_steps ||
        parameters_.lfo_waveform != parameters.lfo_waveform;
    if (parameters_.bass_focus_amount <= 0.0F ||
        parameters.bass_focus_amount <= 0.0F) {
        reset_bass_focus_state();
    }
    parameters_ = parameters;
    if (quantize_state_changed) {
        reset_lfo_quantize_state();
    }
    if (parameters_.lfo_high_cut_hz >= 50.0F) {
        // The project-authored upper endpoint bypasses this smoother, matching
        // the guide's description of 50 Hz as essentially unfiltered.
        lfo_high_cut_alpha_ = 1.0F;
    } else {
        constexpr float kTwoPi = 6.28318530717958647692F;
        const float exponent = -kTwoPi * parameters_.lfo_high_cut_hz / sample_rate_;
        lfo_high_cut_alpha_ = -std::expm1(exponent);
    }
    target_minimum_time_ms_ = parameters_.minimum_time_ms;
    target_maximum_time_ms_ = parameters_.maximum_time_ms;
    target_manual_ = parameters_.manual;
    target_dry_delay_position_ = parameters_.dry_delay_position;
    target_feedback_percent_ = parameters_.feedback_percent;
    const float effective_rate_hz = effective_lfo_rate_hz(parameters_);
    target_lfo_rate_hz_ = effective_rate_hz;
    // Both Flanger rows use the same project-authored rate profile. The scale
    // is calculated here when parameters change, outside process(); tempo sync
    // therefore adds no calculation to the audio callback.
    target_lfo_depth_ = std::min(
        parameters_.lfo_depth *
            flanger_auto_depth_scale(parameters_.auto_depth,
                                     effective_rate_hz),
        10.0F);
    target_lfo_depth_base_ = parameters_.lfo_depth;
    target_lfo_phase_degrees_ = parameters_.lfo_phase_degrees;
    target_thru_zero_mix_ = parameters_.mode == ThruZeroMode::Off ? 0.0F : 1.0F;
    target_lfo_mix_ = parameters_.mode == ThruZeroMode::Manual ? 0.0F : 1.0F;
    target_mix_ = parameters_.mix;
    retarget(false);
    const bool lfo_is_active =
        parameters_.mode != ThruZeroMode::Manual && parameters_.lfo_depth > 0.0F;
    if (was_lfo_inactive && lfo_is_active) {
        reset_lfo_high_cut_state();
    }
}

float ManualThruZeroFlanger::current_wet_time_ms() const noexcept {
    const float minimum = std::clamp(current_minimum_time_ms_, kMinimumTimeMs,
                                     kMaximumTimeMs - kMinimumTimeSpanMs);
    const float maximum = std::clamp(current_maximum_time_ms_,
                                     minimum + kMinimumTimeSpanMs,
                                     kMaximumTimeMs);
    const float manual_position =
        std::clamp(current_manual_ / 10.0F, 0.0F, 1.0F);
    const float depth = std::clamp(current_lfo_depth_ / 10.0F, 0.0F, 1.0F);
    float lfo_sample = parameters_.lfo_quantize_steps == 0U
                           ? lfo_value(parameters_.lfo_waveform, lfo_phase_cycles_)
                           : quantized_lfo_value(parameters_.lfo_waveform,
                                                 lfo_phase_cycles_,
                                                 parameters_.lfo_quantize_steps);
    if (lfo_high_cut_alpha_ < 1.0F) {
        lfo_sample = lfo_high_cut_state_[0] + lfo_high_cut_alpha_ *
                     (lfo_sample - lfo_high_cut_state_[0]);
    }
    const float lfo = apply_vco_response(
        parameters_.vco_response, parameters_.vco_exponent, lfo_sample);
    const float lfo_center = 0.5F + (manual_position - 0.5F) * (1.0F - depth);
    const float lfo_position = std::clamp(
        lfo_center + lfo * 0.5F * depth, 0.0F, 1.0F);
    const float position = std::clamp(
        manual_position + (lfo_position - manual_position) * current_lfo_mix_,
        0.0F, 1.0F);
    return minimum + (maximum - minimum) * position;
}

float ManualThruZeroFlanger::current_dry_time_ms() const noexcept {
    const float minimum = std::clamp(current_minimum_time_ms_, kMinimumTimeMs,
                                     kMaximumTimeMs - kMinimumTimeSpanMs);
    const float maximum = std::clamp(current_maximum_time_ms_,
                                     minimum + kMinimumTimeSpanMs,
                                     kMaximumTimeMs);
    const float position = std::clamp(current_dry_delay_position_, 0.0F, 1.0F);
    return minimum + (maximum - minimum) * position;
}

std::size_t ManualThruZeroFlanger::maximum_path_latency_frames() const noexcept {
    const double frames = std::ceil(static_cast<double>(sample_rate_) *
                                    static_cast<double>(parameters_.maximum_time_ms) /
                                    1000.0);
    if (!std::isfinite(frames) || frames <= 0.0 ||
        frames >= static_cast<double>(std::numeric_limits<std::size_t>::max())) {
        return 0;
    }
    return static_cast<std::size_t>(frames);
}

void ManualThruZeroFlanger::process(std::span<float> interleaved,
                                    std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, nullptr);
}

void ManualThruZeroFlanger::process_with_lfo1(
    std::span<float> interleaved, std::uint16_t channels,
    const Lfo1Block& lfo1) noexcept {
    const std::size_t frames = channels == 0U
        ? 0U : interleaved.size() / channels;
    const Lfo1Block* source = parameters_.lfo1_sync &&
                              parameters_.mode != ThruZeroMode::Manual &&
                              lfo1.valid_for(frames)
        ? &lfo1 : nullptr;
    process_impl(interleaved, channels, source);
}

void ManualThruZeroFlanger::process_with_detector_and_lfo1(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector, std::uint16_t detector_channels,
    const Lfo1Block& lfo1) noexcept {
    (void)detector;
    (void)detector_channels;
    process_with_lfo1(interleaved, channels, lfo1);
}

void ManualThruZeroFlanger::process_with_guide_and_lfo1(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> guide, std::uint16_t guide_channels,
    const Lfo1Block& lfo1) noexcept {
    (void)guide;
    (void)guide_channels;
    process_with_lfo1(interleaved, channels, lfo1);
}

void ManualThruZeroFlanger::process_impl(
    std::span<float> interleaved, std::uint16_t channels,
    const Lfo1Block* lfo1) noexcept {
    if (channels != channels_ || channels == 0 || interleaved.empty()) {
        return;
    }

    const bool resuming_after_bypass = was_bypassed_;
    if (was_bypassed_) {
        if (parameters_.lfo_bypass_reset && lfo1 == nullptr) {
            reset_modulation_phase();
            reset_lfo_quantize_state();
        }
        reset_bass_focus_state();
        was_bypassed_ = false;
    }

    if (lfo1 != nullptr && resuming_after_bypass) {
        // A routed effect never resets the shared source when it is enabled;
        // reinitialize local filter history from the current shared phase.
        lfo_phase_cycles_ = static_cast<float>(lfo1->phase_cycles);
        reset_lfo_quantize_state();
        reset_lfo_high_cut_state();
    }

    const std::size_t frames = interleaved.size() / channels_;
    const float samples_per_ms = sample_rate_ * 0.001F;
    const float lfo1_auto_depth_scale = lfo1 == nullptr
        ? 1.0F
        : flanger_auto_depth_scale(parameters_.auto_depth, lfo1->rate_hz);
    double shared_phase_cycles = lfo1 == nullptr ? 0.0 : lfo1->phase_cycles;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_ramps();

        const float minimum_time = std::clamp(
            current_minimum_time_ms_, kMinimumTimeMs,
            kMaximumTimeMs - kMinimumTimeSpanMs);
        const float maximum_time = std::clamp(
            current_maximum_time_ms_, minimum_time + kMinimumTimeSpanMs,
            kMaximumTimeMs);
        const float span = maximum_time - minimum_time;
        const float dry_position = std::clamp(current_dry_delay_position_, 0.0F, 1.0F);
        const float dry_delay_frames =
            (minimum_time + span * dry_position) * samples_per_ms;
        const float manual_position = std::clamp(current_manual_ / 10.0F, 0.0F, 1.0F);
        const float effective_lfo_depth = lfo1 == nullptr
            ? current_lfo_depth_
            : std::min(current_lfo_depth_base_ * lfo1_auto_depth_scale,
                       10.0F);
        const float depth = std::clamp(effective_lfo_depth / 10.0F,
                                       0.0F, 1.0F);
        const float feedback_gain =
            std::clamp(current_feedback_percent_ / 100.0F, -1.0F, 1.0F) *
            kMaximumFeedbackGain;
        const float dry_gain = 1.0F - current_mix_;
        const std::size_t input_offset = frame * channels_;
        const std::size_t write_offset = write_frame_ * channels_;

        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t index = input_offset + channel;
            const float input = std::isfinite(interleaved[index])
                                    ? interleaved[index]
                                    : 0.0F;
            float phase_cycles = lfo1 == nullptr
                ? lfo_phase_cycles_
                : static_cast<float>(shared_phase_cycles);
            if (channel == 1) {
                phase_cycles += current_lfo_phase_degrees_ / 360.0F;
                if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
            }
            float wet_position = manual_position;
            if (current_lfo_mix_ > 0.0F && depth > 0.0F) {
                const float raw_lfo = parameters_.lfo_quantize_steps == 0U
                                          ? lfo_value(parameters_.lfo_waveform,
                                                      phase_cycles)
                                          : cached_quantized_lfo_value(channel,
                                                                       phase_cycles);
                float filtered_lfo = raw_lfo;
                if (lfo_high_cut_alpha_ < 1.0F) {
                    float& state = lfo_high_cut_state_[channel];
                    state += lfo_high_cut_alpha_ * (raw_lfo - state);
                    filtered_lfo = state;
                } else {
                    lfo_high_cut_state_[channel] = raw_lfo;
                }
                const float lfo = apply_vco_response(
                    parameters_.vco_response, parameters_.vco_exponent,
                    filtered_lfo);
                // Project mapping: Depth=0 follows Manual; at Depth=10 the
                // LFO determines the full sweep. This is not Fractal's law.
                const float lfo_center =
                    0.5F + (manual_position - 0.5F) * (1.0F - depth);
                const float lfo_position = std::clamp(
                    lfo_center + lfo * 0.5F * depth, 0.0F, 1.0F);
                wet_position = std::clamp(
                    manual_position + (lfo_position - manual_position) *
                                         current_lfo_mix_,
                    0.0F, 1.0F);
            }
            const float wet_delay_frames =
                (minimum_time + span * wet_position) * samples_per_ms;
            const float wet = read_delay(wet_storage_, write_frame_, channel,
                                         wet_delay_frames);
            const float delayed_dry = read_delay(
                dry_storage_, write_frame_, channel, dry_delay_frames);
            const float dry = input * (1.0F - current_thru_zero_mix_) +
                              delayed_dry * current_thru_zero_mix_;

            float feedback_sample = input + wet * feedback_gain;
            if (!std::isfinite(feedback_sample)) {
                feedback_sample = 0.0F;
            }
            wet_storage_[write_offset + channel] = feedback_sample;
            dry_storage_[write_offset + channel] = input;

            bool reverse = false;
            switch (parameters_.phase_reverse) {
            case FlangerPhaseReverse::None:
                break;
            case FlangerPhaseReverse::Left:
                reverse = channel == 0;
                break;
            case FlangerPhaseReverse::Right:
                reverse = channel == 1;
                break;
            case FlangerPhaseReverse::Both:
                reverse = true;
                break;
            }
            const float wet_sign = reverse ? -1.0F : 1.0F;
            float output = dry_gain * dry + current_mix_ * wet_sign * wet;
            if (parameters_.bass_focus_amount > 0.0F && current_mix_ > 0.0F) {
                float& wet_low = bass_focus_wet_low_state_[channel];
                wet_low += bass_focus_lowpass_alpha_ * (wet - wet_low);
                const float wet_cut =
                    parameters_.bass_focus_amount * wet_low;

                float dry_compensation = 0.0F;
                if (dry_gain > 0.0F) {
                    float& dry_low = bass_focus_dry_low_state_[channel];
                    dry_low += bass_focus_lowpass_alpha_ * (dry - dry_low);
                    // Follow wet polarity so this term cancels the signed
                    // wet-cut delta for Normal/Left/Right/Both. At 50% Mix it
                    // balances aligned low-band paths; the 0.25 floor and
                    // 1.0 cap bound correction magnitude to +6 dB.
                    const float compensation_gain = std::min(
                        parameters_.bass_focus_amount * current_mix_ /
                            std::max(dry_gain, 0.25F),
                        1.0F);
                    dry_compensation =
                        wet_sign * dry_gain * compensation_gain * dry_low;
                } else {
                    bass_focus_dry_low_state_[channel] = 0.0F;
                }
                output = dry_gain * dry + dry_compensation +
                         current_mix_ * wet_sign * (wet - wet_cut);
            } else if (parameters_.bass_focus_amount > 0.0F) {
                // Keep a re-engaged control from starting with stale filter
                // history after a zero-mix interval.
                reset_bass_focus_state();
            }
            interleaved[index] = std::isfinite(output) ? output : 0.0F;
        }

        ++write_frame_;
        if (write_frame_ == capacity_frames_) {
            write_frame_ = 0;
        }
        if (lfo1 == nullptr) {
            advance_lfo_phase();
        } else {
            shared_phase_cycles += lfo1->cycles_per_sample;
            if (shared_phase_cycles >= 1.0) shared_phase_cycles -= 1.0;
            lfo_phase_cycles_ = static_cast<float>(shared_phase_cycles);
        }
    }
}

void ManualThruZeroFlanger::process_bypassed(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0 || interleaved.empty()) {
        return;
    }

    was_bypassed_ = true;
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_ramps();
        const float depth =
            std::clamp(current_lfo_depth_ / 10.0F, 0.0F, 1.0F);
        if (current_lfo_mix_ > 0.0F && depth > 0.0F) {
            for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                float phase_cycles = lfo_phase_cycles_;
                if (channel == 1) {
                    phase_cycles += current_lfo_phase_degrees_ / 360.0F;
                    if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
                }
                const float raw_lfo =
                    lfo_value(parameters_.lfo_waveform, phase_cycles);
                float& state = lfo_high_cut_state_[channel];
                if (lfo_high_cut_alpha_ < 1.0F) {
                    state += lfo_high_cut_alpha_ * (raw_lfo - state);
                } else {
                    state = raw_lfo;
                }
            }
        }
        advance_lfo_phase();
    }
}

void ManualThruZeroFlanger::reset_modulation_phase() noexcept {
    reset_lfo_quantize_state();
    lfo_phase_cycles_ = kLfoBypassResetPhaseDegrees / 360.0F;
    reset_lfo_high_cut_state();
}

void ManualThruZeroFlanger::reset() noexcept {
    std::fill(wet_storage_.begin(), wet_storage_.end(), 0.0F);
    std::fill(dry_storage_.begin(), dry_storage_.end(), 0.0F);
    write_frame_ = 0;
    was_bypassed_ = false;
    retarget(true);
    reset_modulation_phase();
    reset_lfo_quantize_state();
    reset_bass_focus_state();
}

void ManualThruZeroFlanger::reset_bass_focus_state() noexcept {
    bass_focus_wet_low_state_.fill(0.0F);
    bass_focus_dry_low_state_.fill(0.0F);
}

float ManualThruZeroFlanger::bounded(float value, float fallback,
                                     float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

bool ManualThruZeroFlanger::valid_tap_division(
    DelayDivision division) noexcept {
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

float ManualThruZeroFlanger::beats_for_tap_division(
    DelayDivision division) noexcept {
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

float ManualThruZeroFlanger::effective_lfo_rate_hz(
    const ManualThruZeroFlangerParameters& parameters) noexcept {
    if (!parameters.tempo_sync) {
        return parameters.lfo_rate_hz;
    }
    const float rate_hz = (parameters.tempo_bpm / 60.0F) /
                          beats_for_tap_division(parameters.tap_division);
    return bounded(rate_hz, parameters.lfo_rate_hz, 0.05F,
                   kMaximumSynchronizedRateHz);
}

float ManualThruZeroFlanger::read_delay(const std::vector<float>& storage,
                                        std::size_t write_frame,
                                        std::uint16_t channel,
                                        float delay_frames) const noexcept {
    const float bounded_delay = std::clamp(
        delay_frames, 1.0F, static_cast<float>(capacity_frames_ - 2));
    const std::size_t whole_delay = static_cast<std::size_t>(bounded_delay);
    const float fraction = bounded_delay - static_cast<float>(whole_delay);
    std::size_t newer_frame = write_frame + capacity_frames_ - whole_delay;
    if (newer_frame >= capacity_frames_) {
        newer_frame -= capacity_frames_;
    }
    const std::size_t older_frame = newer_frame == 0
                                        ? capacity_frames_ - 1
                                        : newer_frame - 1;
    const float newer = storage[newer_frame * channels_ + channel];
    const float older = storage[older_frame * channels_ + channel];
    const float value = newer * (1.0F - fraction) + older * fraction;
    return std::isfinite(value) ? value : 0.0F;
}

float ManualThruZeroFlanger::lfo_value(ThruZeroLfoWaveform waveform,
                                       float phase_cycles) noexcept {
    const float phase = std::clamp(phase_cycles, 0.0F, 1.0F);
    if (waveform == ThruZeroLfoWaveform::Square) {
        return phase < 0.5F ? -1.0F : 1.0F;
    }
    if (waveform == ThruZeroLfoWaveform::Triangle) {
        return 1.0F - 4.0F * std::abs(phase - 0.5F);
    }
    constexpr float kTwoPi = 6.28318530717958647692F;
    return std::sin(phase * kTwoPi);
}

void ManualThruZeroFlanger::reset_lfo_high_cut_state() noexcept {
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        float phase_cycles = lfo_phase_cycles_;
        if (channel == 1) {
            phase_cycles += current_lfo_phase_degrees_ / 360.0F;
            if (phase_cycles >= 1.0F) phase_cycles -= 1.0F;
        }
        lfo_high_cut_state_[channel] =
            lfo_value(parameters_.lfo_waveform, phase_cycles);
    }
}

void ManualThruZeroFlanger::reset_lfo_quantize_state() noexcept {
    lfo_quantize_bins_.fill(-1);
    lfo_quantize_values_.fill(0.0F);
}

void ManualThruZeroFlanger::advance_lfo_phase() noexcept {
    lfo_phase_cycles_ += current_lfo_rate_hz_ / sample_rate_;
    if (lfo_phase_cycles_ >= 1.0F) lfo_phase_cycles_ -= 1.0F;
}

float ManualThruZeroFlanger::quantized_lfo_value(
    ThruZeroLfoWaveform waveform, float phase_cycles,
    std::uint8_t steps) noexcept {
    if (steps < 2U) {
        return lfo_value(waveform, phase_cycles);
    }

    if (phase_cycles >= 1.0F) {
        phase_cycles -= 1.0F;
    } else if (phase_cycles < 0.0F) {
        phase_cycles += 1.0F;
    }
    const int bin = static_cast<int>(phase_cycles * static_cast<float>(steps));
    const int bounded_bin = std::clamp(bin, 0, static_cast<int>(steps) - 1);
    const float center_phase =
        (static_cast<float>(bounded_bin) + 0.5F) / static_cast<float>(steps);
    return lfo_value(waveform, center_phase);
}

float ManualThruZeroFlanger::cached_quantized_lfo_value(
    std::uint16_t channel, float phase_cycles) noexcept {
    const std::uint8_t steps = parameters_.lfo_quantize_steps;
    if (channel >= lfo_quantize_bins_.size() || steps < 2U) {
        return lfo_value(parameters_.lfo_waveform, phase_cycles);
    }

    if (phase_cycles >= 1.0F) {
        phase_cycles -= 1.0F;
    } else if (phase_cycles < 0.0F) {
        phase_cycles += 1.0F;
    }
    int bin = static_cast<int>(phase_cycles * static_cast<float>(steps));
    if (bin < 0 || bin >= static_cast<int>(steps)) {
        bin = 0;
    }
    if (lfo_quantize_bins_[channel] != bin) {
        lfo_quantize_bins_[channel] = bin;
        const float center_phase =
            (static_cast<float>(bin) + 0.5F) / static_cast<float>(steps);
        lfo_quantize_values_[channel] =
            lfo_value(parameters_.lfo_waveform, center_phase);
    }
    return lfo_quantize_values_[channel];
}

float ManualThruZeroFlanger::apply_vco_response(
    FlangerVcoResponse response, float exponent, float lfo) noexcept {
    if (response == FlangerVcoResponse::Linear ||
        (response == FlangerVcoResponse::Exponential && exponent == 1.0F)) {
        return lfo;
    }

    // Project-authored transfer curves act on the unipolar sweep coordinate.
    // Exponents above one pull positions toward the shorter-delay end; values
    // below one favor the longer-delay end. No vendor DSP law is asserted.
    const float sweep_position = std::clamp(0.5F + 0.5F * lfo, 0.0F, 1.0F);
    float shaped_position = sweep_position;
    switch (response) {
    case FlangerVcoResponse::Linear:
        return lfo;
    case FlangerVcoResponse::Exponential:
        shaped_position = std::pow(sweep_position, exponent);
        break;
    case FlangerVcoResponse::SquareLaw:
        shaped_position = sweep_position * sweep_position;
        break;
    }
    return 2.0F * shaped_position - 1.0F;
}

void ManualThruZeroFlanger::retarget(bool immediate) noexcept {
    if (immediate) {
        current_minimum_time_ms_ = target_minimum_time_ms_;
        current_maximum_time_ms_ = target_maximum_time_ms_;
        current_manual_ = target_manual_;
        current_dry_delay_position_ = target_dry_delay_position_;
        current_feedback_percent_ = target_feedback_percent_;
        current_lfo_rate_hz_ = target_lfo_rate_hz_;
        current_lfo_depth_ = target_lfo_depth_;
        current_lfo_depth_base_ = target_lfo_depth_base_;
        current_lfo_phase_degrees_ = target_lfo_phase_degrees_;
        current_thru_zero_mix_ = target_thru_zero_mix_;
        current_lfo_mix_ = target_lfo_mix_;
        current_mix_ = target_mix_;
        minimum_time_step_ = 0.0F;
        maximum_time_step_ = 0.0F;
        manual_step_ = 0.0F;
        dry_delay_position_step_ = 0.0F;
        feedback_percent_step_ = 0.0F;
        lfo_rate_step_ = 0.0F;
        lfo_depth_step_ = 0.0F;
        lfo_depth_base_step_ = 0.0F;
        lfo_phase_step_ = 0.0F;
        thru_zero_mix_step_ = 0.0F;
        lfo_mix_step_ = 0.0F;
        mix_step_ = 0.0F;
        ramp_remaining_ = 0;
        return;
    }

    const double requested_frames = static_cast<double>(sample_rate_) *
                                    static_cast<double>(parameters_.smoothing_ms) /
                                    1000.0;
    ramp_remaining_ = static_cast<std::size_t>(std::llround(requested_frames));
    if (ramp_remaining_ == 0) {
        retarget(true);
        return;
    }

    const float denominator = static_cast<float>(ramp_remaining_);
    minimum_time_step_ =
        (target_minimum_time_ms_ - current_minimum_time_ms_) / denominator;
    maximum_time_step_ =
        (target_maximum_time_ms_ - current_maximum_time_ms_) / denominator;
    manual_step_ = (target_manual_ - current_manual_) / denominator;
    dry_delay_position_step_ =
        (target_dry_delay_position_ - current_dry_delay_position_) / denominator;
    feedback_percent_step_ =
        (target_feedback_percent_ - current_feedback_percent_) / denominator;
    lfo_rate_step_ = (target_lfo_rate_hz_ - current_lfo_rate_hz_) / denominator;
    lfo_depth_step_ = (target_lfo_depth_ - current_lfo_depth_) / denominator;
    lfo_depth_base_step_ =
        (target_lfo_depth_base_ - current_lfo_depth_base_) / denominator;
    lfo_phase_step_ =
        (target_lfo_phase_degrees_ - current_lfo_phase_degrees_) / denominator;
    thru_zero_mix_step_ =
        (target_thru_zero_mix_ - current_thru_zero_mix_) / denominator;
    lfo_mix_step_ = (target_lfo_mix_ - current_lfo_mix_) / denominator;
    mix_step_ = (target_mix_ - current_mix_) / denominator;
}

void ManualThruZeroFlanger::advance_ramps() noexcept {
    if (ramp_remaining_ == 0) {
        return;
    }

    current_minimum_time_ms_ += minimum_time_step_;
    current_maximum_time_ms_ += maximum_time_step_;
    current_manual_ += manual_step_;
    current_dry_delay_position_ += dry_delay_position_step_;
    current_feedback_percent_ += feedback_percent_step_;
    current_lfo_rate_hz_ += lfo_rate_step_;
    current_lfo_depth_ += lfo_depth_step_;
    current_lfo_depth_base_ += lfo_depth_base_step_;
    current_lfo_phase_degrees_ += lfo_phase_step_;
    current_thru_zero_mix_ += thru_zero_mix_step_;
    current_lfo_mix_ += lfo_mix_step_;
    current_mix_ += mix_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0) {
        current_minimum_time_ms_ = target_minimum_time_ms_;
        current_maximum_time_ms_ = target_maximum_time_ms_;
        current_manual_ = target_manual_;
        current_dry_delay_position_ = target_dry_delay_position_;
        current_feedback_percent_ = target_feedback_percent_;
        current_lfo_rate_hz_ = target_lfo_rate_hz_;
        current_lfo_depth_ = target_lfo_depth_;
        current_lfo_depth_base_ = target_lfo_depth_base_;
        current_lfo_phase_degrees_ = target_lfo_phase_degrees_;
        current_thru_zero_mix_ = target_thru_zero_mix_;
        current_lfo_mix_ = target_lfo_mix_;
        current_mix_ = target_mix_;
        minimum_time_step_ = 0.0F;
        maximum_time_step_ = 0.0F;
        manual_step_ = 0.0F;
        dry_delay_position_step_ = 0.0F;
        feedback_percent_step_ = 0.0F;
        lfo_rate_step_ = 0.0F;
        lfo_depth_step_ = 0.0F;
        lfo_depth_base_step_ = 0.0F;
        lfo_phase_step_ = 0.0F;
        thru_zero_mix_step_ = 0.0F;
        lfo_mix_step_ = 0.0F;
        mix_step_ = 0.0F;
    }
}

} // namespace tabletfx
