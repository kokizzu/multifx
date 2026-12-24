#include "tabletfx/effects/three_band_drive.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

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

    std::size_t group_delay_frames = 0U;
    if (!estimate_custom_cabinet_ir_group_delay(
            coefficients, sample_rate_, group_delay_frames)) {
        return false;
    }

    const std::size_t aligned_history_frames =
        group_delay_frames + kOversamplingLatencyFrames;
    std::vector<float> low_delay;
    std::vector<float> dry_history;
    std::vector<float> dry_delay;
    try {
        low_delay.resize(static_cast<std::size_t>(channels_) *
                         group_delay_frames);
        dry_history.resize(static_cast<std::size_t>(channels_) *
                           aligned_history_frames);
        dry_delay.resize(static_cast<std::size_t>(channels_) *
                         aligned_history_frames);
    } catch (...) {
        return false;
    }

    custom_cabinet_ir_coefficients_.fill(0.0F);
    std::copy(coefficients.begin(), coefficients.end(),
              custom_cabinet_ir_coefficients_.begin());
    custom_cabinet_ir_tap_count_ = coefficients.size();
    custom_cabinet_ir_group_delay_frames_ = group_delay_frames;
    custom_cabinet_ir_state_ = {};
    custom_low_delay_.swap(low_delay);
    custom_dry_mix_history_.swap(dry_history);
    custom_dry_mix_delay_.swap(dry_delay);
    custom_low_delay_head_ = {};
    dry_mix_history_ = {};
    dry_mix_delay_ = {};
    dry_mix_delay_head_ = {};
    dry_mix_history_frames_ = 0U;
    static_bypass_ = parameters_are_neutral();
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
    custom_cabinet_ir_group_delay_frames_ = 0U;
    custom_cabinet_ir_state_ = {};
    std::vector<float>().swap(custom_low_delay_);
    std::vector<float>().swap(custom_dry_mix_history_);
    std::vector<float>().swap(custom_dry_mix_delay_);
    custom_low_delay_head_ = {};
    dry_mix_history_ = {};
    dry_mix_delay_ = {};
    dry_mix_delay_head_ = {};
    dry_mix_history_frames_ = 0U;
    static_bypass_ = parameters_are_neutral();
    return true;
}

bool ThreeBandDrive::estimate_custom_cabinet_ir_group_delay(
    const std::span<const float> coefficients, const float sample_rate_hz,
    std::size_t& delay_frames) noexcept {
    if (coefficients.empty() || !std::isfinite(sample_rate_hz) ||
        sample_rate_hz <= 0.0F) {
        return false;
    }

    constexpr double kTwoPiDouble = 6.283185307179586476925286766559;
    const double angular_frequency = kTwoPiDouble *
        static_cast<double>(kDefaultLowMidHz) /
        static_cast<double>(sample_rate_hz);
    double response_real = 0.0;
    double response_imaginary = 0.0;
    double weighted_real = 0.0;
    double weighted_imaginary = 0.0;
    double coefficient_magnitude_sum = 0.0;
    for (std::size_t tap = 0U; tap < coefficients.size(); ++tap) {
        const double coefficient = static_cast<double>(coefficients[tap]);
        const double phase = angular_frequency * static_cast<double>(tap);
        const double real = coefficient * std::cos(phase);
        const double imaginary = -coefficient * std::sin(phase);
        response_real += real;
        response_imaginary += imaginary;
        weighted_real += static_cast<double>(tap) * real;
        weighted_imaginary += static_cast<double>(tap) * imaginary;
        coefficient_magnitude_sum += std::abs(coefficient);
    }

    const double response_magnitude_squared =
        response_real * response_real + response_imaginary * response_imaginary;
    const double minimum_response_magnitude =
        std::max(1.0e-18, coefficient_magnitude_sum * 1.0e-6);
    if (!std::isfinite(response_magnitude_squared) ||
        response_magnitude_squared <= minimum_response_magnitude *
                                          minimum_response_magnitude) {
        return false;
    }

    const double group_delay =
        (weighted_real * response_real +
         weighted_imaginary * response_imaginary) /
        response_magnitude_squared;
    if (!std::isfinite(group_delay) || group_delay < -0.5 ||
        group_delay >
            static_cast<double>(kMaximumCustomCabinetIrTaps) - 0.5) {
        return false;
    }

    const long rounded_delay = std::lround(group_delay);
    if (rounded_delay < 0L ||
        rounded_delay >= static_cast<long>(kMaximumCustomCabinetIrTaps)) {
        return false;
    }
    delay_frames = static_cast<std::size_t>(rounded_delay);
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
    for (float& gain_db : parameters.post_eq_gain_db) {
        gain_db = clamp_finite(gain_db, 0.0F,
                               kPostEqMinimumGainDb,
                               kPostEqMaximumGainDb);
    }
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

ThreeBandDrive::PostEqCoefficients ThreeBandDrive::make_post_eq_coefficients(
    const float frequency_hz, const float gain_db, const float q,
    const float sample_rate) noexcept {
    if (gain_db == 0.0F) return {};
    constexpr double kPiDouble = 3.141592653589793238462643383279502884;
    const double omega = 2.0 * kPiDouble * static_cast<double>(frequency_hz) /
                         static_cast<double>(sample_rate);
    const double cosine = std::cos(omega);
    const double alpha = std::sin(omega) / (2.0 * static_cast<double>(q));
    const double amplitude = std::pow(10.0, static_cast<double>(gain_db) / 40.0);
    const double a0 = 1.0 + alpha / amplitude;
    if (!std::isfinite(a0) ||
        std::abs(a0) < std::numeric_limits<double>::min()) {
        return {};
    }
    const double inverse_a0 = 1.0 / a0;
    const PostEqCoefficients coefficients{
        static_cast<float>((1.0 + alpha * amplitude) * inverse_a0),
        static_cast<float>((-2.0 * cosine) * inverse_a0),
        static_cast<float>((1.0 - alpha * amplitude) * inverse_a0),
        static_cast<float>((-2.0 * cosine) * inverse_a0),
        static_cast<float>((1.0 - alpha / amplitude) * inverse_a0),
    };
    if (!std::isfinite(coefficients.b0) ||
        !std::isfinite(coefficients.b1) ||
        !std::isfinite(coefficients.b2) ||
        !std::isfinite(coefficients.a1) ||
        !std::isfinite(coefficients.a2)) {
        return {};
    }
    return coefficients;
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
           custom_cabinet_ir_tap_count_ == 0U &&
           low_gain_ == 1.0F &&
           mid_gain_ == 1.0F && high_gain_ == 1.0F &&
           mid_drive_ == 0.0F && high_drive_ == 0.0F &&
           std::all_of(post_eq_gain_db_.begin(), post_eq_gain_db_.end(),
                       [](const float gain_db) { return gain_db == 0.0F; });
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
    post_eq_ramping_ = false;
    for (std::size_t band = 0U; band < post_eq_gain_db_.size(); ++band) {
        const float frequency_hz = std::min(
            ThreeBandDriveParameters::kPostEqCenterFrequenciesHz[band],
            sample_rate_ * 0.45F);
        target_post_eq_coefficients_[band] = make_post_eq_coefficients(
            frequency_hz, parameters_.post_eq_gain_db[band],
            kPostEqQuality, sample_rate_);
        const float inverse_ramp = 1.0F / static_cast<float>(ramp_total_);
        post_eq_gain_step_[band] =
            (parameters_.post_eq_gain_db[band] - post_eq_gain_db_[band]) *
            inverse_ramp;
        PostEqCoefficientStep& step = post_eq_coefficient_steps_[band];
        const PostEqCoefficients& current = post_eq_coefficients_[band];
        const PostEqCoefficients& target = target_post_eq_coefficients_[band];
        step.b0 = (target.b0 - current.b0) * inverse_ramp;
        step.b1 = (target.b1 - current.b1) * inverse_ramp;
        step.b2 = (target.b2 - current.b2) * inverse_ramp;
        step.a1 = (target.a1 - current.a1) * inverse_ramp;
        step.a2 = (target.a2 - current.a2) * inverse_ramp;
        post_eq_ramping_ = post_eq_ramping_ ||
            parameters_.post_eq_gain_db[band] != post_eq_gain_db_[band];
        post_eq_band_active_[band] =
            parameters_.post_eq_gain_db[band] != 0.0F ||
            post_eq_gain_db_[band] != 0.0F;
    }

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
    if (post_eq_ramping_) {
        for (std::size_t band = 0U; band < post_eq_gain_db_.size(); ++band) {
            post_eq_gain_db_[band] += post_eq_gain_step_[band];
            PostEqCoefficients& current = post_eq_coefficients_[band];
            const PostEqCoefficientStep& step =
                post_eq_coefficient_steps_[band];
            current.b0 += step.b0;
            current.b1 += step.b1;
            current.b2 += step.b2;
            current.a1 += step.a1;
            current.a2 += step.a2;
        }
    }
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
        post_eq_ramping_ = false;
        for (std::size_t band = 0U; band < post_eq_gain_db_.size(); ++band) {
            post_eq_gain_db_[band] = parameters_.post_eq_gain_db[band];
            post_eq_coefficients_[band] = target_post_eq_coefficients_[band];
            post_eq_band_active_[band] = post_eq_gain_db_[band] != 0.0F;
        }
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
            post_eq_state_ = {};
            static_bypass_ = true;
        }
    }
}

void ThreeBandDrive::reset_channel(std::uint16_t channel) noexcept {
    if (channel < state_.size()) state_[channel] = {};
    if (channel < custom_cabinet_ir_state_.size()) {
        custom_cabinet_ir_state_[channel] = {};
    }
    if (channel < custom_low_delay_head_.size()) {
        const std::size_t delay = custom_cabinet_ir_group_delay_frames_;
        if (delay > 0U && custom_low_delay_.size() >=
                              (static_cast<std::size_t>(channel) + 1U) * delay) {
            const std::size_t first = static_cast<std::size_t>(channel) * delay;
            std::fill_n(custom_low_delay_.begin() +
                            static_cast<std::ptrdiff_t>(first),
                        delay, 0.0F);
        }
        custom_low_delay_head_[channel] = 0U;
    }
    if (channel < post_eq_state_.size()) post_eq_state_[channel] = {};
}

float ThreeBandDrive::process_custom_cabinet_ir(
    const float input, const std::uint16_t channel,
    const bool calculate_output, float* delayed_input) noexcept {
    if (channel >= custom_cabinet_ir_state_.size() ||
        custom_cabinet_ir_tap_count_ == 0U) {
        return 0.0F;
    }
    CustomCabinetIrChannelState& state = custom_cabinet_ir_state_[channel];
    state.history[state.head] = input;

    if (delayed_input != nullptr) {
        const std::size_t delay = custom_cabinet_ir_group_delay_frames_;
        const std::size_t delayed_index =
            (state.head + kMaximumCustomCabinetIrTaps - delay) %
            kMaximumCustomCabinetIrTaps;
        *delayed_input = state.history[delayed_index];
    }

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

float ThreeBandDrive::delay_custom_low_band(
    const float input, const std::uint16_t channel) noexcept {
    const std::size_t delay = custom_cabinet_ir_group_delay_frames_;
    if (channel >= channels_ || delay == 0U ||
        custom_low_delay_.size() <
            static_cast<std::size_t>(channels_) * delay) {
        return input;
    }

    std::size_t& head = custom_low_delay_head_[channel];
    const std::size_t base = static_cast<std::size_t>(channel) * delay;
    const std::size_t delayed_index = head;
    const float delayed = custom_low_delay_[base + delayed_index];
    custom_low_delay_[base + head] = std::isfinite(input) ? input : 0.0F;
    head = (head + 1U) % delay;
    return delayed;
}

float ThreeBandDrive::process_post_eq(
    float input, const std::uint16_t channel) noexcept {
    if (channel >= post_eq_state_.size()) return input;
    for (std::size_t band = 0U; band < post_eq_band_active_.size(); ++band) {
        if (!post_eq_band_active_[band]) continue;
        PostEqState& state = post_eq_state_[channel][band];
        const PostEqCoefficients& coefficients = post_eq_coefficients_[band];
        const float output = coefficients.b0 * input + state.z1;
        state.z1 = coefficients.b1 * input - coefficients.a1 * output + state.z2;
        state.z2 = coefficients.b2 * input - coefficients.a2 * output;
        if (!std::isfinite(output) || !std::isfinite(state.z1) ||
            !std::isfinite(state.z2)) {
            state = {};
            return 0.0F;
        }
        input = output;
    }
    return input;
}

void ThreeBandDrive::warm_bypassed_state(
    const float sample, const std::uint16_t channel) noexcept {
    if (channel >= state_.size()) return;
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
    float low_for_cabinet = state.low_second * low_gain_;
    float mid_high_for_cabinet = shape_mid(mid) * mid_gain_ +
                                 shape_high(high) * high_gain_;
    float quality_mix = std::clamp(oversampling_mix_, 0.0F, 1.0F);
    if (parameters_.oversampling_4x && quality_mix <= 0.0F) {
        quality_mix = 1.0F;
    }
    if (parameters_.oversampling_4x || quality_mix > 0.0F) {
        const std::size_t delay_head = state.low_delay_head;
        const float delayed_low = state.low_delay[delay_head];
        state.low_delay[delay_head] = state.low_second;
        state.low_delay_head =
            (delay_head + 1U) % kOversamplingLatencyFrames;
        const float oversampled_mid =
            oversample_mid(mid, state.mid_oversampling);
        const float oversampled_high =
            oversample_high(high, state.high_oversampling);
        low_for_cabinet = low_for_cabinet * (1.0F - quality_mix) +
            delayed_low * low_gain_ * quality_mix;
        mid_high_for_cabinet = mid_high_for_cabinet * (1.0F - quality_mix) +
            (oversampled_mid * mid_gain_ +
             oversampled_high * high_gain_) * quality_mix;
    }
    if (custom_cabinet_ir_tap_count_ > 0U) {
        (void)process_custom_cabinet_ir(
            mid_high_for_cabinet, channel, false, nullptr);
        (void)delay_custom_low_band(low_for_cabinet, channel);
    }
}

void ThreeBandDrive::process(std::span<float> interleaved,
                             std::uint16_t channels) noexcept {
    if (channels == 0U || channels != channels_) return;
    const std::size_t frames = interleaved.size() / channels_;
    const std::size_t valid_samples = frames * channels_;
    block_mix_start_ = oversampling_mix_;
    block_mix_step_ = oversampling_mix_step_;
    block_mix_ramp_frames_ = ramp_remaining_;
    snapshot_dry_mix_history();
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
                } else if (custom_cabinet_ir_tap_count_ > 0U ||
                           parameters_.oversampling_4x ||
                           oversampling_mix_ > 0.0F) {
                    warm_bypassed_state(interleaved[index], channel);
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
                state_[channel] = {};
            }
            continue;
        }
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float sample = interleaved[index];
            if (!std::isfinite(sample)) {
                reset_channel(channel);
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
            float low_for_cabinet = low * low_gain_;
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
                    low_for_cabinet =
                        low_for_cabinet * (1.0F - oversampling_mix_) +
                        delayed_low * low_gain_ * oversampling_mix_;
                    mid_high_for_cabinet = mid_high_for_cabinet *
                                               (1.0F - oversampling_mix_) +
                        (oversampled_mid * mid_gain_ +
                         oversampled_high * high_gain_) * oversampling_mix_;
                }
            }
            if (custom_cabinet_ir_tap_count_ > 0U) {
                const bool calculate_ir = custom_cabinet_ir_mix_ > 0.0F;
                float delayed_mid_high = 0.0F;
                const float cabinet_output = process_custom_cabinet_ir(
                    mid_high_for_cabinet, channel, calculate_ir,
                    &delayed_mid_high);
                const float aligned_low = delay_custom_low_band(
                    low_for_cabinet, channel);
                output = aligned_low + delayed_mid_high +
                    (cabinet_output - delayed_mid_high) *
                        custom_cabinet_ir_mix_;
            }
            if (post_eq_band_active_[0] || post_eq_band_active_[1] ||
                post_eq_band_active_[2] || post_eq_band_active_[3] ||
                post_eq_band_active_[4] || post_eq_band_active_[5] ||
                post_eq_band_active_[6]) {
                output = process_post_eq(output, channel);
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
    std::array<std::array<float, kDryMixHistoryFrames>,
               kMaximumChannels> recent_input{};
    const std::size_t custom_delay =
        custom_cabinet_ir_tap_count_ > 0U
            ? custom_cabinet_ir_group_delay_frames_
            : 0U;
    const auto delayed_sample = [this, &recent_input](
        const std::uint16_t channel, const std::size_t frame,
        const float current, const std::size_t delay) noexcept {
        if (delay == 0U) return current;
        if (frame >= delay) {
            return recent_input[channel][(frame - delay) %
                                          kDryMixHistoryFrames];
        }
        if (delay > dry_mix_history_frames_) return 0.0F;
        const std::size_t history_index = dry_mix_history_frames_ - delay + frame;
        if (custom_cabinet_ir_tap_count_ > 0U) {
            const std::size_t base =
                static_cast<std::size_t>(channel) * dry_mix_history_frames_;
            if (custom_dry_mix_history_.size() <
                base + dry_mix_history_frames_) {
                return 0.0F;
            }
            return custom_dry_mix_history_[base + history_index];
        }
        return dry_mix_history_[channel][history_index];
    };
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t ramped_frames = block_mix_ramp_frames_ == 0U
            ? 0U : std::min(frame + 1U, block_mix_ramp_frames_);
        const float quality_mix = std::clamp(
            block_mix_start_ + block_mix_step_ *
                static_cast<float>(ramped_frames),
            0.0F, 1.0F);
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float input = std::isfinite(dry[index]) ? dry[index] : 0.0F;
            recent_input[channel][frame % kDryMixHistoryFrames] = input;
            const float base_delayed = delayed_sample(
                channel, frame, input, custom_delay);
            const float oversampled_delayed = delayed_sample(
                channel, frame, input,
                custom_delay + kOversamplingLatencyFrames);
            dry[index] = base_delayed * (1.0F - quality_mix) +
                         oversampled_delayed * quality_mix;
        }
    }
    return true;
}

void ThreeBandDrive::snapshot_dry_mix_history() noexcept {
    const std::size_t required_history_frames =
        custom_cabinet_ir_group_delay_frames_ + kOversamplingLatencyFrames;
    dry_mix_history_frames_ = custom_cabinet_ir_tap_count_ > 0U
        ? required_history_frames
        : kOversamplingLatencyFrames;
    if (custom_cabinet_ir_tap_count_ > 0U &&
        (custom_dry_mix_history_.size() <
             static_cast<std::size_t>(channels_) * required_history_frames ||
         custom_dry_mix_delay_.size() <
             static_cast<std::size_t>(channels_) * required_history_frames)) {
        dry_mix_history_frames_ = 0U;
        return;
    }
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        const std::size_t head = dry_mix_delay_head_[channel];
        const std::size_t capacity = custom_cabinet_ir_tap_count_ > 0U
            ? dry_mix_history_frames_
            : kOversamplingLatencyFrames;
        const std::size_t first =
            (head + capacity - dry_mix_history_frames_) % capacity;
        for (std::size_t frame = 0U;
             frame < dry_mix_history_frames_; ++frame) {
            const std::size_t source = (first + frame) % capacity;
            if (custom_cabinet_ir_tap_count_ > 0U) {
                const std::size_t base =
                    static_cast<std::size_t>(channel) * capacity;
                custom_dry_mix_history_[base + frame] =
                    custom_dry_mix_delay_[base + source];
            } else {
                dry_mix_history_[channel][frame] =
                    dry_mix_delay_[channel][source];
            }
        }
    }
}

void ThreeBandDrive::store_dry_mix_history(
    const std::span<const float> interleaved,
    const std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || channels != channels_) return;
    const std::size_t frames = interleaved.size() / channels_;
    const std::size_t history_limit = custom_cabinet_ir_tap_count_ > 0U
        ? custom_cabinet_ir_group_delay_frames_ + kOversamplingLatencyFrames
        : kOversamplingLatencyFrames;
    if (custom_cabinet_ir_tap_count_ > 0U &&
        custom_dry_mix_delay_.size() <
            static_cast<std::size_t>(channels_) * history_limit) {
        return;
    }
    const std::size_t stored_frames =
        std::min(frames, history_limit);
    const std::size_t first_frame = frames - stored_frames;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        const std::size_t original_head = dry_mix_delay_head_[channel];
        const std::size_t capacity = history_limit;
        for (std::size_t offset = 0U; offset < stored_frames; ++offset) {
            const std::size_t frame = first_frame + offset;
            const float sample = interleaved[frame * channels_ + channel];
            const std::size_t slot =
                (original_head + frame) % capacity;
            if (custom_cabinet_ir_tap_count_ > 0U) {
                const std::size_t base =
                    static_cast<std::size_t>(channel) * capacity;
                custom_dry_mix_delay_[base + slot] =
                    std::isfinite(sample) ? sample : 0.0F;
            } else {
                dry_mix_delay_[channel][slot] =
                    std::isfinite(sample) ? sample : 0.0F;
            }
        }
        dry_mix_delay_head_[channel] =
            (original_head + frames) % capacity;
    }
}

void ThreeBandDrive::process_bypassed(std::span<float> interleaved,
                                      const std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || channels != channels_) return;
    const std::size_t valid_samples =
        (interleaved.size() / channels_) * channels_;
    snapshot_dry_mix_history();
    store_dry_mix_history(
        std::span<const float>(interleaved.data(), valid_samples), channels_);
    const bool post_eq_active = std::any_of(
        post_eq_band_active_.begin(), post_eq_band_active_.end(),
        [](const bool active) { return active; });
    const std::size_t frames = valid_samples / channels_;
    std::array<std::array<float, kDryMixHistoryFrames>,
               kMaximumChannels> recent_input{};
    const std::size_t custom_delay =
        custom_cabinet_ir_tap_count_ > 0U
            ? custom_cabinet_ir_group_delay_frames_
            : 0U;
    float quality_mix = std::clamp(oversampling_mix_, 0.0F, 1.0F);
    if (parameters_.oversampling_4x && quality_mix <= 0.0F) {
        quality_mix = 1.0F;
    }
    if (custom_cabinet_ir_tap_count_ == 0U && !post_eq_active &&
        quality_mix <= 0.0F) {
        return;
    }
    const auto delayed_sample = [this, &recent_input](
        const std::uint16_t channel, const std::size_t frame,
        const float current, const std::size_t delay) noexcept {
        if (delay == 0U) return current;
        if (frame >= delay) {
            return recent_input[channel][(frame - delay) %
                                          kDryMixHistoryFrames];
        }
        if (delay > dry_mix_history_frames_) return 0.0F;
        const std::size_t history_index = dry_mix_history_frames_ - delay + frame;
        if (custom_cabinet_ir_tap_count_ > 0U) {
            const std::size_t base =
                static_cast<std::size_t>(channel) * dry_mix_history_frames_;
            if (custom_dry_mix_history_.size() <
                base + dry_mix_history_frames_) {
                return 0.0F;
            }
            return custom_dry_mix_history_[base + history_index];
        }
        return dry_mix_history_[channel][history_index];
    };
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_parameter_ramp();
        quality_mix = std::clamp(oversampling_mix_, 0.0F, 1.0F);
        if (parameters_.oversampling_4x && quality_mix <= 0.0F) {
            quality_mix = 1.0F;
        }
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            const float sample = interleaved[index];
            const float finite_sample = std::isfinite(sample) ? sample : 0.0F;
            recent_input[channel][frame % kDryMixHistoryFrames] = finite_sample;
            if (custom_cabinet_ir_tap_count_ > 0U || quality_mix > 0.0F) {
                warm_bypassed_state(finite_sample, channel);
            }
            if (post_eq_active) (void)process_post_eq(finite_sample, channel);
            const float base_delayed = delayed_sample(
                channel, frame, finite_sample, custom_delay);
            const float oversampled_delayed = delayed_sample(
                channel, frame, finite_sample,
                custom_delay + kOversamplingLatencyFrames);
            interleaved[index] = base_delayed * (1.0F - quality_mix) +
                                 oversampled_delayed * quality_mix;
        }
    }
}

void ThreeBandDrive::reset() noexcept {
    state_ = {};
    custom_cabinet_ir_state_ = {};
    std::fill(custom_low_delay_.begin(), custom_low_delay_.end(), 0.0F);
    std::fill(custom_dry_mix_history_.begin(),
              custom_dry_mix_history_.end(), 0.0F);
    std::fill(custom_dry_mix_delay_.begin(),
              custom_dry_mix_delay_.end(), 0.0F);
    custom_low_delay_head_ = {};
    post_eq_state_ = {};
    dry_mix_history_ = {};
    dry_mix_delay_ = {};
    dry_mix_delay_head_ = {};
    dry_mix_history_frames_ = 0U;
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
    post_eq_ramping_ = false;
    for (std::size_t band = 0U; band < post_eq_gain_db_.size(); ++band) {
        post_eq_gain_db_[band] = parameters_.post_eq_gain_db[band];
        post_eq_coefficients_[band] = target_post_eq_coefficients_[band];
        post_eq_band_active_[band] = post_eq_gain_db_[band] != 0.0F;
    }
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
