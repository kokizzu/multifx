#include "tabletfx/effects/chamber_reverb.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr std::array<float, 4U> kFeedbackDelayMs{
    15.1F, 19.7F, 24.9F, 30.5F};
constexpr std::array<float, 2U> kDiffuserDelayMs{2.9F, 5.7F};
constexpr std::array<float, 4U> kEarlyTapMs{4.5F, 9.5F, 16.0F, 23.5F};
constexpr std::array<float, 4U> kEarlyTapWeights{0.42F, 0.27F, 0.19F, 0.12F};
constexpr std::array<float, 4U> kInputSigns{1.0F, -1.0F, 1.0F, -1.0F};
constexpr float kMaximumSize = 1.5F;
constexpr float kMaximumPredelayMs = 80.0F;
constexpr float kMaximumHistoryMs = 144.0F;
constexpr float kMaximumParameterRampMs = 20.0F;
constexpr float kStereoOffsetMs = 0.31F;
constexpr float kMaxInternalSample = 8.0F;
constexpr float kTwoPi = 6.28318530718F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float gain_from_db(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

std::size_t samples_for_ms(float sample_rate, float milliseconds) noexcept {
    const double samples = static_cast<double>(sample_rate) *
                           static_cast<double>(milliseconds) / 1000.0;
    return std::max<std::size_t>(
        2U, static_cast<std::size_t>(std::ceil(samples)));
}

std::size_t wrap_subtract(std::size_t index, std::size_t amount,
                          std::size_t capacity) noexcept {
    amount %= capacity;
    return index >= amount ? index - amount : capacity - (amount - index);
}

} // namespace

ChamberReverb::ChamberReverb(float sample_rate, std::uint16_t channels,
                             ChamberReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 192000.0F) {
        throw std::invalid_argument(
            "Chamber Reverb sample rate must be between 8 kHz and 192 kHz");
    }
    if (channels_ != 1U && channels_ != 2U) {
        throw std::invalid_argument("Chamber Reverb supports mono or stereo only");
    }

    input_history_capacity_ = samples_for_ms(sample_rate_, kMaximumHistoryMs) + 2U;
    std::size_t storage_samples = input_history_capacity_ * channels_;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        input_history_offset_[channel] =
            static_cast<std::size_t>(channel) * input_history_capacity_;
        const float stereo_offset = channel == 0U ? 0.0F : kStereoOffsetMs;

        for (std::size_t index = 0U; index < kFeedbackLinesPerChannel; ++index) {
            auto& line = feedback_lines_[
                static_cast<std::size_t>(channel) * kFeedbackLinesPerChannel + index];
            line.offset = storage_samples;
            line.nominal_delay_samples = static_cast<float>(samples_for_ms(
                sample_rate_, kFeedbackDelayMs[index] + stereo_offset));
            line.length = samples_for_ms(
                sample_rate_,
                (kFeedbackDelayMs[index] + stereo_offset) * kMaximumSize) + 2U;
            storage_samples += line.length;
        }

        for (std::size_t index = 0U; index < kDiffusersPerChannel; ++index) {
            auto& line = diffusers_[
                static_cast<std::size_t>(channel) * kDiffusersPerChannel + index];
            line.offset = storage_samples;
            line.length = samples_for_ms(
                sample_rate_, kDiffuserDelayMs[index] + stereo_offset);
            storage_samples += line.length;
        }
    }
    storage_.assign(storage_samples, 0.0F);
    parameter_ramp_total_ = samples_for_ms(sample_rate_, kMaximumParameterRampMs);
    configure(parameters);
    settle_parameters();
}

std::size_t ChamberReverb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float);
}

void ChamberReverb::configure(ChamberReverbParameters parameters) noexcept {
    const ChamberReverbParameters defaults{};
    parameters.mix = std::clamp(finite_or(parameters.mix, defaults.mix), 0.0F, 1.0F);
    parameters.decay_seconds = std::clamp(
        finite_or(parameters.decay_seconds, defaults.decay_seconds), 0.25F, 6.0F);
    parameters.pre_delay_ms = std::clamp(
        finite_or(parameters.pre_delay_ms, defaults.pre_delay_ms),
        0.0F, kMaximumPredelayMs);
    parameters.size = std::clamp(
        finite_or(parameters.size, defaults.size), 0.5F, kMaximumSize);
    parameters.diffusion = std::clamp(
        finite_or(parameters.diffusion, defaults.diffusion), 0.0F, 1.0F);
    parameters.early_level = std::clamp(
        finite_or(parameters.early_level, defaults.early_level), 0.0F, 1.0F);
    parameters.late_level = std::clamp(
        finite_or(parameters.late_level, defaults.late_level), 0.0F, 1.0F);
    parameters.early_decay = std::clamp(
        finite_or(parameters.early_decay, defaults.early_decay), 0.0F, 1.0F);
    parameters.early_diffusion = std::clamp(
        finite_or(parameters.early_diffusion, defaults.early_diffusion), 0.0F, 1.0F);
    parameters.early_diffusion_time_ms = std::clamp(
        finite_or(parameters.early_diffusion_time_ms,
                  defaults.early_diffusion_time_ms),
        0.0F, 10.0F);
    parameters.late_input_mix = std::clamp(
        finite_or(parameters.late_input_mix, defaults.late_input_mix), 0.0F, 1.0F);
    parameters.stereo_spacing_ms = std::clamp(
        finite_or(parameters.stereo_spacing_ms, defaults.stereo_spacing_ms),
        0.0F, 4.0F);
    parameters.damping_hz = std::clamp(
        finite_or(parameters.damping_hz, defaults.damping_hz), 700.0F,
        std::min(16000.0F, sample_rate_ * 0.45F));
    parameters.low_cut_hz = std::clamp(
        finite_or(parameters.low_cut_hz, defaults.low_cut_hz), 20.0F,
        std::min(800.0F, sample_rate_ * 0.2F));
    parameters.level_db = std::clamp(
        finite_or(parameters.level_db, defaults.level_db), -24.0F, 12.0F);
    parameters_ = parameters;
    update_targets();
}

void ChamberReverb::update_targets() noexcept {
    predelay_target_samples_ = parameters_.pre_delay_ms * sample_rate_ / 1000.0F;
    size_target_ = parameters_.size;
    diffusion_target_ = parameters_.diffusion;
    early_level_target_ = parameters_.early_level;
    late_level_target_ = parameters_.late_level;
    early_decay_target_ = parameters_.early_decay;
    early_diffusion_target_ = parameters_.early_diffusion;
    early_diffusion_time_target_samples_ =
        parameters_.early_diffusion_time_ms * sample_rate_ / 1000.0F;
    late_input_mix_target_ = parameters_.late_input_mix;
    stereo_spacing_target_samples_ =
        parameters_.stereo_spacing_ms * sample_rate_ / 1000.0F;
    mix_target_ = parameters_.mix;
    level_target_ = gain_from_db(parameters_.level_db);
    damping_target_alpha_ =
        std::exp(-kTwoPi * parameters_.damping_hz / sample_rate_);
    low_cut_target_alpha_ =
        std::exp(-kTwoPi * parameters_.low_cut_hz / sample_rate_);

    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        for (std::size_t index = 0U; index < kFeedbackLinesPerChannel; ++index) {
            auto& line = feedback_lines_[
                static_cast<std::size_t>(channel) * kFeedbackLinesPerChannel + index];
            const float delay_seconds =
                line.nominal_delay_samples * size_target_ / sample_rate_;
            line.feedback_target = std::min(
                0.995F, std::pow(10.0F,
                                 -3.0F * delay_seconds /
                                     parameters_.decay_seconds));
        }
    }

    const float ramp = static_cast<float>(parameter_ramp_total_);
    predelay_step_ = (predelay_target_samples_ - predelay_samples_) / ramp;
    size_step_ = (size_target_ - size_) / ramp;
    diffusion_step_ = (diffusion_target_ - diffusion_) / ramp;
    early_level_step_ = (early_level_target_ - early_level_) / ramp;
    late_level_step_ = (late_level_target_ - late_level_) / ramp;
    early_decay_step_ = (early_decay_target_ - early_decay_) / ramp;
    early_diffusion_step_ =
        (early_diffusion_target_ - early_diffusion_) / ramp;
    early_diffusion_time_step_ =
        (early_diffusion_time_target_samples_ - early_diffusion_time_samples_) /
        ramp;
    late_input_mix_step_ =
        (late_input_mix_target_ - late_input_mix_) / ramp;
    stereo_spacing_step_ =
        (stereo_spacing_target_samples_ - stereo_spacing_samples_) / ramp;
    mix_step_ = (mix_target_ - mix_) / ramp;
    level_step_ = (level_target_ - level_) / ramp;
    damping_alpha_step_ = (damping_target_alpha_ - damping_alpha_) / ramp;
    low_cut_alpha_step_ = (low_cut_target_alpha_ - low_cut_alpha_) / ramp;
    for (auto& line : feedback_lines_) {
        line.feedback_step = (line.feedback_target - line.feedback) / ramp;
    }
    parameter_ramp_remaining_ = parameter_ramp_total_;
}

void ChamberReverb::advance_parameters() noexcept {
    if (parameter_ramp_remaining_ == 0U) return;
    predelay_samples_ += predelay_step_;
    size_ += size_step_;
    diffusion_ += diffusion_step_;
    early_level_ += early_level_step_;
    late_level_ += late_level_step_;
    early_decay_ += early_decay_step_;
    early_diffusion_ += early_diffusion_step_;
    early_diffusion_time_samples_ += early_diffusion_time_step_;
    late_input_mix_ += late_input_mix_step_;
    stereo_spacing_samples_ += stereo_spacing_step_;
    mix_ += mix_step_;
    level_ += level_step_;
    damping_alpha_ += damping_alpha_step_;
    low_cut_alpha_ += low_cut_alpha_step_;
    for (auto& line : feedback_lines_) line.feedback += line.feedback_step;
    --parameter_ramp_remaining_;
    if (parameter_ramp_remaining_ == 0U) settle_parameters();
}

void ChamberReverb::settle_parameters() noexcept {
    predelay_samples_ = predelay_target_samples_;
    size_ = size_target_;
    diffusion_ = diffusion_target_;
    early_level_ = early_level_target_;
    late_level_ = late_level_target_;
    early_decay_ = early_decay_target_;
    early_diffusion_ = early_diffusion_target_;
    early_diffusion_time_samples_ = early_diffusion_time_target_samples_;
    late_input_mix_ = late_input_mix_target_;
    stereo_spacing_samples_ = stereo_spacing_target_samples_;
    mix_ = mix_target_;
    level_ = level_target_;
    damping_alpha_ = damping_target_alpha_;
    low_cut_alpha_ = low_cut_target_alpha_;
    for (auto& line : feedback_lines_) line.feedback = line.feedback_target;
    parameter_ramp_remaining_ = 0U;
}

float ChamberReverb::read_input_history(std::uint16_t channel,
                                       float delay_samples) const noexcept {
    const std::size_t offset = input_history_offset_[channel];
    const std::size_t index = input_history_index_[channel];
    const float bounded = std::clamp(
        delay_samples, 0.0F, static_cast<float>(input_history_capacity_ - 2U));
    const auto whole = static_cast<std::size_t>(bounded);
    const float fraction = bounded - static_cast<float>(whole);
    const std::size_t newer = wrap_subtract(index, whole, input_history_capacity_);
    const std::size_t older =
        wrap_subtract(index, whole + 1U, input_history_capacity_);
    return storage_[offset + newer] * (1.0F - fraction) +
           storage_[offset + older] * fraction;
}

float ChamberReverb::read_delay(const DelayLine& line,
                                float delay_samples) const noexcept {
    const float bounded = std::clamp(
        delay_samples, 1.0F, static_cast<float>(line.length - 2U));
    const auto whole = static_cast<std::size_t>(bounded);
    const float fraction = bounded - static_cast<float>(whole);
    const std::size_t newer = wrap_subtract(line.index, whole, line.length);
    const std::size_t older = wrap_subtract(line.index, whole + 1U, line.length);
    return storage_[line.offset + newer] * (1.0F - fraction) +
           storage_[line.offset + older] * fraction;
}

float ChamberReverb::process_diffuser(DelayLine& line,
                                      float input) noexcept {
    const float delayed = storage_[line.offset + line.index];
    const float coefficient = 0.12F + 0.68F * diffusion_;
    const float output = delayed - coefficient * input;
    const float write = input + coefficient * output;
    storage_[line.offset + line.index] = safe_sample(write);
    line.index = line.index + 1U == line.length ? 0U : line.index + 1U;
    return safe_sample(output);
}

float ChamberReverb::process_channel(float input,
                                     std::uint16_t channel) noexcept {
    const std::size_t input_offset = input_history_offset_[channel];
    const std::size_t input_index = input_history_index_[channel];
    storage_[input_offset + input_index] = safe_sample(input);

    float early = 0.0F;
    float decay_gain = 1.0F;
    for (std::size_t tap = 0U; tap < kEarlyTapMs.size(); ++tap) {
        const float stereo_spacing = channel == 0U
            ? 0.0F
            : stereo_spacing_samples_ *
                  static_cast<float>(tap + 1U) /
                  static_cast<float>(kEarlyTapMs.size());
        const float tap_samples = predelay_samples_ +
            kEarlyTapMs[tap] * size_ * sample_rate_ / 1000.0F + stereo_spacing;
        const float direct_reflection =
            read_input_history(channel, tap_samples);
        float reflection = direct_reflection;
        if (early_diffusion_ > 0.0F && early_diffusion_time_samples_ > 0.0F) {
            const float first_scatter = read_input_history(
                channel, tap_samples + early_diffusion_time_samples_);
            const float second_scatter = read_input_history(
                channel, tap_samples + 2.0F * early_diffusion_time_samples_);
            const float diffused = 0.50F * direct_reflection +
                                   0.35F * first_scatter +
                                   0.15F * second_scatter;
            reflection = (1.0F - early_diffusion_) * direct_reflection +
                         early_diffusion_ * diffused;
        }
        early += kEarlyTapWeights[tap] * decay_gain * reflection;
        decay_gain *= 1.0F - early_decay_;
    }
    const float delayed_input = read_input_history(channel, predelay_samples_);
    input_history_index_[channel] = input_index + 1U == input_history_capacity_
        ? 0U
        : input_index + 1U;

    const float late_input = delayed_input + late_input_mix_ * early;
    const float first_diffusion = process_diffuser(
        diffusers_[static_cast<std::size_t>(channel) * kDiffusersPerChannel],
        late_input);
    const float diffused_input = process_diffuser(
        diffusers_[static_cast<std::size_t>(channel) * kDiffusersPerChannel + 1U],
        first_diffusion);

    std::array<float, kFeedbackLinesPerChannel> delayed{};
    std::array<float, kFeedbackLinesPerChannel> mixed{};
    for (std::size_t index = 0U; index < kFeedbackLinesPerChannel; ++index) {
        auto& line = feedback_lines_[
            static_cast<std::size_t>(channel) * kFeedbackLinesPerChannel + index];
        const float raw = read_delay(line, line.nominal_delay_samples * size_);
        line.damping_state = damping_alpha_ * line.damping_state +
                             (1.0F - damping_alpha_) * raw;
        delayed[index] = safe_sample(line.damping_state);
    }

    constexpr float kHadamardScale = 0.5F;
    mixed[0] = kHadamardScale *
               (delayed[0] + delayed[1] + delayed[2] + delayed[3]);
    mixed[1] = kHadamardScale *
               (delayed[0] - delayed[1] + delayed[2] - delayed[3]);
    mixed[2] = kHadamardScale *
               (delayed[0] + delayed[1] - delayed[2] - delayed[3]);
    mixed[3] = kHadamardScale *
               (delayed[0] - delayed[1] - delayed[2] + delayed[3]);
    for (std::size_t index = 0U; index < kFeedbackLinesPerChannel; ++index) {
        auto& line = feedback_lines_[
            static_cast<std::size_t>(channel) * kFeedbackLinesPerChannel + index];
        const float write = 0.5F * kInputSigns[index] * diffused_input +
                            line.feedback * mixed[index];
        storage_[line.offset + line.index] = safe_sample(write);
        line.index = line.index + 1U == line.length ? 0U : line.index + 1U;
    }

    const float late = kHadamardScale *
                       (delayed[0] + delayed[1] + delayed[2] + delayed[3]);
    const float wet = early_level_ * early + late_level_ * late;
    const float filtered = low_cut_alpha_ *
        (highpass_output_state_[channel] + wet - highpass_input_state_[channel]);
    highpass_input_state_[channel] = wet;
    highpass_output_state_[channel] = safe_sample(filtered);
    return highpass_output_state_[channel];
}

float ChamberReverb::safe_sample(float sample) noexcept {
    if (!std::isfinite(sample)) return 0.0F;
    return std::clamp(sample, -kMaxInternalSample, kMaxInternalSample);
}

void ChamberReverb::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels == 0U || channels != channels_) return;
    bypass_cleared_ = false;
    process_internal(interleaved, false);
}

void ChamberReverb::process_bypassed(std::span<float> interleaved,
                                     std::uint16_t channels) noexcept {
    if (channels == 0U || channels != channels_) return;
    if (!parameters_.spillover) {
        if (!bypass_cleared_) clear_tail_state();
        bypass_cleared_ = true;
        return;
    }
    bypass_cleared_ = false;
    process_internal(interleaved, true);
}

void ChamberReverb::process_internal(std::span<float> interleaved,
                                     bool bypassed) noexcept {
    const std::size_t samples = frame_count(interleaved, channels_) * channels_;
    for (std::size_t frame = 0U; frame < samples; frame += channels_) {
        advance_parameters();
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float dry = interleaved[frame + channel];
            const float wet = process_channel(bypassed ? 0.0F : dry, channel);
            if (!bypassed) {
                interleaved[frame + channel] =
                    (1.0F - mix_) * dry + mix_ * level_ * wet;
            }
        }
    }
}

void ChamberReverb::clear_tail_state() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    input_history_index_.fill(0U);
    highpass_input_state_.fill(0.0F);
    highpass_output_state_.fill(0.0F);
    for (auto& line : feedback_lines_) {
        line.index = 0U;
        line.damping_state = 0.0F;
    }
    for (auto& line : diffusers_) line.index = 0U;
}

void ChamberReverb::reset() noexcept {
    clear_tail_state();
    bypass_cleared_ = false;
}

} // namespace tabletfx
