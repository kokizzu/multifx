#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// Project-authored stereo two-band tremolo. Fender's Tone Master Pro release
// notes describe a stereo harmonic tremolo that moves frequency bands between
// left and right; this implementation does not claim Fender control, topology,
// or DSP parity.
struct StereoHarmonicTremoloParameters {
    float rate_hz = 3.0F;
    float depth = 0.55F;
    float crossover_hz = 800.0F;
    float stereo_width = 0.7F;
    float mix = 0.65F;
    float smoothing_ms = 10.0F;
};

// Complementary one-pole split and phase-opposed band modulation. The two
// bands cross-mix between stereo channels in opposite LFO phases. The processor
// uses fixed state, performs no allocations, and adds no fixed audio-buffer delay.
class StereoHarmonicTremolo final : public Effect {
public:
    explicit StereoHarmonicTremolo(
        float sample_rate = 48000.0F,
        StereoHarmonicTremoloParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "stereo-harmonic-tremolo";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   StereoHarmonicTremoloParameters parameters) noexcept;
    void set_rate_hz(float rate_hz) noexcept;
    void set_depth(float depth) noexcept;
    void set_crossover_hz(float crossover_hz) noexcept;
    void set_stereo_width(float stereo_width) noexcept;
    void set_mix(float mix) noexcept;
    void set_smoothing_ms(float smoothing_ms) noexcept;

    [[nodiscard]] StereoHarmonicTremoloParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 15.0F;
    static constexpr float kMinimumCrossoverHz = 80.0F;
    static constexpr float kMaximumCrossoverHz = 6000.0F;
    static constexpr float kTwoPi = 6.28318530717958647692F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] std::size_t smoothing_frames() const noexcept;
    void ramp_to(float target, float& current, float& ramp_step,
                 std::size_t& remaining) noexcept;
    void update_filter_target(float crossover_hz) noexcept;
    void advance_ramps() noexcept;
    void advance_lfo() noexcept;

    float sample_rate_ = 48000.0F;
    StereoHarmonicTremoloParameters parameters_{};

    float low_state_left_ = 0.0F;
    float low_state_right_ = 0.0F;
    float lowpass_coefficient_ = 0.0F;
    float lowpass_target_ = 0.0F;
    float lowpass_step_ = 0.0F;
    std::size_t lowpass_ramp_remaining_ = 0;

    float depth_current_ = 0.55F;
    float depth_step_ = 0.0F;
    std::size_t depth_ramp_remaining_ = 0;
    float width_current_ = 0.7F;
    float width_step_ = 0.0F;
    std::size_t width_ramp_remaining_ = 0;
    float mix_current_ = 0.65F;
    float mix_step_ = 0.0F;
    std::size_t mix_ramp_remaining_ = 0;

    float sine_phase_ = 0.0F;
    float cosine_phase_ = 1.0F;
    float sine_increment_ = 0.0F;
    float cosine_increment_ = 1.0F;
    std::uint32_t normalization_counter_ = 0U;
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kStereoHarmonicTremoloParameterDescriptors{{
        {"rate_hz", "Rate", "Hz", EffectParameterKind::continuous,
         3.0F, 0.05F, 15.0F, 0.01F, EffectParameterSmoothing::immediate},
        {"depth", "Depth", "ratio", EffectParameterKind::continuous,
         0.55F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"crossover_hz", "Crossover", "Hz",
         EffectParameterKind::continuous, 800.0F, 80.0F, 6000.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction,
         0.45F,
         "Effective maximum is min(6000 Hz, 0.45 x sample rate)."},
        {"stereo_width", "Stereo width", "ratio",
         EffectParameterKind::continuous, 0.7F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"mix", "Mix", "ratio", EffectParameterKind::continuous,
         0.65F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"smoothing_ms", "Parameter smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kStereoHarmonicTremoloDescriptor{
    "stereo-harmonic-tremolo",
    "Stereo Harmonic Tremolo",
    "modulation",
    "Modulation",
    kStereoHarmonicTremoloParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(StereoHarmonicTremolo),
    10.0F,
    false,
    false,
    "Stereo width affects stereo input; mono input remains mono.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
stereo_harmonic_tremolo_descriptor() noexcept {
    return kStereoHarmonicTremoloDescriptor;
}

static_assert(kStereoHarmonicTremoloParameterDescriptors[2].maximum_rule ==
              EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction);
static_assert(kStereoHarmonicTremoloParameterDescriptors[2].sample_rate_maximum_fraction ==
              0.45F);

} // namespace tabletfx
