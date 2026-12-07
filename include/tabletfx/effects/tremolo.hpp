#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class TremoloWaveform : std::uint8_t {
    Sine,
    Triangle,
    Square,
};

struct TremoloParameters {
    float rate_hz = 5.0F;
    float depth = 0.5F;
    // The Fractal Blocks Guide describes ducking as reducing depth as input
    // level rises, with zero off. Its numeric range/threshold are unpublished;
    // this normalized amount and full-scale envelope mapping are project choices.
    // https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf
    float ducking_amount = 0.0F;
    // Project-authored symmetric LFO hard-clip amount; 0 preserves the source wave.
    float lfo_clip_percent = 0.0F;
    // Project-authored curve bend; 50% preserves the current waveform exactly.
    float shape_percent = 50.0F;
    // Project-authored 0–360° LFO position used only when reset-on-engage is on.
    float start_phase_degrees = 0.0F;
    // Fractal Blocks Guide describes a fixed LFO cycle point on engage, but
    // publishes no numeric default. Off preserves the existing free-running mode.
    bool start_phase_on_engage = false;
    // Project-authored square-wave on-time. It is ignored by other waveforms.
    float duty_cycle_percent = 50.0F;
    TremoloWaveform waveform = TremoloWaveform::Sine;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    // Duration of one modulation cycle in quarter-note beats: 1 = quarter,
    // 0.5 = eighth, 2 = half note. Swing is not applied by this DSP block.
    float beats_per_cycle = 1.0F;
    float depth_smoothing_ms = 10.0F;
};

// Zero-delay amplitude modulation. All channels share one LFO phase so stereo
// movement does not collapse to unrelated channel gain changes. Depth changes
// use a bounded 10 ms default ramp. Setters and configure() prepare oscillator
// increments outside process(); processing uses fixed state, no allocation, and
// no per-sample trigonometric calls.
class Tremolo final : public Effect {
public:
    explicit Tremolo(float sample_rate = 48000.0F,
                     TremoloParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "tremolo";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    // bpm is quarter notes per minute; beats_per_cycle is the number of
    // quarter-note beats per tremolo period.
    void configure(float sample_rate, TremoloParameters parameters) noexcept;
    void set_rate_hz(float rate_hz) noexcept;
    void set_depth(float depth) noexcept;
    void set_start_phase_degrees(float degrees) noexcept;
    void set_start_phase_on_engage(bool enabled) noexcept;
    void set_lfo_clip_percent(float clip_percent) noexcept;
    void set_shape_percent(float shape_percent) noexcept;
    void set_duty_cycle_percent(float duty_cycle_percent) noexcept;
    void set_depth_smoothing_ms(float smoothing_ms) noexcept;
    void set_ducking_amount(float amount) noexcept;
    void set_waveform(TremoloWaveform waveform) noexcept;
    void set_tempo_sync(bool enabled, float bpm,
                        float beats_per_cycle) noexcept;

    [[nodiscard]] TremoloParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float effective_rate_hz() const noexcept {
        return effective_rate_hz_;
    }
    [[nodiscard]] float current_depth() const noexcept { return current_depth_; }
    [[nodiscard]] float current_duty_cycle_percent() const noexcept {
        return current_duty_cycle_percent_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    // Called on a false-to-true effect enable transition. This is opt-in and
    // does not add processing latency or per-sample work.
    void engage() noexcept;
    // Restart only the LFO phase. Parameter smoothing and its current ramps
    // continue unchanged.
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    void set_phase_position(float phase) noexcept;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 20.0F;
    static constexpr float kMinimumDutyCyclePercent = 5.0F;
    static constexpr float kMaximumDutyCyclePercent = 95.0F;
    static constexpr float kMinimumBpm = 30.0F;
    static constexpr float kMaximumBpm = 300.0F;
    static constexpr float kMinimumBeatsPerCycle = 0.0625F;
    static constexpr float kMaximumBeatsPerCycle = 16.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    void prepare_oscillator() noexcept;

    float sample_rate_ = 48000.0F;
    TremoloParameters parameters_{};
    float effective_rate_hz_ = 5.0F;
    float current_depth_ = 0.5F;
    float target_depth_ = 0.5F;
    float depth_ramp_step_ = 0.0F;
    std::size_t depth_ramp_remaining_ = 0;
    float current_duty_cycle_percent_ = 50.0F;
    float target_duty_cycle_percent_ = 50.0F;
    float duty_cycle_ramp_step_ = 0.0F;
    std::size_t duty_cycle_ramp_remaining_ = 0;
    float shape_bend_ = 0.0F;
    float phase_increment_ = 0.0F;
    float sine_increment_ = 0.0F;
    float cosine_increment_ = 1.0F;
    float phase_ = 0.0F;
    float sine_phase_ = 0.0F;
    float cosine_phase_ = 1.0F;
    std::uint32_t normalization_counter_ = 0;
    float ducking_envelope_ = 0.0F;
    float ducking_attack_coefficient_ = 0.0F;
    float ducking_release_coefficient_ = 0.0F;
};

} // namespace tabletfx
