#include "tabletfx/effects.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr std::array<float, 4> kSmallRoomCombMs{29.7F, 33.1F, 37.9F, 41.1F};
constexpr std::array<float, 4> kLargeRoomCombMs{43.7F, 48.3F, 53.1F, 58.7F};
constexpr std::array<float, 2> kDiffuserMs{5.3F, 7.8F};
constexpr float kStereoOffsetMs = 0.83F;
constexpr float kDefaultDiffusePercent = 68.0F;
constexpr float kMaximumDiffusePercent = 90.0F;
constexpr float kLowShelfPivotHz = 280.0F;
constexpr float kHighShelfPivotHz = 5200.0F;
constexpr float kDispersionLowpassHz = 250.0F;
constexpr float kDispersionDelayMs = 4.0F;
constexpr float kMinimumCrossoverHz = 80.0F;
constexpr float kMaximumCrossoverHz = 8000.0F;
constexpr float kMinimumDecaySeconds = 0.15F;
constexpr float kMaximumDecaySeconds = 8.0F;
constexpr float kMinimumToneDb = -12.0F;
constexpr float kMaximumToneDb = 12.0F;
constexpr float kParameterSmoothingMs = 20.0F;
constexpr float kMaxInternalSample = 64.0F;
constexpr float kMaxStackSample = 8.0F;

std::size_t samples_for_ms(float sample_rate, float milliseconds) noexcept {
    const double samples = static_cast<double>(sample_rate) *
                           static_cast<double>(milliseconds) / 1000.0;
    return std::max<std::size_t>(1, static_cast<std::size_t>(std::llround(samples)));
}

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

std::size_t wrap_subtract(std::size_t index, std::size_t amount,
                          std::size_t capacity) noexcept {
    amount %= capacity;
    return index >= amount ? index - amount : capacity - (amount - index);
}

} // namespace

RoomReverb::RoomReverb(float sample_rate, std::uint16_t channels,
                       RoomReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 384000.0F) {
        throw std::invalid_argument("room reverb sample rate must be between 8 kHz and 384 kHz");
    }
    if (channels_ != 1 && channels_ != 2) {
        throw std::invalid_argument("room reverb supports mono or stereo only");
    }

    predelay_capacity_ = samples_for_ms(sample_rate_, 80.0F) + 2;
    std::size_t storage_samples = predelay_capacity_ * channels_;
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        predelay_offset_[channel] = static_cast<std::size_t>(channel) * predelay_capacity_;
        const float stereo_offset = channel == 0 ? 0.0F : kStereoOffsetMs;
        for (std::size_t index = 0; index < kLargeRoomCombMs.size(); ++index) {
            auto& line = combs_[static_cast<std::size_t>(channel) * 4 + index];
            line.offset = storage_samples;
            line.length = samples_for_ms(sample_rate_, kLargeRoomCombMs[index] + stereo_offset) + 1;
            storage_samples += line.length;
        }
        for (std::size_t index = 0; index < kDiffuserMs.size(); ++index) {
            auto& line = diffusers_[static_cast<std::size_t>(channel) * 2 + index];
            line.offset = storage_samples;
            line.length = samples_for_ms(sample_rate_, kDiffuserMs[index] + stereo_offset) + 1;
            storage_samples += line.length;
        }
    }
    dispersion_delay_samples_ = samples_for_ms(sample_rate_, kDispersionDelayMs);
    dispersion_capacity_ = dispersion_delay_samples_ + 1;
    dispersion_storage_.assign(
        static_cast<std::size_t>(channels_) * dispersion_capacity_, 0.0F);
    storage_.assign(storage_samples, 0.0F);
    configure_size(RoomSize::small, 100.0F);
    configure(parameters);
    // Preset construction starts at the selected values; it must not fade in
    // from the defaults or carry an artificial parameter ramp into the first block.
    decay_seconds_ = target_decay_seconds_;
    damping_alpha_ = target_damping_alpha_;
    crossover_alpha_ = target_crossover_alpha_;
    diffuser_coefficient_ = target_diffuser_coefficient_;
    low_eq_gain_ = target_low_eq_gain_;
    high_eq_gain_ = target_high_eq_gain_;
    pre_delay_samples_ = target_pre_delay_samples_;
    wet_mix_ = target_wet_mix_;
    wet_level_ = target_wet_level_;
    dispersion_mix_ = target_dispersion_mix_;
    for (auto& line : combs_) {
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
        line.high_feedback = line.high_feedback_target;
        line.high_feedback_step = 0.0F;
    }
    parameter_ramp_remaining_ = 0;
}

std::size_t RoomReverb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float) +
           dispersion_storage_.capacity() * sizeof(float);
}

void RoomReverb::configure_size(RoomSize size, float room_size_percent) noexcept {
    const bool large = size == RoomSize::large;
    const auto& delays = large ? kLargeRoomCombMs : kSmallRoomCombMs;
    const float size_scale = room_size_percent / 100.0F;
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        const float stereo_offset = channel == 0 ? 0.0F : kStereoOffsetMs;
        for (std::size_t index = 0; index < delays.size(); ++index) {
            auto& line = combs_[static_cast<std::size_t>(channel) * 4 + index];
            line.length = samples_for_ms(
                sample_rate_, delays[index] * size_scale + stereo_offset);
            line.index %= line.length;
        }
    }
}

void RoomReverb::update_targets() noexcept {
    const float target_damping_hz = std::clamp(parameters_.damping_hz, 200.0F,
                                                std::min(18000.0F, sample_rate_ * 0.45F));
    target_damping_alpha_ = std::exp(-6.28318530718F * target_damping_hz / sample_rate_);
    target_crossover_alpha_ = std::exp(
        -6.28318530718F * parameters_.crossover_hz / sample_rate_);
    target_diffuser_coefficient_ = parameters_.diffuse_percent / 100.0F;
    low_eq_alpha_ = std::exp(-6.28318530718F * kLowShelfPivotHz / sample_rate_);
    high_eq_alpha_ = std::exp(-6.28318530718F * kHighShelfPivotHz / sample_rate_);
    target_low_eq_gain_ = std::pow(10.0F, parameters_.low_eq_db / 20.0F);
    target_high_eq_gain_ = std::pow(10.0F, parameters_.high_eq_db / 20.0F);
    dispersion_alpha_ = std::exp(-6.28318530718F * kDispersionLowpassHz /
                                 sample_rate_);
    target_dispersion_mix_ = parameters_.dispersion_enabled ? 1.0F : 0.0F;
    const bool requested_tone_eq = parameters_.low_eq_db != 0.0F ||
                                   parameters_.high_eq_db != 0.0F;
    if (requested_tone_eq && !tone_eq_active_) tone_eq_reseed_ = true;
    tone_eq_active_ = tone_eq_active_ || requested_tone_eq;
    target_pre_delay_samples_ = parameters_.pre_delay_ms * sample_rate_ / 1000.0F;
    target_wet_mix_ = parameters_.mix;
    target_wet_level_ = std::pow(10.0F, parameters_.level_db / 20.0F);

    const float decay = parameters_.decay_seconds;
    const float low_decay = parameters_.frequency_dependent_decay
                                ? parameters_.low_freq_time_seconds
                                : decay;
    const float high_decay = parameters_.frequency_dependent_decay
                                 ? parameters_.high_freq_time_seconds
                                 : decay;
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        for (std::size_t index = 0; index < 4; ++index) {
            auto& line = combs_[static_cast<std::size_t>(channel) * 4 + index];
            const float delay_seconds = static_cast<float>(line.length) / sample_rate_;
            line.feedback_target = std::min(
                0.995F, std::pow(10.0F, -3.0F * delay_seconds / low_decay));
            line.high_feedback_target = std::min(
                0.995F, std::pow(10.0F, -3.0F * delay_seconds / high_decay));
        }
    }

    const double ramp_samples = static_cast<double>(sample_rate_) *
                                static_cast<double>(kParameterSmoothingMs) / 1000.0;
    parameter_ramp_total_ = std::max<std::size_t>(
        1, static_cast<std::size_t>(std::llround(ramp_samples)));
    parameter_ramp_remaining_ = parameter_ramp_total_;
    const float ramp = static_cast<float>(parameter_ramp_total_);
    decay_step_ = (target_decay_seconds_ - decay_seconds_) / ramp;
    damping_step_ = (target_damping_alpha_ - damping_alpha_) / ramp;
    crossover_step_ = (target_crossover_alpha_ - crossover_alpha_) / ramp;
    diffuser_step_ = (target_diffuser_coefficient_ - diffuser_coefficient_) / ramp;
    low_eq_gain_step_ = (target_low_eq_gain_ - low_eq_gain_) / ramp;
    high_eq_gain_step_ = (target_high_eq_gain_ - high_eq_gain_) / ramp;
    predelay_step_ = (target_pre_delay_samples_ - pre_delay_samples_) / ramp;
    mix_step_ = (target_wet_mix_ - wet_mix_) / ramp;
    level_step_ = (target_wet_level_ - wet_level_) / ramp;
    dispersion_step_ = (target_dispersion_mix_ - dispersion_mix_) / ramp;
    for (auto& line : combs_) {
        line.feedback_step = (line.feedback_target - line.feedback) / ramp;
        line.high_feedback_step =
            (line.high_feedback_target - line.high_feedback) / ramp;
    }
}

void RoomReverb::configure(RoomReverbParameters parameters) noexcept {
    if (parameters.size != RoomSize::small && parameters.size != RoomSize::large) {
        parameters.size = RoomSize::small;
    }
    parameters.decay_seconds = std::clamp(finite_or(parameters.decay_seconds, 0.8F),
                                          kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters.room_size_percent = std::clamp(
        finite_or(parameters.room_size_percent, 100.0F), 50.0F, 100.0F);
    parameters.pre_delay_ms = std::clamp(finite_or(parameters.pre_delay_ms, 10.0F),
                                         0.0F, 80.0F);
    const float maximum_damping_hz = std::min(18000.0F, sample_rate_ * 0.45F);
    parameters.damping_hz = std::clamp(finite_or(parameters.damping_hz, 6000.0F),
                                       200.0F, maximum_damping_hz);
    parameters.diffuse_percent = std::clamp(
        finite_or(parameters.diffuse_percent, kDefaultDiffusePercent),
        0.0F, kMaximumDiffusePercent);
    parameters.low_eq_db = std::clamp(
        finite_or(parameters.low_eq_db, 0.0F), kMinimumToneDb, kMaximumToneDb);
    parameters.high_eq_db = std::clamp(
        finite_or(parameters.high_eq_db, 0.0F), kMinimumToneDb, kMaximumToneDb);
    const float maximum_crossover_hz =
        std::min(kMaximumCrossoverHz, sample_rate_ * 0.4F);
    parameters.crossover_hz = std::clamp(
        finite_or(parameters.crossover_hz, 500.0F), kMinimumCrossoverHz,
        maximum_crossover_hz);
    parameters.low_freq_time_seconds = std::clamp(
        finite_or(parameters.low_freq_time_seconds, 0.8F),
        kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters.high_freq_time_seconds = std::clamp(
        finite_or(parameters.high_freq_time_seconds, 0.8F),
        kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters.mix = std::clamp(finite_or(parameters.mix, 0.2F), 0.0F, 1.0F);
    parameters.level_db = std::clamp(finite_or(parameters.level_db, 0.0F), -24.0F, 12.0F);
    parameters.gate_threshold_db = std::clamp(
        finite_or(parameters.gate_threshold_db, -36.0F), -120.0F, 0.0F);
    parameters.gate_attenuation_db = std::clamp(
        finite_or(parameters.gate_attenuation_db, -96.0F), -96.0F, 0.0F);
    parameters.gate_hysteresis_db = std::clamp(
        finite_or(parameters.gate_hysteresis_db, 3.0F), 0.0F, 24.0F);
    parameters.gate_attack_ms = std::clamp(
        finite_or(parameters.gate_attack_ms, 0.5F), 0.0F, 2000.0F);
    parameters.gate_hold_ms = std::clamp(
        finite_or(parameters.gate_hold_ms, 80.0F), 0.0F, 5000.0F);
    parameters.gate_release_ms = std::clamp(
        finite_or(parameters.gate_release_ms, 20.0F), 0.0F, 5000.0F);
    const bool size_changed = parameters.size != parameters_.size ||
        parameters.room_size_percent != parameters_.room_size_percent;
    const bool enable_frequency_decay =
        !parameters_.frequency_dependent_decay && parameters.frequency_dependent_decay;
    const bool enable_dispersion =
        !parameters_.dispersion_enabled && parameters.dispersion_enabled;
    const auto previous_tail_mode = parameters_.tail_mode;
    if (parameters.tail_mode != RoomReverbTailMode::off &&
        parameters.tail_mode != RoomReverbTailMode::hold &&
        parameters.tail_mode != RoomReverbTailMode::stack &&
        parameters.tail_mode != RoomReverbTailMode::gated) {
        parameters.tail_mode = RoomReverbTailMode::off;
    }
    parameters_ = parameters;
    if (enable_dispersion) {
        if (!dispersion_active_) {
            std::fill(dispersion_storage_.begin(), dispersion_storage_.end(), 0.0F);
            dispersion_index_.fill(0);
            dispersion_low_state_.fill(0.0F);
        }
        dispersion_active_ = true;
    }
    if (enable_frequency_decay) {
        for (auto& line : combs_) line.crossover_state = line.damping_state;
    }
    if (previous_tail_mode != RoomReverbTailMode::hold &&
        parameters_.tail_mode == RoomReverbTailMode::hold) {
        // A held tail must not receive notes that were only waiting in pre-delay.
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const auto first = storage_.begin() +
                               static_cast<std::ptrdiff_t>(predelay_offset_[channel]);
            std::fill_n(first, predelay_capacity_, 0.0F);
        }
    }
    NoiseGateParameters gate_parameters;
    gate_parameters.threshold_db = parameters_.gate_threshold_db;
    gate_parameters.attenuation_db = parameters_.gate_attenuation_db;
    gate_parameters.hysteresis_db = parameters_.gate_hysteresis_db;
    gate_parameters.attack_ms = parameters_.gate_attack_ms;
    gate_parameters.hold_ms = parameters_.gate_hold_ms;
    gate_parameters.release_ms = parameters_.gate_release_ms;
    gate_parameters.detector_source = NoiseGateDetectorSource::PreEffectDry;
    wet_gate_.configure(sample_rate_, gate_parameters);
    if ((previous_tail_mode == RoomReverbTailMode::gated) !=
        (parameters_.tail_mode == RoomReverbTailMode::gated)) {
        wet_gate_.reset();
    }
    if (size_changed) {
        configure_size(parameters_.size, parameters_.room_size_percent);
    }
    target_decay_seconds_ = parameters_.decay_seconds;
    update_targets();
}

void RoomReverb::advance_parameters() noexcept {
    if (parameter_ramp_remaining_ == 0) return;
    decay_seconds_ += decay_step_;
    damping_alpha_ += damping_step_;
    crossover_alpha_ += crossover_step_;
    diffuser_coefficient_ += diffuser_step_;
    low_eq_gain_ += low_eq_gain_step_;
    high_eq_gain_ += high_eq_gain_step_;
    pre_delay_samples_ += predelay_step_;
    wet_mix_ += mix_step_;
    wet_level_ += level_step_;
    dispersion_mix_ += dispersion_step_;
    for (auto& line : combs_) {
        line.feedback += line.feedback_step;
        line.high_feedback += line.high_feedback_step;
    }
    --parameter_ramp_remaining_;
    if (parameter_ramp_remaining_ == 0) {
        decay_seconds_ = target_decay_seconds_;
        damping_alpha_ = target_damping_alpha_;
        crossover_alpha_ = target_crossover_alpha_;
        diffuser_coefficient_ = target_diffuser_coefficient_;
        low_eq_gain_ = target_low_eq_gain_;
        high_eq_gain_ = target_high_eq_gain_;
        pre_delay_samples_ = target_pre_delay_samples_;
        wet_mix_ = target_wet_mix_;
        wet_level_ = target_wet_level_;
        dispersion_mix_ = target_dispersion_mix_;
        dispersion_active_ = target_dispersion_mix_ > 0.0F;
        for (auto& line : combs_) {
            line.feedback = line.feedback_target;
            line.high_feedback = line.high_feedback_target;
        }
        if (target_low_eq_gain_ == 1.0F && target_high_eq_gain_ == 1.0F) {
            tone_eq_active_ = false;
            tone_eq_reseed_ = false;
        }
    }
}

float RoomReverb::read_predelay(std::uint16_t channel, float input) noexcept {
    const std::size_t offset = predelay_offset_[channel];
    const std::size_t index = predelay_index_[channel];
    storage_[offset + index] = input;
    const float delay = std::clamp(pre_delay_samples_, 0.0F,
                                   static_cast<float>(predelay_capacity_ - 2));
    const auto whole = static_cast<std::size_t>(delay);
    const float fraction = delay - static_cast<float>(whole);
    const std::size_t newer = wrap_subtract(index, whole, predelay_capacity_);
    const std::size_t older = wrap_subtract(index, whole + 1, predelay_capacity_);
    const float result = storage_[offset + newer] * (1.0F - fraction) +
                         storage_[offset + older] * fraction;
    predelay_index_[channel] = index + 1 == predelay_capacity_ ? 0 : index + 1;
    return result;
}

float RoomReverb::process_comb(DelayLine& line, float input,
                               float damping_alpha) noexcept {
    const float delayed = storage_[line.offset + line.index];
    const bool frozen = parameters_.tail_mode == RoomReverbTailMode::hold ||
                        parameters_.tail_mode == RoomReverbTailMode::stack;
    if (frozen) {
        line.damping_state = delayed;
        line.crossover_state = delayed;
    } else {
        line.damping_state = damping_alpha * line.damping_state +
                             (1.0F - damping_alpha) * delayed;
        if (parameters_.frequency_dependent_decay) {
            line.crossover_state = crossover_alpha_ * line.crossover_state +
                                   (1.0F - crossover_alpha_) * line.damping_state;
        }
    }
    float feedback_sample = line.damping_state * line.feedback;
    if (parameters_.frequency_dependent_decay && !frozen) {
        const float high_band = line.damping_state - line.crossover_state;
        feedback_sample = line.crossover_state * line.feedback +
                          high_band * line.high_feedback;
    }
    float write = input + (frozen ? line.damping_state : feedback_sample);
    if (!std::isfinite(write)) write = 0.0F;
    const float maximum = parameters_.tail_mode == RoomReverbTailMode::stack
                              ? kMaxStackSample
                              : kMaxInternalSample;
    write = std::clamp(write, -maximum, maximum);
    storage_[line.offset + line.index] = write;
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return delayed;
}

float RoomReverb::process_diffuser(DelayLine& line, float input) noexcept {
    const float delayed = storage_[line.offset + line.index];
    const float output = delayed - diffuser_coefficient_ * input;
    float write = input + diffuser_coefficient_ * output;
    if (!std::isfinite(write)) write = 0.0F;
    storage_[line.offset + line.index] =
        std::clamp(write, -kMaxInternalSample, kMaxInternalSample);
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return std::isfinite(output) ? output : 0.0F;
}

void RoomReverb::process(std::span<float> interleaved,
                         std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) return;
    bypass_cleared_ = false;
    process_internal(interleaved, false);
}

void RoomReverb::process_bypassed(std::span<float> interleaved,
                                 std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) return;
    if (!parameters_.spillover) {
        if (!bypass_cleared_) reset();
        bypass_cleared_ = true;
        return;
    }
    bypass_cleared_ = false;
    process_internal(interleaved, true);
}

void RoomReverb::process_internal(std::span<float> interleaved,
                                  bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_parameters();
        const std::size_t frame_offset = frame * channels_;
        std::array<float, 2> passthrough_frame{};
        std::array<float, 2> dry_frame{};
        std::array<float, 2> wet_frame{};
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t sample_index = frame_offset + channel;
            const float passthrough = std::isfinite(interleaved[sample_index])
                                          ? interleaved[sample_index]
                                          : 0.0F;
            const float dry = bypassed ? 0.0F : std::clamp(passthrough, -8.0F, 8.0F);
            passthrough_frame[channel] = passthrough;
            dry_frame[channel] = dry;
            const float excitation = parameters_.tail_mode == RoomReverbTailMode::hold
                                         ? 0.0F
                                         : dry;
            const float input = read_predelay(channel, excitation);
            float wet = 0.0F;
            const std::size_t comb_offset = static_cast<std::size_t>(channel) * 4;
            for (std::size_t index = 0; index < 4; ++index) {
                wet += process_comb(combs_[comb_offset + index], input, damping_alpha_);
            }
            wet *= 0.25F;
            const std::size_t diffuser_offset = static_cast<std::size_t>(channel) * 2;
            wet = process_diffuser(diffusers_[diffuser_offset], wet);
            wet = process_diffuser(diffusers_[diffuser_offset + 1], wet);
            if (parameters_.tail_mode == RoomReverbTailMode::stack) {
                wet = std::clamp(wet, -kMaxStackSample, kMaxStackSample);
            }
            wet_frame[channel] = wet;
        }
        if (parameters_.tail_mode == RoomReverbTailMode::gated) {
            wet_gate_.process_with_detector(
                std::span<float>(wet_frame.data(), channels_),
                std::span<const float>(dry_frame.data(), channels_), channels_);
        }
        if (tone_eq_active_ && tone_eq_reseed_) {
            for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                low_eq_state_[channel] = wet_frame[channel];
                high_eq_state_[channel] = wet_frame[channel];
            }
            tone_eq_reseed_ = false;
        }
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const float dry = dry_frame[channel];
            const float wet = wet_frame[channel];
            float equalized_wet = wet;
            if (tone_eq_active_) {
                low_eq_state_[channel] =
                    low_eq_alpha_ * low_eq_state_[channel] +
                    (1.0F - low_eq_alpha_) * wet;
                high_eq_state_[channel] =
                    high_eq_alpha_ * high_eq_state_[channel] +
                    (1.0F - high_eq_alpha_) * wet;
                equalized_wet +=
                    (low_eq_gain_ - 1.0F) * low_eq_state_[channel] +
                    (high_eq_gain_ - 1.0F) *
                        (wet - high_eq_state_[channel]);
            }
            if (parameters_.tail_mode == RoomReverbTailMode::stack) {
                equalized_wet = std::clamp(equalized_wet, -kMaxStackSample,
                                           kMaxStackSample);
            }
            if (dispersion_active_) {
                const std::size_t dispersion_offset =
                    static_cast<std::size_t>(channel) * dispersion_capacity_;
                const std::size_t dispersion_index = dispersion_index_[channel];
                dispersion_low_state_[channel] =
                    dispersion_alpha_ * dispersion_low_state_[channel] +
                    (1.0F - dispersion_alpha_) * equalized_wet;
                dispersion_storage_[dispersion_offset + dispersion_index] =
                    dispersion_low_state_[channel];
                const std::size_t delayed_index = wrap_subtract(
                    dispersion_index, dispersion_delay_samples_,
                    dispersion_capacity_);
                const float delayed_low =
                    dispersion_storage_[dispersion_offset + delayed_index];
                dispersion_index_[channel] =
                    dispersion_index + 1 == dispersion_capacity_
                        ? 0
                        : dispersion_index + 1;
                if (dispersion_mix_ > 0.0F) {
                    const float high_band =
                        equalized_wet - dispersion_low_state_[channel];
                    const float dispersed = high_band + delayed_low;
                    equalized_wet += (dispersed - equalized_wet) * dispersion_mix_;
                    if (parameters_.tail_mode == RoomReverbTailMode::stack) {
                        equalized_wet = std::clamp(equalized_wet, -kMaxStackSample,
                                                   kMaxStackSample);
                    }
                }
            }
            const float output = bypassed
                                     ? passthrough_frame[channel] +
                                           equalized_wet * wet_mix_ * wet_level_
                                     : dry * (1.0F - wet_mix_) +
                                           equalized_wet * wet_mix_ * wet_level_;
            interleaved[frame_offset + channel] = std::isfinite(output) ? output : 0.0F;
        }
    }
}

void RoomReverb::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    std::fill(dispersion_storage_.begin(), dispersion_storage_.end(), 0.0F);
    predelay_index_.fill(0);
    dispersion_index_.fill(0);
    dispersion_low_state_.fill(0.0F);
    for (auto& line : combs_) {
        line.index = 0;
        line.damping_state = 0.0F;
        line.crossover_state = 0.0F;
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
        line.high_feedback = line.high_feedback_target;
        line.high_feedback_step = 0.0F;
    }
    for (auto& line : diffusers_) line.index = 0;
    low_eq_state_.fill(0.0F);
    high_eq_state_.fill(0.0F);
    wet_gate_.reset();
    decay_seconds_ = target_decay_seconds_;
    damping_alpha_ = target_damping_alpha_;
    crossover_alpha_ = target_crossover_alpha_;
    diffuser_coefficient_ = target_diffuser_coefficient_;
    low_eq_gain_ = target_low_eq_gain_;
    high_eq_gain_ = target_high_eq_gain_;
    tone_eq_active_ = target_low_eq_gain_ != 1.0F ||
                      target_high_eq_gain_ != 1.0F;
    tone_eq_reseed_ = tone_eq_active_;
    pre_delay_samples_ = target_pre_delay_samples_;
    wet_mix_ = target_wet_mix_;
    wet_level_ = target_wet_level_;
    dispersion_mix_ = target_dispersion_mix_;
    dispersion_active_ = target_dispersion_mix_ > 0.0F;
    parameter_ramp_remaining_ = 0;
    bypass_cleared_ = true;
}

} // namespace tabletfx
