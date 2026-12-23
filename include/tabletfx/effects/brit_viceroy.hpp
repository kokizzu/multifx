#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

enum class BritViceroyDiodeMode : std::uint8_t {
    symmetric = 0U,
    asymmetric = 1U,
};

struct BritViceroyParameters {
    float gain = 0.45F;
    BritViceroyDiodeMode diodes = BritViceroyDiodeMode::symmetric;
    float bass_db = 0.0F;
    float mid_db = 0.0F;
    float treble_db = 0.0F;
    float volume = 0.75F;
    float level_db = 0.0F;
};

// Project-authored drive, diode-symmetry selector, three-band tone control,
// and separate post-drive Volume/Level controls. Its rational clipper,
// thresholds, tone splits, ranges, and Volume-dependent low-pass response are
// project choices; this is not a Marshall Guv'nor or Line 6 DSP/sound claim.
class BritViceroy final : public Effect {
public:
    static constexpr std::string_view kStableId =
        "brit-viceroy-project-authored";

    explicit BritViceroy(float sample_rate = 48000.0F,
                         BritViceroyParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] BritViceroyParameters parameters() const noexcept {
        return parameters_;
    }

    void set_parameters(BritViceroyParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct ChannelState {
        float tone_low = 0.0F;
        float tone_high = 0.0F;
        float volume_low = 0.0F;
    };

    [[nodiscard]] static BritViceroyParameters sanitize(
        BritViceroyParameters parameters) noexcept;
    [[nodiscard]] static float db_to_gain(float db) noexcept;
    [[nodiscard]] static float low_pass_alpha(float cutoff_hz,
                                              float sample_rate) noexcept;
    [[nodiscard]] static float clip(float sample, float threshold) noexcept;
    void update_targets() noexcept;
    void retarget() noexcept;
    void advance_ramp() noexcept;
    void snap_to_targets() noexcept;

    float sample_rate_ = 48000.0F;
    float bass_split_alpha_ = 0.0258F;
    float treble_split_alpha_ = 0.2606F;
    BritViceroyParameters parameters_{};
    std::array<float, 8U> controls_{};
    std::array<float, 8U> targets_{};
    std::array<float, 8U> steps_{};
    std::uint32_t ramp_remaining_ = 0U;
    std::array<ChannelState, 2U> channel_state_{};
};

inline constexpr std::array<EffectParameterDescriptor, 7U>
    kBritViceroyParameterDescriptors{{
        {"gain", "Gain", "%", EffectParameterKind::continuous,
         0.45F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored normalized drive; Stadium numeric range/default are unpublished."},
        {"diodes", "Diodes", "", EffectParameterKind::choice,
         0.0F, 0.0F, 1.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project symmetric/asymmetric clipping modes; exact Stadium choices and circuit are unpublished."},
        {"bass_db", "Bass", "dB", EffectParameterKind::continuous,
         0.0F, -12.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored low-band gain range."},
        {"mid_db", "Mid", "dB", EffectParameterKind::continuous,
         0.0F, -12.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored mid-band gain range."},
        {"treble_db", "Treble", "dB", EffectParameterKind::continuous,
         0.0F, -12.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored high-band gain range."},
        {"volume", "Volume", "%", EffectParameterKind::continuous,
         0.75F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored post-drive level plus a low-pass strongest near mid-position."},
        {"level_db", "Level", "dB", EffectParameterKind::continuous,
         0.0F, -24.0F, 12.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::fixed, 0.0F,
         "Project-authored block output trim after Volume; does not change tone."},
    }};

inline constexpr EffectDescriptor kBritViceroyDescriptor{
    BritViceroy::kStableId,
    "Brit Viceroy (project-authored)",
    "drive",
    "Drive & fuzz",
    kBritViceroyParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(BritViceroy),
    5.0F,
    false,
    false,
    "Project-authored mono/stereo clipping and tone stages with fixed per-channel state; no Line 6 or Marshall DSP/sound parity.",
};

static_assert(kBritViceroyDescriptor.parameters.size() == 7U);
static_assert(kBritViceroyDescriptor.state_bytes == sizeof(BritViceroy));
static_assert(kBritViceroyDescriptor.fixed_latency_frames == 0U);
static_assert(!kBritViceroyDescriptor.process_allocates);
static_assert(!kBritViceroyDescriptor.process_uses_locks);

} // namespace tabletfx
