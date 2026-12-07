#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

struct Xr1WowFlutterParameters {
    float wow_rate_hz = 0.31F;
    float wow_depth_ms = 0.25F;
    float flutter_rate_hz = 6.2F;
    float flutter_depth_ms = 0.10F;
    float mix = 0.25F;
    float smoothing_ms = 10.0F;
};

// Project-authored, standalone wow/flutter modulation with a fixed 2 ms wet
// center delay. The XR1 V1.1.0 manual lists a Modulation-category Wow Flutter
// model but publishes no model-specific controls, bounds, defaults, routing,
// or processing topology. Every control and implementation choice here is
// project-authored and makes no claim of XRecer DSP, settings, or sound parity.
//
// The bounded ring is allocated at construction. The dry path is immediate;
// the wet tap is constrained to 0.5–3.5 ms by a summed ±1.5 ms modulation
// limit. process() performs no allocation.
class Xr1WowFlutter final : public Effect {
public:
    static constexpr std::string_view kStableId = "xr1-wow-flutter";

    explicit Xr1WowFlutter(float sample_rate = 48000.0F,
                           std::uint16_t channels = 2U,
                           Xr1WowFlutterParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] const Xr1WowFlutterParameters& parameters() const noexcept {
        return parameters_;
    }

    void set_parameters(Xr1WowFlutterParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kCenterDelayMs = 2.0F;
    static constexpr float kMaximumTotalDepthMs = 1.5F;
    static constexpr float kStorageDelayMs = 4.0F;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;

    [[nodiscard]] static float bounded(
        float value, const EffectParameterDescriptor& descriptor) noexcept;
    void prepare_rates() noexcept;
    void retarget(bool immediate) noexcept;
    void advance_controls() noexcept;
    void advance_modulators() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2U;
    std::size_t capacity_frames_ = 0U;
    std::size_t write_frame_ = 0U;
    std::vector<float> storage_;
    Xr1WowFlutterParameters parameters_{};

    float current_wow_depth_ms_ = 0.25F;
    float current_flutter_depth_ms_ = 0.10F;
    float current_mix_ = 0.25F;
    float wow_depth_step_ = 0.0F;
    float flutter_depth_step_ = 0.0F;
    float mix_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;

    float wow_sine_increment_ = 0.0F;
    float wow_cosine_increment_ = 1.0F;
    float flutter_sine_increment_ = 0.0F;
    float flutter_cosine_increment_ = 1.0F;
    float target_wow_sine_increment_ = 0.0F;
    float target_wow_cosine_increment_ = 1.0F;
    float target_flutter_sine_increment_ = 0.0F;
    float target_flutter_cosine_increment_ = 1.0F;
    float wow_sine_increment_step_ = 0.0F;
    float wow_cosine_increment_step_ = 0.0F;
    float flutter_sine_increment_step_ = 0.0F;
    float flutter_cosine_increment_step_ = 0.0F;
    float wow_sine_phase_ = 0.0F;
    float wow_cosine_phase_ = 1.0F;
    float flutter_sine_phase_ = 0.0F;
    float flutter_cosine_phase_ = 1.0F;
    std::uint32_t normalization_counter_ = 0U;
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kXr1WowFlutterParameterDescriptors{{
        {"wow_rate_hz", "Wow rate", "Hz", EffectParameterKind::continuous,
         0.31F, 0.1F, 2.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"wow_depth_ms", "Wow depth", "ms", EffectParameterKind::continuous,
         0.25F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"flutter_rate_hz", "Flutter rate", "Hz",
         EffectParameterKind::continuous, 6.2F, 2.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled},
        {"flutter_depth_ms", "Flutter depth", "ms",
         EffectParameterKind::continuous, 0.10F, 0.0F, 0.5F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         0.25F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"smoothing_ms", "Control smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 1000.0F, 0.1F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::fixed, 0.0F,
          "Advanced host control; omitted from the current browser sliders.",
          {}, false},
    }};

inline constexpr EffectDescriptor kXr1WowFlutterDescriptor{
    Xr1WowFlutter::kStableId,
    "Wow Flutter",
    "modulation",
    "Modulation",
    kXr1WowFlutterParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(Xr1WowFlutter),
    10.0F,
    false,
    false,
    "Dry path is immediate; wet center is 2 ms. state_bytes is object-only; "
    "call memory_bytes() for the preallocated delay ring.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
xr1_wow_flutter_descriptor() noexcept {
    return kXr1WowFlutterDescriptor;
}

static_assert(!kXr1WowFlutterParameterDescriptors[5].editor_visible);

}  // namespace tabletfx
