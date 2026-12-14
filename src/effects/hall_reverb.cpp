#include "tabletfx/effects/hall_reverb.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr std::array<float, 6> kHallCombMs{47.3F, 51.7F, 57.1F,
                                           61.3F, 67.9F, 71.9F};
constexpr std::array<float, 2> kHallDiffuserMs{8.9F, 13.8F};
constexpr float kStereoDelayOffsetMs = 0.61F;
constexpr float kDiffuserCoefficient = 0.72F;
constexpr float kDefaultDiffusePercent = 72.0F;
constexpr float kMaximumDiffusePercent = 90.0F;
constexpr float kDefaultHallSizePercent = 100.0F;
constexpr float kMinimumHallSizePercent = 50.0F;
constexpr float kMaximumHallSizePercent = 150.0F;
constexpr float kLowEqPivotHz = 250.0F;
constexpr float kHighEqPivotHz = 5000.0F;
constexpr float kMaximumEqGainDb = 12.0F;
constexpr float kDispersionLowpassHz = 250.0F;
constexpr float kDispersionDelayMs = 4.0F;
constexpr float kHallModulationRateHz = 0.25F;
constexpr float kMaximumHallModulationDepthMs = 3.0F;
constexpr float kHalf = 0.5F;
constexpr float kSineSixtyDegrees = 0.86602540378F;
constexpr float kParameterSmoothingMs = 20.0F;
constexpr float kMaxInternalSample = 64.0F;
constexpr float kPiTimesTwo = 6.28318530718F;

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

float read_scaled_delay(const std::vector<float>& storage, std::size_t offset,
                        std::size_t index, std::size_t capacity,
                        float delay_samples) noexcept {
    const float bounded_delay = std::clamp(
        delay_samples, 1.0F, static_cast<float>(capacity - 2));
    const auto whole = static_cast<std::size_t>(bounded_delay);
    const float fraction = bounded_delay - static_cast<float>(whole);
    const std::size_t newer = wrap_subtract(index, whole, capacity);
    const float newer_sample = storage[offset + newer];
    if (fraction == 0.0F) return newer_sample;
    const std::size_t older = wrap_subtract(index, whole + 1, capacity);
    return newer_sample * (1.0F - fraction) +
           storage[offset + older] * fraction;
}

} // namespace

HallReverb::HallReverb(float sample_rate, std::uint16_t channels,
                       HallReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 192000.0F) {
        throw std::invalid_argument("Hall reverb sample rate must be between 8 kHz and 192 kHz");
    }
    if (channels_ != 1 && channels_ != 2) {
        throw std::invalid_argument("Hall reverb supports mono or stereo only");
    }

    predelay_capacity_ = samples_for_ms(sample_rate_, 120.0F) + 2;
    std::size_t storage_samples = predelay_capacity_ * channels_;
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        predelay_offset_[channel] = static_cast<std::size_t>(channel) * predelay_capacity_;
        const float stereo_offset = channel == 0 ? 0.0F : kStereoDelayOffsetMs;
        for (std::size_t index = 0; index < kHallCombMs.size(); ++index) {
            auto& line = combs_[static_cast<std::size_t>(channel) * kHallCombMs.size() + index];
            line.offset = storage_samples;
            line.nominal_length =
                samples_for_ms(sample_rate_, kHallCombMs[index] + stereo_offset);
            line.length = (line.nominal_length * 3U + 1U) / 2U + 2U;
            storage_samples += line.length;
        }
        for (std::size_t index = 0; index < kHallDiffuserMs.size(); ++index) {
            auto& line = diffusers_[static_cast<std::size_t>(channel) * kHallDiffuserMs.size() + index];
            line.offset = storage_samples;
            line.nominal_length =
                samples_for_ms(sample_rate_, kHallDiffuserMs[index] + stereo_offset);
            line.length = (line.nominal_length * 3U + 1U) / 2U + 2U;
            storage_samples += line.length;
        }
    }
    dispersion_delay_samples_ = samples_for_ms(sample_rate_, kDispersionDelayMs);
    dispersion_capacity_ = dispersion_delay_samples_ + 1U;
    dispersion_storage_.assign(
        static_cast<std::size_t>(channels_) * dispersion_capacity_, 0.0F);
    storage_.assign(storage_samples, 0.0F);
    dispersion_alpha_ = std::exp(-kPiTimesTwo * kDispersionLowpassHz / sample_rate_);
    low_eq_alpha_ = std::exp(-kPiTimesTwo *
        std::min(kLowEqPivotHz, sample_rate_ * 0.15F) / sample_rate_);
    high_eq_alpha_ = std::exp(-kPiTimesTwo *
        std::min(kHighEqPivotHz, sample_rate_ * 0.40F) / sample_rate_);
    configure(parameters);

    // Presets start at their saved settings without a parameter transition.
    highpass_alpha_ = target_highpass_alpha_;
    highcut_alpha_ = target_highcut_alpha_;
    predelay_samples_ = target_predelay_samples_;
    mix_ = target_mix_;
    hall_size_scale_ = target_hall_size_scale_;
    diffuser_coefficient_ = target_diffuser_coefficient_;
    low_eq_gain_ = target_low_eq_gain_;
    high_eq_gain_ = target_high_eq_gain_;
    level_ = target_level_;
    dispersion_mix_ = target_dispersion_mix_;
    modulation_depth_samples_ = target_modulation_depth_samples_;
    dispersion_active_ = target_dispersion_mix_ > 0.0F;
    for (auto& line : combs_) {
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
    }
    parameter_ramp_remaining_ = 0;
}

std::size_t HallReverb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float) +
           dispersion_storage_.capacity() * sizeof(float);
}

void HallReverb::configure(HallReverbParameters parameters) noexcept {
    parameters.decay_seconds = std::clamp(finite_or(parameters.decay_seconds, 3.2F),
                                          0.5F, 12.0F);
    parameters.pre_delay_ms = std::clamp(finite_or(parameters.pre_delay_ms, 32.0F),
                                         0.0F, 120.0F);
    parameters.low_cut_hz = std::clamp(
        finite_or(parameters.low_cut_hz, 100.0F), 20.0F,
        std::min(1500.0F, sample_rate_ * 0.2F));
    parameters.damping_hz = std::clamp(
        finite_or(parameters.damping_hz, 9000.0F), 200.0F,
        std::min(18000.0F, sample_rate_ * 0.45F));
    parameters.mix = std::clamp(finite_or(parameters.mix, 0.25F), 0.0F, 1.0F);
    parameters.level_db = std::clamp(finite_or(parameters.level_db, 0.0F), -24.0F, 12.0F);
    parameters.hall_size_percent = std::clamp(
        finite_or(parameters.hall_size_percent, kDefaultHallSizePercent),
        kMinimumHallSizePercent, kMaximumHallSizePercent);
    parameters.diffuse_percent = std::clamp(
        finite_or(parameters.diffuse_percent, kDefaultDiffusePercent),
        0.0F, kMaximumDiffusePercent);
    parameters.low_eq_db = std::clamp(
        finite_or(parameters.low_eq_db, 0.0F), -kMaximumEqGainDb,
        kMaximumEqGainDb);
    parameters.high_eq_db = std::clamp(
        finite_or(parameters.high_eq_db, 0.0F), -kMaximumEqGainDb,
        kMaximumEqGainDb);
    parameters.modulation_depth_percent = std::clamp(
        finite_or(parameters.modulation_depth_percent, 0.0F), 0.0F, 100.0F);
    parameters.global_mix_offset = std::clamp(
        finite_or(parameters.global_mix_offset, 0.0F), -50.0F, 50.0F);
    parameters.ducking_threshold_db = std::clamp(
        finite_or(parameters.ducking_threshold_db, -36.0F), -60.0F, 0.0F);
    parameters.ducking_amount_db = std::clamp(
        finite_or(parameters.ducking_amount_db, 12.0F), 0.0F, 24.0F);
    parameters.ducking_attack_ms = std::clamp(
        finite_or(parameters.ducking_attack_ms, 5.0F), 1.0F, 100.0F);
    parameters.ducking_release_ms = std::clamp(
        finite_or(parameters.ducking_release_ms, 250.0F), 20.0F, 2000.0F);
    const bool enable_dispersion =
        !parameters_.dispersion_enabled && parameters.dispersion_enabled;
    parameters_ = parameters;
    if (!parameters_.ducking_enabled) ducking_envelope_ = 0.0F;
    if (enable_dispersion && !dispersion_active_) {
        std::fill(dispersion_storage_.begin(), dispersion_storage_.end(), 0.0F);
        dispersion_index_.fill(0U);
        dispersion_low_state_.fill(0.0F);
        dispersion_active_ = true;
    }
    target_decay_seconds_ = parameters_.decay_seconds;
    update_targets();
}

void HallReverb::update_targets() noexcept {
    target_highpass_alpha_ =
        std::exp(-kPiTimesTwo * parameters_.low_cut_hz / sample_rate_);
    target_highcut_alpha_ =
        std::exp(-kPiTimesTwo * parameters_.damping_hz / sample_rate_);
    target_predelay_samples_ = parameters_.pre_delay_ms * sample_rate_ / 1000.0F;
    target_mix_ = parameters_.mix;
    target_hall_size_scale_ = parameters_.hall_size_percent * 0.01F;
    target_diffuser_coefficient_ = parameters_.diffuse_percent * 0.01F;
    target_low_eq_gain_ = std::pow(10.0F, parameters_.low_eq_db / 20.0F);
    target_high_eq_gain_ = std::pow(10.0F, parameters_.high_eq_db / 20.0F);
    dispersion_alpha_ = std::exp(-kPiTimesTwo * kDispersionLowpassHz / sample_rate_);
    target_dispersion_mix_ = parameters_.dispersion_enabled ? 1.0F : 0.0F;
    target_modulation_depth_samples_ =
        parameters_.modulation_depth_percent * 0.01F *
        kMaximumHallModulationDepthMs * sample_rate_ / 1000.0F;
    modulation_phase_increment_ = kPiTimesTwo * kHallModulationRateHz / sample_rate_;
    const bool requested_wet_eq = parameters_.low_eq_db != 0.0F ||
                                  parameters_.high_eq_db != 0.0F;
    if (requested_wet_eq && !wet_eq_active_) {
        wet_eq_reseed_mask_ = static_cast<std::uint8_t>((1U << channels_) - 1U);
    }
    wet_eq_active_ = wet_eq_active_ || requested_wet_eq;
    if (parameters_.diffuse_percent == kDefaultDiffusePercent) {
        target_diffuser_coefficient_ = kDiffuserCoefficient;
    }
    if (parameters_.global_mix_enabled) {
        target_mix_ = std::clamp(
            target_mix_ + parameters_.global_mix_offset * 0.01F, 0.0F, 1.0F);
    }
    target_level_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    ducking_threshold_ = std::pow(10.0F, parameters_.ducking_threshold_db / 20.0F);
    ducking_min_gain_ = std::pow(10.0F, -parameters_.ducking_amount_db / 20.0F);
    ducking_attack_coefficient_ = std::exp(
        -1.0F / (0.001F * parameters_.ducking_attack_ms * sample_rate_));
    ducking_release_coefficient_ = std::exp(
        -1.0F / (0.001F * parameters_.ducking_release_ms * sample_rate_));

    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        for (std::size_t index = 0; index < kHallCombMs.size(); ++index) {
            auto& line = combs_[static_cast<std::size_t>(channel) * kHallCombMs.size() + index];
            const float delay_seconds =
                static_cast<float>(line.nominal_length) * target_hall_size_scale_ /
                sample_rate_;
            line.feedback_target = std::min(
                0.995F, std::pow(10.0F, -3.0F * delay_seconds / target_decay_seconds_));
        }
    }

    const double ramp_samples = static_cast<double>(sample_rate_) *
                                static_cast<double>(kParameterSmoothingMs) / 1000.0;
    parameter_ramp_total_ = std::max<std::size_t>(
        1, static_cast<std::size_t>(std::llround(ramp_samples)));
    parameter_ramp_remaining_ = parameter_ramp_total_;
    const float ramp = static_cast<float>(parameter_ramp_total_);
    highpass_step_ = (target_highpass_alpha_ - highpass_alpha_) / ramp;
    highcut_step_ = (target_highcut_alpha_ - highcut_alpha_) / ramp;
    predelay_step_ = (target_predelay_samples_ - predelay_samples_) / ramp;
    mix_step_ = (target_mix_ - mix_) / ramp;
    hall_size_scale_step_ = (target_hall_size_scale_ - hall_size_scale_) / ramp;
    diffuser_coefficient_step_ =
        (target_diffuser_coefficient_ - diffuser_coefficient_) / ramp;
    low_eq_gain_step_ = (target_low_eq_gain_ - low_eq_gain_) / ramp;
    high_eq_gain_step_ = (target_high_eq_gain_ - high_eq_gain_) / ramp;
    dispersion_step_ = (target_dispersion_mix_ - dispersion_mix_) / ramp;
    modulation_depth_step_ =
        (target_modulation_depth_samples_ - modulation_depth_samples_) / ramp;
    level_step_ = (target_level_ - level_) / ramp;
    for (auto& line : combs_) {
        line.feedback_step = (line.feedback_target - line.feedback) / ramp;
    }
}

void HallReverb::advance_parameters() noexcept {
    if (parameter_ramp_remaining_ == 0) return;
    highpass_alpha_ += highpass_step_;
    highcut_alpha_ += highcut_step_;
    predelay_samples_ += predelay_step_;
    mix_ += mix_step_;
    hall_size_scale_ += hall_size_scale_step_;
    diffuser_coefficient_ += diffuser_coefficient_step_;
    low_eq_gain_ += low_eq_gain_step_;
    high_eq_gain_ += high_eq_gain_step_;
    dispersion_mix_ += dispersion_step_;
    modulation_depth_samples_ += modulation_depth_step_;
    level_ += level_step_;
    for (auto& line : combs_) line.feedback += line.feedback_step;
    --parameter_ramp_remaining_;
    if (parameter_ramp_remaining_ == 0) {
        highpass_alpha_ = target_highpass_alpha_;
        highcut_alpha_ = target_highcut_alpha_;
        predelay_samples_ = target_predelay_samples_;
        mix_ = target_mix_;
        hall_size_scale_ = target_hall_size_scale_;
        diffuser_coefficient_ = target_diffuser_coefficient_;
        low_eq_gain_ = target_low_eq_gain_;
        high_eq_gain_ = target_high_eq_gain_;
        dispersion_mix_ = target_dispersion_mix_;
        modulation_depth_samples_ = target_modulation_depth_samples_;
        dispersion_active_ = target_dispersion_mix_ > 0.0F;
        level_ = target_level_;
        for (auto& line : combs_) line.feedback = line.feedback_target;
        if (target_low_eq_gain_ == 1.0F && target_high_eq_gain_ == 1.0F) {
            wet_eq_active_ = false;
            wet_eq_reseed_mask_ = 0U;
            low_eq_state_.fill(0.0F);
            high_eq_state_.fill(0.0F);
        }
    }
}

float HallReverb::read_predelay(std::uint16_t channel, float input) noexcept {
    const std::size_t offset = predelay_offset_[channel];
    const std::size_t index = predelay_index_[channel];
    storage_[offset + index] = input;
    const float delay = std::clamp(predelay_samples_, 0.0F,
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

float HallReverb::process_comb(DelayLine& line, float input,
                               float size_scale,
                               float modulation_offset_samples) noexcept {
    float delay_samples = static_cast<float>(line.nominal_length) * size_scale;
    if (modulation_offset_samples != 0.0F) {
        delay_samples += modulation_offset_samples;
    }
    const float delayed = read_scaled_delay(storage_, line.offset, line.index,
                                            line.length, delay_samples);
    line.damping_state = highcut_alpha_ * line.damping_state +
                         (1.0F - highcut_alpha_) * delayed;
    float write = input + line.feedback * line.damping_state;
    if (!std::isfinite(write)) write = 0.0F;
    write = std::clamp(write, -kMaxInternalSample, kMaxInternalSample);
    storage_[line.offset + line.index] = write;
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return delayed;
}

float HallReverb::process_diffuser(DelayLine& line, float input,
                                   float size_scale) noexcept {
    const float delay_samples = static_cast<float>(line.nominal_length) * size_scale;
    const float delayed = read_scaled_delay(storage_, line.offset, line.index,
                                            line.length, delay_samples);
    const float output = delayed - diffuser_coefficient_ * input;
    float write = input + diffuser_coefficient_ * output;
    if (!std::isfinite(write)) write = 0.0F;
    storage_[line.offset + line.index] =
        std::clamp(write, -kMaxInternalSample, kMaxInternalSample);
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return std::isfinite(output) ? output : 0.0F;
}

void HallReverb::process(std::span<float> interleaved,
                         std::uint16_t channels) noexcept {
    if (channels == 0 || channels != channels_) return;
    bypass_cleared_ = false;
    process_internal(interleaved, false);
}

void HallReverb::process_bypassed(std::span<float> interleaved,
                                  std::uint16_t channels) noexcept {
    if (channels == 0 || channels != channels_) return;
    if (!parameters_.spillover) {
        if (!bypass_cleared_) reset();
        bypass_cleared_ = true;
        return;
    }
    bypass_cleared_ = false;
    process_internal(interleaved, true);
}

void HallReverb::process_internal(std::span<float> interleaved,
                                  bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    std::array<float, kHallCombMs.size()> modulation_offsets{};
    bool modulation_offsets_active = false;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_parameters();
        const std::size_t frame_offset = frame * channels_;
        if (modulation_depth_samples_ > 0.0F) {
            const float phase_sine = std::sin(modulation_phase_);
            const float phase_cosine = std::cos(modulation_phase_);
            const float half_sine = kHalf * phase_sine;
            const float sixty_cosine = kSineSixtyDegrees * phase_cosine;
            const float depth = modulation_depth_samples_;
            modulation_offsets[0] = phase_sine * depth;
            modulation_offsets[1] = (half_sine + sixty_cosine) * depth;
            modulation_offsets[2] = (-half_sine + sixty_cosine) * depth;
            modulation_offsets[3] = -phase_sine * depth;
            modulation_offsets[4] = (-half_sine - sixty_cosine) * depth;
            modulation_offsets[5] = (half_sine - sixty_cosine) * depth;
            modulation_offsets_active = true;
        } else if (modulation_offsets_active) {
            modulation_offsets.fill(0.0F);
            modulation_offsets_active = false;
        }
        float wet_duck_gain = 1.0F;
        if (parameters_.ducking_enabled) {
            float detector = 0.0F;
            for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                const float input = interleaved[frame_offset + channel];
                const float finite_input = std::isfinite(input) ? input : 0.0F;
                detector = std::max(
                    detector, std::abs(std::clamp(finite_input, -8.0F, 8.0F)));
            }
            const float coefficient = detector > ducking_envelope_
                                          ? ducking_attack_coefficient_
                                          : ducking_release_coefficient_;
            ducking_envelope_ = coefficient * ducking_envelope_ +
                                (1.0F - coefficient) * detector;
            if (!std::isfinite(ducking_envelope_)) ducking_envelope_ = 0.0F;
            const float above_threshold =
                std::max(0.0F, ducking_envelope_ - ducking_threshold_);
            const float duck_strength = std::clamp(
                above_threshold / std::max(ducking_threshold_, 1.0e-6F),
                0.0F, 1.0F);
            wet_duck_gain = 1.0F - duck_strength * (1.0F - ducking_min_gain_);
        }
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t sample_index = frame_offset + channel;
            const float passthrough = std::isfinite(interleaved[sample_index])
                                          ? interleaved[sample_index]
                                          : 0.0F;
            const float dry = bypassed ? 0.0F : std::clamp(passthrough, -8.0F, 8.0F);
            const float highpassed = highpass_alpha_ *
                                     (highpass_previous_[channel] + dry -
                                      input_previous_[channel]);
            input_previous_[channel] = dry;
            highpass_previous_[channel] = std::isfinite(highpassed) ? highpassed : 0.0F;
            const float input = read_predelay(channel, highpass_previous_[channel]);

            float wet = 0.0F;
            const std::size_t comb_offset = static_cast<std::size_t>(channel) * kHallCombMs.size();
            for (std::size_t index = 0; index < kHallCombMs.size(); ++index) {
                wet += process_comb(combs_[comb_offset + index], input,
                                    hall_size_scale_, modulation_offsets[index]);
            }
            wet /= static_cast<float>(kHallCombMs.size());
            const std::size_t diffuser_offset =
                static_cast<std::size_t>(channel) * kHallDiffuserMs.size();
            wet = process_diffuser(diffusers_[diffuser_offset], wet,
                                   hall_size_scale_);
            wet = process_diffuser(diffusers_[diffuser_offset + 1], wet,
                                   hall_size_scale_);
            if (wet_eq_active_) {
                const auto channel_mask = static_cast<std::uint8_t>(1U << channel);
                if ((wet_eq_reseed_mask_ & channel_mask) != 0U) {
                    low_eq_state_[channel] = wet;
                    high_eq_state_[channel] = wet;
                    wet_eq_reseed_mask_ = static_cast<std::uint8_t>(
                        wet_eq_reseed_mask_ & static_cast<std::uint8_t>(~channel_mask));
                }
                const float low_band =
                    low_eq_alpha_ * low_eq_state_[channel] +
                    (1.0F - low_eq_alpha_) * wet;
                const float high_lowpass =
                    high_eq_alpha_ * high_eq_state_[channel] +
                    (1.0F - high_eq_alpha_) * wet;
                low_eq_state_[channel] = std::isfinite(low_band) ? low_band : 0.0F;
                high_eq_state_[channel] =
                    std::isfinite(high_lowpass) ? high_lowpass : 0.0F;
                wet += (low_eq_gain_ - 1.0F) * low_eq_state_[channel] +
                       (high_eq_gain_ - 1.0F) *
                           (wet - high_eq_state_[channel]);
                if (!std::isfinite(wet)) wet = 0.0F;
            }
            wet *= wet_duck_gain;

            if (dispersion_active_) {
                const std::size_t dispersion_offset =
                    static_cast<std::size_t>(channel) * dispersion_capacity_;
                const std::size_t dispersion_index = dispersion_index_[channel];
                const float low_band =
                    dispersion_alpha_ * dispersion_low_state_[channel] +
                    (1.0F - dispersion_alpha_) * wet;
                dispersion_low_state_[channel] =
                    std::isfinite(low_band) ? low_band : 0.0F;
                dispersion_storage_[dispersion_offset + dispersion_index] =
                    dispersion_low_state_[channel];
                const std::size_t delayed_index = wrap_subtract(
                    dispersion_index, dispersion_delay_samples_,
                    dispersion_capacity_);
                const float delayed_low =
                    dispersion_storage_[dispersion_offset + delayed_index];
                dispersion_index_[channel] =
                    dispersion_index + 1U == dispersion_capacity_
                        ? 0U
                        : dispersion_index + 1U;
                if (dispersion_mix_ > 0.0F) {
                    const float high_band =
                        wet - dispersion_low_state_[channel];
                    const float dispersed = high_band + delayed_low;
                    wet += (dispersed - wet) * dispersion_mix_;
                    if (!std::isfinite(wet)) wet = 0.0F;
                }
            }

            const float output = bypassed ? passthrough + wet * mix_ * level_
                                          : dry * (1.0F - mix_) + wet * mix_ * level_;
            interleaved[sample_index] = std::isfinite(output) ? output : 0.0F;
        }
        if (modulation_depth_samples_ > 0.0F) {
            modulation_phase_ += modulation_phase_increment_;
            if (modulation_phase_ >= kPiTimesTwo) {
                modulation_phase_ -= kPiTimesTwo;
            }
        }
    }
}

void HallReverb::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    std::fill(dispersion_storage_.begin(), dispersion_storage_.end(), 0.0F);
    predelay_index_.fill(0);
    input_previous_.fill(0.0F);
    highpass_previous_.fill(0.0F);
    low_eq_state_.fill(0.0F);
    high_eq_state_.fill(0.0F);
    dispersion_low_state_.fill(0.0F);
    dispersion_index_.fill(0U);
    ducking_envelope_ = 0.0F;
    for (auto& line : combs_) {
        line.index = 0;
        line.damping_state = 0.0F;
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
    }
    for (auto& line : diffusers_) line.index = 0;
    highpass_alpha_ = target_highpass_alpha_;
    highcut_alpha_ = target_highcut_alpha_;
    predelay_samples_ = target_predelay_samples_;
    mix_ = target_mix_;
    hall_size_scale_ = target_hall_size_scale_;
    diffuser_coefficient_ = target_diffuser_coefficient_;
    low_eq_gain_ = target_low_eq_gain_;
    high_eq_gain_ = target_high_eq_gain_;
    dispersion_mix_ = target_dispersion_mix_;
    modulation_phase_ = 0.0F;
    modulation_depth_samples_ = target_modulation_depth_samples_;
    dispersion_active_ = target_dispersion_mix_ > 0.0F;
    level_ = target_level_;
    wet_eq_active_ = target_low_eq_gain_ != 1.0F ||
                     target_high_eq_gain_ != 1.0F;
    wet_eq_reseed_mask_ = wet_eq_active_
        ? static_cast<std::uint8_t>((1U << channels_) - 1U)
        : 0U;
    parameter_ramp_remaining_ = 0;
    bypass_cleared_ = true;
}

} // namespace tabletfx
