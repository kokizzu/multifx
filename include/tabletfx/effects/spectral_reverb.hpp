#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/plate_reverb.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx::effects {

// Project-authored controls for a pitched-reflection reverb inspired by the
// roles named in Fender Tone Master Pro Model Guide H. The manual does not
// publish numeric bounds/defaults or DSP details; these are local choices.
struct SpectralReverbParameters {
    float decay_seconds = 4.0F;       // Project range [0.2, 12] s.
    float tone_hz = 8500.0F;          // Wet-output low-pass, project range.
    float mix = 0.25F;                // Dry/wet blend, [0, 1].
    float spectrum = 0.35F;           // Pitch-reflection amount, [0, 1].
    float pitch_semitones = 12.0F;    // Positive shift, project range [1, 12].
    bool spillover = true;            // Emit the wet tail while bypassed.
};

// A compact project-authored pitch-fed plate reverb with a dual-head delay
// transposer. It is not a reproduction of Fender's algorithm, settings, DSP
// use, or sound. Dry audio stays immediate; only wet reflections are shifted
// and filtered. Storage is prepared by the constructor and process() performs
// no allocation or locking.
class SpectralReverb final : public tabletfx::Effect {
public:
    explicit SpectralReverb(float sample_rate = 48000.0F,
                            std::uint16_t channels = 2U,
                            SpectralReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "spectral-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::size_t fixed_latency_samples() const noexcept {
        return 0U;
    }
    [[nodiscard]] SpectralReverbParameters parameters() const noexcept {
        return parameters_;
    }

    void configure(SpectralReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kMaximumChannels = 2U;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    void advance_controls() noexcept;
    [[nodiscard]] float read_pitch_history(std::size_t channel,
                                           float delay_frames) const noexcept;
    void process_internal(std::span<float> interleaved,
                          bool bypassed) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    SpectralReverbParameters parameters_{};
    std::size_t pitch_window_frames_ = 1U;
    std::size_t base_delay_frames_ = 1U;
    std::size_t ring_frames_ = 1U;
    tabletfx::PlateReverb reverb_;
    std::vector<float> pitch_history_;
    std::array<float, kMaximumChannels> tone_state_{};
    std::array<float, kMaximumChannels> feedback_state_{};
    std::size_t pitch_write_frame_ = 0U;
    double pitch_phase_ = 0.5;
    float mix_ = 0.25F;
    float target_mix_ = 0.25F;
    float mix_step_ = 0.0F;
    float spectrum_ = 0.35F;
    float target_spectrum_ = 0.35F;
    float spectrum_step_ = 0.0F;
    float tone_alpha_ = 1.0F;
    float target_tone_alpha_ = 1.0F;
    float tone_alpha_step_ = 0.0F;
    double pitch_phase_increment_ = 0.0;
    double target_pitch_phase_increment_ = 0.0;
    double pitch_phase_increment_step_ = 0.0;
    std::size_t ramp_total_ = 1U;
    std::size_t ramp_remaining_ = 0U;
    bool bypassed_cleared_ = false;
    bool has_enabled_history_ = false;
};

}  // namespace tabletfx::effects
