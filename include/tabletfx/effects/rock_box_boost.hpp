#pragma once

#include "tabletfx/effect_descriptor.hpp"
#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

struct RockBoxBoostParameters {
    // Project-authored bounds. Line 6 does not publish ranges or defaults.
    float boost_db = 0.0F;
    float level_db = 0.0F;
    float smoothing_ms = 10.0F;
};

/*
 * Project-authored gain stage guided by the Line 6 Helix Stadium Rock Box
 * Boost control descriptions: Boost sets the boost-circuit output and Level
 * sets the block output. Stadium firmware 1.4 lists it as a mono/stereo model
 * based on the Z.Vex Box of Rock boost circuit. Line 6 publishes no numeric
 * bounds, defaults, or DSP topology. This implementation uses two cascaded
 * linear gains with independently smoothed controls; all values and processing
 * are project choices and do not claim Line 6 or Z.Vex settings or sound parity.
 *
 * State is fixed-size and process() performs no allocation.
 * Source: https://kb.line6.com/helix-stadium-1-4-release-notes
 */
class RockBoxBoost final : public Effect {
public:
    static constexpr std::string_view kStableId = "rock-box-boost";

    explicit RockBoxBoost(float sample_rate = 48000.0F,
                          RockBoxBoostParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   RockBoxBoostParameters parameters) noexcept;
    void set_parameters(RockBoxBoostParameters parameters) noexcept;
    [[nodiscard]] RockBoxBoostParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] static RockBoxBoostParameters sanitize(
        RockBoxBoostParameters parameters) noexcept;
    [[nodiscard]] static float db_to_gain(float db) noexcept;
    [[nodiscard]] std::size_t ramp_length() const noexcept;
    void retarget() noexcept;
    void advance_ramp() noexcept;
    void snap_to_targets() noexcept;

    float sample_rate_ = 48000.0F;
    RockBoxBoostParameters parameters_{};
    float smoothing_ms_ = 10.0F;
    float target_boost_gain_ = 1.0F;
    float target_level_gain_ = 1.0F;
    float boost_gain_ = 1.0F;
    float level_gain_ = 1.0F;
    float boost_gain_step_ = 0.0F;
    float level_gain_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;
};

inline constexpr std::array<EffectParameterDescriptor, 3>
    kRockBoxBoostParameterDescriptors{{
        {"boost_db", "Boost", "dB", EffectParameterKind::continuous,
         0.0F, 0.0F, 24.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored range; Line 6 documents the control role, not bounds."},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored range; Line 6 documents the control role, not bounds."},
        {"smoothing_ms", "Parameter smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 1000.0F, 1.0F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored control; not a Stadium parameter."},
    }};

inline constexpr EffectDescriptor kRockBoxBoostDescriptor{
    RockBoxBoost::kStableId,
    "Rock Box Boost",
    "drive",
    "Drive & fuzz",
    kRockBoxBoostParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(RockBoxBoost),
    10.0F,
    false,
    false,
    "Mono and stereo input are supported; both channels share one gain ramp.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
rock_box_boost_descriptor() noexcept {
    return kRockBoxBoostDescriptor;
}

static_assert(kRockBoxBoostDescriptor.parameters.size() == 3U);
static_assert(kRockBoxBoostDescriptor.state_bytes == sizeof(RockBoxBoost));
static_assert(kRockBoxBoostDescriptor.fixed_latency_frames == 0U);
static_assert(!kRockBoxBoostDescriptor.process_allocates);
static_assert(!kRockBoxBoostDescriptor.process_uses_locks);
static_assert(kRockBoxBoostParameterDescriptors[0].default_value ==
              RockBoxBoostParameters{}.boost_db);
static_assert(kRockBoxBoostParameterDescriptors[1].default_value ==
              RockBoxBoostParameters{}.level_db);
static_assert(kRockBoxBoostParameterDescriptors[2].default_value ==
              RockBoxBoostParameters{}.smoothing_ms);

} // namespace tabletfx
