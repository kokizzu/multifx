#include "tabletfx/effects/gate_expander.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <numbers>

namespace tabletfx {
namespace {

constexpr float kMinSampleRate = 1.0F;
constexpr float kMaxSampleRate = 384000.0F;
constexpr float kMinSignal = 1.0e-12F;

float decibels_to_linear(float value) noexcept {
    return std::pow(10.0F, value * 0.05F);
}

float time_coefficient(float milliseconds, float sample_rate) noexcept {
    if (!(milliseconds > 0.0F)) return 0.0F;
    const double samples = static_cast<double>(milliseconds) * 0.001 *
                           static_cast<double>(sample_rate);
    return static_cast<float>(std::exp(-1.0 / samples));
}

std::size_t duration_samples(float milliseconds, float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) * 0.001 *
                           static_cast<double>(sample_rate);
    return static_cast<std::size_t>(std::llround(std::max(0.0, samples)));
}

GateExpanderMode bounded_mode(GateExpanderMode mode) noexcept {
    switch (mode) {
    case GateExpanderMode::ClassicExpander:
    case GateExpanderMode::ClassicGate:
    case GateExpanderMode::ModernExpander:
    case GateExpanderMode::ModernGate:
        return mode;
    default:
        return GateExpanderMode::ModernExpander;
    }
}

GateExpanderDetector bounded_detector(GateExpanderDetector detector) noexcept {
    switch (detector) {
    case GateExpanderDetector::Peak:
    case GateExpanderDetector::Rms:
        return detector;
    default:
        return GateExpanderDetector::Rms;
    }
}

GateExpanderSidechain bounded_sidechain(GateExpanderSidechain sidechain) noexcept {
    switch (sidechain) {
    case GateExpanderSidechain::BlockLPlusR:
    case GateExpanderSidechain::Left:
    case GateExpanderSidechain::Right:
        return sidechain;
    default:
        return GateExpanderSidechain::BlockLPlusR;
    }
}

} // namespace

GateExpander::GateExpander(float sample_rate,
                           GateExpanderParameters parameters) noexcept {
    configure(sample_rate, parameters);
    reset();
}

void GateExpander::configure(float sample_rate,
                             GateExpanderParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) && sample_rate >= kMinSampleRate &&
                           sample_rate <= kMaxSampleRate
                       ? sample_rate
                       : 48000.0F;
    parameters_.mode = bounded_mode(parameters.mode);
    parameters_.threshold_db = std::isfinite(parameters.threshold_db)
                                   ? std::clamp(parameters.threshold_db, -90.0F, 0.0F)
                                   : -45.0F;
    parameters_.ratio = std::isfinite(parameters.ratio)
                            ? std::clamp(parameters.ratio, 1.0F, 10.0F)
                            : 2.0F;
    parameters_.attenuation_db = std::isfinite(parameters.attenuation_db)
                                     ? std::clamp(parameters.attenuation_db, -96.0F, 0.0F)
                                     : -72.0F;
    parameters_.attack_ms = std::isfinite(parameters.attack_ms)
                                ? std::clamp(parameters.attack_ms, 0.05F, 500.0F)
                                : 2.0F;
    parameters_.release_ms = std::isfinite(parameters.release_ms)
                                 ? std::clamp(parameters.release_ms, 1.0F, 1000.0F)
                                 : 100.0F;
    parameters_.hold_ms = std::isfinite(parameters.hold_ms)
                              ? std::clamp(parameters.hold_ms, 0.0F, 500.0F)
                              : 20.0F;
    parameters_.knee_db = std::isfinite(parameters.knee_db)
                              ? std::clamp(parameters.knee_db, 0.0F, 24.0F)
                              : 6.0F;
    parameters_.detector = bounded_detector(parameters.detector);
    parameters_.sidechain = bounded_sidechain(parameters.sidechain);

    const float max_cut = std::max(1.0F, sample_rate_ * 0.45F);
    const float low_cut_max = std::max(20.0F, std::min(2000.0F, max_cut));
    const float high_cut_min = std::min(1000.0F, max_cut);
    const float high_cut_max = std::max(high_cut_min, std::min(20000.0F, max_cut));
    parameters_.low_cut_hz = std::isfinite(parameters.low_cut_hz)
                                ? std::clamp(parameters.low_cut_hz, 20.0F,
                                             low_cut_max)
                                : 20.0F;
    parameters_.high_cut_hz = std::isfinite(parameters.high_cut_hz)
                                  ? std::clamp(parameters.high_cut_hz, high_cut_min,
                                               high_cut_max)
                                  : high_cut_max;
    if (parameters_.high_cut_hz <= parameters_.low_cut_hz) {
        parameters_.high_cut_hz = std::min(max_cut, parameters_.low_cut_hz + 10.0F);
        parameters_.low_cut_hz = std::min(parameters_.low_cut_hz,
                                          parameters_.high_cut_hz - 10.0F);
    }

    const float low_cut = std::min(parameters_.low_cut_hz, max_cut);
    const float high_cut = std::min(parameters_.high_cut_hz, max_cut);
    low_cut_coefficient_ = std::exp(-2.0F * std::numbers::pi_v<float> * low_cut /
                                    sample_rate_);
    high_cut_coefficient_ = std::exp(-2.0F * std::numbers::pi_v<float> * high_cut /
                                     sample_rate_);
    attack_coefficient_ = time_coefficient(parameters_.attack_ms, sample_rate_);
    modern_gate_attack_coefficient_ =
        time_coefficient(parameters_.attack_ms * 4.0F, sample_rate_);
    release_coefficient_ = time_coefficient(parameters_.release_ms, sample_rate_);
    threshold_linear_ = decibels_to_linear(parameters_.threshold_db);
    knee_floor_linear_ = threshold_linear_ *
                         decibels_to_linear(-parameters_.knee_db);
    closed_gain_ = decibels_to_linear(parameters_.attenuation_db);
    hold_duration_samples_ = duration_samples(parameters_.hold_ms, sample_rate_);
    hold_remaining_samples_ = std::min(hold_remaining_samples_, hold_duration_samples_);
    gain_ = std::clamp(gain_, std::min(closed_gain_, 1.0F), 1.0F);
}

bool GateExpander::is_gate() const noexcept {
    return parameters_.mode == GateExpanderMode::ClassicGate ||
           parameters_.mode == GateExpanderMode::ModernGate;
}

bool GateExpander::is_modern() const noexcept {
    return parameters_.mode == GateExpanderMode::ModernExpander ||
           parameters_.mode == GateExpanderMode::ModernGate;
}

float GateExpander::detector_sample(float left, float right,
                                   std::uint16_t channels,
                                   bool external_detector) noexcept {
    std::array<float, 2> input{std::isfinite(left) ? left : 0.0F,
                               channels > 1U && std::isfinite(right) ? right : 0.0F};
    std::array<float, 2> filtered{};
    auto& low_cut_state = external_detector ? external_low_cut_state_
                                            : low_cut_state_;
    auto& high_cut_state = external_detector ? external_high_cut_state_
                                             : high_cut_state_;
    for (std::uint16_t channel = 0; channel < channels; ++channel) {
        const float low = low_cut_coefficient_ * low_cut_state[channel] +
                          (1.0F - low_cut_coefficient_) * input[channel];
        low_cut_state[channel] = low;
        const float high_passed = input[channel] - low;
        const float band = high_cut_coefficient_ * high_cut_state[channel] +
                           (1.0F - high_cut_coefficient_) * high_passed;
        high_cut_state[channel] = band;
        filtered[channel] = band;
    }

    std::array<float, 2> selected{};
    std::uint16_t selected_count = 0U;
    if (external_detector ||
        parameters_.sidechain == GateExpanderSidechain::BlockLPlusR) {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            selected[selected_count++] = filtered[channel];
        }
    } else if (parameters_.sidechain == GateExpanderSidechain::Left) {
        selected[selected_count++] = filtered[0];
    } else if (parameters_.sidechain == GateExpanderSidechain::Right) {
        selected[selected_count++] = filtered[channels > 1U ? 1U : 0U];
    }

    float detected = 0.0F;
    float power = 0.0F;
    for (std::uint16_t i = 0; i < selected_count; ++i) {
        detected = std::max(detected, std::abs(selected[i]));
        power += selected[i] * selected[i];
    }
    if (parameters_.detector == GateExpanderDetector::Peak) {
        const float coefficient = detected > peak_envelope_ ? attack_coefficient_
                                                            : release_coefficient_;
        peak_envelope_ = coefficient * peak_envelope_ + (1.0F - coefficient) * detected;
        return peak_envelope_;
    }

    const float mean_power = selected_count > 0U
                                 ? power / static_cast<float>(selected_count)
                                 : 0.0F;
    const float coefficient = mean_power > rms_power_ ? attack_coefficient_
                                                      : release_coefficient_;
    rms_power_ = coefficient * rms_power_ + (1.0F - coefficient) * mean_power;
    return std::sqrt(std::max(0.0F, rms_power_));
}

float GateExpander::target_gain(float envelope) const noexcept {
    if (is_gate()) return gate_open_ ? 1.0F : closed_gain_;
    if (parameters_.ratio <= 1.0F || envelope >= threshold_linear_) return 1.0F;
    const float ratio = std::clamp(envelope / threshold_linear_, 0.0F, 1.0F);
    if (is_modern() && parameters_.knee_db > 0.0F &&
        envelope > knee_floor_linear_) {
        const float below_threshold_db = -20.0F * std::log10(
            std::max(ratio, kMinSignal));
        const float u = std::clamp(below_threshold_db / parameters_.knee_db,
                                   0.0F, 1.0F);
        const float reduction_db =
            (parameters_.ratio - 1.0F) * parameters_.knee_db *
            u * u * (2.0F - u);
        return decibels_to_linear(-reduction_db);
    }

    // For a hard-knee downward expander, the output/input gain is the
    // normalized detector level raised to (ratio - 1). This avoids a dB
    // conversion plus a second power conversion on the common deep-expansion
    // path.
    return std::pow(ratio, parameters_.ratio - 1.0F);
}

void GateExpander::process(std::span<float> interleaved,
                           std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, {}, 0U, false);
}

void GateExpander::process_with_detector(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector,
    std::uint16_t detector_channels) noexcept {
    if ((channels != 1U && channels != 2U) ||
        interleaved.size() % channels != 0U ||
        (detector_channels != 1U && detector_channels != 2U) ||
        detector.size() % detector_channels != 0U ||
        interleaved.size() / channels != detector.size() / detector_channels) {
        return;
    }
    process_impl(interleaved, channels, detector, detector_channels, true);
}

void GateExpander::process_impl(std::span<float> interleaved,
                                std::uint16_t channels,
                                std::span<const float> detector,
                                std::uint16_t detector_channels,
                                bool use_external_detector) noexcept {
    if (channels != 1U && channels != 2U) return;
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const std::size_t detector_offset = frame * detector_channels;
        const float detector_left = use_external_detector
                                        ? detector[detector_offset]
                                        : interleaved[offset];
        const float detector_right = use_external_detector
                                         ? (detector_channels > 1U
                                                ? detector[detector_offset + 1U]
                                                : 0.0F)
                                         : (channels > 1U
                                                ? interleaved[offset + 1U]
                                                : 0.0F);
        const std::uint16_t active_detector_channels = use_external_detector
                                                           ? detector_channels
                                                           : channels;
        const float envelope = detector_sample(
            detector_left, detector_right, active_detector_channels,
            use_external_detector);
        if (is_gate()) {
            if (envelope >= threshold_linear_) {
                gate_open_ = true;
                hold_remaining_samples_ = hold_duration_samples_;
            } else if (gate_open_ && hold_remaining_samples_ > 0U) {
                --hold_remaining_samples_;
            } else {
                gate_open_ = false;
            }
        }

        const float target = target_gain(envelope);
        const float attack = parameters_.mode == GateExpanderMode::ModernGate
                                 ? modern_gate_attack_coefficient_
                                 : attack_coefficient_;
        const float coefficient = target > gain_ ? attack : release_coefficient_;
        gain_ = coefficient * gain_ + (1.0F - coefficient) * target;
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const std::size_t index = offset + channel;
            const float sample = interleaved[index];
            interleaved[index] = std::isfinite(sample) ? sample * gain_ : 0.0F;
        }
    }
}

void GateExpander::reset() noexcept {
    low_cut_state_.fill(0.0F);
    high_cut_state_.fill(0.0F);
    external_low_cut_state_.fill(0.0F);
    external_high_cut_state_.fill(0.0F);
    peak_envelope_ = 0.0F;
    rms_power_ = 0.0F;
    gate_open_ = false;
    hold_remaining_samples_ = 0U;
    gain_ = is_gate() ? closed_gain_ : 1.0F;
}

} // namespace tabletfx
