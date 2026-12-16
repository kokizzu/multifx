#include "tabletfx/effects/dattorro_reverb.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr float kReferenceSampleRate = 29761.0F;
constexpr float kTwoPi = 6.28318530718F;
constexpr float kParameterSmoothingMs = 20.0F;
constexpr float kMaximumInternalSample = 32.0F;
constexpr float kMaximumOutputSample = 16.0F;
constexpr float kModulationHz = 0.7F;
constexpr float kModulationExcursionReferenceSamples = 8.0F;

struct ModeSettings {
    float input_diffusion_1;
    float input_diffusion_2;
    float tank_diffusion_1;
    float tank_diffusion_2;
    float input_cutoff_scale;
    float tank_cutoff_scale;
};

ModeSettings mode_settings(DattorroReverbMode mode) noexcept {
    switch (mode) {
    case DattorroReverbMode::Plate:
        return {0.75F, 0.625F, 0.70F, 0.50F, 1.00F, 0.90F};
    case DattorroReverbMode::Large:
        return {0.82F, 0.68F, 0.78F, 0.62F, 0.86F, 0.74F};
    case DattorroReverbMode::Room:
    default:
        return {0.58F, 0.45F, 0.54F, 0.38F, 0.78F, 0.65F};
    }
}

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float safe_sample(float value, float maximum) noexcept {
    if (!std::isfinite(value)) return 0.0F;
    return std::clamp(value, -maximum, maximum);
}

float one_pole_alpha(float cutoff_hz, float sample_rate) noexcept {
    const float cutoff = std::clamp(cutoff_hz, 20.0F, sample_rate * 0.45F);
    return std::exp(-kTwoPi * cutoff / sample_rate);
}

} // namespace

DattorroReverb::DattorroReverb(float sample_rate, std::uint16_t channels,
                               DattorroReverbParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < 8000.0F ||
        sample_rate_ > 384000.0F) {
        throw std::invalid_argument(
            "Dattorro reverb sample rate must be between 8 kHz and 384 kHz");
    }
    if (channels_ != 1U && channels_ != 2U) {
        throw std::invalid_argument("Dattorro reverb supports mono or stereo only");
    }

    // Reference delay lengths follow the published plate-class topology. The
    // delay state and tap geometry are allocated once and shared by all modes.
    predelay_ = allocate_line(2976.1F);
    constexpr std::array<float, kInputDiffuserCount> input_lengths{
        142.0F, 107.0F, 379.0F, 277.0F};
    for (std::size_t index = 0U; index < input_lengths.size(); ++index) {
        input_diffusers_[index].line = allocate_line(input_lengths[index]);
    }

    constexpr std::array<float, 2U> first_diffuser_lengths{672.0F, 908.0F};
    constexpr std::array<float, 2U> long_delay_lengths{4453.0F, 4217.0F};
    constexpr std::array<float, 2U> second_diffuser_lengths{1800.0F, 2656.0F};
    constexpr std::array<float, 2U> output_delay_lengths{3720.0F, 3163.0F};
    for (std::size_t index = 0U; index < tanks_.size(); ++index) {
        tanks_[index].first_diffuser.line = allocate_line(
            first_diffuser_lengths[index], kModulationExcursionReferenceSamples);
        tanks_[index].long_delay = allocate_line(long_delay_lengths[index]);
        tanks_[index].second_diffuser.line = allocate_line(
            second_diffuser_lengths[index]);
        tanks_[index].output_delay = allocate_line(output_delay_lengths[index]);
    }
    storage_.assign(storage_samples_, 0.0F);
    lfo_phase_ = {0.0F, 0.5F};
    configure(parameters);
    settle_parameters();
}

DattorroReverb::DelayLine DattorroReverb::allocate_line(
    float reference_samples, float extra_reference_samples) noexcept {
    const float scale = sample_rate_ / kReferenceSampleRate;
    const float delay = std::max(1.0F, reference_samples * scale);
    const float extent = std::max(1.0F, (reference_samples + extra_reference_samples) * scale);
    const std::size_t capacity = static_cast<std::size_t>(std::ceil(extent)) + 2U;
    DelayLine line;
    line.offset = storage_samples_;
    line.capacity = capacity;
    line.base_delay = delay;
    storage_samples_ += capacity;
    return line;
}

std::size_t DattorroReverb::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float);
}

float DattorroReverb::read_delay(const DelayLine& line,
                                 float delay_samples) const noexcept {
    const float maximum_delay = static_cast<float>(line.capacity - 2U);
    const double delay = static_cast<double>(
        std::clamp(delay_samples, 0.0F, maximum_delay));
    double position = static_cast<double>(line.write_index) - delay;
    if (position < 0.0) position += static_cast<double>(line.capacity);
    const auto first = static_cast<std::size_t>(std::floor(position));
    const auto second = first + 1U == line.capacity ? 0U : first + 1U;
    const float fraction = static_cast<float>(position - static_cast<double>(first));
    const float a = storage_[line.offset + first];
    const float b = storage_[line.offset + second];
    return a + (b - a) * fraction;
}

void DattorroReverb::write_delay(DelayLine& line, float sample) noexcept {
    storage_[line.offset + line.write_index] =
        safe_sample(sample, kMaximumInternalSample);
    ++line.write_index;
    if (line.write_index == line.capacity) line.write_index = 0U;
}

float DattorroReverb::process_diffuser(Diffuser& diffuser, float input,
                                       float delay_samples) noexcept {
    const float delayed = read_delay(diffuser.line, delay_samples);
    const float output = safe_sample(
        delayed - diffuser.coefficient * input, kMaximumInternalSample);
    write_delay(diffuser.line, input + diffuser.coefficient * output);
    return output;
}

void DattorroReverb::process_tank(TankSide& side, float input,
                                  float modulation_samples) noexcept {
    const float first = process_diffuser(
        side.first_diffuser, input,
        side.first_diffuser.line.base_delay + modulation_samples);
    const float delayed = read_delay(side.long_delay, side.long_delay.base_delay);
    write_delay(side.long_delay, first);
    side.damping_state += (1.0F - damping_alpha_) *
                          (delayed - side.damping_state);
    side.damping_state = safe_sample(side.damping_state, kMaximumInternalSample);
    const float second = process_diffuser(
        side.second_diffuser, side.damping_state,
        side.second_diffuser.line.base_delay);
    const float returned = read_delay(side.output_delay,
                                      side.output_delay.base_delay);
    write_delay(side.output_delay, second);
    side.return_sample = safe_sample(returned, kMaximumInternalSample);
}

void DattorroReverb::configure(DattorroReverbParameters parameters) noexcept {
    const DattorroReverbParameters defaults{};
    switch (parameters.mode) {
    case DattorroReverbMode::Room:
    case DattorroReverbMode::Plate:
    case DattorroReverbMode::Large:
        break;
    default:
        parameters.mode = defaults.mode;
        break;
    }
    parameters.time_seconds = std::clamp(
        finite_or(parameters.time_seconds, defaults.time_seconds), 0.2F, 10.0F);
    parameters.predelay_ms = std::clamp(
        finite_or(parameters.predelay_ms, defaults.predelay_ms), 0.0F, 100.0F);
    parameters.color_percent = std::clamp(
        finite_or(parameters.color_percent, defaults.color_percent), 0.0F, 100.0F);
    parameters.mix_percent = std::clamp(
        finite_or(parameters.mix_percent, defaults.mix_percent), 0.0F, 100.0F);
    parameters_ = parameters;
    update_targets();
}

void DattorroReverb::update_targets() noexcept {
    const ModeSettings settings = mode_settings(parameters_.mode);
    const float ramp_samples_float = sample_rate_ * kParameterSmoothingMs / 1000.0F;
    ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::lround(ramp_samples_float)));
    ramp_remaining_ = ramp_total_;
    const float ramp = static_cast<float>(ramp_total_);

    input_diffusers_[0].target_coefficient = settings.input_diffusion_1;
    input_diffusers_[1].target_coefficient = settings.input_diffusion_1;
    input_diffusers_[2].target_coefficient = settings.input_diffusion_2;
    input_diffusers_[3].target_coefficient = settings.input_diffusion_2;
    for (auto& diffuser : input_diffusers_) {
        diffuser.coefficient_step =
            (diffuser.target_coefficient - diffuser.coefficient) / ramp;
    }
    for (auto& side : tanks_) {
        side.first_diffuser.target_coefficient = settings.tank_diffusion_1;
        side.first_diffuser.coefficient_step =
            (settings.tank_diffusion_1 - side.first_diffuser.coefficient) / ramp;
        side.second_diffuser.target_coefficient = settings.tank_diffusion_2;
        side.second_diffuser.coefficient_step =
            (settings.tank_diffusion_2 - side.second_diffuser.coefficient) / ramp;
    }

    const float color = parameters_.color_percent / 100.0F;
    const float base_cutoff = 700.0F + color * 17300.0F;
    target_input_color_alpha_ = one_pole_alpha(
        base_cutoff * settings.input_cutoff_scale, sample_rate_);
    target_damping_alpha_ = one_pole_alpha(
        base_cutoff * settings.tank_cutoff_scale, sample_rate_);
    input_color_alpha_step_ =
        (target_input_color_alpha_ - input_color_alpha_) / ramp;
    damping_alpha_step_ = (target_damping_alpha_ - damping_alpha_) / ramp;
    target_predelay_samples_ = parameters_.predelay_ms * sample_rate_ / 1000.0F;
    target_predelay_samples_ = std::clamp(
        target_predelay_samples_, 0.0F,
        static_cast<float>(predelay_.capacity - 2U));
    predelay_step_ = (target_predelay_samples_ - predelay_samples_) / ramp;
    target_mix_ = parameters_.mix_percent / 100.0F;
    mix_step_ = (target_mix_ - mix_) / ramp;

    const float large_scale = parameters_.mode == DattorroReverbMode::Large
                                  ? 1.2F : 1.0F;
    const float effective_time = parameters_.time_seconds * large_scale;
    const float left_loop = (tanks_[0].first_diffuser.line.base_delay +
                             tanks_[0].long_delay.base_delay +
                             tanks_[0].second_diffuser.line.base_delay +
                             tanks_[0].output_delay.base_delay) / sample_rate_;
    const float right_loop = (tanks_[1].first_diffuser.line.base_delay +
                              tanks_[1].long_delay.base_delay +
                              tanks_[1].second_diffuser.line.base_delay +
                              tanks_[1].output_delay.base_delay) / sample_rate_;
    const float loop_seconds = 0.5F * (left_loop + right_loop);
    target_feedback_gain_ = std::clamp(
        std::pow(0.001F, loop_seconds / effective_time), 0.0F, 0.92F);
    feedback_gain_step_ = (target_feedback_gain_ - feedback_gain_) / ramp;
}

void DattorroReverb::advance_parameters() noexcept {
    if (ramp_remaining_ == 0U) return;
    predelay_samples_ += predelay_step_;
    input_color_alpha_ += input_color_alpha_step_;
    damping_alpha_ += damping_alpha_step_;
    feedback_gain_ += feedback_gain_step_;
    mix_ += mix_step_;
    for (auto& diffuser : input_diffusers_) {
        diffuser.coefficient += diffuser.coefficient_step;
    }
    for (auto& side : tanks_) {
        side.first_diffuser.coefficient += side.first_diffuser.coefficient_step;
        side.second_diffuser.coefficient += side.second_diffuser.coefficient_step;
    }
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) settle_parameters();
}

void DattorroReverb::settle_parameters() noexcept {
    predelay_samples_ = target_predelay_samples_;
    input_color_alpha_ = target_input_color_alpha_;
    damping_alpha_ = target_damping_alpha_;
    feedback_gain_ = target_feedback_gain_;
    mix_ = target_mix_;
    for (auto& diffuser : input_diffusers_) {
        diffuser.coefficient = diffuser.target_coefficient;
        diffuser.coefficient_step = 0.0F;
    }
    for (auto& side : tanks_) {
        side.first_diffuser.coefficient =
            side.first_diffuser.target_coefficient;
        side.first_diffuser.coefficient_step = 0.0F;
        side.second_diffuser.coefficient =
            side.second_diffuser.target_coefficient;
        side.second_diffuser.coefficient_step = 0.0F;
    }
    predelay_step_ = 0.0F;
    input_color_alpha_step_ = 0.0F;
    damping_alpha_step_ = 0.0F;
    feedback_gain_step_ = 0.0F;
    mix_step_ = 0.0F;
    ramp_remaining_ = 0U;
}

void DattorroReverb::process(std::span<float> interleaved,
                             std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U) return;
    process_internal(interleaved, false);
}

void DattorroReverb::process_bypassed(std::span<float> interleaved,
                                      std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U) return;
    process_internal(interleaved, true);
}

void DattorroReverb::process_internal(std::span<float> interleaved,
                                      bool bypassed) noexcept {
    const std::size_t frames = interleaved.size() / channels_;
    const float modulation_excursion =
        kModulationExcursionReferenceSamples * sample_rate_ /
        kReferenceSampleRate;
    const float phase_step = kModulationHz / sample_rate_;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_parameters();
        const std::size_t offset = frame * channels_;
        const float passthrough_left = std::isfinite(interleaved[offset])
                                           ? interleaved[offset] : 0.0F;
        const float passthrough_right = channels_ == 2U
            ? (std::isfinite(interleaved[offset + 1U])
                   ? interleaved[offset + 1U] : 0.0F)
            : passthrough_left;
        const float dry_left = safe_sample(passthrough_left, 8.0F);
        const float dry_right = safe_sample(passthrough_right, 8.0F);
        const float mono_input = bypassed
            ? 0.0F
            : channels_ == 2U
                ? 0.5F * (dry_left + dry_right)
                : dry_left;

        storage_[predelay_.offset + predelay_.write_index] = mono_input;
        float wet_input = read_delay(predelay_, predelay_samples_);
        predelay_.write_index = predelay_.write_index + 1U == predelay_.capacity
                                    ? 0U : predelay_.write_index + 1U;
        input_color_state_ += (1.0F - input_color_alpha_) *
                              (wet_input - input_color_state_);
        input_color_state_ = safe_sample(input_color_state_, kMaximumInternalSample);
        wet_input = input_color_state_;
        for (std::size_t index = 0U; index < input_diffusers_.size(); ++index) {
            wet_input = process_diffuser(
                input_diffusers_[index], wet_input,
                input_diffusers_[index].line.base_delay);
        }

        const float previous_left_return = tanks_[0].return_sample;
        const float previous_right_return = tanks_[1].return_sample;
        const float left_input = safe_sample(
            wet_input + feedback_gain_ * previous_right_return,
            kMaximumInternalSample);
        const float right_input = safe_sample(
            wet_input + feedback_gain_ * previous_left_return,
            kMaximumInternalSample);
        const float left_modulation =
            std::sin(kTwoPi * lfo_phase_[0]) * modulation_excursion;
        const float right_modulation =
            std::sin(kTwoPi * lfo_phase_[1]) * modulation_excursion;
        process_tank(tanks_[0], left_input, left_modulation);
        process_tank(tanks_[1], right_input, right_modulation);
        lfo_phase_[0] += phase_step;
        lfo_phase_[1] += phase_step;
        if (lfo_phase_[0] >= 1.0F) lfo_phase_[0] -= 1.0F;
        if (lfo_phase_[1] >= 1.0F) lfo_phase_[1] -= 1.0F;

        // Read the published seven signed taps from the corresponding tank
        // lines. Tap zero is the most recently written sample, so add one to
        // each paper tap offset when translating it to this ring-buffer API.
        // This exposes the early tank response instead of waiting for a whole
        // long-delay line to complete before producing wet output.
        const float tap_scale = sample_rate_ / kReferenceSampleRate;
        const auto tank_tap = [this, tap_scale](const DelayLine& line,
                                               float reference_samples) noexcept {
            return read_delay(line, (reference_samples + 1.0F) * tap_scale);
        };
        const float wet_left = safe_sample(
            0.6F * (tank_tap(tanks_[1].long_delay, 266.0F) +
                    tank_tap(tanks_[1].long_delay, 2974.0F) -
                    tank_tap(tanks_[1].second_diffuser.line, 1913.0F) +
                    tank_tap(tanks_[1].output_delay, 1996.0F) -
                    tank_tap(tanks_[0].long_delay, 1990.0F) -
                    tank_tap(tanks_[0].second_diffuser.line, 187.0F) -
                    tank_tap(tanks_[0].output_delay, 1066.0F)),
            kMaximumOutputSample);
        const float wet_right = safe_sample(
            0.6F * (tank_tap(tanks_[0].long_delay, 353.0F) +
                    tank_tap(tanks_[0].long_delay, 3627.0F) -
                    tank_tap(tanks_[0].second_diffuser.line, 1228.0F) +
                    tank_tap(tanks_[0].output_delay, 2673.0F) -
                    tank_tap(tanks_[1].long_delay, 2111.0F) -
                    tank_tap(tanks_[1].second_diffuser.line, 335.0F) -
                    tank_tap(tanks_[1].output_delay, 121.0F)),
            kMaximumOutputSample);

        if (bypassed) {
            interleaved[offset] = safe_sample(
                passthrough_left + wet_left * mix_, kMaximumOutputSample);
            if (channels_ == 2U) {
                interleaved[offset + 1U] = safe_sample(
                    passthrough_right + wet_right * mix_, kMaximumOutputSample);
            }
        } else {
            interleaved[offset] = safe_sample(
                dry_left * (1.0F - mix_) + wet_left * mix_,
                kMaximumOutputSample);
            if (channels_ == 2U) {
                interleaved[offset + 1U] = safe_sample(
                    dry_right * (1.0F - mix_) + wet_right * mix_,
                    kMaximumOutputSample);
            }
        }
    }
}

void DattorroReverb::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    input_color_state_ = 0.0F;
    lfo_phase_ = {0.0F, 0.5F};
    predelay_.write_index = 0U;
    for (auto& diffuser : input_diffusers_) diffuser.line.write_index = 0U;
    for (auto& side : tanks_) {
        side.first_diffuser.line.write_index = 0U;
        side.long_delay.write_index = 0U;
        side.damping_state = 0.0F;
        side.second_diffuser.line.write_index = 0U;
        side.output_delay.write_index = 0U;
        side.return_sample = 0.0F;
    }
    settle_parameters();
}

} // namespace tabletfx
