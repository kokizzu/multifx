#include "tabletfx/effects/spring_reverb.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr std::array<float, 3> kSpringDelayMs{11.7F, 15.3F, 19.1F};
constexpr std::array<float, 2> kInputDiffuserMs{2.1F, 3.7F};
constexpr std::array<float, 3> kSpringOutputWeights{0.50F, 0.31F, 0.19F};
constexpr std::array<float, 3> kSpringInputWeights{0.78F, 0.62F, 0.46F};
constexpr std::array<float, 3> kDispersionA{0.72F, 0.59F, 0.43F};
constexpr std::array<float, 3> kDispersionB{-0.36F, -0.51F, -0.64F};
constexpr float kInputDiffuserCoefficient = 0.62F;
constexpr float kParameterSmoothingMs = 20.0F;
constexpr float kMaxInternalSample = 64.0F;
constexpr float kWetTonePivotHz = 6500.0F;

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

float first_order_allpass(float input, float coefficient, float& state) noexcept {
    const float output = state - coefficient * input;
    state = input + coefficient * output;
    return output;
}

} // namespace

SpringReverb::SpringReverb(float sample_rate, std::uint16_t channels,
                           SpringReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 384000.0F) {
        throw std::invalid_argument("spring reverb sample rate must be between 8 kHz and 384 kHz");
    }
    if (channels_ != 1 && channels_ != 2) {
        throw std::invalid_argument("spring reverb supports mono or stereo only");
    }
    const float wet_tone_pivot_hz =
        std::min(kWetTonePivotHz, sample_rate_ * 0.45F);
    wet_tone_alpha_ =
        std::exp(-6.28318530718F * wet_tone_pivot_hz / sample_rate_);

    predelay_capacity_ = samples_for_ms(sample_rate_, 100.0F) + 2;
    std::size_t storage_samples = predelay_capacity_ * channels_;
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        predelay_offset_[channel] = static_cast<std::size_t>(channel) * predelay_capacity_;
        const float stereo_offset = channel == 0 ? 0.0F : 0.47F;
        for (std::size_t index = 0; index < kSpringDelayMs.size(); ++index) {
            auto& line = springs_[static_cast<std::size_t>(channel) * 3 + index];
            line.offset = storage_samples;
            line.length = samples_for_ms(sample_rate_,
                                         kSpringDelayMs[index] + stereo_offset);
            storage_samples += line.length;
        }
        for (std::size_t index = 0; index < kInputDiffuserMs.size(); ++index) {
            auto& line = diffusers_[static_cast<std::size_t>(channel) * 2 + index];
            line.offset = storage_samples;
            line.length = samples_for_ms(sample_rate_,
                                         kInputDiffuserMs[index] + stereo_offset);
            storage_samples += line.length;
        }
    }
    storage_.assign(storage_samples, 0.0F);
    configure(parameters);

    damping_alpha_ = target_damping_alpha_;
    pre_delay_samples_ = target_pre_delay_samples_;
    dwell_drive_ = target_dwell_drive_;
    spring_input_weights_ = target_spring_input_weights_;
    spring_output_weights_ = target_spring_output_weights_;
    series_parallel_mix_ = target_series_parallel_mix_;
    scattering_ = target_scattering_;
    wet_mix_ = target_wet_mix_;
    wet_level_ = target_wet_level_;
    wet_tone_high_gain_ = target_wet_tone_high_gain_;
    for (auto& line : springs_) {
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
    }
    parameter_ramp_remaining_ = 0;
}

std::size_t SpringReverb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float);
}

void SpringReverb::update_targets() noexcept {
    const float maximum_damping_hz = std::min(18000.0F, sample_rate_ * 0.45F);
    const float damping_hz = std::clamp(parameters_.damping_hz, 200.0F,
                                        maximum_damping_hz);
    target_damping_alpha_ = std::exp(-6.28318530718F * damping_hz / sample_rate_);
    target_pre_delay_samples_ = parameters_.pre_delay_ms * sample_rate_ / 1000.0F;
    target_dwell_drive_ = 0.25F + 2.75F * parameters_.dwell;
    target_wet_mix_ = parameters_.mix;
    target_wet_level_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    target_wet_tone_high_gain_ =
        std::pow(10.0F, parameters_.wet_tone_db / 20.0F);
    target_series_parallel_mix_ =
        parameters_.tank_topology == SpringTankTopology::SeriesParallel ? 1.0F : 0.0F;
    target_scattering_ = parameters_.scattering;

    float active_output_weight_sum = 0.0F;
    for (std::size_t index = 0; index < parameters_.spring_count; ++index) {
        active_output_weight_sum += kSpringOutputWeights[index];
    }
    for (std::size_t index = 0; index < kSpringOutputWeights.size(); ++index) {
        const bool active = index < parameters_.spring_count;
        target_spring_input_weights_[index] =
            active ? kSpringInputWeights[index] : 0.0F;
        target_spring_output_weights_[index] =
            active ? kSpringOutputWeights[index] / active_output_weight_sum : 0.0F;
    }

    for (auto& line : springs_) {
        const float delay_seconds = static_cast<float>(line.length) / sample_rate_;
        line.feedback_target = std::min(
            0.995F, std::pow(10.0F, -3.0F * delay_seconds /
                                        parameters_.decay_seconds));
    }

    const double ramp_samples = static_cast<double>(sample_rate_) *
                                static_cast<double>(kParameterSmoothingMs) / 1000.0;
    parameter_ramp_total_ = std::max<std::size_t>(
        1, static_cast<std::size_t>(std::llround(ramp_samples)));
    parameter_ramp_remaining_ = parameter_ramp_total_;
    const float ramp = static_cast<float>(parameter_ramp_total_);
    damping_step_ = (target_damping_alpha_ - damping_alpha_) / ramp;
    predelay_step_ = (target_pre_delay_samples_ - pre_delay_samples_) / ramp;
    dwell_step_ = (target_dwell_drive_ - dwell_drive_) / ramp;
    mix_step_ = (target_wet_mix_ - wet_mix_) / ramp;
    level_step_ = (target_wet_level_ - wet_level_) / ramp;
    wet_tone_high_gain_step_ =
        (target_wet_tone_high_gain_ - wet_tone_high_gain_) / ramp;
    series_parallel_mix_step_ =
        (target_series_parallel_mix_ - series_parallel_mix_) / ramp;
    scattering_step_ = (target_scattering_ - scattering_) / ramp;
    for (std::size_t index = 0; index < target_spring_input_weights_.size(); ++index) {
        spring_input_weight_steps_[index] =
            (target_spring_input_weights_[index] - spring_input_weights_[index]) / ramp;
        spring_output_weight_steps_[index] =
            (target_spring_output_weights_[index] - spring_output_weights_[index]) / ramp;
    }
    for (auto& line : springs_) {
        line.feedback_step = (line.feedback_target - line.feedback) / ramp;
    }
}

void SpringReverb::configure(SpringReverbParameters parameters) noexcept {
    parameters.decay_seconds = std::clamp(finite_or(parameters.decay_seconds, 2.4F),
                                          0.15F, 10.0F);
    parameters.pre_delay_ms = std::clamp(finite_or(parameters.pre_delay_ms, 0.0F),
                                         0.0F, 100.0F);
    const float maximum_damping_hz = std::min(18000.0F, sample_rate_ * 0.45F);
    parameters.damping_hz = std::clamp(finite_or(parameters.damping_hz, 8000.0F),
                                       200.0F, maximum_damping_hz);
    parameters.dwell = std::clamp(finite_or(parameters.dwell, 0.35F), 0.0F, 1.0F);
    parameters.mix = std::clamp(finite_or(parameters.mix, 0.2F), 0.0F, 1.0F);
    parameters.level_db = std::clamp(finite_or(parameters.level_db, 0.0F),
                                      -24.0F, 12.0F);
    parameters.wet_tone_db = std::clamp(
        finite_or(parameters.wet_tone_db, 0.0F), -12.0F, 12.0F);
    parameters.spring_count = std::clamp<std::uint8_t>(parameters.spring_count, 1, 3);
    if (parameters.tank_topology != SpringTankTopology::Parallel &&
        parameters.tank_topology != SpringTankTopology::SeriesParallel) {
        parameters.tank_topology = SpringTankTopology::Parallel;
    }
    parameters.scattering = std::clamp(finite_or(parameters.scattering, 0.35F),
                                       0.0F, 1.0F);
    parameters_ = parameters;
    update_targets();
}

void SpringReverb::advance_parameters() noexcept {
    if (parameter_ramp_remaining_ == 0) return;
    damping_alpha_ += damping_step_;
    pre_delay_samples_ += predelay_step_;
    dwell_drive_ += dwell_step_;
    wet_mix_ += mix_step_;
    wet_level_ += level_step_;
    wet_tone_high_gain_ += wet_tone_high_gain_step_;
    series_parallel_mix_ += series_parallel_mix_step_;
    scattering_ += scattering_step_;
    for (std::size_t index = 0; index < spring_input_weights_.size(); ++index) {
        spring_input_weights_[index] += spring_input_weight_steps_[index];
        spring_output_weights_[index] += spring_output_weight_steps_[index];
    }
    for (auto& line : springs_) line.feedback += line.feedback_step;
    --parameter_ramp_remaining_;
    if (parameter_ramp_remaining_ == 0) {
        damping_alpha_ = target_damping_alpha_;
        pre_delay_samples_ = target_pre_delay_samples_;
        dwell_drive_ = target_dwell_drive_;
        wet_mix_ = target_wet_mix_;
        wet_level_ = target_wet_level_;
        wet_tone_high_gain_ = target_wet_tone_high_gain_;
        series_parallel_mix_ = target_series_parallel_mix_;
        scattering_ = target_scattering_;
        spring_input_weights_ = target_spring_input_weights_;
        spring_output_weights_ = target_spring_output_weights_;
        for (auto& line : springs_) line.feedback = line.feedback_target;
    }
}

float SpringReverb::read_predelay(std::uint16_t channel, float input) noexcept {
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

float SpringReverb::process_diffuser(DelayLine& line, float input) noexcept {
    const float delayed = storage_[line.offset + line.index];
    const float output = delayed - kInputDiffuserCoefficient * input;
    const float write = input + kInputDiffuserCoefficient * output;
    storage_[line.offset + line.index] =
        std::clamp(std::isfinite(write) ? write : 0.0F,
                   -kMaxInternalSample, kMaxInternalSample);
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return std::isfinite(output) ? output : 0.0F;
}

float SpringReverb::process_spring_line(SpringLine& line, float input,
                                        float dispersion_a,
                                        float dispersion_b) noexcept {
    const float delayed = storage_[line.offset + line.index];
    line.damping_state = damping_alpha_ * line.damping_state +
                         (1.0F - damping_alpha_) * delayed;
    float dispersed = first_order_allpass(line.damping_state, dispersion_a,
                                          line.dispersion_state[0]);
    dispersed = first_order_allpass(dispersed, dispersion_b,
                                    line.dispersion_state[1]);
    const float loop_drive = 0.75F + 0.5F * dwell_drive_;
    const float shaped_feedback = std::tanh(dispersed * loop_drive) / loop_drive;
    float write = input + line.feedback * shaped_feedback;
    if (!std::isfinite(write)) write = 0.0F;
    storage_[line.offset + line.index] =
        std::clamp(write, -kMaxInternalSample, kMaxInternalSample);
    line.index = line.index + 1 == line.length ? 0 : line.index + 1;
    return std::isfinite(delayed) ? delayed : 0.0F;
}

void SpringReverb::process(std::span<float> interleaved,
                           std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) return;
    bypass_cleared_ = false;
    process_internal(interleaved, false);
}

void SpringReverb::process_bypassed(std::span<float> interleaved,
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

void SpringReverb::process_internal(std::span<float> interleaved,
                                    bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_parameters();
        const bool wet_tone_active =
            wet_tone_high_gain_ != 1.0F ||
            target_wet_tone_high_gain_ != 1.0F;
        const std::size_t frame_offset = frame * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t sample_index = frame_offset + channel;
            const float passthrough = std::isfinite(interleaved[sample_index])
                                          ? interleaved[sample_index]
                                          : 0.0F;
            const float dry = bypassed ? 0.0F : std::clamp(passthrough, -8.0F, 8.0F);
            float wet_input = read_predelay(channel, dry);
            const std::size_t diffuser_offset = static_cast<std::size_t>(channel) * 2;
            wet_input = process_diffuser(diffusers_[diffuser_offset], wet_input);
            wet_input = process_diffuser(diffusers_[diffuser_offset + 1], wet_input);
            const float excitation = std::tanh(wet_input * dwell_drive_);

            float wet = 0.0F;
            const std::size_t spring_offset = static_cast<std::size_t>(channel) * 3;
            if (series_parallel_mix_ <= 0.0F || scattering_ <= 0.0F) {
                for (std::size_t index = 0; index < kSpringDelayMs.size(); ++index) {
                    wet += spring_output_weights_[index] *
                           process_spring_line(
                               springs_[spring_offset + index],
                               excitation * spring_input_weights_[index],
                               kDispersionA[index], kDispersionB[index]);
                }
            } else {
                std::array<float, 3> line_output{};
                const float scattering = series_parallel_mix_ * scattering_ * 0.35F;
                for (std::size_t index = 0; index < kSpringDelayMs.size(); ++index) {
                    float input = excitation * spring_input_weights_[index];
                    if (index == 1) {
                        const float active = std::clamp(
                            spring_input_weights_[index] / kSpringInputWeights[index],
                            0.0F, 1.0F);
                        input += scattering * active * line_output[0];
                    } else if (index == 2) {
                        const float active = std::clamp(
                            spring_input_weights_[index] / kSpringInputWeights[index],
                            0.0F, 1.0F);
                        input += scattering * active *
                                 0.5F * (line_output[0] + line_output[1]);
                    }
                    line_output[index] = process_spring_line(
                        springs_[spring_offset + index], input,
                        kDispersionA[index], kDispersionB[index]);
                    wet += spring_output_weights_[index] * line_output[index];
                }
            }
            if (wet_tone_active) {
                float tone_low =
                    wet_tone_alpha_ * wet_tone_low_state_[channel] +
                    (1.0F - wet_tone_alpha_) * wet;
                if (!std::isfinite(tone_low)) tone_low = 0.0F;
                wet_tone_low_state_[channel] = tone_low;
                if (wet_tone_high_gain_ != 1.0F) {
                    wet = tone_low + (wet - tone_low) * wet_tone_high_gain_;
                }
            }
            const float output = bypassed
                                     ? passthrough + wet * wet_mix_ * wet_level_
                                     : dry * (1.0F - wet_mix_) +
                                           wet * wet_mix_ * wet_level_;
            interleaved[sample_index] = std::isfinite(output) ? output : 0.0F;
        }
    }
}

void SpringReverb::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    predelay_index_.fill(0);
    for (auto& line : springs_) {
        line.index = 0;
        line.damping_state = 0.0F;
        line.dispersion_state.fill(0.0F);
        line.feedback = line.feedback_target;
        line.feedback_step = 0.0F;
    }
    for (auto& line : diffusers_) line.index = 0;
    damping_alpha_ = target_damping_alpha_;
    pre_delay_samples_ = target_pre_delay_samples_;
    dwell_drive_ = target_dwell_drive_;
    spring_input_weights_ = target_spring_input_weights_;
    spring_output_weights_ = target_spring_output_weights_;
    series_parallel_mix_ = target_series_parallel_mix_;
    scattering_ = target_scattering_;
    wet_mix_ = target_wet_mix_;
    wet_level_ = target_wet_level_;
    wet_tone_low_state_.fill(0.0F);
    wet_tone_high_gain_ = target_wet_tone_high_gain_;
    parameter_ramp_remaining_ = 0;
    bypass_cleared_ = true;
}

} // namespace tabletfx
