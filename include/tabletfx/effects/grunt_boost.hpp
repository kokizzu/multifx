#pragma once

#include "tabletfx/effect_descriptor.hpp"
#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

struct GruntBoostParameters {
    float gain_db = 0.0F;
};

/*
 * Project-authored one-knob boost inspired by the Fender Tone Master Pro
 * Grunt Boost description. Fender documents low-end tightening and up to
 * +20 dB, but not the circuit, cutoff, parameter curve, or default. This
 * implementation uses a linear 0–20 dB gain control and a project-authored
 * one-pole high-pass whose cutoff rises linearly from 0 Hz at 0 dB (bypassed)
 * to 120 Hz at 20 dB. The cutoff and all processing choices are not vendor
 * settings or sound-parity claims. Gain and filter coefficient ramp over a
 * fixed project-authored 10 ms. The process path owns fixed-size state and
 * performs no allocation or locking.
 */
class GruntBoost final : public Effect {
public:
    static constexpr std::string_view kStableId = "grunt-boost-project-authored";
    static constexpr float kMaximumCutoffHz = 120.0F;
    static constexpr float kControlSmoothingMs = 10.0F;

    explicit GruntBoost(float sample_rate = 48000.0F,
                        GruntBoostParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   GruntBoostParameters parameters = {}) noexcept;
    void set_parameters(GruntBoostParameters parameters) noexcept;
    [[nodiscard]] GruntBoostParameters parameters() const noexcept {
        return parameters_;
    }
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] static GruntBoostParameters sanitize(
        GruntBoostParameters parameters) noexcept;
    void update_targets() noexcept;
    void retarget() noexcept;
    void snap_to_targets() noexcept;

    float sample_rate_ = 48000.0F;
    GruntBoostParameters parameters_{};
    float target_gain_ = 1.0F;
    float gain_step_ = 0.0F;
    float target_hpf_alpha_ = 1.0F;
    float hpf_alpha_step_ = 0.0F;
    std::array<float, 3> controls_{}; // current gain, HPF alpha, remaining frames
    std::array<float, 2> previous_input_{};
    std::array<float, 2> previous_output_{};
};

inline constexpr std::array<EffectParameterDescriptor, 1>
    kGruntBoostParameterDescriptors{{
        {"gain_db", "Boost", "dB", EffectParameterKind::continuous,
         0.0F, 0.0F, 20.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored gain range and mapping; Fender documents up to +20 dB."},
    }};

inline constexpr EffectDescriptor kGruntBoostDescriptor{
    GruntBoost::kStableId,
    "Grunt Boost (project-authored)",
    "drive",
    "Drive & fuzz",
    kGruntBoostParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(GruntBoost),
    GruntBoost::kControlSmoothingMs,
    false,
    false,
    "Mono and stereo input are supported; the project-authored filter state is per channel.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
grunt_boost_descriptor() noexcept {
    return kGruntBoostDescriptor;
}

static_assert(kGruntBoostParameterDescriptors.size() == 1U);
static_assert(kGruntBoostDescriptor.parameters.size() == 1U);
static_assert(kGruntBoostDescriptor.state_bytes == sizeof(GruntBoost));
static_assert(kGruntBoostDescriptor.fixed_latency_frames == 0U);
static_assert(!kGruntBoostDescriptor.process_allocates);
static_assert(!kGruntBoostDescriptor.process_uses_locks);
static_assert(kGruntBoostParameterDescriptors[0U].default_value ==
              GruntBoostParameters{}.gain_db);

} // namespace tabletfx
