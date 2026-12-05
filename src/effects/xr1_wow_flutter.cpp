#include "tabletfx/effects/xr1_wow_flutter.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr std::size_t parameter_index(std::string_view key) noexcept {
    for (std::size_t index = 0U;
         index < kXr1WowFlutterParameterDescriptors.size(); ++index) {
        if (kXr1WowFlutterParameterDescriptors[index].key == key) return index;
    }
    return kXr1WowFlutterParameterDescriptors.size();
}

constexpr std::size_t kWowRateIndex = parameter_index("wow_rate_hz");
constexpr std::size_t kWowDepthIndex = parameter_index("wow_depth_ms");
constexpr std::size_t kFlutterRateIndex = parameter_index("flutter_rate_hz");
constexpr std::size_t kFlutterDepthIndex = parameter_index("flutter_depth_ms");
constexpr std::size_t kMixIndex = parameter_index("mix");
constexpr std::size_t kSmoothingIndex = parameter_index("smoothing_ms");

static_assert(kWowRateIndex < kXr1WowFlutterParameterDescriptors.size());
static_assert(kWowDepthIndex < kXr1WowFlutterParameterDescriptors.size());
static_assert(kFlutterRateIndex < kXr1WowFlutterParameterDescriptors.size());
static_assert(kFlutterDepthIndex < kXr1WowFlutterParameterDescriptors.size());
static_assert(kMixIndex < kXr1WowFlutterParameterDescriptors.size());
static_assert(kSmoothingIndex < kXr1WowFlutterParameterDescriptors.size());

}  // namespace

Xr1WowFlutter::Xr1WowFlutter(float sample_rate, std::uint16_t channels,
                             Xr1WowFlutterParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0U || channels_ > 2U) {
        throw std::invalid_argument(
            "XR1 Wow Flutter requires 8–384 kHz and mono or stereo channels");
    }

    const double frames = std::ceil(static_cast<double>(sample_rate_) *
                                    static_cast<double>(kStorageDelayMs) / 1000.0);
    if (!std::isfinite(frames) || frames < 1.0 ||
        frames > static_cast<double>(std::numeric_limits<std::size_t>::max() - 2U)) {
        throw std::length_error("XR1 Wow Flutter delay buffer is too large");
    }
    capacity_frames_ = static_cast<std::size_t>(frames) + 2U;
    storage_.assign(capacity_frames_ * channels_, 0.0F);

    set_parameters(parameters);
    retarget(true);
}

float Xr1WowFlutter::bounded(
    float value, const EffectParameterDescriptor& descriptor) noexcept {
    return std::isfinite(value)
        ? std::clamp(value, descriptor.minimum, descriptor.maximum)
        : descriptor.default_value;
}

void Xr1WowFlutter::set_parameters(Xr1WowFlutterParameters parameters) noexcept {
    const auto& descriptors = kXr1WowFlutterParameterDescriptors;
    parameters.wow_rate_hz = bounded(parameters.wow_rate_hz,
                                     descriptors[kWowRateIndex]);
    parameters.wow_depth_ms = bounded(parameters.wow_depth_ms,
                                      descriptors[kWowDepthIndex]);
    parameters.flutter_rate_hz = bounded(parameters.flutter_rate_hz,
                                         descriptors[kFlutterRateIndex]);
    parameters.flutter_depth_ms = bounded(parameters.flutter_depth_ms,
                                          descriptors[kFlutterDepthIndex]);
    parameters.mix = bounded(parameters.mix, descriptors[kMixIndex]);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms,
                                      descriptors[kSmoothingIndex]);
    parameters_ = parameters;

    prepare_rates();
    retarget(false);
}

void Xr1WowFlutter::prepare_rates() noexcept {
    const float wow_step = kTwoPi * parameters_.wow_rate_hz / sample_rate_;
    const float flutter_step = kTwoPi * parameters_.flutter_rate_hz / sample_rate_;
    target_wow_sine_increment_ = std::sin(wow_step);
    target_wow_cosine_increment_ = std::cos(wow_step);
    target_flutter_sine_increment_ = std::sin(flutter_step);
    target_flutter_cosine_increment_ = std::cos(flutter_step);
}

void Xr1WowFlutter::retarget(bool immediate) noexcept {
    if (immediate) {
        current_wow_depth_ms_ = parameters_.wow_depth_ms;
        current_flutter_depth_ms_ = parameters_.flutter_depth_ms;
        current_mix_ = parameters_.mix;
        wow_sine_increment_ = target_wow_sine_increment_;
        wow_cosine_increment_ = target_wow_cosine_increment_;
        flutter_sine_increment_ = target_flutter_sine_increment_;
        flutter_cosine_increment_ = target_flutter_cosine_increment_;
        wow_depth_step_ = 0.0F;
        flutter_depth_step_ = 0.0F;
        mix_step_ = 0.0F;
        wow_sine_increment_step_ = 0.0F;
        wow_cosine_increment_step_ = 0.0F;
        flutter_sine_increment_step_ = 0.0F;
        flutter_cosine_increment_step_ = 0.0F;
        ramp_remaining_ = 0U;
        return;
    }

    const double requested_frames = static_cast<double>(sample_rate_) *
                                    static_cast<double>(parameters_.smoothing_ms) /
                                    1000.0;
    ramp_remaining_ = static_cast<std::size_t>(std::llround(requested_frames));
    if (ramp_remaining_ == 0U) {
        retarget(true);
        return;
    }

    const float denominator = static_cast<float>(ramp_remaining_);
    wow_depth_step_ = (parameters_.wow_depth_ms - current_wow_depth_ms_) /
                      denominator;
    flutter_depth_step_ = (parameters_.flutter_depth_ms - current_flutter_depth_ms_) /
                          denominator;
    mix_step_ = (parameters_.mix - current_mix_) / denominator;
    wow_sine_increment_step_ =
        (target_wow_sine_increment_ - wow_sine_increment_) / denominator;
    wow_cosine_increment_step_ =
        (target_wow_cosine_increment_ - wow_cosine_increment_) / denominator;
    flutter_sine_increment_step_ =
        (target_flutter_sine_increment_ - flutter_sine_increment_) / denominator;
    flutter_cosine_increment_step_ =
        (target_flutter_cosine_increment_ - flutter_cosine_increment_) / denominator;
}

void Xr1WowFlutter::advance_controls() noexcept {
    if (ramp_remaining_ == 0U) return;

    current_wow_depth_ms_ += wow_depth_step_;
    current_flutter_depth_ms_ += flutter_depth_step_;
    current_mix_ += mix_step_;
    wow_sine_increment_ += wow_sine_increment_step_;
    wow_cosine_increment_ += wow_cosine_increment_step_;
    flutter_sine_increment_ += flutter_sine_increment_step_;
    flutter_cosine_increment_ += flutter_cosine_increment_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) {
        current_wow_depth_ms_ = parameters_.wow_depth_ms;
        current_flutter_depth_ms_ = parameters_.flutter_depth_ms;
        current_mix_ = parameters_.mix;
        wow_sine_increment_ = target_wow_sine_increment_;
        wow_cosine_increment_ = target_wow_cosine_increment_;
        flutter_sine_increment_ = target_flutter_sine_increment_;
        flutter_cosine_increment_ = target_flutter_cosine_increment_;
        wow_depth_step_ = 0.0F;
        flutter_depth_step_ = 0.0F;
        mix_step_ = 0.0F;
        wow_sine_increment_step_ = 0.0F;
        wow_cosine_increment_step_ = 0.0F;
        flutter_sine_increment_step_ = 0.0F;
        flutter_cosine_increment_step_ = 0.0F;
    }
}

void Xr1WowFlutter::advance_modulators() noexcept {
    const float previous_wow_sine = wow_sine_phase_;
    wow_sine_phase_ = previous_wow_sine * wow_cosine_increment_ +
                      wow_cosine_phase_ * wow_sine_increment_;
    wow_cosine_phase_ = wow_cosine_phase_ * wow_cosine_increment_ -
                        previous_wow_sine * wow_sine_increment_;

    const float previous_flutter_sine = flutter_sine_phase_;
    flutter_sine_phase_ = previous_flutter_sine * flutter_cosine_increment_ +
                           flutter_cosine_phase_ * flutter_sine_increment_;
    flutter_cosine_phase_ = flutter_cosine_phase_ * flutter_cosine_increment_ -
                            previous_flutter_sine * flutter_sine_increment_;

    if (++normalization_counter_ != 4096U) return;

    const float wow_magnitude_squared = wow_sine_phase_ * wow_sine_phase_ +
                                        wow_cosine_phase_ * wow_cosine_phase_;
    if (std::isfinite(wow_magnitude_squared) && wow_magnitude_squared > 0.0F) {
        const float inverse_magnitude = 1.0F / std::sqrt(wow_magnitude_squared);
        wow_sine_phase_ *= inverse_magnitude;
        wow_cosine_phase_ *= inverse_magnitude;
    } else {
        wow_sine_phase_ = 0.0F;
        wow_cosine_phase_ = 1.0F;
    }

    const float flutter_magnitude_squared = flutter_sine_phase_ * flutter_sine_phase_ +
                                           flutter_cosine_phase_ * flutter_cosine_phase_;
    if (std::isfinite(flutter_magnitude_squared) && flutter_magnitude_squared > 0.0F) {
        const float inverse_magnitude = 1.0F / std::sqrt(flutter_magnitude_squared);
        flutter_sine_phase_ *= inverse_magnitude;
        flutter_cosine_phase_ *= inverse_magnitude;
    } else {
        flutter_sine_phase_ = 0.0F;
        flutter_cosine_phase_ = 1.0F;
    }
    normalization_counter_ = 0U;
}

void Xr1WowFlutter::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U || channels > 2U) return;

    const std::size_t frames = interleaved.size() / channels_;
    const float samples_per_ms = sample_rate_ * 0.001F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_controls();

        const float modulation_ms = std::clamp(
            current_wow_depth_ms_ * wow_sine_phase_ +
                current_flutter_depth_ms_ * flutter_sine_phase_,
            -kMaximumTotalDepthMs, kMaximumTotalDepthMs);
        const float delay_frames = std::clamp(
            (kCenterDelayMs + modulation_ms) * samples_per_ms,
            0.5F * samples_per_ms,
            static_cast<float>(capacity_frames_ - 2U));
        const std::size_t whole_delay = static_cast<std::size_t>(delay_frames);
        const float fraction = delay_frames - static_cast<float>(whole_delay);
        std::size_t read_frame = write_frame_ + capacity_frames_ - whole_delay;
        if (read_frame >= capacity_frames_) read_frame -= capacity_frames_;
        const std::size_t older_frame = read_frame == 0U
            ? capacity_frames_ - 1U
            : read_frame - 1U;
        const std::size_t write_offset = write_frame_ * channels_;
        const std::size_t input_offset = frame * channels_;

        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = input_offset + channel;
            const float source = interleaved[index];
            const float input = std::isfinite(source) ? source : 0.0F;
            const float newer = storage_[read_frame * channels_ + channel];
            const float older = storage_[older_frame * channels_ + channel];
            const float wet = newer * (1.0F - fraction) + older * fraction;
            storage_[write_offset + channel] = input;

            const float output = input * (1.0F - current_mix_) + wet * current_mix_;
            interleaved[index] = std::isfinite(output) ? output : 0.0F;
        }

        ++write_frame_;
        if (write_frame_ == capacity_frames_) write_frame_ = 0U;
        advance_modulators();
    }
}

void Xr1WowFlutter::reset_modulation_phase() noexcept {
    wow_sine_phase_ = 0.0F;
    wow_cosine_phase_ = 1.0F;
    flutter_sine_phase_ = 0.0F;
    flutter_cosine_phase_ = 1.0F;
    normalization_counter_ = 0U;
}

void Xr1WowFlutter::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    write_frame_ = 0U;
    reset_modulation_phase();
    retarget(true);
}

}  // namespace tabletfx
