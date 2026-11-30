#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

// Project-authored control choices. Fender's Tone Master Pro Model Guide
// v1.1.100 lists Sustain, Level, Tone, Blend, and Mids for its Big Green/Big
// Horn Fuzz models, but does not provide numeric ranges/defaults or DSP.
// These values therefore describe this processor only.
struct MuffFuzzParameters {
    float sustain = 0.65F;       // Project drive amount, [0, 1].
    float level_db = 0.0F;       // Project output level, [-24, +12] dB.
    float tone = 0.5F;           // Project low-pass position, [0, 1].
    float clean_blend = 0.0F;    // Project dry-signal amount, [0, 1].
    float mids = 0.5F;           // Project mid gain, [0, 1]; 0.5 is neutral.
};

// Lightweight project-authored fuzz using two smooth clipping stages, a
// project tone low-pass, a broad mid band, and a clean/fuzz blend. It does not
// reproduce a Fender, Big Muff, or other commercial circuit or sound. All
// storage is fixed in the object, and process() performs no allocations.
class MuffFuzz final : public Effect {
public:
    explicit MuffFuzz(float sample_rate = 48000.0F,
                      MuffFuzzParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "muff-fuzz";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] const MuffFuzzParameters& parameters() const noexcept {
        return parameters_;
    }

    void configure(MuffFuzzParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kMaximumChannels = 2U;
    static constexpr float kControlSmoothingMs = 10.0F;
    static constexpr float kMaximumInputMagnitude = 1000000.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static float low_pass_alpha(float cutoff_hz,
                                              float sample_rate) noexcept;
    [[nodiscard]] static float tone_alpha(float tone,
                                         float sample_rate) noexcept;
    [[nodiscard]] static float db_to_gain(float level_db) noexcept;
    [[nodiscard]] static float soft_clip(float sample) noexcept;
    void retarget() noexcept;
    void advance_controls() noexcept;

    float sample_rate_ = 48000.0F;
    MuffFuzzParameters parameters_{};

    float target_drive_ = 16.6F;
    float drive_ = 16.6F;
    float drive_step_ = 0.0F;
    float target_second_stage_gain_ = 1.22F;
    float second_stage_gain_ = 1.22F;
    float second_stage_gain_step_ = 0.0F;
    float target_tone_alpha_ = 0.28F;
    float tone_alpha_ = 0.28F;
    float tone_alpha_step_ = 0.0F;
    float target_level_gain_ = 1.0F;
    float level_gain_ = 1.0F;
    float level_gain_step_ = 0.0F;
    float target_clean_blend_ = 0.0F;
    float clean_blend_ = 0.0F;
    float clean_blend_step_ = 0.0F;
    float low_mid_alpha_ = 0.031F;
    float high_mid_alpha_ = 0.18F;
    float target_mids_gain_ = 1.0F;
    float mids_gain_ = 1.0F;
    float mids_gain_step_ = 0.0F;
    std::size_t ramp_total_ = 480U;
    std::size_t ramp_remaining_ = 0U;

    std::array<float, kMaximumChannels> tone_state_{};
    std::array<float, kMaximumChannels> low_mid_state_{};
    std::array<float, kMaximumChannels> high_mid_state_{};
};

} // namespace tabletfx
