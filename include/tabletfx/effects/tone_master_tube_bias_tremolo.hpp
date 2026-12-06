#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/delay_timing.hpp"
#include "tabletfx/effects/tremolo.hpp"

#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

struct ToneMasterTubeBiasTremoloParameters {
    // Fender documents Speed, Tap Division, Intensity, and Level for its
    // Tone Master Pro Tube Bias Tremolo, but not bounds or defaults. These
    // project-authored values are deliberately moderate starting points.
    float speed_hz = 4.0F;
    DelayDivision tap_division = DelayDivision::quarter;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    float intensity = 0.55F;
    float level_db = 0.0F;
};

// Project-authored zero-latency smooth amplitude tremolo with its own stable
// identity and documented control roles. It reuses the existing fixed-state
// sine Tremolo kernel; this is not Fender DSP, settings, or sound parity.
// Numeric bounds/defaults and the 10 ms control ramp are project choices.
class ToneMasterTubeBiasTremolo final : public Effect {
public:
    static constexpr std::size_t kFixedLatencyFrames = 0U;

    explicit ToneMasterTubeBiasTremolo(
        float sample_rate = 48000.0F,
        ToneMasterTubeBiasTremoloParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "tone-master-tube-bias-tremolo";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   ToneMasterTubeBiasTremoloParameters parameters) noexcept;
    void set_parameters(
        ToneMasterTubeBiasTremoloParameters parameters) noexcept;
    void set_speed_hz(float speed_hz) noexcept;
    void set_tap_division(DelayDivision division) noexcept;
    void set_tempo_sync(bool enabled, float bpm,
                        DelayDivision division) noexcept;
    void set_intensity(float intensity) noexcept;
    void set_level_db(float level_db) noexcept;

    [[nodiscard]] ToneMasterTubeBiasTremoloParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float effective_speed_hz() const noexcept {
        return modulator_.effective_rate_hz();
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumSpeedHz = 0.05F;
    static constexpr float kMaximumSpeedHz = 20.0F;
    static constexpr float kMinimumBpm = 30.0F;
    static constexpr float kMaximumBpm = 300.0F;
    static constexpr float kMinimumLevelDb = -24.0F;
    static constexpr float kMaximumLevelDb = 12.0F;
    static constexpr float kControlSmoothingMs = 10.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static DelayDivision sanitize_division(
        DelayDivision division) noexcept;
    [[nodiscard]] static float beats_for_division(
        DelayDivision division) noexcept;
    void retarget_level() noexcept;

    float sample_rate_ = 48000.0F;
    ToneMasterTubeBiasTremoloParameters parameters_{};
    Tremolo modulator_{};
    float current_level_gain_ = 1.0F;
    float target_level_gain_ = 1.0F;
    float level_ramp_step_ = 0.0F;
    std::size_t level_ramp_remaining_ = 0U;
};

} // namespace tabletfx
