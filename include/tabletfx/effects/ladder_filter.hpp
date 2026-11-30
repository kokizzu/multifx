#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class LadderFilterMode : std::uint8_t {
    LowPass,
    BandPass,
};

enum class LadderFilterOrder : std::uint8_t {
    TwoPole,
    FourPole,
};

enum class LadderCutoffControl : std::uint8_t {
    Static,
    Lfo,
    Touch,
};

enum class LadderLfoWaveform : std::uint8_t {
    Sine,
    Triangle,
    Square,
};

// Project-authored parameters for a resonant ladder-style filter. They describe
// a compact musical implementation, not Fractal Audio's undocumented DSP or
// parameter mappings. Its only intentionally sourced values are the documented
// four-pole default and the 100 Hz–10 kHz Touch sweep range.
struct LadderFilterParameters {
    LadderFilterMode mode = LadderFilterMode::LowPass;
    LadderFilterOrder order = LadderFilterOrder::FourPole;
    LadderCutoffControl cutoff_control = LadderCutoffControl::Static;
    LadderLfoWaveform lfo_waveform = LadderLfoWaveform::Sine;

    // Static cutoff: 20–18,000 Hz (also limited to 0.2 * sample rate).
    float cutoff_hz = 1000.0F;

    // Dynamic controls sweep linearly between these frequencies. Touch mode
    // uses the documented 100 Hz–10 kHz span; LFO mode is project-authored.
    float start_frequency_hz = 220.0F;
    float stop_frequency_hz = 2400.0F;

    // Project range 0–0.96, mapped below the unstable feedback region.
    float resonance = 0.20F;
    // Project range −12…+24 dB. 0 dB is the neutral default.
    float drive_db = 0.0F;
    // Project range 0–1; only affects LowPass mode.
    float bass_compensation = 0.0F;
    // Project range 0–1; fully wet by default.
    float mix = 1.0F;

    // Project-authored LFO controls.
    float lfo_rate_hz = 0.5F;
    float lfo_phase = 0.0F; // cycles, [0, 1)
    float lfo_duty_percent = 50.0F;

    // Project-authored Touch envelope controls. The detector responds to the
    // processed block input only; external hardware detector sources are not
    // part of this processor API.
    float touch_sensitivity = 0.50F;
    float touch_attack_ms = 5.0F;
    float touch_release_ms = 80.0F;
    float touch_emphasis = 0.20F;
    // Project range 0–10; 5 is linear, low values dwell high, high values dwell low.
    float sweep_shape = 5.0F;

    // Project-authored smoothing time for cutoff, resonance, drive, bass
    // compensation, and wet mix. Zero disables parameter smoothing.
    float smoothing_ms = 10.0F;
};

// Low-latency resonant low-pass/band-pass ladder-style effect. It uses four
// fixed one-pole stages with bounded feedback, no delay line, and no allocations
// in process(). Supports mono and stereo; other channel counts pass through.
class LadderFilter final : public Effect {
public:
    explicit LadderFilter(float sample_rate = 48000.0F,
                          LadderFilterParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "ladder-filter";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    // Configure outside the processing loop. Continuous controls ramp toward
    // their targets with the parameter smoothing time; topology and control
    // mode switches take effect immediately.
    void configure(float sample_rate, LadderFilterParameters parameters) noexcept;
    void reset() noexcept override;
    void reset_modulation_phase() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

    [[nodiscard]] const LadderFilterParameters& parameters() const noexcept {
        return parameters_;
    }

private:
    [[nodiscard]] float cutoff_target(float touch_envelope) noexcept;
    [[nodiscard]] float next_lfo_value() noexcept;
    [[nodiscard]] float filter_coefficient(float cutoff_hz) const noexcept;
    [[nodiscard]] static float bounded(float value, float low,
                                       float high, float fallback) noexcept;

    float sample_rate_ = 48000.0F;
    LadderFilterParameters parameters_{};

    // Fixed two-channel state: four ladder poles and a low-band compensation
    // filter per channel. No heap-owned buffers are needed.
    std::array<std::array<float, 4>, 2> pole_state_{};
    std::array<float, 2> bass_state_{};
    std::array<float, 2> previous_input_{};

    float touch_envelope_ = 0.0F;
    float lfo_phase_ = 0.0F;
    float lfo_phase_increment_ = 0.0F;
    float touch_attack_coefficient_ = 0.0F;
    float touch_release_coefficient_ = 0.0F;
    float smoothing_alpha_ = 1.0F;
    float bass_filter_coefficient_ = 0.0F;

    float target_cutoff_hz_ = 1000.0F;
    float current_cutoff_hz_ = 1000.0F;
    float target_resonance_ = 0.20F;
    float current_resonance_ = 0.20F;
    float target_drive_linear_ = 1.0F;
    float current_drive_linear_ = 1.0F;
    float target_bass_compensation_ = 0.0F;
    float current_bass_compensation_ = 0.0F;
    float target_mix_ = 1.0F;
    float current_mix_ = 1.0F;
    bool initialized_ = false;
};

} // namespace tabletfx
