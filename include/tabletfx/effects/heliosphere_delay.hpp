#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx::effects {

// Line 6 documents the control roles, but not numeric ranges or defaults.
// These values and the DSP response are project-authored, not model parity.
struct HeliosphereDelayParameters {
    float time_ms = 380.0F;
    float feedback = 0.35F;
    float rate_hz = 0.5F;
    float depth_ms = 1.0F;
    float mix = 0.25F;
    float level_db = 0.0F;
    float scale = 0.70F;
    float reverb_mix = 0.30F;
    float reverb_decay_seconds = 2.4F;
    float headroom_db = 0.0F;
    bool trails = true;
};

// Delay/reverb processor with the reverb placed inside the delay feedback
// path. Storage is prepared by the constructor; processing does not allocate.
// The direct dry path has no fixed algorithmic latency.
class HeliosphereDelay final : public tabletfx::Effect {
public:
    explicit HeliosphereDelay(
        float sample_rate = 48000.0F,
        std::uint16_t channels = 2,
        HeliosphereDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "heliosphere-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::size_t fixed_latency_frames() const noexcept { return 0U; }
    [[nodiscard]] std::size_t maximum_delay_frames() const noexcept {
        return delay_capacity_frames_ > 0U ? delay_capacity_frames_ - 2U : 0U;
    }
    [[nodiscard]] std::uint16_t configured_channels() const noexcept {
        return channels_;
    }
    [[nodiscard]] HeliosphereDelayParameters parameters() const noexcept {
        return parameters_;
    }

    void configure(HeliosphereDelayParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct DelayLine {
        std::vector<float> samples;
        std::size_t write_index = 0U;
    };

    struct ReverbChannel {
        std::array<DelayLine, 4> combs;
        std::array<DelayLine, 2> allpasses;
        std::array<float, 4> comb_damping{};
        std::array<float, 4> comb_feedback{};
    };

    [[nodiscard]] float read_delay(std::uint16_t channel,
                                   float delay_frames) const noexcept;
    [[nodiscard]] float process_reverb(std::uint16_t channel,
                                       float input) noexcept;
    [[nodiscard]] float advance_sample(std::uint16_t channel,
                                       float input) noexcept;
    void clear_reverb() noexcept;
    void update_reverb_coefficients() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2U;
    std::size_t delay_capacity_frames_ = 0U;
    std::vector<float> delay_storage_;
    std::array<ReverbChannel, 2> reverb_{};
    std::size_t write_frame_ = 0U;
    float lfo_phase_ = 0.0F;
    float output_gain_ = 1.0F;
    float headroom_drive_ = 1.0F;
    float feedback_coefficient_ = 0.35F;
    float left_delay_frames_ = 1.0F;
    float right_delay_frames_ = 1.0F;
    float lfo_increment_ = 0.0F;
    HeliosphereDelayParameters parameters_{};
};

} // namespace tabletfx::effects
