#pragma once

#include "tabletfx/effect.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <vector>

namespace tabletfx {

enum class EnhancerMode : std::uint8_t {
    Modern,
    Classic,
    Stereoizer,
    ADTSpread,
};

enum class EnhancerPhaseInvert : std::uint8_t {
    None,
    Left,
    Right,
    Both,
};

struct EnhancerParameters {
    EnhancerMode mode = EnhancerMode::Modern;
    // Project-authored side-width multiplier; 1.0 preserves existing side level.
    float width = 1.0F;
    // Project-authored amount of synthetic side information.
    float depth = 0.25F;
    float low_cut_hz = 120.0F;
    float high_cut_hz = 12000.0F;
    // The Fractal guide calls this Classic-mode Width and documents 0–20 ms.
    // The implementation exposes the guide's 0–20 ms documented range.
    float classic_delay_ms = 7.0F;
    EnhancerPhaseInvert phase_invert = EnhancerPhaseInvert::None;
    // 0 = hard left, 0.5 = center, 1 = hard right.
    float pan_left = 0.0F;
    float pan_right = 1.0F;
    // Project-authored output balance; negative favors left, positive right.
    float balance = 0.0F;
    float mix = 1.0F;
    // Project-authored mono-safe ADT-style spread mode controls.
    float adt_spread_offset_ms = 15.0F;
    float adt_spread_wobble_percent = 25.0F;
    float adt_spread_crossover_hz = 130.0F;
    bool adt_spread_wobble_enabled = true;
    bool adt_spread_crossover_enabled = true;
    bool adt_spread_diffuse_enabled = true;
};

/*
 * Project-authored stereo enhancer with Modern, Classic, Stereoizer, and ADT
 * Spread modes.
 * The mode names and control concepts follow the FM9-family Blocks Guide, but
 * these DSP algorithms are independent approximations and do not claim Fractal
 * sound or parameter parity. Modern mode widens a selected band in the M/S
 * side signal while preserving the mid signal. Stereoizer makes a decorrelated
 * side signal with a small all-pass cascade. Classic mode delays only the right
 * input before applying phase, pan, and balance controls. ADT Spread keeps a
 * low-frequency mono core and adds a smoothed, fractionally delayed and
 * diffused high band to one side. It treats the left channel as the source
 * while engaged; the global Mix control restores the original stereo image at
 * its dry endpoint. Mono in-place buffers are sanitized pass-through: channel
 * expansion belongs in a channel converter. Delay storage is allocated at
 * construction; process() does not allocate.
 */
class Enhancer final : public Effect {
public:
    explicit Enhancer(float sample_rate = 48000.0F,
                      std::uint16_t channels = 2,
                      EnhancerParameters parameters = {})
        : sample_rate_(sample_rate), channels_(channels) {
        if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
            sample_rate_ > kMaximumSampleRate || channels_ == 0 || channels_ > 2) {
            throw std::invalid_argument(
                "Enhancer requires 8–384 kHz and mono or stereo channels");
        }

        if (channels_ == 2) {
            const double maximum_delay_frames = std::ceil(
                static_cast<double>(sample_rate_) *
                static_cast<double>(kMaximumAdtDelayMs) / 1000.0);
            if (!std::isfinite(maximum_delay_frames) || maximum_delay_frames < 1.0 ||
                maximum_delay_frames >
                    static_cast<double>(delay_buffer_.max_size() - 4U)) {
                throw std::length_error("Enhancer delay buffer is too large");
            }
            delay_buffer_.assign(
                static_cast<std::size_t>(maximum_delay_frames) + 4U, 0.0F);
        }

        configure_adt_diffuser();
        configure_adt_modulators();
        set_parameters(parameters);
        reset();
    }

    [[nodiscard]] std::string_view id() const noexcept override {
        return "enhancer";
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + delay_buffer_.capacity() * sizeof(float);
    }

    [[nodiscard]] EnhancerParameters parameters() const noexcept {
        return parameters_;
    }

    void set_parameters(EnhancerParameters parameters) noexcept {
        const EnhancerMode previous_mode = parameters_.mode;
        const bool previous_crossover_enabled =
            parameters_.adt_spread_crossover_enabled;
        const bool previous_diffuse_enabled =
            parameters_.adt_spread_diffuse_enabled;
        const bool previous_wobble_enabled =
            parameters_.adt_spread_wobble_enabled;

        if (!valid_mode(parameters.mode)) parameters.mode = EnhancerMode::Modern;
        if (!valid_phase(parameters.phase_invert)) {
            parameters.phase_invert = EnhancerPhaseInvert::None;
        }

        parameters.width = bounded(parameters.width, 1.0F, 0.0F, kMaximumWidth);
        parameters.depth = bounded(parameters.depth, 0.25F, 0.0F, kMaximumDepth);
        parameters.high_cut_hz = bounded(
            parameters.high_cut_hz, 12000.0F, kMinimumHighCutHz,
            std::min(kMaximumCutHz, sample_rate_ * 0.45F));
        const float maximum_low_cut = std::max(
            kMinimumLowCutHz,
            std::min(kMaximumLowCutHz, parameters.high_cut_hz - kCutSeparationHz));
        parameters.low_cut_hz = bounded(parameters.low_cut_hz, 120.0F,
                                        kMinimumLowCutHz, maximum_low_cut);
        parameters.classic_delay_ms = bounded(parameters.classic_delay_ms, 7.0F,
                                              0.0F, kMaximumClassicDelayMs);
        parameters.pan_left = bounded(parameters.pan_left, 0.0F, 0.0F, 1.0F);
        parameters.pan_right = bounded(parameters.pan_right, 1.0F, 0.0F, 1.0F);
        parameters.balance = bounded(parameters.balance, 0.0F, -1.0F, 1.0F);
        parameters.mix = bounded(parameters.mix, 1.0F, 0.0F, 1.0F);
        parameters.adt_spread_offset_ms = bounded(
            parameters.adt_spread_offset_ms, 15.0F, -kMaximumAdtOffsetMs,
            kMaximumAdtOffsetMs);
        parameters.adt_spread_wobble_percent = bounded(
            parameters.adt_spread_wobble_percent, 25.0F, 0.0F, 100.0F);
        parameters.adt_spread_crossover_hz = bounded(
            parameters.adt_spread_crossover_hz, kAdtCrossoverDefaultHz,
            kMinimumAdtCrossoverHz, kMaximumAdtCrossoverHz);

        parameters_ = parameters;
        low_cut_alpha_ = lowpass_alpha(parameters_.low_cut_hz);
        high_cut_alpha_ = lowpass_alpha(parameters_.high_cut_hz);
        update_pan_matrix();
        if (!adt_crossover_configured_) {
            adt_crossover_frequency_hz_ =
                parameters_.adt_spread_crossover_hz;
            adt_crossover_.configure(adt_crossover_frequency_hz_, sample_rate_);
            adt_crossover_configured_ = true;
        }

        const std::uint32_t ramp_frames = adt_section_ramp_frames();
        adt_wobble_depth_.set_target(
            parameters_.adt_spread_wobble_enabled
                ? parameters_.adt_spread_wobble_percent * 0.01F
                : 0.0F,
            ramp_frames);
        adt_crossover_mix_.set_target(
            parameters_.adt_spread_crossover_enabled ? 1.0F : 0.0F,
            ramp_frames);
        adt_diffuse_mix_.set_target(
            parameters_.adt_spread_diffuse_enabled ? 1.0F : 0.0F,
            ramp_frames);
        adt_effect_mix_.set_target(parameters_.mix, ramp_frames);

        if (previous_mode != parameters_.mode) {
            delay_history_filled_ = 0;
            if (parameters_.mode == EnhancerMode::ADTSpread) {
                adt_effect_mix_.reset(0.0F);
                adt_effect_mix_.set_target(parameters_.mix, ramp_frames);
                reset_adt_state();
            }
        } else if ((!previous_crossover_enabled &&
                    parameters_.adt_spread_crossover_enabled) ||
                   (!previous_diffuse_enabled &&
                    parameters_.adt_spread_diffuse_enabled) ||
                   (!previous_wobble_enabled &&
                    parameters_.adt_spread_wobble_enabled)) {
            // Start newly enabled branches from cleared state; their 25 ms
            // ramps keep the resulting change continuous.
            if (!previous_crossover_enabled &&
                parameters_.adt_spread_crossover_enabled) {
                adt_crossover_.reset();
            }
            if (!previous_diffuse_enabled &&
                parameters_.adt_spread_diffuse_enabled) {
                reset_adt_diffuser();
            }
            if (!previous_wobble_enabled &&
                parameters_.adt_spread_wobble_enabled) {
                reset_adt_wobble();
            }
        }
    }

    void configure(EnhancerParameters parameters) noexcept {
        set_parameters(parameters);
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override {
        if (channels == 0 || channels != channels_) return;
        const std::size_t frames = interleaved.size() / channels_;
        if (channels_ == 1) {
            for (std::size_t index = 0; index < frames; ++index) {
                if (!std::isfinite(interleaved[index])) interleaved[index] = 0.0F;
            }
            return;
        }

        for (std::size_t frame = 0; frame < frames; ++frame) {
            if (parameters_.mode == EnhancerMode::ADTSpread &&
                parameters_.adt_spread_crossover_enabled &&
                (frame % kAdtCrossoverUpdateFrames) == 0U) {
                update_adt_crossover_frequency(
                    std::min(kAdtCrossoverUpdateFrames, frames - frame));
            }
            const std::size_t index = frame * 2U;
            const float left = finite_sample(interleaved[index]);
            const float right = finite_sample(interleaved[index + 1U]);
            if (!delay_buffer_.empty() &&
                parameters_.mode != EnhancerMode::ADTSpread) {
                delay_buffer_[delay_write_] = right;
            }

            float effected_left = left;
            float effected_right = right;
            switch (parameters_.mode) {
            case EnhancerMode::Modern:
                process_modern(left, right, effected_left, effected_right);
                break;
            case EnhancerMode::Classic:
                process_classic(left, right, effected_left, effected_right);
                break;
            case EnhancerMode::Stereoizer:
                process_stereoizer(left, right, effected_left, effected_right);
                break;
            case EnhancerMode::ADTSpread:
                process_adt_spread(left, right, effected_left, effected_right);
                break;
            }

            const float wet = parameters_.mode == EnhancerMode::ADTSpread
                                  ? adt_effect_mix_.next()
                                  : parameters_.mix;
            const float dry = 1.0F - wet;
            interleaved[index] = bounded_output(left * dry + effected_left * wet);
            interleaved[index + 1U] =
                bounded_output(right * dry + effected_right * wet);

            if (!delay_buffer_.empty()) {
                ++delay_write_;
                if (delay_write_ == delay_buffer_.size()) delay_write_ = 0;
                if (delay_history_filled_ < delay_buffer_.size()) {
                    ++delay_history_filled_;
                }
            }
        }
    }

    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override {
        if (channels != 2U || channels != channels_ ||
            parameters_.mode != EnhancerMode::ADTSpread) {
            return;
        }

        const std::size_t frames = interleaved.size() / channels_;
        for (std::size_t frame = 0; frame < frames; ++frame) {
            if (parameters_.adt_spread_crossover_enabled &&
                (frame % kAdtCrossoverUpdateFrames) == 0U) {
                update_adt_crossover_frequency(
                    std::min(kAdtCrossoverUpdateFrames, frames - frame));
            }

            const std::size_t index = frame * 2U;
            float unused_left = 0.0F;
            float unused_right = 0.0F;
            process_adt_spread(finite_sample(interleaved[index]),
                               finite_sample(interleaved[index + 1U]),
                               unused_left, unused_right);
            static_cast<void>(adt_effect_mix_.next());

            if (!delay_buffer_.empty()) {
                ++delay_write_;
                if (delay_write_ == delay_buffer_.size()) delay_write_ = 0;
                if (delay_history_filled_ < delay_buffer_.size()) {
                    ++delay_history_filled_;
                }
            }
        }
    }

    void reset() noexcept override {
        std::fill(delay_buffer_.begin(), delay_buffer_.end(), 0.0F);
        delay_write_ = 0;
        delay_history_filled_ = 0;
        modern_mid_filter_.reset();
        modern_side_filter_.reset();
        allpass_one_.reset();
        allpass_two_.reset();
        allpass_three_.reset();
        adt_crossover_frequency_hz_ = parameters_.adt_spread_crossover_hz;
        adt_crossover_.configure(adt_crossover_frequency_hz_, sample_rate_);
        adt_crossover_.reset();
        reset_adt_diffuser();
        reset_adt_wobble();
        adt_offset_state_ms_ = parameters_.adt_spread_offset_ms;
        adt_wobble_depth_.reset(adt_wobble_target());
        adt_crossover_mix_.reset(
            parameters_.adt_spread_crossover_enabled ? 1.0F : 0.0F);
        adt_diffuse_mix_.reset(
            parameters_.adt_spread_diffuse_enabled ? 1.0F : 0.0F);
        adt_effect_mix_.reset(parameters_.mix);
    }

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMaximumClassicDelayMs = 20.0F;
    static constexpr float kMinimumLowCutHz = 20.0F;
    static constexpr float kMaximumLowCutHz = 2000.0F;
    static constexpr float kMinimumHighCutHz = 200.0F;
    static constexpr float kMaximumCutHz = 20000.0F;
    static constexpr float kCutSeparationHz = 20.0F;
    static constexpr float kMaximumWidth = 2.0F;
    static constexpr float kMaximumDepth = 1.0F;
    static constexpr float kMaximumInternalSample = 16.0F;
    static constexpr float kMaximumAdtOffsetMs = 24.0F;
    static constexpr float kMaximumAdtWobbleMs = 1.2F;
    static constexpr float kMaximumAdtDelayMs =
        kMaximumAdtOffsetMs + kMaximumAdtWobbleMs;
    static constexpr float kMinimumAdtCrossoverHz = 32.5F;
    static constexpr float kMaximumAdtCrossoverHz = 520.0F;
    static constexpr float kAdtCrossoverDefaultHz = 130.0F;
    static constexpr float kAdtDiffuserLowHz = 300.0F;
    static constexpr float kAdtDiffuserHighHz = 6000.0F;
    static constexpr float kAdtWobbleRateHz = 0.3F;
    static constexpr float kAdtOffsetSmoothingSeconds = 0.1F;
    static constexpr float kAdtCrossoverSmoothingSeconds = 0.025F;
    static constexpr float kAdtCenterBlendMs = 1.0F;
    static constexpr float kAdtSectionRampSeconds = 0.025F;
    static constexpr std::size_t kAdtCrossoverUpdateFrames = 64U;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr std::uint32_t kAdtWobbleSeed = 0x6D2B79F5U;

    struct LinearRamp {
        float current = 0.0F;
        float target = 0.0F;
        float step = 0.0F;
        std::uint32_t remaining = 0;

        void set_target(float value, std::uint32_t frames) noexcept {
            if (value == target) return;
            target = value;
            if (frames == 0 || target == current) {
                reset(target);
                return;
            }
            remaining = frames;
            step = (target - current) / static_cast<float>(remaining);
        }

        [[nodiscard]] float next() noexcept {
            if (remaining != 0) {
                current += step;
                --remaining;
                if (remaining == 0) current = target;
            }
            return current;
        }

        void reset(float value) noexcept {
            current = target = value;
            step = 0.0F;
            remaining = 0;
        }
    };

    struct Biquad {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
        float z1 = 0.0F;
        float z2 = 0.0F;

        void configure(double tangent, bool highpass) noexcept {
            const double q = 0.70710678118654752440;
            const double norm =
                1.0 / (1.0 + tangent / q + tangent * tangent);
            if (highpass) {
                b0 = static_cast<float>(norm);
                b1 = -2.0F * b0;
                b2 = b0;
            } else {
                b0 = static_cast<float>(tangent * tangent * norm);
                b1 = 2.0F * b0;
                b2 = b0;
            }
            a1 = static_cast<float>(
                2.0 * (tangent * tangent - 1.0) * norm);
            a2 = static_cast<float>(
                (1.0 - tangent / q + tangent * tangent) * norm);
        }

        [[nodiscard]] float process(float input) noexcept {
            const float output = b0 * input + z1;
            z1 = b1 * input - a1 * output + z2;
            z2 = b2 * input - a2 * output;
            if (!std::isfinite(output) || !std::isfinite(z1) ||
                !std::isfinite(z2)) {
                reset();
                return 0.0F;
            }
            return output;
        }

        void reset() noexcept { z1 = z2 = 0.0F; }
    };

    struct CrossoverBands {
        float low = 0.0F;
        float high = 0.0F;
    };

    struct LinkwitzRileyCrossover {
        Biquad low_first{};
        Biquad low_second{};
        Biquad high_first{};
        Biquad high_second{};
        float configured_hz = -1.0F;

        void configure(float frequency_hz, float sample_rate) noexcept {
            if (frequency_hz == configured_hz) return;
            configured_hz = frequency_hz;
            const double tangent =
                std::tan(static_cast<double>(kPi) * frequency_hz /
                         static_cast<double>(sample_rate));
            low_first.configure(tangent, false);
            low_second.configure(tangent, false);
            high_first.configure(tangent, true);
            high_second.configure(tangent, true);
        }

        [[nodiscard]] CrossoverBands process(float input) noexcept {
            return {low_second.process(low_first.process(input)),
                    high_second.process(high_first.process(input))};
        }

        void reset() noexcept {
            low_first.reset();
            low_second.reset();
            high_first.reset();
            high_second.reset();
        }
    };

    struct BandpassState {
        float low_cut_state = 0.0F;
        float high_cut_state = 0.0F;

        [[nodiscard]] float process(float input, float low_alpha,
                                    float high_alpha) noexcept {
            low_cut_state += low_alpha * (input - low_cut_state);
            const float high_passed = input - low_cut_state;
            high_cut_state += high_alpha * (high_passed - high_cut_state);
            return high_cut_state;
        }

        void reset() noexcept {
            low_cut_state = 0.0F;
            high_cut_state = 0.0F;
        }
    };

    struct AllpassState {
        float previous_input = 0.0F;
        float previous_output = 0.0F;

        [[nodiscard]] float process(float input, float coefficient) noexcept {
            const float output = coefficient * input + previous_input -
                                 coefficient * previous_output;
            previous_input = input;
            previous_output = finite_sample(output);
            return previous_output;
        }

        void reset() noexcept {
            previous_input = 0.0F;
            previous_output = 0.0F;
        }
    };

    [[nodiscard]] static bool valid_mode(EnhancerMode mode) noexcept {
        return mode == EnhancerMode::Modern || mode == EnhancerMode::Classic ||
               mode == EnhancerMode::Stereoizer ||
               mode == EnhancerMode::ADTSpread;
    }

    [[nodiscard]] static bool valid_phase(EnhancerPhaseInvert phase) noexcept {
        return phase == EnhancerPhaseInvert::None ||
               phase == EnhancerPhaseInvert::Left ||
               phase == EnhancerPhaseInvert::Right ||
               phase == EnhancerPhaseInvert::Both;
    }

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept {
        const float safe_fallback = std::clamp(fallback, minimum, maximum);
        return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                    : safe_fallback;
    }

    [[nodiscard]] static float finite_sample(float sample) noexcept {
        return std::isfinite(sample) ? sample : 0.0F;
    }

    [[nodiscard]] static float bounded_output(float sample) noexcept {
        return std::isfinite(sample)
                   ? std::clamp(sample, -kMaximumInternalSample,
                                kMaximumInternalSample)
                   : 0.0F;
    }

    [[nodiscard]] float lowpass_alpha(float frequency_hz) const noexcept {
        const double exponent = -2.0 * static_cast<double>(kPi) *
                                static_cast<double>(frequency_hz) /
                                static_cast<double>(sample_rate_);
        return static_cast<float>(1.0 - std::exp(exponent));
    }

    void update_pan_matrix() noexcept {
        const float left_angle = parameters_.pan_left * (kPi * 0.5F);
        const float right_angle = parameters_.pan_right * (kPi * 0.5F);
        left_to_left_ = std::cos(left_angle);
        left_to_right_ = std::sin(left_angle);
        right_to_left_ = std::cos(right_angle);
        right_to_right_ = std::sin(right_angle);
        left_balance_gain_ = parameters_.balance > 0.0F
                                 ? 1.0F - parameters_.balance
                                 : 1.0F;
        right_balance_gain_ = parameters_.balance < 0.0F
                                  ? 1.0F + parameters_.balance
                                  : 1.0F;
    }

    void process_modern(float left, float right, float& output_left,
                        float& output_right) noexcept {
        const float mid = 0.5F * (left + right);
        const float side = 0.5F * (left - right);
        const float mid_band = modern_mid_filter_.process(
            mid, low_cut_alpha_, high_cut_alpha_);
        const float side_band = modern_side_filter_.process(
            side, low_cut_alpha_, high_cut_alpha_);
        const float shaped_side = side - side_band +
                                  parameters_.width * side_band +
                                  parameters_.depth * mid_band;
        output_left = mid + shaped_side;
        output_right = mid - shaped_side;
    }

    [[nodiscard]] float delayed_right(float input) const noexcept {
        const float delay_samples = parameters_.classic_delay_ms *
                                    (sample_rate_ * 0.001F);
        if (delay_samples <= 0.0F || delay_buffer_.empty()) return input;

        const float maximum_samples =
            static_cast<float>(delay_buffer_.size() - 2U);
        const float delay = std::clamp(delay_samples, 0.0F, maximum_samples);
        const std::size_t whole = static_cast<std::size_t>(delay);
        const float fraction = delay - static_cast<float>(whole);
        const auto read_age = [this, input](std::size_t age) noexcept {
            if (age == 0U) return input;
            if (age > delay_history_filled_ || age >= delay_buffer_.size()) {
                return 0.0F;
            }
            const std::size_t index = delay_write_ >= age
                                          ? delay_write_ - age
                                          : delay_buffer_.size() -
                                                (age - delay_write_);
            return delay_buffer_[index];
        };
        const float recent = read_age(whole);
        const float older = read_age(whole + 1U);
        return recent + (older - recent) * fraction;
    }

    void process_classic(float left, float right, float& output_left,
                         float& output_right) const noexcept {
        float phase_left = left;
        float phase_right = delayed_right(right);
        if (parameters_.phase_invert == EnhancerPhaseInvert::Left ||
            parameters_.phase_invert == EnhancerPhaseInvert::Both) {
            phase_left = -phase_left;
        }
        if (parameters_.phase_invert == EnhancerPhaseInvert::Right ||
            parameters_.phase_invert == EnhancerPhaseInvert::Both) {
            phase_right = -phase_right;
        }

        output_left = (phase_left * left_to_left_ +
                       phase_right * right_to_left_) * left_balance_gain_;
        output_right = (phase_left * left_to_right_ +
                        phase_right * right_to_right_) * right_balance_gain_;
    }

    void process_stereoizer(float left, float right, float& output_left,
                            float& output_right) noexcept {
        const float mid = 0.5F * (left + right);
        const float side = 0.5F * (left - right);
        const float first = allpass_one_.process(mid, 0.63F);
        const float second = allpass_two_.process(first, -0.41F);
        const float third = allpass_three_.process(second, 0.78F);
        const float decorrelated =
            0.25F * ((first - second) + (third - mid));
        const float shaped_side = parameters_.width * side +
                                  parameters_.depth * decorrelated;
        output_left = mid + shaped_side;
        output_right = mid - shaped_side;
    }

    [[nodiscard]] std::uint32_t adt_section_ramp_frames() const noexcept {
        const double frames =
            std::round(static_cast<double>(sample_rate_) *
                       static_cast<double>(kAdtSectionRampSeconds));
        return static_cast<std::uint32_t>(std::max(1.0, frames));
    }

    void update_adt_crossover_frequency(std::size_t frames) noexcept {
        const double exponent =
            -static_cast<double>(frames) /
            (static_cast<double>(kAdtCrossoverSmoothingSeconds) *
             static_cast<double>(sample_rate_));
        const float smoothing = static_cast<float>(1.0 - std::exp(exponent));
        adt_crossover_frequency_hz_ +=
            smoothing * (parameters_.adt_spread_crossover_hz -
                         adt_crossover_frequency_hz_);
        adt_crossover_.configure(adt_crossover_frequency_hz_, sample_rate_);
    }

    [[nodiscard]] float adt_wobble_target() const noexcept {
        return parameters_.adt_spread_wobble_enabled
                   ? parameters_.adt_spread_wobble_percent * 0.01F
                   : 0.0F;
    }

    void reset_adt_diffuser() noexcept {
        for (auto& stage : adt_diffusers_) stage.reset();
    }

    void reset_adt_wobble() noexcept {
        adt_wobble_rng_ = kAdtWobbleSeed;
        adt_wobble_state_one_ = 0.0F;
        adt_wobble_state_two_ = 0.0F;
    }

    void reset_adt_state() noexcept {
        adt_crossover_.reset();
        reset_adt_diffuser();
        reset_adt_wobble();
        adt_offset_state_ms_ = parameters_.adt_spread_offset_ms;
        adt_wobble_depth_.reset(adt_wobble_target());
        adt_crossover_mix_.reset(
            parameters_.adt_spread_crossover_enabled ? 1.0F : 0.0F);
        adt_diffuse_mix_.reset(
            parameters_.adt_spread_diffuse_enabled ? 1.0F : 0.0F);
    }

    void configure_adt_diffuser() noexcept {
        for (std::size_t index = 0; index < adt_diffusers_.size(); ++index) {
            const double fraction =
                static_cast<double>(index) /
                static_cast<double>(adt_diffusers_.size() - 1U);
            const double frequency =
                static_cast<double>(kAdtDiffuserLowHz) *
                std::pow(static_cast<double>(kAdtDiffuserHighHz /
                                            kAdtDiffuserLowHz),
                         fraction);
            const double safe_frequency =
                std::min(frequency,
                         static_cast<double>(sample_rate_) * 0.49);
            const double tangent =
                std::tan(static_cast<double>(kPi) * safe_frequency /
                         static_cast<double>(sample_rate_));
            adt_diffuser_coefficients_[index] =
                static_cast<float>((tangent - 1.0) / (tangent + 1.0));
        }
    }

    void configure_adt_modulators() noexcept {
        adt_offset_coeff_ = static_cast<float>(
            1.0 - std::exp(-1.0 /
                           (static_cast<double>(kAdtOffsetSmoothingSeconds) *
                            static_cast<double>(sample_rate_))));
        adt_wobble_coeff_ = static_cast<float>(
            1.0 - std::exp(-2.0 * static_cast<double>(kPi) *
                           static_cast<double>(kAdtWobbleRateHz) /
                           static_cast<double>(sample_rate_)));

        const double coefficient = static_cast<double>(adt_wobble_coeff_);
        const double pole = 1.0 - coefficient;
        const double variance_gain =
            coefficient * coefficient * coefficient * coefficient *
            (1.0 + pole * pole) /
            ((1.0 - pole * pole) * (1.0 - pole * pole) *
             (1.0 - pole * pole));
        const double standard_deviation =
            std::sqrt(std::max(variance_gain / 3.0, 1.0e-24));
        adt_wobble_normalization_ = static_cast<float>(
            1.0 / (3.0 * standard_deviation));
    }

    [[nodiscard]] float next_adt_wobble() noexcept {
        std::uint32_t value = adt_wobble_rng_;
        value ^= value << 13U;
        value ^= value >> 17U;
        value ^= value << 5U;
        adt_wobble_rng_ = value;
        const float white =
            static_cast<float>((value >> 8U) & 0x00FFFFFFU) *
                (2.0F / 16777215.0F) -
            1.0F;
        adt_wobble_state_one_ +=
            adt_wobble_coeff_ * (white - adt_wobble_state_one_);
        adt_wobble_state_two_ +=
            adt_wobble_coeff_ *
            (adt_wobble_state_one_ - adt_wobble_state_two_);
        return std::clamp(adt_wobble_state_two_ * adt_wobble_normalization_,
                          -1.0F, 1.0F);
    }

    [[nodiscard]] float read_adt_delay_age(float current,
                                           std::size_t age) const noexcept {
        if (age == 0U) return current;
        if (age > delay_history_filled_ || age >= delay_buffer_.size()) {
            return 0.0F;
        }
        const std::size_t index =
            delay_write_ >= age
                ? delay_write_ - age
                : delay_buffer_.size() - (age - delay_write_);
        return delay_buffer_[index];
    }

    [[nodiscard]] float delayed_adt(float current,
                                    float delay_ms) const noexcept {
        if (delay_buffer_.empty()) return current;
        const float maximum_samples =
            static_cast<float>(delay_buffer_.size() - 4U);
        const float delay_samples = std::clamp(
            delay_ms * (sample_rate_ * 0.001F), 0.0F, maximum_samples);
        const std::size_t whole =
            static_cast<std::size_t>(std::floor(delay_samples));
        const float fraction = delay_samples - static_cast<float>(whole);
        const float one = read_adt_delay_age(current, whole);
        const float two = read_adt_delay_age(current, whole + 1U);
        const float three = read_adt_delay_age(current, whole + 2U);
        const float four = read_adt_delay_age(current, whole + 3U);
        const float f0 = (1.0F - fraction) * (2.0F - fraction) *
                        (3.0F - fraction) * (1.0F / 6.0F);
        const float f1 = fraction * (fraction - 2.0F) *
                         (fraction - 3.0F) * 0.5F;
        const float f2 = -fraction * (fraction - 1.0F) *
                         (fraction - 3.0F) * 0.5F;
        const float f3 = fraction * (fraction - 1.0F) *
                         (fraction - 2.0F) * (1.0F / 6.0F);
        return f0 * one + f1 * two + f2 * three + f3 * four;
    }

    void process_adt_spread(float left, float right, float& output_left,
                            float& output_right) noexcept {
        adt_offset_state_ms_ += adt_offset_coeff_ *
            (parameters_.adt_spread_offset_ms - adt_offset_state_ms_);

        const float crossover_mix = adt_crossover_mix_.next();
        const float mid = 0.5F * (left + right);
        const float side = 0.5F * (left - right);
        float low = 0.0F;
        float high = mid;
        if (crossover_mix > 0.0F) {
            const CrossoverBands bands = adt_crossover_.process(mid);
            low = bands.low * crossover_mix;
            high = mid + (bands.high - mid) * crossover_mix;
        }

        // Store only the treatment band. In the crossover-off position, high
        // equals the full input and this is a full-band doubler.
        if (!delay_buffer_.empty()) delay_buffer_[delay_write_] = high;

        const float wobble_depth = adt_wobble_depth_.next();
        const float wobble_ms =
            wobble_depth > 0.0F
                ? kMaximumAdtWobbleMs * wobble_depth * next_adt_wobble()
                : 0.0F;
        const float offset_ms = adt_offset_state_ms_;
        const float delay_ms = std::clamp(
            std::abs(offset_ms) + wobble_ms, 0.0F, kMaximumAdtDelayMs);
        float delayed = delayed_adt(high, delay_ms);

        const float diffuse_mix = adt_diffuse_mix_.next();
        if (diffuse_mix > 0.0F) {
            float diffused = delayed;
            for (std::size_t index = 0; index < adt_diffusers_.size(); ++index) {
                diffused = adt_diffusers_[index].process(
                    diffused, adt_diffuser_coefficients_[index]);
            }
            delayed += (diffused - delayed) * diffuse_mix;
        }

        constexpr float lag_gain = 1.1885022274370185F; // +1.5 dB
        delayed *= lag_gain;
        const float center_blend =
            std::clamp(std::abs(offset_ms) / kAdtCenterBlendMs, 0.0F, 1.0F);
        delayed = high + (delayed - high) * center_blend;

        const float reference_left = low + high + side;
        const float reference_right = low + high - side;
        const float lagged_left = low + delayed + side;
        const float lagged_right = low + delayed - side;
        output_left = offset_ms >= 0.0F ? reference_left : lagged_left;
        output_right = offset_ms >= 0.0F ? lagged_right : reference_right;
    }

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    std::vector<float> delay_buffer_;
    std::size_t delay_write_ = 0;
    std::size_t delay_history_filled_ = 0;
    EnhancerParameters parameters_{};
    float low_cut_alpha_ = 0.0F;
    float high_cut_alpha_ = 0.0F;
    float left_to_left_ = 1.0F;
    float left_to_right_ = 0.0F;
    float right_to_left_ = 0.0F;
    float right_to_right_ = 1.0F;
    float left_balance_gain_ = 1.0F;
    float right_balance_gain_ = 1.0F;
    BandpassState modern_mid_filter_{};
    BandpassState modern_side_filter_{};
    AllpassState allpass_one_{};
    AllpassState allpass_two_{};
    AllpassState allpass_three_{};
    LinkwitzRileyCrossover adt_crossover_{};
    float adt_crossover_frequency_hz_ = 130.0F;
    bool adt_crossover_configured_ = false;
    std::array<AllpassState, 6> adt_diffusers_{};
    std::array<float, 6> adt_diffuser_coefficients_{};
    LinearRamp adt_wobble_depth_{};
    LinearRamp adt_crossover_mix_{};
    LinearRamp adt_diffuse_mix_{};
    LinearRamp adt_effect_mix_{};
    float adt_offset_state_ms_ = 15.0F;
    float adt_offset_coeff_ = 0.0F;
    float adt_wobble_coeff_ = 0.0F;
    float adt_wobble_normalization_ = 1.0F;
    float adt_wobble_state_one_ = 0.0F;
    float adt_wobble_state_two_ = 0.0F;
    std::uint32_t adt_wobble_rng_ = kAdtWobbleSeed;
};

} // namespace tabletfx
