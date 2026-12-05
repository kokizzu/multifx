#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

// Project-authored control choices for an XR1 Mice Distortion / Pro Co RAT
// reference. XRecer's XR1 V1.1.0 manual does not publish this model's control
// table, numeric ranges/defaults, or DSP. These controls and processing are
// not an XR1 or Pro Co hardware emulation claim.
struct MiceDistortionParameters {
    float distortion = 0.35F; // project range 0..1
    float filter = 0.25F;     // project range 0..1; higher means darker
    float volume_db = 0.0F;   // project range -24..+12 dB
    float mix = 1.0F;         // project range 0..1; project-only blend
    float smoothing_ms = 10.0F; // project range 0..100 ms
};

// Project-authored gain, soft-clipping, and one-pole high-cut stage. Filter is
// intentionally reversed like the documented RAT control role: increasing it
// lowers the post-clipping cutoff. The dry mix path is immediate; processing
// adds no fixed latency and uses fixed per-channel state only.
class MiceDistortion final : public Effect {
public:
    static constexpr std::string_view kStableId = "mice-distortion";

    explicit MiceDistortion(
        float sample_rate = 48000.0F,
        MiceDistortionParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void set_parameters(MiceDistortionParameters parameters) noexcept;
    [[nodiscard]] MiceDistortionParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float filter_cutoff_hz() const noexcept {
        return target_filter_cutoff_hz_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] static MiceDistortionParameters sanitize(
        MiceDistortionParameters parameters) noexcept;

private:
    struct ChannelState {
        float filter_state = 0.0F;
    };

    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumFilterHz = 600.0F;
    static constexpr float kMaximumFilterHz = 18000.0F;
    static constexpr float kMaximumDriveGain = 36.0F;
    static constexpr float kMaximumInput = 16.0F;
    static constexpr float kMaximumSmoothingMs = 100.0F;
    static constexpr float kTwoPi = 6.28318530717958647692F;

    [[nodiscard]] static float cutoff_for_filter(float filter,
                                                  float sample_rate) noexcept;
    [[nodiscard]] static float low_pass_alpha(float cutoff_hz,
                                              float sample_rate) noexcept;
    [[nodiscard]] static float level_gain(float volume_db) noexcept;
    [[nodiscard]] static float clip(float sample) noexcept;
    [[nodiscard]] std::size_t ramp_length() const noexcept;
    void retarget() noexcept;
    void advance_ramp() noexcept;
    void snap_to_targets() noexcept;

    float sample_rate_ = 48000.0F;
    MiceDistortionParameters parameters_{};
    std::array<ChannelState, 2> channel_state_{};

    float target_drive_gain_ = 5.2875F;
    float target_filter_cutoff_hz_ = 9000.0F;
    float target_filter_alpha_ = 0.691F;
    float target_volume_gain_ = 1.0F;
    float target_mix_ = 1.0F;

    float drive_gain_ = 5.2875F;
    float filter_alpha_ = 0.691F;
    float volume_gain_ = 1.0F;
    float mix_ = 1.0F;

    float drive_gain_step_ = 0.0F;
    float filter_alpha_step_ = 0.0F;
    float volume_gain_step_ = 0.0F;
    float mix_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0;
};

inline constexpr std::array<EffectParameterDescriptor, 5>
    kMiceDistortionParameterDescriptors{{
        {"distortion", "Distortion", "%", EffectParameterKind::continuous,
         0.35F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored normalized control; XR1 publishes no range or default."},
        {"filter", "Filter", "%", EffectParameterKind::continuous,
         0.25F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored; higher values lower the high-cut frequency."},
        {"volume_db", "Volume", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored output range; XR1 publishes no numeric specification."},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         1.0F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-only dry/wet blend; not documented as an XR1 Mice control."},
        {"smoothing_ms", "Parameter smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-only parameter smoothing control."},
    }};

inline constexpr EffectDescriptor kMiceDistortionDescriptor{
    MiceDistortion::kStableId,
    "Mice Distortion",
    "drive",
    "Drive & fuzz",
    kMiceDistortionParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(MiceDistortion),
    10.0F,
    false,
    false,
    "Project-authored mono/stereo processing with independent fixed filter state per channel; not XR1 or RAT DSP parity.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
mice_distortion_descriptor() noexcept {
    return kMiceDistortionDescriptor;
}

static_assert(kMiceDistortionDescriptor.parameters.size() == 5U);
static_assert(kMiceDistortionDescriptor.state_bytes == sizeof(MiceDistortion));
static_assert(kMiceDistortionDescriptor.fixed_latency_frames == 0U);
static_assert(!kMiceDistortionDescriptor.process_allocates);
static_assert(!kMiceDistortionDescriptor.process_uses_locks);
static_assert(kMiceDistortionParameterDescriptors[0].default_value ==
              MiceDistortionParameters{}.distortion);
static_assert(kMiceDistortionParameterDescriptors[1].default_value ==
              MiceDistortionParameters{}.filter);
static_assert(kMiceDistortionParameterDescriptors[2].default_value ==
              MiceDistortionParameters{}.volume_db);
static_assert(kMiceDistortionParameterDescriptors[3].default_value ==
              MiceDistortionParameters{}.mix);
static_assert(kMiceDistortionParameterDescriptors[4].default_value ==
              MiceDistortionParameters{}.smoothing_ms);

} // namespace tabletfx
