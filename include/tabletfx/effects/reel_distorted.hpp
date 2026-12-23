#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

struct ReelDistortedParameters {
    float saturation = 0.24F;
    float tape_speed = 0.55F;
    float texture = 0.4F;
    float low_cut_hz = 0.0F;
    float high_cut = 0.0F;
    float level_db = 0.0F;
};

// Project-authored tape-colour drive with a rational soft clip and fixed
// one-pole filtering. Its controls reflect documented role names only; it is
// not an emulation of the Helix Stadium Reel Distorted circuit or DSP.
class ReelDistorted final : public Effect {
public:
    static constexpr std::string_view kStableId =
        "reel-distorted-project-authored";

    explicit ReelDistorted(float sample_rate = 48000.0F,
                           ReelDistortedParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] ReelDistortedParameters parameters() const noexcept {
        return parameters_;
    }

    void configure(ReelDistortedParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct ChannelState {
        float texture_low = 0.0F;
        float low_cut_low = 0.0F;
        float speed_low = 0.0F;
        float high_cut_low = 0.0F;
    };

    [[nodiscard]] static ReelDistortedParameters sanitize(
        ReelDistortedParameters parameters) noexcept;
    void update_targets() noexcept;
    void retarget() noexcept;
    void snap_to_targets() noexcept;
    void advance_ramp() noexcept;

    float sample_rate_ = 48000.0F;
    float texture_alpha_ = 0.0F;
    ReelDistortedParameters parameters_{};
    std::array<float, 6> controls_{};
    std::array<float, 6> targets_{};
    std::array<float, 6> steps_{};
    std::uint32_t ramp_remaining_ = 0U;
    std::array<ChannelState, 2> channel_states_{};
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kReelDistortedParameterDescriptors{{
        {"saturation", "Saturation", "%", EffectParameterKind::continuous,
         0.24F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored rational soft-clip amount; not a Line 6 circuit or control-range claim."},
        {"tape_speed", "Tape Speed", "%", EffectParameterKind::continuous,
         0.55F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored bandwidth mapping inspired by the documented filtering role; exact vendor transfer is not published."},
        {"texture", "Texture", "%", EffectParameterKind::continuous,
         0.4F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored pre-saturation high-band emphasis; inactive when Saturation is zero."},
        {"low_cut_hz", "Low Cut", "Hz", EffectParameterKind::continuous,
         0.0F, 0.0F, 300.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored one-pole high-pass; zero bypasses this filter."},
        {"high_cut", "High Cut", "%", EffectParameterKind::continuous,
         0.0F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored one-pole low-pass amount; zero bypasses this filter."},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored post-filter output trim."},
    }};

inline constexpr EffectDescriptor kReelDistortedDescriptor{
    ReelDistorted::kStableId,
    "Reel Distorted (project-authored)",
    "drive",
    "Drive & fuzz",
    kReelDistortedParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(ReelDistorted),
    5.0F,
    false,
    false,
    "Project-authored soft saturation and one-pole filters; independent fixed mono/stereo state, no vendor DSP claim.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
reel_distorted_descriptor() noexcept {
    return kReelDistortedDescriptor;
}

static_assert(kReelDistortedDescriptor.parameters.size() == 6U);
static_assert(kReelDistortedDescriptor.state_bytes == sizeof(ReelDistorted));
static_assert(kReelDistortedDescriptor.fixed_latency_frames == 0U);
static_assert(!kReelDistortedDescriptor.process_allocates);
static_assert(!kReelDistortedDescriptor.process_uses_locks);

} // namespace tabletfx
