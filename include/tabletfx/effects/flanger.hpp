#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/delay_timing.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

enum class FlangerFeedbackPolarity : std::uint8_t {
    Positive,
    Negative,
};

enum class FlangerMode : std::uint8_t {
    Flanger,
    Filter,
};

enum class FlangerLfoWaveform : std::uint8_t {
    Sine,
    Square,
    Triangle,
    SawUp,
    SawDown,
    Random,
};

enum class FlangerAutoDepth : std::uint8_t {
    Off,
    Low,
    Medium,
    High,
};

// Shared project-authored rate-to-depth mapping for all Flanger modes.
[[nodiscard]] float flanger_auto_depth_scale(
    FlangerAutoDepth auto_depth, float rate_hz) noexcept;

struct FlangerParameters {
    float rate_hz = 0.25F;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    DelayDivision tap_division = DelayDivision::quarter;
    float base_delay_ms = 2.0F;
    float depth_ms = 1.0F;
    float feedback = 0.35F;
    FlangerFeedbackPolarity feedback_polarity = FlangerFeedbackPolarity::Positive;
    float mix = 0.35F;
    float right_channel_phase_degrees = 180.0F;
    float smoothing_ms = 10.0F;
    FlangerMode mode = FlangerMode::Flanger;
    // Project interpretation of Fractal's Global Mix feature. The offset is
    // normalized (0.2 means +20 percentage points), is applied only in
    // Flanger mode, and is ignored unless enabled. The manufacturer does not
    // publish the exact offset equation.
    bool global_mix_enabled = false;
    float global_mix_offset = 0.0F;
    // Project-authored static-comb feedback/intensity control used only by
    // Filter mode: 0..0.9, default 0.35. It is not a Fender Color scale.
    float color = 0.35F;
    // The November 2026 Fractal Blocks Guide (Flanger p. 50) lists OFF/LOW/
    // MED/HIGH and says Auto Depth scales Depth with Rate for consistency. It
    // publishes no profile curves, bounds, or default. Project profiles use
    // exponents 0.15/0.30/0.45 around 1 Hz, clamped to 0.125..2.0; they are
    // applied only when parameters change, never per audio sample. Off preserves
    // the existing output. Applicability to FM9 Mark II Turbo is unverified.
    FlangerAutoDepth auto_depth = FlangerAutoDepth::Off;
    // Project-authored phase-bin quantization. Fractal's November 2026 guide
    // describes stepped Flanger LFO motion similar to sample-and-hold, but
    // gives no range/default/mapping. Off preserves the smooth LFO; 2–16 steps
    // are project choices, not Fractal settings or sound parity.
    std::uint8_t lfo_quantize_steps = 0U;
    // Fractal documents LFO High Cut up to 50 Hz but publishes no lower bound,
    // default, or filter law. This project uses a one-pole smoother over
    // 1..50 Hz; 50 Hz is the unfiltered, backward-compatible default.
    float lfo_high_cut_hz = 50.0F;
    // Project-authored fixed-50%-duty Square, linear Triangle, linear Saw, and
    // deterministic sample-and-hold Random options. Sine remains the default.
    // Square and Random ignore phase-bin Quantize; Triangle and saws use the
    // existing phase-bin cache and High Cut smoother. Random uses one shared
    // bipolar value per LFO cycle and ignores stereo phase.
    FlangerLfoWaveform lfo_waveform = FlangerLfoWaveform::Sine;
};

// Project-authored short sine-LFO modulated delay flanger. Filter mode uses a
// fixed comb delay tuned from the Rate setting and reuses the same storage.
// Neither mode claims Fender DSP, settings, or sound parity. Delay storage is
// allocated at construction; process() is allocation-free.
class Flanger final : public Effect {
public:
    explicit Flanger(float sample_rate = 48000.0F, std::uint16_t channels = 2,
                     FlangerParameters parameters = {},
                     bool allow_extended_rate = false);

    [[nodiscard]] std::string_view id() const noexcept override { return "flanger"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }

    void set_parameters(FlangerParameters parameters) noexcept;
    [[nodiscard]] FlangerParameters parameters() const noexcept { return parameters_; }
    [[nodiscard]] float effective_rate_hz() const noexcept;
    [[nodiscard]] float effective_depth_ms() const noexcept { return target_depth_ms_; }
    [[nodiscard]] float effective_mix() const noexcept { return target_mix_; }
    [[nodiscard]] float current_feedback() const noexcept { return current_feedback_; }

    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMaximumRateHz = 8.0F;
    static constexpr float kMaximumExtendedRateHz = 10.0F;
    static constexpr float kMinimumTempoBpm = 20.0F;
    static constexpr float kMaximumTempoBpm = 300.0F;
    static constexpr float kMinimumDelayMs = 0.5F;
    static constexpr float kMaximumDelayMs = 10.0F;
    static constexpr float kStorageDelayMs = 12.0F;
    static constexpr float kFilterMinimumRate = 0.05F;
    static constexpr float kFilterMaximumRate = 8.0F;
    static constexpr float kFilterMaximumColor = 0.9F;
    static constexpr float kMaximumSynchronizedRateHz = 80.0F;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static bool valid_tap_division(DelayDivision division) noexcept;
    [[nodiscard]] static FlangerMode sanitize_mode(FlangerMode mode) noexcept;
    [[nodiscard]] static FlangerLfoWaveform sanitize_lfo_waveform(
        FlangerLfoWaveform waveform) noexcept;
    [[nodiscard]] static FlangerAutoDepth sanitize_auto_depth(
        FlangerAutoDepth auto_depth) noexcept;
    [[nodiscard]] static float phase_cycles_from_sine_cosine(
        float sine, float cosine) noexcept;
    [[nodiscard]] static float filter_delay_ms(float rate_setting) noexcept;
    [[nodiscard]] static float beats_for_tap_division(DelayDivision division) noexcept;
    [[nodiscard]] float cached_quantized_lfo_value(
        std::uint16_t channel, float phase_cycles) noexcept;
    void prepare_rate() noexcept;
    void retarget(bool immediate) noexcept;
    void advance_modulator() noexcept;
    void reset_lfo_quantize_state() noexcept;
    void reset_lfo_random_state() noexcept;
    void reset_lfo_high_cut_state() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    bool allow_extended_rate_ = false;
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    std::vector<float> storage_;
    FlangerParameters parameters_{};
    float current_base_delay_ms_ = 2.0F;
    float current_depth_ms_ = 1.0F;
    float current_feedback_ = 0.35F;
    float current_mix_ = 0.35F;
    float right_phase_sine_ = 0.0F;
    float right_phase_cosine_ = -1.0F;
    float target_right_phase_sine_ = 0.0F;
    float target_right_phase_cosine_ = -1.0F;
    float right_phase_sine_step_ = 0.0F;
    float right_phase_cosine_step_ = 1.0F;
    float lfo_phase_cycles_ = 0.0F;
    float right_phase_cycles_ = 0.5F;
    float target_right_phase_cycles_ = 0.5F;
    float right_phase_cycles_step_ = 0.0F;
    float lfo_phase_cycles_step_ = 0.0F;
    std::array<std::int8_t, 2U> lfo_quantize_bins_{{-1, -1}};
    std::array<float, 2U> lfo_quantize_values_{};
    std::array<float, 2U> lfo_high_cut_state_{};
    std::uint32_t lfo_random_state_ = 0x6D2B79F5U;
    float lfo_random_value_ = 0.0F;
    float target_base_delay_ms_ = 2.0F;
    float target_depth_ms_ = 1.0F;
    float target_feedback_ = 0.35F;
    float target_mix_ = 0.35F;
    float base_delay_step_ = 0.0F;
    float depth_step_ = 0.0F;
    float feedback_step_ = 0.0F;
    float mix_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0;
    float sine_increment_ = 0.0F;
    float cosine_increment_ = 1.0F;
    float sine_phase_ = 0.0F;
    float cosine_phase_ = 1.0F;
    float lfo_high_cut_alpha_ = 1.0F;
    std::uint32_t normalization_counter_ = 0;
};

} // namespace tabletfx
