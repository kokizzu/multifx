#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// Project-authored fast, stereo-linked gate. It uses a direct peak detector,
// hysteresis, and a short gain ramp to avoid adding lookahead latency or
// discontinuous sample changes. The controls and defaults are project choices;
// this class does not claim to reproduce a commercial gate's settings or DSP.
struct FastHardGateParameters {
    float threshold_db = -55.0F;
    float floor_db = -96.0F;
    float hysteresis_db = 4.0F;
    float attack_ms = 0.2F;
    float hold_ms = 35.0F;
    float release_ms = 30.0F;
};

class FastHardGate final : public Effect {
public:
    static constexpr std::string_view kStableId = "fast-hard-gate";

    explicit FastHardGate(float sample_rate = 48000.0F,
                          FastHardGateParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   FastHardGateParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_with_detector(std::span<float> interleaved,
                               std::uint16_t channels,
                               std::span<const float> detector,
                               std::uint16_t detector_channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] FastHardGateParameters parameters() const noexcept {
        return parameters_;
    }

private:
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      std::span<const float> detector,
                      std::uint16_t detector_channels,
                      bool use_external_detector) noexcept;

    float sample_rate_ = 48000.0F;
    FastHardGateParameters parameters_{};
    float open_threshold_ = 0.0F;
    float close_threshold_ = 0.0F;
    float floor_gain_ = 0.0F;
    float attack_coefficient_ = 0.0F;
    float release_coefficient_ = 0.0F;
    float gain_ = 0.0F;
    std::size_t hold_duration_samples_ = 0;
    std::size_t hold_remaining_samples_ = 0;
    bool open_ = false;
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kFastHardGateParameterDescriptors{{
        {"threshold_db", "Threshold", "dB", EffectParameterKind::continuous,
         -55.0F, -120.0F, 0.0F, 0.1F, EffectParameterSmoothing::immediate},
        {"floor_db", "Closed floor", "dB", EffectParameterKind::continuous,
         -96.0F, -120.0F, 0.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::minimum_of_fixed_and_parameter, 0.0F,
         "Effective maximum is the Threshold value.", "threshold_db"},
        {"hysteresis_db", "Hysteresis", "dB",
         EffectParameterKind::continuous, 4.0F, 0.0F, 24.0F, 0.1F,
         EffectParameterSmoothing::immediate},
        {"attack_ms", "Attack", "ms", EffectParameterKind::continuous,
         0.2F, 0.05F, 100.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"hold_ms", "Hold", "ms", EffectParameterKind::continuous,
         35.0F, 0.0F, 5000.0F, 1.0F,
         EffectParameterSmoothing::immediate},
        {"release_ms", "Release", "ms", EffectParameterKind::continuous,
         30.0F, 0.5F, 1000.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled},
    }};

inline constexpr EffectDescriptor kFastHardGateDescriptor{
    FastHardGate::kStableId,
    "Fast Hard Gate",
    "dynamics",
    "Dynamics",
    kFastHardGateParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(FastHardGate),
    0.0F,
    false,
    false,
    "All channels share one peak detector and gain envelope.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
fast_hard_gate_descriptor() noexcept {
    return kFastHardGateDescriptor;
}

static_assert(kFastHardGateDescriptor.stable_id == FastHardGate::kStableId);
static_assert(kFastHardGateDescriptor.parameters.size() == 6U);
static_assert(kFastHardGateDescriptor.state_bytes == sizeof(FastHardGate));
static_assert(kFastHardGateDescriptor.fixed_latency_frames == 0U);
static_assert(!kFastHardGateDescriptor.process_allocates);
static_assert(!kFastHardGateDescriptor.process_uses_locks);
static_assert(kFastHardGateParameterDescriptors[1].maximum_rule ==
              EffectParameterMaximumRule::minimum_of_fixed_and_parameter);
static_assert(kFastHardGateParameterDescriptors[1].maximum_parameter_key ==
              "threshold_db");
static_assert(kFastHardGateParameterDescriptors[0].default_value ==
              FastHardGateParameters{}.threshold_db);
static_assert(kFastHardGateParameterDescriptors[1].default_value ==
              FastHardGateParameters{}.floor_db);
static_assert(kFastHardGateParameterDescriptors[2].default_value ==
              FastHardGateParameters{}.hysteresis_db);
static_assert(kFastHardGateParameterDescriptors[3].default_value ==
              FastHardGateParameters{}.attack_ms);
static_assert(kFastHardGateParameterDescriptors[4].default_value ==
              FastHardGateParameters{}.hold_ms);
static_assert(kFastHardGateParameterDescriptors[5].default_value ==
              FastHardGateParameters{}.release_ms);

} // namespace tabletfx
