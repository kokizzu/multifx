#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

// Project-authored, bass-oriented transient and tone shaping. This is a role
// neighbor for Zoom's B1on Defret label, not a fretless slide model or vendor
// DSP/sound match. It uses no pitch tracker, delay buffer, or fixed latency.
struct BassAttackSoftenerParameters {
    float sensitivity = 1.5F;
    float softening = 0.45F;
    float tone_hz = 4500.0F;
    float mix = 0.5F;
    float level_db = 0.0F;
    float smoothing_ms = 10.0F;
};

class BassAttackSoftener final : public Effect {
public:
    explicit BassAttackSoftener(
        float sample_rate = 48000.0F,
        BassAttackSoftenerParameters parameters = {}) noexcept;

    void configure(float sample_rate,
                   BassAttackSoftenerParameters parameters = {}) noexcept;
    void set_parameters(BassAttackSoftenerParameters parameters) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "bass-attack-softener";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] BassAttackSoftenerParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] float fixed_latency_ms() const noexcept { return 0.0F; }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct ChannelState {
        float fast_envelope = 0.0F;
        float slow_envelope = 0.0F;
        float tone_lowpass = 0.0F;
    };

    [[nodiscard]] BassAttackSoftenerParameters sanitize(
        BassAttackSoftenerParameters parameters) const noexcept;
    void update_targets() noexcept;
    void snap_to_targets() noexcept;
    void advance_controls() noexcept;

    float sample_rate_ = 48000.0F;
    BassAttackSoftenerParameters parameters_{};
    std::array<ChannelState, 2U> channels_{};
    float fast_attack_coefficient_ = 0.0F;
    float fast_release_coefficient_ = 0.0F;
    float slow_attack_coefficient_ = 0.0F;
    float slow_release_coefficient_ = 0.0F;
    float sensitivity_ = 1.5F;
    float sensitivity_target_ = 1.5F;
    float softening_ = 0.45F;
    float softening_target_ = 0.45F;
    float tone_coefficient_ = 0.445F;
    float tone_coefficient_target_ = 0.445F;
    float mix_ = 0.5F;
    float mix_target_ = 0.5F;
    float wet_gain_ = 1.0F;
    float wet_gain_target_ = 1.0F;
    float control_smoothing_coefficient_ = 0.0F;
    bool initialized_ = false;
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kBassAttackSoftenerParameterDescriptors{{
        {"sensitivity", "Sensitivity", "x", EffectParameterKind::continuous,
         1.5F, 0.25F, 4.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"softening", "Attack softening", "%", EffectParameterKind::continuous,
         0.45F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"tone_hz", "Tone", "Hz", EffectParameterKind::continuous,
         4500.0F, 800.0F, 18000.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction,
         0.45F, "Effective maximum is min(18,000 Hz, 0.45 x sample rate)."},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         0.5F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled},
        {"smoothing_ms", "Smoothing", "ms", EffectParameterKind::continuous,
         10.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kBassAttackSoftenerDescriptor{
    "bass-attack-softener",
    "Bass Attack Softener",
    "instrument-simulation",
    "Instrument simulation",
    kBassAttackSoftenerParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(BassAttackSoftener),
    5.0F,
    false,
    false,
    "Independent transient and tone state per input channel.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
bass_attack_softener_descriptor() noexcept {
    return kBassAttackSoftenerDescriptor;
}

static_assert(kBassAttackSoftenerDescriptor.stable_id == "bass-attack-softener");
static_assert(kBassAttackSoftenerDescriptor.parameters.size() == 6U);
static_assert(kBassAttackSoftenerDescriptor.state_bytes ==
              sizeof(BassAttackSoftener));
static_assert(kBassAttackSoftenerDescriptor.fixed_latency_frames == 0U);
static_assert(!kBassAttackSoftenerDescriptor.process_allocates);
static_assert(!kBassAttackSoftenerDescriptor.process_uses_locks);

} // namespace tabletfx
