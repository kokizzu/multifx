#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

struct GreerLightspeedParameters {
    // Project-authored controls. Greer's manual publishes roles, not ranges.
    float drive = 0.25F;
    float freq = 0.5F;
    float loudness_db = 0.0F;
    float smoothing_ms = 10.0F;
};

/*
 * Project-authored light overdrive guided by the Greer Lightspeed control
 * roles documented in the licensed Greer manual used by Fender Tone Master
 * Pro firmware v1.8.85 and later. The project uses a bounded rational soft
 * clipper, a complementary first-order tone tilt, and output gain. Numerical
 * ranges, defaults, topology, DSP cost, and sound are project choices; no
 * Greer or Fender algorithm/settings/sound parity is claimed.
 *
 * State is fixed-size, added latency is zero, and process() allocates nothing.
 */
class GreerLightspeed final : public Effect {
public:
    static constexpr std::string_view kStableId =
        "greer-lightspeed-project-authored";

    explicit GreerLightspeed(
        float sample_rate = 48000.0F,
        GreerLightspeedParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   GreerLightspeedParameters parameters) noexcept;
    void set_parameters(GreerLightspeedParameters parameters) noexcept;
    [[nodiscard]] GreerLightspeedParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }

private:
    [[nodiscard]] static GreerLightspeedParameters sanitize(
        GreerLightspeedParameters parameters) noexcept;
    void update_targets() noexcept;

    float sample_rate_ = 48000.0F;
    float smoothing_alpha_ = 1.0F;
    GreerLightspeedParameters parameters_{};
    // Current controls are Drive gain, high-band gain, Loudness gain, and
    // one-pole tone alpha. Keeping the ramp state contiguous supports the
    // optional Goose C kernel without callback allocation.
    std::array<float, 4U> current_controls_{};
    std::array<float, 4U> target_controls_{};
    std::array<float, 2U> lowpass_state_{};
};

inline constexpr std::array<EffectParameterDescriptor, 4U>
    kGreerLightspeedParameterDescriptors{{
        {"drive", "Drive", "%", EffectParameterKind::continuous,
         0.25F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored scale; Greer publishes the control role only."},
        {"freq", "Freq", "%", EffectParameterKind::continuous,
         0.5F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored scale; center is flat and clockwise is brighter."},
        {"loudness_db", "Loudness", "dB", EffectParameterKind::continuous,
         0.0F, -12.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored range; Greer publishes the output-volume role."},
        {"smoothing_ms", "Parameter smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 100.0F, 0.1F,
         EffectParameterSmoothing::immediate,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored control time constant; not a vendor parameter."},
    }};

inline constexpr EffectDescriptor kGreerLightspeedDescriptor{
    GreerLightspeed::kStableId,
    "Lightspeed · project-authored",
    "drive",
    "Drive & fuzz",
    kGreerLightspeedParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(GreerLightspeed),
    10.0F,
    false,
    false,
    "Project-authored overdrive guided by Lightspeed control roles; no vendor DSP or sound parity.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
greer_lightspeed_descriptor() noexcept {
    return kGreerLightspeedDescriptor;
}

static_assert(kGreerLightspeedDescriptor.parameters.size() == 4U);
static_assert(kGreerLightspeedDescriptor.state_bytes == sizeof(GreerLightspeed));
static_assert(kGreerLightspeedDescriptor.fixed_latency_frames == 0U);
static_assert(!kGreerLightspeedDescriptor.process_allocates);
static_assert(!kGreerLightspeedDescriptor.process_uses_locks);
static_assert(kGreerLightspeedParameterDescriptors[0U].default_value ==
              GreerLightspeedParameters{}.drive);
static_assert(kGreerLightspeedParameterDescriptors[1U].default_value ==
              GreerLightspeedParameters{}.freq);
static_assert(kGreerLightspeedParameterDescriptors[2U].default_value ==
              GreerLightspeedParameters{}.loudness_db);
static_assert(kGreerLightspeedParameterDescriptors[3U].default_value ==
              GreerLightspeedParameters{}.smoothing_ms);

} // namespace tabletfx
