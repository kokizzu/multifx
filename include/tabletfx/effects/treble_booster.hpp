#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

struct TrebleBoosterParameters {
    float cutoff_hz = 500.0F;
    float boost_db = 6.0F;
    float level_db = 0.0F;
    float mix = 1.0F;
    float smoothing_ms = 10.0F;
};

// Project-authored one-pole high-pass followed by linear boost and dry/wet
// mixing. This is not an analog circuit model and adds no fixed latency.
class TrebleBooster final : public Effect {
public:
    static constexpr std::string_view kStableId = "treble-booster";

    explicit TrebleBooster(float sample_rate = 48000.0F,
                           TrebleBoosterParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] TrebleBoosterParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float cutoff_hz() const noexcept { return parameters_.cutoff_hz; }
    [[nodiscard]] float boost_db() const noexcept { return parameters_.boost_db; }
    [[nodiscard]] float level_db() const noexcept { return parameters_.level_db; }
    [[nodiscard]] float mix() const noexcept { return parameters_.mix; }
    [[nodiscard]] float smoothing_ms() const noexcept {
        return parameters_.smoothing_ms;
    }

    void configure(TrebleBoosterParameters parameters) noexcept;
    void set_cutoff_hz(float cutoff_hz) noexcept;
    void set_boost_db(float boost_db) noexcept;
    void set_level_db(float level_db) noexcept;
    void set_mix(float mix) noexcept;
    void set_smoothing_ms(float smoothing_ms) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct ChannelState {
        float previous_input = 0.0F;
        float previous_output = 0.0F;
    };

    [[nodiscard]] static TrebleBoosterParameters sanitize(
        TrebleBoosterParameters parameters) noexcept;
    void update_targets() noexcept;
    void retarget() noexcept;
    void snap_to_targets() noexcept;
    void advance_ramp() noexcept;

    float sample_rate_ = 48000.0F;
    TrebleBoosterParameters parameters_{};
    float target_alpha_ = 0.0F;
    float alpha_step_ = 0.0F;
    float target_boost_gain_ = 1.99526231F;
    float boost_gain_step_ = 0.0F;
    float target_level_gain_ = 1.0F;
    float level_gain_step_ = 0.0F;
    float target_mix_ = 1.0F;
    float mix_step_ = 0.0F;
    std::array<float, 5> controls_{}; // alpha, boost, level, mix, remaining frames
    std::array<ChannelState, 2> channel_states_{};
};

inline constexpr std::array<EffectParameterDescriptor, 5>
    kTrebleBoosterParameterDescriptors{{
        {"cutoff_hz", "Cutoff", "Hz", EffectParameterKind::continuous,
         500.0F, 200.0F, 1800.0F, 10.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored one-pole high-pass cutoff; not a vendor control range."},
        {"boost_db", "Boost", "dB", EffectParameterKind::continuous,
         6.0F, 0.0F, 18.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored linear gain range; no saturation or circuit emulation."},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored output trim range."},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         1.0F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored dry/wet blend."},
        {"smoothing_ms", "Parameter smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored control-ramp duration."},
    }};

inline constexpr EffectDescriptor kTrebleBoosterDescriptor{
    TrebleBooster::kStableId,
    "Treble Booster (project-authored)",
    "drive",
    "Drive & fuzz",
    kTrebleBoosterParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(TrebleBooster),
    TrebleBoosterParameters{}.smoothing_ms,
    false,
    false,
    "Supports mono and stereo with independent fixed one-pole state per channel; other channel layouts are left unchanged.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
treble_booster_descriptor() noexcept {
    return kTrebleBoosterDescriptor;
}

static_assert(kTrebleBoosterDescriptor.parameters.size() == 5U);
static_assert(kTrebleBoosterDescriptor.state_bytes == sizeof(TrebleBooster));
static_assert(kTrebleBoosterDescriptor.fixed_latency_frames == 0U);
static_assert(!kTrebleBoosterDescriptor.process_allocates);
static_assert(!kTrebleBoosterDescriptor.process_uses_locks);
static_assert(kTrebleBoosterParameterDescriptors[0U].default_value ==
              TrebleBoosterParameters{}.cutoff_hz);
static_assert(kTrebleBoosterParameterDescriptors[1U].default_value ==
              TrebleBoosterParameters{}.boost_db);
static_assert(kTrebleBoosterParameterDescriptors[2U].default_value ==
              TrebleBoosterParameters{}.level_db);
static_assert(kTrebleBoosterParameterDescriptors[3U].default_value ==
              TrebleBoosterParameters{}.mix);
static_assert(kTrebleBoosterParameterDescriptors[4U].default_value ==
              TrebleBoosterParameters{}.smoothing_ms);

} // namespace tabletfx
