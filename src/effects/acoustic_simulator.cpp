#include "tabletfx/effects/acoustic_simulator.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr double kTwoPi = 6.283185307179586476925286766559;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kBodyFrequencyHz = 180.0F;
constexpr float kHollowFrequencyHz = 650.0F;
constexpr float kAttackShelfHz = 3300.0F;
constexpr float kMaximumInput = 16.0F;
constexpr float kMaximumOutput = 8.0F;

struct CharacterOffsets {
    float body_db;
    float hollow_db;
    float attack_db;
};

CharacterOffsets character_offsets(AcousticCharacter character) noexcept {
    switch (character) {
        case AcousticCharacter::FullBody:
            return {3.0F, -1.0F, 1.0F};
        case AcousticCharacter::Attack:
            return {-2.0F, -1.0F, 4.0F};
        case AcousticCharacter::PiezoLike:
            return {-3.0F, 1.0F, 3.0F};
        case AcousticCharacter::Natural:
        default:
            return {};
    }
}

float db_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

} // namespace

AcousticSimulator::AcousticSimulator(
    float sample_rate, AcousticSimulatorParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void AcousticSimulator::configure(
    float sample_rate, AcousticSimulatorParameters parameters) noexcept {
    const float next_sample_rate = bounded_sample_rate(sample_rate);
    const bool rate_changed = initialized_ && next_sample_rate != sample_rate_;
    sample_rate_ = next_sample_rate;
    parameters_ = sanitize(parameters);
    set_targets();

    if (!initialized_ || rate_changed) {
        snap_to_targets();
        state_ = {};
        initialized_ = true;
    } else {
        retarget();
    }
}

void AcousticSimulator::set_parameters(
    AcousticSimulatorParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    set_targets();
    if (!initialized_) {
        snap_to_targets();
        initialized_ = true;
        return;
    }
    retarget();
}

void AcousticSimulator::process(std::span<float> interleaved,
                                std::uint16_t channels) noexcept {
    if (channels == 0U || channels > kMaximumChannels) return;

    const std::size_t channel_count = static_cast<std::size_t>(channels);
    const std::size_t frames = interleaved.size() / channel_count;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_ramp();
        const std::size_t offset = frame * channel_count;
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            float& sample = interleaved[offset + channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                state_[channel] = {};
                continue;
            }

            const float dry = sample;
            float wet = std::clamp(dry, -kMaximumInput, kMaximumInput);
            for (std::size_t section = 0U; section < kSectionCount; ++section) {
                wet = process_section(wet, channel, section);
            }
            if (mix_ <= 0.0F) {
                sample = dry;
                continue;
            }
            const float output = dry * (1.0F - mix_) +
                                 wet * mix_ * wet_gain_;
            sample = std::clamp(output, -kMaximumOutput, kMaximumOutput);
        }
    }
}

void AcousticSimulator::reset() noexcept {
    state_ = {};
    snap_to_targets();
    ramp_remaining_ = 0U;
}

AcousticSimulatorParameters AcousticSimulator::sanitize(
    AcousticSimulatorParameters parameters) noexcept {
    const AcousticSimulatorParameters defaults{};
    switch (parameters.character) {
        case AcousticCharacter::Natural:
        case AcousticCharacter::FullBody:
        case AcousticCharacter::Attack:
        case AcousticCharacter::PiezoLike:
            break;
        default:
            parameters.character = defaults.character;
            break;
    }
    parameters.body_db = std::isfinite(parameters.body_db)
                             ? std::clamp(parameters.body_db, -12.0F, 12.0F)
                             : defaults.body_db;
    parameters.hollow_db = std::isfinite(parameters.hollow_db)
                               ? std::clamp(parameters.hollow_db, -12.0F, 12.0F)
                               : defaults.hollow_db;
    parameters.attack_db = std::isfinite(parameters.attack_db)
                               ? std::clamp(parameters.attack_db, -12.0F, 12.0F)
                               : defaults.attack_db;
    parameters.mix = std::isfinite(parameters.mix)
                         ? std::clamp(parameters.mix, 0.0F, 1.0F)
                         : defaults.mix;
    parameters.level_db = std::isfinite(parameters.level_db)
                              ? std::clamp(parameters.level_db, -24.0F, 12.0F)
                              : defaults.level_db;
    parameters.smoothing_ms = std::isfinite(parameters.smoothing_ms)
                                  ? std::clamp(parameters.smoothing_ms,
                                               0.0F, 1000.0F)
                                  : defaults.smoothing_ms;
    return parameters;
}

float AcousticSimulator::bounded_sample_rate(float sample_rate) noexcept {
    return std::isfinite(sample_rate) && sample_rate >= kMinimumSampleRate &&
                   sample_rate <= kMaximumSampleRate
               ? sample_rate
               : 48000.0F;
}

AcousticSimulator::Biquad AcousticSimulator::peaking_filter(
    float sample_rate, float frequency_hz, float quality,
    float gain_db) noexcept {
    if (std::abs(gain_db) < 1.0e-7F) return {};

    const double fs = static_cast<double>(sample_rate);
    const double frequency = static_cast<double>(std::clamp(
        frequency_hz, 10.0F, sample_rate * 0.45F));
    const double q = static_cast<double>(quality);
    const double a = std::pow(10.0, static_cast<double>(gain_db) / 40.0);
    const double omega = kTwoPi * frequency / fs;
    const double cosine = std::cos(omega);
    const double alpha = std::sin(omega) / (2.0 * q);
    const double a0 = 1.0 + alpha / a;

    Biquad result;
    result.b0 = static_cast<float>((1.0 + alpha * a) / a0);
    result.b1 = static_cast<float>((-2.0 * cosine) / a0);
    result.b2 = static_cast<float>((1.0 - alpha * a) / a0);
    result.a1 = static_cast<float>((-2.0 * cosine) / a0);
    result.a2 = static_cast<float>((1.0 - alpha / a) / a0);
    return result;
}

AcousticSimulator::Biquad AcousticSimulator::high_shelf_filter(
    float sample_rate, float frequency_hz, float gain_db) noexcept {
    if (std::abs(gain_db) < 1.0e-7F) return {};

    const double fs = static_cast<double>(sample_rate);
    const double frequency = static_cast<double>(std::clamp(
        frequency_hz, 10.0F, sample_rate * 0.45F));
    const double a = std::pow(10.0, static_cast<double>(gain_db) / 40.0);
    const double omega = kTwoPi * frequency / fs;
    const double cosine = std::cos(omega);
    const double sine = std::sin(omega);
    constexpr double slope = 1.0;
    const double alpha = (sine * 0.5) * std::sqrt(
        (a + 1.0 / a) * (1.0 / slope - 1.0) + 2.0);
    const double beta = 2.0 * std::sqrt(a) * alpha;
    const double a0 = (a + 1.0) - (a - 1.0) * cosine + beta;

    Biquad result;
    result.b0 = static_cast<float>(
        (a * ((a + 1.0) + (a - 1.0) * cosine + beta)) / a0);
    result.b1 = static_cast<float>(
        (-2.0 * a * ((a - 1.0) + (a + 1.0) * cosine)) / a0);
    result.b2 = static_cast<float>(
        (a * ((a + 1.0) + (a - 1.0) * cosine - beta)) / a0);
    result.a1 = static_cast<float>(
        (2.0 * ((a - 1.0) - (a + 1.0) * cosine)) / a0);
    result.a2 = static_cast<float>(
        ((a + 1.0) - (a - 1.0) * cosine - beta) / a0);
    return result;
}

void AcousticSimulator::set_targets() noexcept {
    const CharacterOffsets offsets = character_offsets(parameters_.character);
    const float body_db = std::clamp(parameters_.body_db + offsets.body_db,
                                     -12.0F, 12.0F);
    const float hollow_db = std::clamp(parameters_.hollow_db + offsets.hollow_db,
                                       -12.0F, 12.0F);
    const float attack_db = std::clamp(parameters_.attack_db + offsets.attack_db,
                                       -12.0F, 12.0F);
    target_[0] = peaking_filter(sample_rate_, kBodyFrequencyHz, 0.9F,
                                body_db);
    target_[1] = peaking_filter(sample_rate_, kHollowFrequencyHz, 1.0F,
                                hollow_db);
    target_[2] = high_shelf_filter(sample_rate_, kAttackShelfHz,
                                   attack_db);
    target_mix_ = parameters_.mix;
    target_wet_gain_ = db_to_linear(parameters_.level_db);
}

void AcousticSimulator::snap_to_targets() noexcept {
    current_ = target_;
    mix_ = target_mix_;
    wet_gain_ = target_wet_gain_;
    step_ = {};
    mix_step_ = 0.0F;
    wet_gain_step_ = 0.0F;
    ramp_remaining_ = 0U;
}

void AcousticSimulator::retarget() noexcept {
    const double requested = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters_.smoothing_ms) / 1000.0);
    if (!(requested >= 1.0)) {
        snap_to_targets();
        return;
    }

    // At the maximum accepted sample rate, the 1,000 ms smoothing bound is
    // 384,000 frames, so this conversion is safely bounded.
    const std::size_t ramp_samples = static_cast<std::size_t>(requested);
    const float divisor = static_cast<float>(ramp_samples);
    for (std::size_t section = 0U; section < kSectionCount; ++section) {
        step_[section].b0 = (target_[section].b0 - current_[section].b0) / divisor;
        step_[section].b1 = (target_[section].b1 - current_[section].b1) / divisor;
        step_[section].b2 = (target_[section].b2 - current_[section].b2) / divisor;
        step_[section].a1 = (target_[section].a1 - current_[section].a1) / divisor;
        step_[section].a2 = (target_[section].a2 - current_[section].a2) / divisor;
    }
    mix_step_ = (target_mix_ - mix_) / divisor;
    wet_gain_step_ = (target_wet_gain_ - wet_gain_) / divisor;
    ramp_remaining_ = ramp_samples;
}

void AcousticSimulator::advance_ramp() noexcept {
    if (ramp_remaining_ == 0U) return;
    for (std::size_t section = 0U; section < kSectionCount; ++section) {
        current_[section].b0 += step_[section].b0;
        current_[section].b1 += step_[section].b1;
        current_[section].b2 += step_[section].b2;
        current_[section].a1 += step_[section].a1;
        current_[section].a2 += step_[section].a2;
    }
    mix_ += mix_step_;
    wet_gain_ += wet_gain_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) snap_to_targets();
}

float AcousticSimulator::process_section(float input, std::size_t channel,
                                         std::size_t section) noexcept {
    const Biquad& coefficients = current_[section];
    BiquadState& history = state_[channel][section];
    const float output = coefficients.b0 * input +
                         coefficients.b1 * history.x1 +
                         coefficients.b2 * history.x2 -
                         coefficients.a1 * history.y1 -
                         coefficients.a2 * history.y2;
    history.x2 = history.x1;
    history.x1 = input;
    history.y2 = history.y1;
    history.y1 = std::isfinite(output)
                     ? std::clamp(output, -64.0F, 64.0F)
                     : 0.0F;
    return history.y1;
}

} // namespace tabletfx
