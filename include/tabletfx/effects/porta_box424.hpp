#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// These controls follow the names in Line 6 Stadium firmware 1.4 release
// notes. All numeric ranges/defaults below are project-authored because Line 6
// does not publish numeric settings for this model.
// https://kb.line6.com/helix-stadium-1-4-release-notes
struct PortaBox424Parameters {
    float gain1_db = 8.0F;
    float gain2_db = 4.0F;
    float bass_db = 0.0F;
    float treble_db = 0.0F;
    float level_db = 0.0F;
};

// Low-cost, project-authored two-stage soft-clipping effect. It is informed by
// the documented control roles (input trim, second-stage level, bass, treble,
// output level); it does not claim to reproduce the PortaBox/JHS/Tascam circuit
// or the Stadium sound. Processing is allocation-free and has no explicit
// delay line. The tone shelves use short one-pole state per channel; their
// frequency-dependent phase response is part of the tone shaping.
class PortaBox424 final : public Effect {
public:
    explicit PortaBox424(float sample_rate = 48000.0F,
                         PortaBox424Parameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "porta-box424";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    // configure() resets filter history and applies its parameters immediately.
    // set_parameters() preserves filter history and ramps controls over the
    // fixed, project-authored 8 ms transition.
    void configure(float sample_rate,
                   PortaBox424Parameters parameters) noexcept;
    void set_parameters(PortaBox424Parameters parameters) noexcept;

    [[nodiscard]] PortaBox424Parameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] static PortaBox424Parameters sanitize(
        PortaBox424Parameters parameters) noexcept;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumGainDb = 0.0F;
    static constexpr float kMaximumGainDb = 36.0F;
    static constexpr float kMinimumToneDb = -12.0F;
    static constexpr float kMaximumToneDb = 12.0F;
    static constexpr float kMinimumLevelDb = -24.0F;
    static constexpr float kMaximumLevelDb = 12.0F;
    static constexpr float kControlSmoothingMs = 8.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static float db_to_linear(float decibels) noexcept;
    [[nodiscard]] static float one_pole_alpha(float cutoff_hz,
                                               float sample_rate) noexcept;
    [[nodiscard]] static float saturate(float input) noexcept;
    void set_target_gains(bool immediate) noexcept;
    void advance_gains() noexcept;

    float sample_rate_ = 48000.0F;
    float stage_alpha_ = 0.0F;
    float bass_alpha_ = 0.0F;
    float treble_alpha_ = 0.0F;
    PortaBox424Parameters parameters_{};

    float gain1_ = 0.0F;
    float gain1_target_ = 0.0F;
    float gain1_step_ = 0.0F;
    float gain2_ = 0.0F;
    float gain2_target_ = 0.0F;
    float gain2_step_ = 0.0F;
    float bass_gain_ = 1.0F;
    float bass_gain_target_ = 1.0F;
    float bass_gain_step_ = 0.0F;
    float treble_gain_ = 1.0F;
    float treble_gain_target_ = 1.0F;
    float treble_gain_step_ = 0.0F;
    float level_gain_ = 1.0F;
    float level_gain_target_ = 1.0F;
    float level_gain_step_ = 0.0F;
    std::size_t gain_ramp_remaining_ = 0;

    // Four one-pole memories per channel: two post-stage smoothing filters,
    // plus the low-frequency state used by the bass/treble shelves.
    std::array<float, 2> stage1_filter_{};
    std::array<float, 2> stage2_filter_{};
    std::array<float, 2> bass_filter_{};
    std::array<float, 2> treble_filter_{};
};

} // namespace tabletfx
