#pragma once

#include "tabletfx/effects/flanger.hpp"

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

// Evidence basis: Fractal Audio Systems, Blocks Guide (November 2026), Flanger
// Block, pp. 48–50: Manual 0–10, feedback −100…+100, overall Min/Max Time
// extrema 0.340–20 ms, adjustable Dry Delay, and wet phase reversal on one or
// both channels. The guide says Type changes auto-seed Min/Max Time, but does
// not publish this type's exact seeds or the Dry Delay range. This processor
// uses its own bounded control law and defaults; it does not claim Fractal DSP
// or preset parity.
// https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf
enum class FlangerPhaseReverse : std::uint8_t {
    None,
    Left,
    Right,
    Both,
};

enum class ThruZeroMode : std::uint8_t {
    Off,
    Auto,
    Manual,
};

enum class ThruZeroLfoWaveform : std::uint8_t {
    Sine,
    Triangle,
    Square,
};

enum class FlangerVcoResponse : std::uint8_t {
    Linear,
    Exponential,
    SquareLaw,
};

struct ManualThruZeroFlangerParameters {
    // Delay endpoints follow the documented FM9-family extrema (0.340–20 ms).
    // The exact Manual TZF seeds are not published; defaults and the 0.010 ms
    // minimum span are project choices. Vendor extrema do not imply that each
    // model uses these exact values.
    float minimum_time_ms = 0.34F;
    float maximum_time_ms = 8.0F;
    // Manual is a documented 0–10 position control (not milliseconds); it
    // moves the wet delay between minimum_time_ms and maximum_time_ms.
    float manual = 5.0F;
    // Vendor documentation says Dry Delay moves the cancellation point, but
    // does not give a range here. This project uses a normalized 0–1 position
    // within the same delay span so the wet tap can cross the delayed dry tap.
    float dry_delay_position = 0.5F;
    // UI scale follows the documented -100…+100 feedback control. Internally
    // this project maps it to a stable feedback gain no greater than 0.90.
    float feedback_percent = 0.0F;
    // Project-authored per-channel selector for the documented Phase Reverse
    // capability; exact control labels and mode combinations are not asserted.
    FlangerPhaseReverse phase_reverse = FlangerPhaseReverse::Both;
    ThruZeroMode mode = ThruZeroMode::Manual;
    // Auto/Off LFO controls use project-authored bounds and mapping because the
    // FM9-family guide does not publish numeric ranges/defaults for them.
    float lfo_rate_hz = 0.25F;
    // The November 2026 guide documents Tempo sync on the Flanger block but
    // does not list divisions or bounds. TabletFX uses the shared project
    // tempo range/divisions; free Rate remains the default.
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    DelayDivision tap_division = DelayDivision::quarter;
    // When enabled, Auto/Off LFO motion follows the chain-owned shared phase
    // source. Manual mode remains static and ignores LFO routing.
    bool lfo1_sync = false;
    float lfo_depth = 5.0F;
    // Project-authored staircase quantization: 0 keeps the smooth LFO; 2–16
    // holds each phase-bin value. Fractal documents the control concept, not
    // a step-count range or mapping.
    std::uint8_t lfo_quantize_steps = 0;
    // The vendor documents Off/Low/Med/High but does not publish the profile
    // curves. Project profiles are computed when parameters are set.
    FlangerAutoDepth auto_depth = FlangerAutoDepth::Off;
    ThruZeroLfoWaveform lfo_waveform = ThruZeroLfoWaveform::Sine;
    // The November 2026 Fractal Blocks Guide describes LFO High Cut up to
    // 50 Hz; it publishes no minimum or default. This project uses 1–50 Hz
    // and defaults to 50 Hz, bypassing the added smoothing at that endpoint.
    float lfo_high_cut_hz = 50.0F;
    // Fractal documents LFO Bypass Reset as off by default. When enabled, this
    // project restarts the LFO at its project-selected 0° phase on re-enable;
    // when disabled, process_bypassed() keeps the oscillator free-running.
    bool lfo_bypass_reset = false;
    float lfo_phase_degrees = 180.0F;
    // Project-authored curve over the normalized LFO sweep position. The
    // Fractal guide names Linear, Exponential, Square Law, and Exponent, but
    // does not publish the transfer function, exponent range, or default.
    // Exponent is project-bounded to 0.25–4.0; 1.0 is exactly neutral.
    FlangerVcoResponse vco_response = FlangerVcoResponse::Linear;
    float vco_exponent = 1.0F;
    // These are project-authored linear wet/dry and smoothing controls; their
    // ranges are not presented as Fractal parameter ranges.
    float mix = 0.5F;
    float smoothing_ms = 10.0F;
    // Project-authored Bass Focus amount: 0 is an exact legacy bypass; 1.0 is
    // the maximum wet-bass reduction. Fractal publishes the role, not numeric
    // bounds, cutoff, curve, or a default. This project uses a fixed nominal
    // 120 Hz one-pole split and bounded dry-path compensation.
    float bass_focus_amount = 0.0F;
};

// Project-authored Off/Auto/Manual through-zero flanger. Auto sweeps the wet
// delay with an LFO; Manual controls its position by hand. Dry Delay moves the
// cancellation point. The LFO mapping, numeric bounds/defaults, and DSP are
// project choices, not Fractal settings or sound parity. Off uses an immediate
// dry path; Auto/Manual delay both paths by their selected taps (0.340–20 ms).
// maximum_path_latency_frames() reports the configured upper bound for graph
// budgeting. The processor does not compensate other graph paths. Construction
// allocates delay storage; process() is allocation-free.
class ManualThruZeroFlanger final : public Effect {
public:
    explicit ManualThruZeroFlanger(
        float sample_rate = 48000.0F, std::uint16_t channels = 2,
        ManualThruZeroFlangerParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "manual-thru-zero-flanger";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) +
               (wet_storage_.capacity() + dry_storage_.capacity()) * sizeof(float);
    }

    void set_parameters(ManualThruZeroFlangerParameters parameters) noexcept;
    [[nodiscard]] ManualThruZeroFlangerParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float current_wet_time_ms() const noexcept;
    [[nodiscard]] float current_dry_time_ms() const noexcept;
    [[nodiscard]] std::size_t maximum_path_latency_frames() const noexcept;

    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void process_with_lfo1(std::span<float> interleaved,
                           std::uint16_t channels,
                           const Lfo1Block& lfo1) noexcept override;
    void process_with_detector_and_lfo1(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector, std::uint16_t detector_channels,
        const Lfo1Block& lfo1) noexcept override;
    void process_with_guide_and_lfo1(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> guide, std::uint16_t guide_channels,
        const Lfo1Block& lfo1) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumTimeMs = 0.340F;
    static constexpr float kMaximumTimeMs = 20.0F;
    static constexpr float kMinimumTimeSpanMs = 0.010F;
    static constexpr float kMaximumFeedbackGain = 0.90F;
    static constexpr float kMinimumTempoBpm = 20.0F;
    static constexpr float kMaximumTempoBpm = 300.0F;
    static constexpr float kMaximumSynchronizedRateHz = 80.0F;
    static constexpr float kLfoBypassResetPhaseDegrees = 0.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static bool valid_tap_division(DelayDivision division) noexcept;
    [[nodiscard]] static float beats_for_tap_division(DelayDivision division) noexcept;
    [[nodiscard]] static float effective_lfo_rate_hz(
        const ManualThruZeroFlangerParameters& parameters) noexcept;
    [[nodiscard]] float read_delay(const std::vector<float>& storage,
                                   std::size_t write_frame,
                                   std::uint16_t channel,
                                   float delay_frames) const noexcept;
    [[nodiscard]] static float lfo_value(ThruZeroLfoWaveform waveform,
                                         float phase_cycles) noexcept;
    [[nodiscard]] static float quantized_lfo_value(
        ThruZeroLfoWaveform waveform, float phase_cycles,
        std::uint8_t steps) noexcept;
    [[nodiscard]] float cached_quantized_lfo_value(
        std::uint16_t channel, float phase_cycles) noexcept;
    [[nodiscard]] static float apply_vco_response(
        FlangerVcoResponse response, float exponent, float lfo_value) noexcept;
    void advance_lfo_phase() noexcept;
    void reset_lfo_quantize_state() noexcept;
    void reset_lfo_high_cut_state() noexcept;
    void reset_bass_focus_state() noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      const Lfo1Block* lfo1) noexcept;
    void retarget(bool immediate) noexcept;
    void advance_ramps() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    std::vector<float> wet_storage_;
    std::vector<float> dry_storage_;
    ManualThruZeroFlangerParameters parameters_{};

    float current_minimum_time_ms_ = 0.34F;
    float current_maximum_time_ms_ = 8.0F;
    float current_manual_ = 5.0F;
    float current_dry_delay_position_ = 0.5F;
    float current_feedback_percent_ = 0.0F;
    float current_lfo_rate_hz_ = 0.25F;
    float current_lfo_depth_ = 5.0F;
    float current_lfo_depth_base_ = 5.0F;
    float current_lfo_phase_degrees_ = 180.0F;
    std::array<float, 2U> lfo_high_cut_state_{};
    std::array<float, 2U> bass_focus_wet_low_state_{};
    std::array<float, 2U> bass_focus_dry_low_state_{};
    std::array<int, 2U> lfo_quantize_bins_{{-1, -1}};
    std::array<float, 2U> lfo_quantize_values_{};
    float lfo_high_cut_alpha_ = 1.0F;
    float bass_focus_lowpass_alpha_ = 0.0F;
    bool was_bypassed_ = false;
    float current_thru_zero_mix_ = 1.0F;
    float current_lfo_mix_ = 0.0F;
    float current_mix_ = 0.5F;
    float target_minimum_time_ms_ = 0.34F;
    float target_maximum_time_ms_ = 8.0F;
    float target_manual_ = 5.0F;
    float target_dry_delay_position_ = 0.5F;
    float target_feedback_percent_ = 0.0F;
    float target_lfo_rate_hz_ = 0.25F;
    float target_lfo_depth_ = 5.0F;
    float target_lfo_depth_base_ = 5.0F;
    float target_lfo_phase_degrees_ = 180.0F;
    float target_thru_zero_mix_ = 1.0F;
    float target_lfo_mix_ = 0.0F;
    float target_mix_ = 0.5F;
    float minimum_time_step_ = 0.0F;
    float maximum_time_step_ = 0.0F;
    float manual_step_ = 0.0F;
    float dry_delay_position_step_ = 0.0F;
    float feedback_percent_step_ = 0.0F;
    float lfo_rate_step_ = 0.0F;
    float lfo_depth_step_ = 0.0F;
    float lfo_depth_base_step_ = 0.0F;
    float lfo_phase_step_ = 0.0F;
    float thru_zero_mix_step_ = 0.0F;
    float lfo_mix_step_ = 0.0F;
    float mix_step_ = 0.0F;
    float lfo_phase_cycles_ = 0.0F;
    std::size_t ramp_remaining_ = 0;
};

} // namespace tabletfx
