#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// Project-authored, threshold-triggered noise burst. This is a functional
// pick-triggered effect role and does not reproduce any vendor waveform.
struct PickBurstParameters {
    float threshold_db = -24.0F;
    float decay_ms = 260.0F;
    float power = 0.35F;
    float tone_hz = 3000.0F;
    float mix = 0.2F;
    float level_db = -6.0F;
};

class PickBurst final : public Effect {
public:
    explicit PickBurst(float sample_rate = 48000.0F,
                       PickBurstParameters parameters = {}) noexcept;

    void configure(float sample_rate,
                   PickBurstParameters parameters = {}) noexcept;
    void set_parameters(PickBurstParameters parameters) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "pick-burst";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] PickBurstParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float fixed_latency_ms() const noexcept { return 0.0F; }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] PickBurstParameters sanitize(
        PickBurstParameters parameters) const noexcept;
    void update_coefficients() noexcept;
    [[nodiscard]] float next_noise() noexcept;

    float sample_rate_ = 48000.0F;
    PickBurstParameters parameters_{};
    float threshold_ = 0.0630957F;
    float rearm_threshold_ = 0.0220835F;
    float decay_coefficient_ = 0.99992F;
    float tone_coefficient_ = 0.322F;
    float wet_gain_ = 0.501187F;
    float burst_envelope_ = 0.0F;
    float tone_state_ = 0.0F;
    std::uint32_t rearm_samples_ = 576U;
    std::uint32_t quiet_samples_ = 0U;
    std::uint32_t random_state_ = 0x6D2B79F5U;
    bool armed_ = true;
};

inline constexpr std::array<EffectParameterDescriptor, 6>
    kPickBurstParameterDescriptors{{
        {"threshold_db", "Pick threshold", "dBFS",
         EffectParameterKind::continuous, -24.0F, -48.0F, -6.0F, 0.1F,
         EffectParameterSmoothing::immediate},
        {"decay_ms", "Burst decay", "ms", EffectParameterKind::continuous,
         260.0F, 80.0F, 1200.0F, 1.0F,
         EffectParameterSmoothing::immediate},
        {"power", "Burst power", "%", EffectParameterKind::continuous,
         0.35F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::immediate},
        {"tone_hz", "Burst tone", "Hz", EffectParameterKind::continuous,
         3000.0F, 300.0F, 12000.0F, 1.0F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction,
         0.45F, "Effective maximum is min(12,000 Hz, 0.45 x sample rate)."},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         0.2F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::immediate},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         -6.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kPickBurstDescriptor{
    "pick-burst",
    "Pick Burst",
    "special",
    "Special",
    kPickBurstParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(PickBurst),
    5.0F,
    false,
    false,
    "Stereo input uses a linked peak trigger and a centered generated burst.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
pick_burst_descriptor() noexcept {
    return kPickBurstDescriptor;
}

static_assert(kPickBurstDescriptor.stable_id == "pick-burst");

} // namespace tabletfx
