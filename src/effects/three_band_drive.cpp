#include "tabletfx/effects/three_band_drive.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kTwoPi = 6.28318530717958647692F;
constexpr float kPi = 3.14159265358979323846F;
constexpr float kDefaultLowMidHz = 180.0F;
constexpr float kDefaultMidHighHz = 2500.0F;
constexpr float kMinimumCrossoverHz = 40.0F;
constexpr float kMaximumLowMidHz = 1000.0F;
constexpr float kMaximumMidHighRateFraction = 0.40F;
constexpr float kMidHighSeparationHz = 100.0F;
constexpr float kMinimumGainDb = -24.0F;
constexpr float kMaximumGainDb = 12.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float clamp_finite(float value, float fallback, float minimum,
                   float maximum) noexcept {
    return std::clamp(finite_or(value, fallback), minimum, maximum);
}

} // namespace

ThreeBandDrive::ThreeBandDrive(float sample_rate, std::uint16_t channels)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRateHz ||
        sample_rate_ > kMaximumSampleRateHz) {
        throw std::invalid_argument(
            "ThreeBandDrive sample rate must be in [8000, 192000] Hz");
    }
    if (channels_ == 0U || channels_ > 2U) {
        throw std::invalid_argument("ThreeBandDrive supports mono or stereo");
    }

    ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::lround(
                static_cast<double>(sample_rate_) * kParameterRampMs / 1000.0)));
    prepare_oversampling_coefficients();
    parameters_ = sanitize({});
    set_targets_from_parameters();
    low_alpha_ = target_low_alpha_;
    upper_alpha_ = target_upper_alpha_;
    low_gain_ = target_low_gain_;
    mid_gain_ = target_mid_gain_;
    high_gain_ = target_high_gain_;
    mid_drive_ = target_mid_drive_;
    high_drive_ = target_high_drive_;
    mid_normalization_ = target_mid_normalization_;
    high_normalization_ = target_high_normalization_;
}

bool ThreeBandDrive::set_custom_cabinet_ir(
    const std::span<const float> coefficients) noexcept {
    if (coefficients.empty() ||
        coefficients.size() > kMaximumCustomCabinetIrTaps ||
        parameters_.custom_cabinet_ir_enabled ||
        custom_cabinet_ir_mix_ > 0.0F ||
        target_custom_cabinet_ir_mix_ > 0.0F) {
        return false;
    }
    if (!std::all_of(coefficients.begin(), coefficients.end(),
                     [](const float value) {
                         return std::isfinite(value) &&
                             std::abs(value) <=
                                 kMaximumCustomCabinetIrCoefficientMagnitude;
                     })) {
        return false;
    }

    custom_cabinet_ir_coefficients_.fill(0.0F);
    std::copy(coefficients.begin(), coefficients.end(),
              custom_cabinet_ir_coefficients_.begin());
    custom_cabinet_ir_tap_count_ = coefficients.size();
    custom_cabinet_ir_state_ = {};
    return true;
}

bool ThreeBandDrive::clear_custom_cabinet_ir() noexcept {
    if (parameters_.custom_cabinet_ir_enabled ||
        custom_cabinet_ir_mix_ > 0.0F ||
        target_custom_cabinet_ir_mix_ > 0.0F) {
        return false;
    }
    custom_cabinet_ir_coefficients_.fill(0.0F);
    custom_cabinet_ir_tap_count_ = 0U;
    custom_cabinet_ir_state_ = {};
    return true;
}

void ThreeBandDrive::prepare_oversampling_coefficients() noexcept {
    float sum = 0.0F;
    for (std::size_t tap = 0U; tap < kHalfBandTaps; ++tap) {
        const int offset = static_cast<int>(tap) -
                           static_cast<int>(kHalfBandTaps / 2U);
        if (offset != 0 && offset % 2 == 0) {
            halfband_coefficients_[tap] = 0.0F;
            continue;
        }

        const float ideal = offset == 0
                                ? 0.5F
                                : std::sin(kPi * 0.5F *
                                           static_cast<float>(offset)) /
                                      (kPi * static_cast<float>(offset));
        const float position = static_cast<float>(tap) /
                               static_cast<float>(kHalfBandTaps - 1U);
        const float window = 0.42F - 0.5F *
                                       std::cos(kTwoPi * position) +
                             0.08F * std::cos(2.0F * kTwoPi * position);
        halfband_coefficients_[tap] = ideal * window;
        sum += halfband_coefficients_[tap];
    }
    if (sum > 0.0F) {
        for (float& coefficient : halfband_coefficients_) {
            coefficient /= sum;
        }
    }
}

ThreeBandDriveParameters ThreeBandDrive::sanitize(
    ThreeBandDriveParameters parameters) const noexcept {
    const float low_max = std::min(kMaximumLowMidHz, sample_rate_ * 0.12F);
    const float upper_max = sample_rate_ * kMaximumMidHighRateFraction;
    parameters.low_mid_crossover_hz = clamp_finite(
        parameters.low_mid_crossover_hz, kDefaultLowMidHz,
        kMinimumCrossoverHz, low_max);
    const float upper_min = std::min(
        upper_max, parameters.low_mid_crossover_hz + kMidHighSeparationHz);
    parameters.mid_high_crossover_hz = clamp_finite(
        parameters.mid_high_crossover_hz, kDefaultMidHighHz,
        upper_min, upper_max);
    parameters.mid_drive = clamp_finite(parameters.mid_drive, 0.0F, 0.0F,
                                        kMaximumDrive);
    parameters.high_drive = clamp_finite(parameters.high_drive, 0.0F, 0.0F,
                                         kMaximumDrive);
    parameters.low_level_db = clamp_finite(parameters.low_level_db, 0.0F,
                                           kMinimumGainDb, kMaximumGainDb);
    parameters.mid_level_db = clamp_finite(parameters.mid_level_db, 0.0F,
                                           kMinimumGainDb, kMaximumGainDb);
    parameters.high_level_db = clamp_finite(parameters.high_level_db, 0.0F,
                                             kMinimumGainDb, kMaximumGainDb);
    if (!valid_mid_character(parameters.mid_character)) {
        parameters.mid_character = ThreeBandDriveCharacter::Soft;
    }
    if (!valid_high_character(parameters.high_character)) {
        parameters.high_character = ThreeBandDriveCharacter::Soft;
    }
    return parameters;
}

float ThreeBandDrive::crossover_alpha(float frequency_hz) const noexcept {
    // Prepare the one-pole coefficient off the sample loop. Two sections give
    // steeper slopes while keeping exact residual recombination.
    return 1.0F - std::exp(-kTwoPi * frequency_hz / sample_rate_);
}

float ThreeBandDrive::linear_gain(float gain_db) noexcept {
    return std::pow(10.0F, gain_db / 20.0F);
}

float ThreeBandDrive::fast_tanh(float value) noexcept {
    // Bounded rational tanh approximation. Clamping to its unit-asymptote
    // point keeps arbitrary finite input from escaping the waveshaper.
    const float limited = std::clamp(value, -3.0F, 3.0F);
    const float square = limited * limited;
    return limited * (27.0F + square) / (27.0F + 9.0F * square);
}

float ThreeBandDrive::shape(float value, float drive,
                           float normalization,
                           const ThreeBandDriveCharacter character) noexcept {
    if (drive <= 1.0e-5F) return value;
    const float driven = value * drive;
    switch (character) {
        case ThreeBandDriveCharacter::Soft:
            return fast_tanh(driven) * normalization;
        case ThreeBandDriveCharacter::Tube: {
            constexpr float kBias = 0.35F;
            return (fast_tanh(driven + kBias) - fast_tanh(kBias)) *
                   normalization;
        }
        case ThreeBandDriveCharacter::Grind:
            return std::clamp(driven * 1.75F, -1.0F, 1.0F) * normalization;
        case ThreeBandDriveCharacter::Fuzz: {
            const float first_stage = fast_tanh(driven * 1.4F);
            return fast_tanh(first_stage * (1.0F + drive * 1.5F)) *
                   normalization;
        }
        case ThreeBandDriveCharacter::Fizz:
            return fast_tanh(driven + 0.45F * std::abs(driven)) *
                   normalization;
    }
    return 0.0F;
}

std::size_t ThreeBandDrive::character_index(
    const ThreeBandDriveCharacter character) noexcept {
    const auto index = static_cast<std::size_t>(character);
    return index < kCharacterCount ? index : 0U;
}

bool ThreeBandDrive::valid_mid_character(
    const ThreeBandDriveCharacter character) noexcept {
    return character == ThreeBandDriveCharacter::Soft ||
           character == ThreeBandDriveCharacter::Tube ||
           character == ThreeBandDriveCharacter::Grind ||
           character == ThreeBandDriveCharacter::Fuzz;
}

bool ThreeBandDrive::valid_high_character(
    const ThreeBandDriveCharacter character) noexcept {
    return character == ThreeBandDriveCharacter::Soft ||
           character == ThreeBandDriveCharacter::Tube ||
           character == ThreeBandDriveCharacter::Fizz;
}

float ThreeBandDrive::shape_mid(const float value) const noexcept {
    if (!mid_character_ramping_) {
        return shape(value, mid_drive_, mid_normalization_,
                     parameters_.mid_character);
    }
    float output = 0.0F;
    for (std::size_t index = 0U; index < kCharacterCount; ++index) {
        if (mid_character_mix_[index] <= 1.0e-6F) continue;
        output += shape(value, mid_drive_, mid_normalization_,
                        static_cast<ThreeBandDriveCharacter>(index)) *
                  mid_character_mix_[index];
    }
    return output;
}

float ThreeBandDrive::shape_high(const float value) const noexcept {
    if (!high_character_ramping_) {
        return shape(value, high_drive_, high_normalization_,
                     parameters_.high_character);
    }
    float output = 0.0F;
    for (std::size_t index = 0U; index < kCharacterCount; ++index) {
        if (high_character_mix_[index] <= 1.0e-6F) continue;
        output += shape(value, high_drive_, high_normalization_,
                        static_cast<ThreeBandDriveCharacter>(index)) *
                  high_character_mix_[index];
    }
    return output;
}

float ThreeBandDrive::oversample_band(
    const float value, OversampledBandState& state,
    const bool high_band) noexcept {
    const auto upsample = [this](Upsampler2xState& up, const float input,
                                 std::array<float, 2U>& output) noexcept {
        up.history[up.head] = input;
        const std::size_t delayed_index =
            (up.head + kUpsamplerHistory - kHalfBandTaps / 4U) %
            kUpsamplerHistory;
        output[0] = 2.0F * halfband_coefficients_[kHalfBandTaps / 2U] *
                    up.history[delayed_index];

        float odd_phase = 0.0F;
        for (std::size_t tap = 1U; tap < kHalfBandTaps; tap += 2U) {
            const std::size_t age = (tap - 1U) / 2U;
            const std::size_t input_index =
                (up.head + kUpsamplerHistory - age) % kUpsamplerHistory;
            odd_phase += halfband_coefficients_[tap] * up.history[input_index];
        }
        output[1] = 2.0F * odd_phase;
        up.head = (up.head + 1U) % kUpsamplerHistory;
    };

    const auto downsample = [this](Downsampler2xState& down,
                                   const float input, float& output) noexcept {
        down.history[down.head] = input;
        const bool emit = down.emit;
        down.emit = !down.emit;
        if (emit) {
            float sum = 0.0F;
            std::size_t index = down.head;
            for (std::size_t tap = 0U; tap < kHalfBandTaps; ++tap) {
                if (tap == kHalfBandTaps / 2U || (tap % 2U) == 1U) {
                    sum += halfband_coefficients_[tap] * down.history[index];
                }
                index = index == 0U ? kHalfBandTaps - 1U : index - 1U;
            }
            output = sum;
        }
        down.head = (down.head + 1U) % kHalfBandTaps;
        return emit;
    };

    std::array<float, 2U> first_stage{};
    std::array<float, 2U> second_stage{};
    upsample(state.first_up, value, first_stage);
    float result = 0.0F;
    for (const float first : first_stage) {
        upsample(state.second_up, first, second_stage);
        for (const float sample : second_stage) {
            const float shaped = high_band ? shape_high(sample)
                                           : shape_mid(sample);
            float intermediate = 0.0F;
            if (downsample(state.second_down, shaped, intermediate)) {
                float decimated = 0.0F;
                if (downsample(state.first_down, intermediate, decimated)) {
                    result = decimated;
                }
            }
        }
    }
    return result;
}

float ThreeBandDrive::oversample_mid(
    const float value, OversampledBandState& state) noexcept {
    return oversample_band(value, state, false);
}

float ThreeBandDrive::oversample_high(
    const float value, OversampledBandState& state) noexcept {
    return oversample_band(value, state, true);
}

bool ThreeBandDrive::parameters_are_neutral() const noexcept {
    return !parameters_.oversampling_4x && oversampling_mix_ <= 0.0F &&
           custom_cabinet_ir_mix_ <= 0.0F &&
           low_gain_ == 1.0F &&
           mid_gain_ == 1.0F && high_gain_ == 1.0F &&
           mid_drive_ == 0.0F && high_drive_ == 0.0F;
}

void ThreeBandDrive::set_targets_from_parameters() noexcept {
    target_low_alpha_ = crossover_alpha(parameters_.low_mid_crossover_hz);
    target_upper_alpha_ = crossover_alpha(parameters_.mid_high_crossover_hz);

    const bool any_solo = parameters_.low_solo || parameters_.mid_solo ||
                          parameters_.high_solo;
    const bool low_active = (any_solo ? parameters_.low_solo : true) &&
                            !parameters_.low_mute;
    const bool mid_active = (any_solo ? parameters_.mid_solo : true) &&
                            !parameters_.mid_mute;
    const bool high_active = (any_solo ? parameters_.high_solo : true) &&
                             !parameters_.high_mute;
    target_low_gain_ = low_active ? linear_gain(parameters_.low_level_db) : 0.0F;
    target_mid_gain_ = mid_active ? linear_gain(parameters_.mid_level_db) : 0.0F;
    target_high_gain_ = high_active ? linear_gain(parameters_.high_level_db) : 0.0F;

    target_mid_drive_ = parameters_.mid_drive;
    target_high_drive_ = parameters_.high_drive;
    target_mid_normalization_ = target_mid_drive_ <= 1.0e-5F
                                    ? 1.0F
                                    : 1.0F / fast_tanh(target_mid_drive_);
    target_high_normalization_ = target_high_drive_ <= 1.0e-5F
                                     ? 1.0F
                                     : 1.0F / fast_tanh(target_high_drive_);
    const float target_oversampling_mix =
        parameters_.oversampling_4x ? 1.0F : 0.0F;
    oversampling_mix_step_ =
        (target_oversampling_mix - oversampling_mix_) /
        static_cast<float>(ramp_total_);
    target_custom_cabinet_ir_mix_ =
        custom_cabinet_ir_tap_count_ > 0U &&
                parameters_.custom_cabinet_ir_enabled
            ? 1.0F
            : 0.0F;
    custom_cabinet_ir_mix_step_ =
        (target_custom_cabinet_ir_mix_ - custom_cabinet_ir_mix_) /
        static_cast<float>(ramp_total_);

    const auto set_character_steps = [this](
        const ThreeBandDriveCharacter target,
        std::array<float, kCharacterCount>& mix,
        std::array<float, kCharacterCount>& step,
        bool& ramping) noexcept {
        const std::size_t target_index = character_index(target);
        ramping = false;
        for (std::size_t index = 0U; index < kCharacterCount; ++index) {
            const float target_weight = index == target_index ? 1.0F : 0.0F;
            step[index] = (target_weight - mix[index]) /
                          static_cast<float>(ramp_total_);
            ramping = ramping || std::abs(target_weight - mix[index]) > 1.0e-6F;
        }
    };
    set_character_steps(parameters_.mid_character, mid_character_mix_,
                        mid_character_step_, mid_character_ramping_);
    set_character_steps(parameters_.high_character, high_character_mix_,
                        high_character_step_, high_character_ramping_);

    const float divisor = static_cast<float>(ramp_total_);
    low_alpha_step_ = (target_low_alpha_ - low_alpha_) / divisor;
    upper_alpha_step_ = (target_upper_alpha_ - upper_alpha_) / divisor;
    low_gain_step_ = (target_low_gain_ - low_gain_) / divisor;
    mid_gain_step_ = (target_mid_gain_ - mid_gain_) / divisor;
    high_gain_step_ = (target_high_gain_ - high_gain_) / divisor;
    mid_drive_step_ = (target_mid_drive_ - mid_drive_) / divisor;
    high_drive_step_ = (target_high_drive_ - high_drive_) / divisor;
    mid_normalization_step_ =
        (target_mid_normalization_ - mid_normalization_) / divisor;
    high_normalization_step_ =
        (target_high_normalization_ - high_normalization_) / divisor;
}

void ThreeBandDrive::set_parameters(
    ThreeBandDriveParameters parameters) noexcept {
    const bool enabling_oversampling =
        parameters.oversampling_4x && !parameters_.oversampling_4x &&
        oversampling_mix_ <= 0.0F;
    parameters_ = sanitize(parameters);
    if (enabling_oversampling) {
        for (ChannelState& channel : state_) {
            channel.mid_oversampling = {};
            channel.high_oversampling = {};
            channel.low_delay = {};
            channel.low_delay_head = 0U;
        }
    }
    set_targets_from_parameters();
    ramp_remaining_ = ramp_total_;
    static_bypass_ = false;
}

void ThreeBandDrive::advance_parameter_ramp() noexcept {
    if (ramp_remaining_ == 0U) return;

    low_alpha_ += low_alpha_step_;
    upper_alpha_ += upper_alpha_step_;
    low_gain_ += low_gain_step_;
    mid_gain_ += mid_gain_step_;
    high_gain_ += high_gain_step_;
    mid_drive_ += mid_drive_step_;
    high_drive_ += high_drive_step_;
    mid_normalization_ += mid_normalization_step_;
    high_normalization_ += high_normalization_step_;
    oversampling_mix_ += oversampling_mix_step_;
    custom_cabinet_ir_mix_ += custom_cabinet_ir_mix_step_;
    if (mid_character_ramping_) {
        for (std::size_t index = 0U; index < kCharacterCount; ++index) {
            mid_character_mix_[index] += mid_character_step_[index];
        }
    }
    if (high_character_ramping_) {
        for (std::size_t index = 0U; index < kCharacterCount; ++index) {
            high_character_mix_[index] += high_character_step_[index];
        }
    }
    --ramp_remaining_;

    if (ramp_remaining_ == 0U) {
        low_alpha_ = target_low_alpha_;
        upper_alpha_ = target_upper_alpha_;
        low_gain_ = target_low_gain_;
        mid_gain_ = target_mid_gain_;
        high_gain_ = target_high_gain_;
        mid_drive_ = target_mid_drive_;
        high_drive_ = target_high_drive_;
        mid_normalization_ = target_mid_normalization_;
        high_normalization_ = target_high_normalization_;
        oversampling_mix_ = parameters_.oversampling_4x ? 1.0F : 0.0F;
        custom_cabinet_ir_mix_ = target_custom_cabinet_ir_mix_;
        const std::size_t mid_index = character_index(parameters_.mid_character);
        const std::size_t high_index = character_index(parameters_.high_character);
        mid_character_mix_.fill(0.0F);
        high_character_mix_.fill(0.0F);
        mid_character_mix_[mid_index] = 1.0F;
        high_character_mix_[high_index] = 1.0F;
        mid_character_ramping_ = false;
        high_character_ramping_ = false;
        if (parameters_are_neutral()) {
            state_ = {};
            static_bypass_ = true;
        }
    }
}

void ThreeBandDrive::reset_channel(std::uint16_t channel) noexcept {
    if (channel < state_.size()) state_[channel] = {};
    if (channel < custom_cabinet_ir_state_.size()) {
        custom_cabinet_ir_state_[channel] = {};
    }
}

float ThreeBandDrive::process_custom_cabinet_ir(
    const float input, const std::uint16_t channel,
    const bool calculate_output) noexcept {
    if (channel >= custom_cabinet_ir_state_.size() ||
        custom_cabinet_ir_tap_count_ == 0U) {
        return 0.0F;
    }
    CustomCabinetIrChannelState& state = custom_cabinet_ir_state_[channel];
    state.history[state.head] = input;

    float output = 0.0F;
    if (calculate_output) {
        std::size_t history_index = state.head;
        for (std::size_t tap = 0U; tap < custom_cabinet_ir_tap_count_; ++tap) {
            output += custom_cabinet_ir_coefficients_[tap] *
                      state.history[history_index];
            history_index = history_index == 0U
                ? kMaximumCustomCabinetIrTaps - 1U
                : history_index - 1U;
        }
    }
    state.head = (state.head + 1U) % kMaximumCustomCabinetIrTaps;
    return output;
}

void ThreeBandDrive::warm_custom_cabinet_ir_history(
    const float sample, const std::uint16_t channel) noexcept {
    if (channel >= state_.size() || custom_cabinet_ir_tap_count_ == 0U) return;
    if (!std::isfinite(sample)) {
        reset_channel(channel);
        return;
    }

    const float input = std::clamp(sample, -kMaximumInputMagnitude,
                                   kMaximumInputMagnitude);
    ChannelState& state = state_[channel];
    state.low_first += low_alpha_ * (input - state.low_first);
    state.low_second += low_alpha_ * (state.low_first - state.low_second);
    const float upper_input = input - state.low_second;
    state.upper_first += upper_alpha_ * (upper_input - state.upper_first);
    state.upper_second += upper_alpha_ * (state.upper_first - state.upper_second);
    const float mid = state.upper_second;
    const float high = upper_input - mid;
    const float shaped_mid_high = shape_mid(mid) * mid_gain_ +
                                  shape_high(high) * high_gain_;
    (void)process_custom_cabinet_ir(shaped_mid_high, channel, false);
}

void ThreeBandDrive::process(std::span<float> interleaved,
                             std::uint16_t channels) noexcept {
    if (channels == 0U || channels != channels_) return;
    const std::size_t frames = interleaved.size() / channels_;
    const std::size_t valid_samples = frames * channels_;
    block_mix_start_ = oversampling_mix_;
    block_mix_step_ = oversampling_mix_step_;
    block_mix_ramp_frames_ = ramp_remaining_;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        const ChannelState& state = state_[channel];
        for (std::size_t frame = 0U;
             frame < kOversamplingLatencyFrames; ++frame) {
            const std::size_t history_index =
                (state.dry_mix_delay_head + frame) %
                kOversamplingLatencyFrames;
            dry_mix_history_[channel][frame] =
                state.dry_mix_delay[history_index];
        }
    }
    store_dry_mix_history(
        std::span<const float>(interleaved.data(), valid_samples), channels_);
    if (static_bypass_) {
        if (custom_cabinet_ir_tap_count_ == 0U) {
            for (std::size_t index = 0U; index < valid_samples; ++index) {
                if (!std::isfinite(interleaved[index])) interleaved[index] = 0.0F;
            }
            return;
        }
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                const std::size_t index = frame * channels_ + channel;
                if (!std::isfinite(interleaved[index])) {
                    interleaved[index] = 0.0F;
                    reset_channel(channel);
                } else if (custom_cabinet_ir_tap_count_ > 0U) {
                    warm_custom_cabinet_ir_history(interleaved[index], channel);
                }
            }
        }
        return;
    }

    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_parameter_ramp();
        if (static_bypass_) {
            const std::size_t first = frame * channels_;
            for (std::size_t index = first; index < valid_samples; ++index) {
                if (!std::isfinite(interleaved[index])) interleaved[index] = 0.0F;
            }
            return;
        }
        if (parameters_are_neutral()) {
            const std::size_t first = frame * channels_;
            for (std::size_t index = first; index < first + channels_; ++index) {
                if (!std::isfinite(interleaved[index])) interleaved[index] = 0.0F;
            }
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                const auto dry_delay = state_[channel].dry_mix_delay;
                const std::size_t dry_delay_head =
                    state_[channel].dry_mix_delay_head;
                state_[channel] = {};
                state_[channel].dry_mix_delay = dry_delay;
                state_[channel].dry_mix_delay_head = dry_delay_head;
            }
            continue;
        }
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float sample = interleaved[index];
            if (!std::isfinite(sample)) {
                const auto dry_delay = state_[channel].dry_mix_delay;
                const std::size_t dry_delay_head =
                    state_[channel].dry_mix_delay_head;
                reset_channel(channel);
                state_[channel].dry_mix_delay = dry_delay;
                state_[channel].dry_mix_delay_head = dry_delay_head;
                interleaved[index] = 0.0F;
                continue;
            }

            const float input = std::clamp(sample, -kMaximumInputMagnitude,
                                           kMaximumInputMagnitude);
            ChannelState& state = state_[channel];

            state.low_first += low_alpha_ * (input - state.low_first);
            state.low_second += low_alpha_ * (state.low_first - state.low_second);
            const float low = state.low_second;
            const float upper_input = input - low;

            state.upper_first += upper_alpha_ *
                                 (upper_input - state.upper_first);
            state.upper_second += upper_alpha_ *
                                  (state.upper_first - state.upper_second);
            const float mid = state.upper_second;
            const float high = upper_input - mid;

            const float shaped_mid = shape_mid(mid);
            const float shaped_high = shape_high(high);
            const float base_output = low * low_gain_ +
                                      shaped_mid * mid_gain_ +
                                      shaped_high * high_gain_;
            float output = base_output;
            float mid_high_for_cabinet = 0.0F;
            if (custom_cabinet_ir_tap_count_ > 0U) {
                mid_high_for_cabinet =
                    shaped_mid * mid_gain_ + shaped_high * high_gain_;
            }
            if (parameters_.oversampling_4x || oversampling_mix_ > 0.0F) {
                const std::size_t delay_head = state.low_delay_head;
                const float delayed_low = state.low_delay[delay_head];
                state.low_delay[delay_head] = low;
                state.low_delay_head =
                    (delay_head + 1U) % kOversamplingLatencyFrames;
                const float oversampled_mid =
                    oversample_mid(mid, state.mid_oversampling);
                const float oversampled_high =
                    oversample_high(high, state.high_oversampling);
                const float oversampled_output = delayed_low * low_gain_ +
                    oversampled_mid * mid_gain_ +
                    oversampled_high * high_gain_;
                output = base_output * (1.0F - oversampling_mix_) +
                         oversampled_output * oversampling_mix_;
                if (custom_cabinet_ir_tap_count_ > 0U) {
                    mid_high_for_cabinet = mid_high_for_cabinet *
                                               (1.0F - oversampling_mix_) +
                        (oversampled_mid * mid_gain_ +
                         oversampled_high * high_gain_) * oversampling_mix_;
                }
            }
            if (custom_cabinet_ir_tap_count_ > 0U) {
                const bool calculate_ir = custom_cabinet_ir_mix_ > 0.0F;
                const float cabinet_output = process_custom_cabinet_ir(
                    mid_high_for_cabinet, channel, calculate_ir);
                if (calculate_ir) {
                    output += (cabinet_output - mid_high_for_cabinet) *
                              custom_cabinet_ir_mix_;
                }
            }
            if (!std::isfinite(output)) {
                reset_channel(channel);
                interleaved[index] = 0.0F;
            } else {
                interleaved[index] = std::clamp(
                    output, -kMaximumOutputMagnitude, kMaximumOutputMagnitude);
            }
        }
    }
}

bool ThreeBandDrive::align_block_mix_dry(
    std::span<float> dry, const std::uint16_t channels,
    const std::uint32_t wet_percent) noexcept {
    if ((channels != 1U && channels != 2U) || channels != channels_ ||
        dry.size() % channels != 0U || wet_percent >= 100U) {
        return false;
    }
    const std::size_t frames = dry.size() / channels;
    std::array<std::array<float, kOversamplingLatencyFrames>,
               kMaximumChannels> recent_input{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t ramped_frames = block_mix_ramp_frames_ == 0U
            ? 0U : std::min(frame + 1U, block_mix_ramp_frames_);
        const float quality_mix = std::clamp(
            block_mix_start_ + block_mix_step_ *
                static_cast<float>(ramped_frames),
            0.0F, 1.0F);
        const std::size_t ring_index = frame % kOversamplingLatencyFrames;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float input = std::isfinite(dry[index]) ? dry[index] : 0.0F;
            const float delayed = frame < kOversamplingLatencyFrames
                ? dry_mix_history_[channel][frame]
                : recent_input[channel][ring_index];
            recent_input[channel][ring_index] = input;
            dry[index] = input * (1.0F - quality_mix) +
                         delayed * quality_mix;
        }
    }
    return true;
}

void ThreeBandDrive::store_dry_mix_history(
    const std::span<const float> interleaved,
    const std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || channels != channels_) return;
    const std::size_t frames = interleaved.size() / channels_;
    const std::size_t stored_frames =
        std::min(frames, kOversamplingLatencyFrames);
    const std::size_t first_frame = frames - stored_frames;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        ChannelState& state = state_[channel];
        const std::size_t original_head = state.dry_mix_delay_head;
        for (std::size_t offset = 0U; offset < stored_frames; ++offset) {
            const std::size_t frame = first_frame + offset;
            const float sample = interleaved[frame * channels_ + channel];
            const std::size_t slot =
                (original_head + frame) % kOversamplingLatencyFrames;
            state.dry_mix_delay[slot] =
                std::isfinite(sample) ? sample : 0.0F;
        }
        state.dry_mix_delay_head =
            (original_head + frames) % kOversamplingLatencyFrames;
    }
}

void ThreeBandDrive::process_bypassed(std::span<float> interleaved,
                                      const std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || channels != channels_) return;
    const std::size_t valid_samples =
        (interleaved.size() / channels_) * channels_;
    store_dry_mix_history(
        std::span<const float>(interleaved.data(), valid_samples), channels_);
    if (custom_cabinet_ir_tap_count_ == 0U) return;
    const std::size_t frames = valid_samples / channels_;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            warm_custom_cabinet_ir_history(
                interleaved[frame * channels_ + channel], channel);
        }
    }
}

void ThreeBandDrive::reset() noexcept {
    state_ = {};
    custom_cabinet_ir_state_ = {};
    dry_mix_history_ = {};
    block_mix_start_ = oversampling_mix_;
    block_mix_step_ = 0.0F;
    block_mix_ramp_frames_ = 0U;
    low_alpha_ = target_low_alpha_;
    upper_alpha_ = target_upper_alpha_;
    low_gain_ = target_low_gain_;
    mid_gain_ = target_mid_gain_;
    high_gain_ = target_high_gain_;
    mid_drive_ = target_mid_drive_;
    high_drive_ = target_high_drive_;
    mid_normalization_ = target_mid_normalization_;
    high_normalization_ = target_high_normalization_;
    oversampling_mix_ = parameters_.oversampling_4x ? 1.0F : 0.0F;
    oversampling_mix_step_ = 0.0F;
    custom_cabinet_ir_mix_ = target_custom_cabinet_ir_mix_;
    custom_cabinet_ir_mix_step_ = 0.0F;
    const std::size_t mid_index = character_index(parameters_.mid_character);
    const std::size_t high_index = character_index(parameters_.high_character);
    mid_character_mix_.fill(0.0F);
    high_character_mix_.fill(0.0F);
    mid_character_mix_[mid_index] = 1.0F;
    high_character_mix_[high_index] = 1.0F;
    mid_character_ramping_ = false;
    high_character_ramping_ = false;
    ramp_remaining_ = 0U;
    static_bypass_ = parameters_are_neutral();
}

} // namespace tabletfx
