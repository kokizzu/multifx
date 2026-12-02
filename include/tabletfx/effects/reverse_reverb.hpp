#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx::effects {

// Project-authored ranges and defaults for Reverse Reverb controls. Fender's
// Tone Master Pro guide documents control roles but does not publish numeric
// bounds or defaults; none of these project choices claim Fender settings.
struct ReverseReverbParameters {
    float mix = 0.28F;               // Project range: 0..1, default 0.28.
    float size_seconds = 0.55F;      // Project range: 0.12..1.5 s, default 0.55.
    float diffuse = 0.62F;           // Project range: 0..1, default 0.62.
    float pitch_cents = 0.0F;        // Project range: -1200..+1200 cents, default 0.
    float pitch_decay = 0.38F;       // Project range: 0..0.95, default 0.38.
    std::uint8_t response = 4U;      // Project range: 2..8 reverse voices, default 4.
    float mod_rate_hz = 0.35F;       // Project range: 0.05..8 Hz, default 0.35.
    float mod_depth = 0.18F;         // Project range: 0..1, default 0.18.
    float high_cut_hz = 11500.0F;    // Project range: 500..Nyquist-aware, default 11.5 kHz.
    float low_cut_hz = 80.0F;        // Project range: 20..2 kHz, default 80 Hz.
    bool spillover = false;          // Project default: off.
};

/*
 * Project-authored reverse-grain reverb using the documented control roles
 * (Mix, Size, Diffuse, Pitch, Pitch Decay, Response, modulation, feedback
 * cuts, and Spillover). It is not Fender DSP, a Fender parameter preset, or a
 * claim of Reverse Nebula sound parity. Size sets the reversed grain duration;
 * overlapping grains read the input history backwards with a tapered window.
 * Pitch shifts the delayed feedback path with crossfaded moving delay heads.
 * The high and low cuts filter only that feedback path.
 *
 * Delay memory is allocated at construction. process() and
 * process_bypassed() allocate nothing. The dry path has zero fixed latency.
 */
class ReverseReverb final : public tabletfx::Effect {
public:
    explicit ReverseReverb(float sample_rate = 48000.0F,
                           std::uint16_t channels = 2U,
                           ReverseReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "reverse-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::size_t fixed_latency_samples() const noexcept {
        return 0U;
    }
    [[nodiscard]] const ReverseReverbParameters& parameters() const noexcept {
        return parameters_;
    }

    void configure(ReverseReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kMaximumChannels = 2U;
    static constexpr std::size_t kMaximumResponses = 8U;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static float finite_internal_sample(float sample) noexcept;
    [[nodiscard]] float read_history(std::size_t channel,
                                     float lag_samples) const noexcept;
    [[nodiscard]] float read_feedback_delay(std::size_t channel,
                                            float delay_samples) const noexcept;
    [[nodiscard]] float read_pitch_feedback(std::size_t channel) noexcept;
    [[nodiscard]] float process_reverse_grains(std::size_t channel,
                                               float modulation_samples) const noexcept;
    [[nodiscard]] float filter_feedback(std::size_t channel,
                                        float sample) noexcept;
    void process_internal(std::span<float> interleaved,
                          bool bypassed) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    ReverseReverbParameters parameters_{};

    std::vector<float> reverse_history_;
    std::vector<float> feedback_history_;
    std::size_t history_capacity_ = 0U;
    std::size_t feedback_capacity_ = 0U;
    std::array<std::size_t, kMaximumChannels> history_write_index_{};
    std::array<std::size_t, kMaximumChannels> feedback_write_index_{};
    std::array<double, kMaximumChannels> pitch_phase_{};
    double modulation_phase_ = 0.0;
    std::array<float, kMaximumChannels> highpass_state_{};
    std::array<float, kMaximumChannels> highpass_previous_input_{};
    std::array<float, kMaximumChannels> lowpass_state_{};

    std::size_t grain_length_samples_ = 1U;
    float feedback_base_delay_samples_ = 1.0F;
    float feedback_span_samples_ = 1.0F;
    float feedback_pitch_direction_ = 0.0F;
    double pitch_phase_increment_ = 0.0;
    double modulation_phase_increment_ = 0.0;
    float modulation_depth_samples_ = 0.0F;
    float lowpass_alpha_ = 1.0F;
    float highpass_pole_ = 0.0F;
    std::uint64_t frame_counter_ = 0U;
    bool bypass_cleared_ = true;
};

} // namespace tabletfx::effects
