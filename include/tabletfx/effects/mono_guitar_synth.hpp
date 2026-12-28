#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/diatonic_harmonizer.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx::effects {

enum class MonoGuitarSynthWaveform : std::uint8_t {
    Sine,
    Triangle,
    Sawtooth,
    Square,
    PulseWidthModulated,
    // Fixed project-authored partials; not a vendor organ engine.
    AdditiveOrgan,
    FmKeys,
    FmBass,
    FmBell,
    FmFourOperator,
};

enum class MonoGuitarSynthDivision : std::uint8_t {
    Free,
    Whole,
    Half,
    DottedHalf,
    Quarter,
    DottedQuarter,
    QuarterTriplet,
    Eighth,
    DottedEighth,
    EighthTriplet,
    Sixteenth,
    DottedSixteenth,
    SixteenthTriplet,
    ThirtySecond,
};

// Project-authored controls and bounds. They are not settings copied from a
// Fractal Audio, Fender, or Zoom synthesizer model.
struct MonoGuitarSynthConfig {
    MonoGuitarSynthWaveform waveform = MonoGuitarSynthWaveform::Sawtooth;
    float mix = 0.75F;                 // Linear dry/synth blend, [0, 1].
    float level = 0.6F;                // Linear synth level, [0, 2].
    float gate_threshold_db = -54.0F;  // Peak threshold in dBFS, [-90, 0].
    float attack_ms = 8.0F;            // Synth gate attack, [0, 2000] ms.
    float release_ms = 180.0F;         // Synth gate release, [0, 5000] ms.
    float portamento_ms = 8.0F;        // Pitch smoothing, [0, 250] ms.
    bool arpeggiator_enabled = false;  // Off preserves existing synth behavior.
    std::uint8_t arpeggiator_steps = 4; // Active note steps, [1, 16].
    std::array<int, 16> arpeggiator_semitone_steps{
        0, 4, 7, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    MonoGuitarSynthDivision arpeggiator_division =
        MonoGuitarSynthDivision::Eighth;
    float arpeggiator_tempo_bpm = 120.0F; // Project bounds: [30, 300] BPM.
    float arpeggiator_gate_percent = 80.0F; // Project bounds: [5, 100]%.
    float arpeggiator_release_ms = 5.0F; // Step note-off release, [1, 100] ms.
    float arpeggiator_free_step_ms = 250.0F; // Free-time step, [10, 2000] ms.
    std::uint8_t fm_algorithm = 0U; // Project routing layout, [0, 11].
    std::array<float, 4U> fm_operator_ratios{1.0F, 2.0F, 3.0F, 4.0F};
    std::array<float, 4U> fm_operator_levels{1.0F, 0.75F, 0.5F, 0.25F};
    float fm_index = 1.0F; // Project modulation depth, [0, 4].
    std::array<float, 4U> fm_operator_feedback{}; // Per-operator, [0, 0.75].
};

// Project-authored, monophonic guitar synth. The input detector is strictly
// monophonic and uses DiatonicHarmonizer's raw detected-input-frequency API;
// it does not infer polyphony from the detector's polyphonic audio shifter.
//
// The detector accepts fundamentals from about 55 to 1100 Hz and can miss or
// octave-misread chords, distorted input, noisy attacks, and fast note changes.
// At 48 kHz, a complete detector frame spans 1024 input samples / 21.3 ms. The
// oscillator adds no separate block delay, but the generated note waits for a
// confident pitch estimate. Waveforms, envelope behavior, and bounds here are
// project choices and do not claim Fractal, Fender, or Zoom DSP/parameter
// parity. PulseWidthModulated uses a project-authored 0.5 Hz triangle sweep
// from 30% to 70% duty; the Zoom B1on PWM timing and width are unpublished.
// The oscillator is deliberately small: no oversampling or measured aliasing
// quality is claimed, especially for the brighter waveforms.
// The input gate uses a linked channel-peak follower with fixed 1 ms attack,
// 25 ms release, and 6 dB hysteresis; synth attack/release are separate.
// The tracker uses its detector-only entry point, so the pitch shifter, delay,
// and output mixer do not run. The current tracker type still retains their
// fixed state in memory; no claim of reduced tracker memory is made.
class MonoGuitarSynth final : public tabletfx::Effect {
public:
    explicit MonoGuitarSynth(
        float sample_rate = 48000.0F,
        MonoGuitarSynthConfig config = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "mono-guitar-synth";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    // Live parameter changes blend the previous processed-signal delta into
    // the new configuration over 256 frames, with no added audio delay or
    // process allocation.
    void configure(const MonoGuitarSynthConfig& config) noexcept;
    [[nodiscard]] const MonoGuitarSynthConfig& config() const noexcept {
        return config_;
    }

    // Pitch-control response is the detector's complete analysis-frame span;
    // the harmonizer shifter latency is excluded because its audio is discarded.
    [[nodiscard]] std::size_t pitch_response_latency_samples() const noexcept {
        const std::size_t control_latency =
            tracker_.pitch_control_latency_samples();
        const std::size_t shifter_latency = tracker_.latency_samples();
        return control_latency >= shifter_latency
                   ? control_latency - shifter_latency
                   : 0U;
    }
    [[nodiscard]] float pitch_response_latency_ms() const noexcept;
    [[nodiscard]] float detected_input_frequency_hz() const noexcept {
        return tracker_.detected_input_frequency_hz();
    }
    [[nodiscard]] float envelope() const noexcept { return synth_envelope_; }
    [[nodiscard]] bool arpeggiator_running() const noexcept {
        return arpeggiator_running_;
    }
    [[nodiscard]] std::uint8_t arpeggiator_step() const noexcept {
        return arpeggiator_step_;
    }
    [[nodiscard]] bool arpeggiator_note_gate_open() const noexcept {
        return arpeggiator_note_gate_open_;
    }

    // Clears detector, gate, oscillator phase, and envelope state while
    // retaining configured controls.
    void reset() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 96000.0F;
    static constexpr std::size_t kParameterTransitionFrames = 256U;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static bool valid_waveform(
        MonoGuitarSynthWaveform waveform) noexcept;
    [[nodiscard]] float time_coefficient(float milliseconds) const noexcept;
    [[nodiscard]] float oscillator_sample() noexcept;
    [[nodiscard]] float four_operator_sample(float carrier_increment) noexcept;
    [[nodiscard]] static bool valid_division(
        MonoGuitarSynthDivision division) noexcept;
    [[nodiscard]] static double division_multiplier(
        MonoGuitarSynthDivision division) noexcept;
    [[nodiscard]] static float poly_blep(float phase,
                                         float phase_increment) noexcept;
    [[nodiscard]] static float finite_output(double sample) noexcept;

    float sample_rate_;
    DiatonicHarmonizer tracker_;
    MonoGuitarSynthConfig config_{};
    float input_level_ = 0.0F;
    float synth_envelope_ = 0.0F;
    float current_frequency_hz_ = 0.0F;
    float gate_open_threshold_ = 0.0019952623F;
    float gate_close_threshold_ = 0.0009976312F;
    float input_attack_coefficient_ = 0.0F;
    float input_release_coefficient_ = 0.0F;
    float synth_attack_coefficient_ = 0.0F;
    float synth_release_coefficient_ = 0.0F;
    float portamento_coefficient_ = 1.0F;
    std::array<float, 16> arpeggiator_ratios_{
        1.0F, 1.25992105F, 1.49830708F, 2.0F, 1.0F, 1.0F, 1.0F, 1.0F,
        1.0F, 1.0F, 1.0F, 1.0F, 1.0F, 1.0F, 1.0F, 1.0F};
    double arpeggiator_step_samples_ = 12000.0;
    double arpeggiator_elapsed_samples_ = 0.0;
    std::array<float, 2U> last_effect_delta_{};
    std::array<float, 2U> transition_old_effect_delta_{};
    std::size_t parameter_transition_remaining_ = 0U;
    float arpeggiator_release_coefficient_ = 0.0184F;
    float arpeggiator_envelope_ = 1.0F;
    double phase_ = 0.0;
    std::array<double, 4U> fm_operator_phases_{};
    std::array<float, 4U> fm_feedback_state_{};
    float pwm_phase_ = 0.0F;
    std::uint8_t arpeggiator_step_ = 0;
    std::uint16_t last_channels_ = 0U;
    bool gate_open_ = false;
    bool arpeggiator_running_ = false;
    bool arpeggiator_note_gate_open_ = false;
    bool last_effect_delta_valid_ = false;
};

}  // namespace tabletfx::effects
