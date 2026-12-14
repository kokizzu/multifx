#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <vector>

namespace tabletfx {

enum class FractalChromaticPitchMode : std::uint8_t {
    Dual,
    Quad,
    QuadDelay,
};

// The November 2026 Blocks Guide defines these bypass behaviors generally;
// the FM9 Owner's Manual specifically names MUTE FX IN and THRU as Pitch
// approaches but does not publish an exhaustive per-type menu. These are
// project-authored implementations of those two named behaviors.
enum class FractalChromaticPitchBypassMode : std::uint8_t {
    Thru,
    MuteFxIn,
};

struct FractalChromaticPitchVoiceParameters {
    bool enabled = false;
    float shift_semitones = 0.0F;
    float detune_cents = 0.0F;
    float delay_ms = 0.0F;
    // The guide documents per-voice Level and Pan, but not their numeric bounds
    // or defaults. This project uses -60..+12 dB and -100..+100%, respectively.
    float level_db = -12.0F;
    float pan_percent = 0.0F;
    // Dual-mode only: project-authored amount (0–0.9) sent to the other voice.
    // In QuadDelay mode the same project-authored range controls each voice's
    // own post-shifter delay feedback; Fractal publishes no numeric bounds or
    // defaults for feedback.
    float feedback = 0.0F;
    // Zero selects the manual Delay value. Positive values select a project
    // subset of the guide's shared rhythmic divisions, measured in beats.
    float delay_tempo_beats = 0.0F;
    // Project-authored per-voice wet blend. The full-wet default preserves the
    // existing sound; changes are smoothed over 5 ms without adding latency.
    float mix = 1.0F;
};

struct FractalChromaticPitchParameters {
    FractalChromaticPitchMode mode = FractalChromaticPitchMode::Dual;
    // Project-authored options named for Pitch in Fractal's FM9 manual.
    // THRU is the neutral default; MUTE FX IN passes the dry path and keeps
    // the existing shifter/delay tail processing while muting new FX input.
    FractalChromaticPitchBypassMode bypass_mode =
        FractalChromaticPitchBypassMode::Thru;
    // Project-authored pitch-shifter quality/latency profile. BalancedV1
    // preserves the established default; profile changes rebuild shifters
    // during non-realtime configuration.
    PolyPitchShifterProfile profile = PolyPitchShifterProfile::BalancedV1;
    // A project-authored starting harmony: +7 and -12 semitones, each at -9 dB.
    std::array<FractalChromaticPitchVoiceParameters, 4> voices{{
        {true, 7.0F, 0.0F, 0.0F, -9.0F, -35.0F},
        {true, -12.0F, 0.0F, 0.0F, -9.0F, 35.0F},
        {false, 0.0F, 0.0F, 0.0F, -12.0F, -60.0F},
        {false, 0.0F, 0.0F, 0.0F, -12.0F, 60.0F},
    }};
    // Mono Sum is the project default. Stereo Split sends L to voices 1/3 and
    // R to voices 2/4, following the Fractal guide's stereo-input description.
    bool stereo_input = false;
    float mix = 0.35F;
    // Project-only, effect-local interpretation of Fractal Pitch Global Mix.
    // When enabled, its stored ±50 percentage-point offset is added to the
    // base Mix and clamped to [0, 1]. The guide does not specify the Pitch
    // block's combination equation or this project's settings/defaults.
    bool global_mix_enabled = false;
    float global_mix_offset_percentage_points = 0.0F;
    // Project-authored gain for the signal sent to the pitch voices. The dry
    // path and internal feedback returns are independent of this control.
    // Fractal documents the role but does not publish a range or default.
    float input_gain_db = 0.0F;
    // Project-authored common Pitch Mix control. When enabled, direct input is
    // removed while the existing Mix-scaled shifted signal remains active.
    bool kill_dry = false;
    float master_level_db = 0.0F;
    // Fractal lists Balance on the common Pitch Mix page but gives no range,
    // default, or curve. This project uses centered 0% and linear opposite-
    // channel attenuation over -100..+100% on stereo output only.
    float balance_percent = 0.0F;
    // Project-authored overall block output trim. The Blocks Guide documents
    // Pitch Mix Level as the block's output level but publishes no range or
    // default. 0 dB is an exact neutral default; changes ramp over 5 ms.
    float block_level_db = 0.0F;
    // Project-authored master scalars based on the documented Fractal roles.
    // Fractal's numeric bounds/defaults are not published in the Blocks Guide.
    float master_pan_scale = 1.0F;
    float master_feedback_scale = 1.0F;
    float master_pitch_scale = 1.0F;
    float master_delay_scale = 1.0F;
    // Fractal documents shared LFO Rate, Tempo, and Depth without numeric
    // bounds/defaults. Project-authored bounds are 0.05–10 Hz, 20–300 BPM,
    // 0–50 cents, and 0–16 beats per cycle; zero tempo-beats selects free rate.
    float lfo_rate_hz = 0.5F;
    float lfo_tempo_bpm = 120.0F;
    float lfo_tempo_beats = 0.0F;
    float lfo_depth_cents = 0.0F;
    // Project-authored first-order wet-only filters. Zero bypasses each filter;
    // the 0–20 kHz ranges and disabled defaults are project choices.
    float low_cut_hz = 0.0F;
    float high_cut_hz = 0.0F;
    // Project-authored spectral-envelope controls corresponding to the
    // November 2026 Fractal Blocks Guide's Pitch Formant Correction/Shift.
    // Correction defaults Off; Shift is neutral at 0 and limited to ±12
    // semitones. These use the shared project PolyPitchShifter path, not
    // Fractal DSP, control defaults, or sound parity.
    bool formant_correction_enabled = false;
    float formant_shift_semitones = 0.0F;
};

// Project-authored, fixed-shift, parallel pitch voices inspired by the
// Fractal Audio Blocks Guide's Dual/Quad Chromatic types. The November 2026
// guide documents per-voice shift (±24 semitones), detune (±50 cents), delay
// (0–2,000 ms), Level and Pan. It distinguishes Dual's pre-shifter cross-fed
// feedback from Quad Chromatic Delay's per-voice post-shifter feedback. This
// project adds the latter as a third mode. Numeric defaults, feedback bounds,
// and delay-tempo divisions below are project-authored. FM9-family guidance
// does not independently confirm installed firmware on the Mark II Turbo.
//
// This processor is not a Fractal algorithm or sound match. Each enabled voice
// uses the project's STFT polyphonic pitch shifter (5.333 ms reported wet
// latency at 48 kHz); dry remains immediate. Each enabled voice with a
// nonzero delay also uses a separate mono post-shifter delay line; Dual routes
// its delayed voice output into the other pitch shifter's feedback input.
// All four shifters and four maximum-length delay rings are prepared during
// setup. Parameter and mode changes reuse that storage; process() does not
// allocate. Optional project-authored first-order Low Cut and High Cut filters
// act only on the summed wet signal before Mix, default to bypassed, and add no
// fixed latency. The dual/quad names do not imply vendor parity.
class FractalChromaticPitch final : public Effect {
public:
    [[nodiscard]] static constexpr PolyPitchShifterProfileInfo profile_info()
        noexcept {
        return PolyPitchShifter::profile_info();
    }
    [[nodiscard]] static constexpr PolyPitchShifterProfileInfo profile_info(
        PolyPitchShifterProfile profile) noexcept {
        return PolyPitchShifter::profile_info(profile);
    }

    // At 48 kHz the project STFT shifter reports 5.333 ms wet algorithmic
    // latency. The dry path remains immediate; per-voice delay follows pitch.
    explicit FractalChromaticPitch(
        float sample_rate = 48000.0F,
        FractalChromaticPitchParameters parameters = {},
        std::uint8_t reserved_voice_count = 4U,
        bool reserve_post_delay_storage = true) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "fractal-chromatic-pitch";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    void configure(float sample_rate,
                   FractalChromaticPitchParameters parameters) noexcept;
    void set_parameters(FractalChromaticPitchParameters parameters) noexcept;
    // Allocation-free update for a pre-reserved configuration. It preserves
    // pitch and delay ring positions and fails only if setup storage is absent.
    [[nodiscard]] bool set_parameters_realtime(
        FractalChromaticPitchParameters parameters) noexcept;
    // Small allocation-free updates for tracker-driven pitch changes.
    [[nodiscard]] bool set_voice_pitch_realtime(
        std::size_t voice, float shift_semitones) noexcept;
    [[nodiscard]] bool set_voice_enabled_realtime(
        std::size_t voice, bool enabled) noexcept;
    // Applies project-authored formant processing to one prepared voice.
    // The controls are scalar-only and allocate no memory.
    [[nodiscard]] bool set_voice_formant_controls_realtime(
        std::size_t voice, bool correction_enabled,
        float formant_shift_semitones) noexcept;
    [[nodiscard]] FractalChromaticPitchParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] static FractalChromaticPitchParameters sanitize(
        FractalChromaticPitchParameters parameters) noexcept;

private:
    struct VoiceState {
        float post_delay_frames = 0.0F;
        std::size_t post_delay_write_frame = 0U;
        std::size_t post_delay_valid_frames = 0U;
        float level = 0.0F;
        float pan_left = 0.70710678F;
        float pan_right = 0.70710678F;
        bool enabled = false;
    };

    static constexpr float kMaximumLfoRateHz = 10.0F;
    static constexpr std::size_t kPitchUpdateFrames = 128U;

    void rebuild_voice_states() noexcept;
    [[nodiscard]] bool ensure_pitch_shifters(
        std::size_t voices, PolyPitchShifterProfile profile) noexcept;
    [[nodiscard]] bool ensure_post_delay_storage(
        std::size_t frames, std::uint8_t voice_mask) noexcept;
    [[nodiscard]] std::uint8_t post_delay_voice_mask(
        const FractalChromaticPitchParameters& parameters,
        std::size_t active_voices) const noexcept;
    [[nodiscard]] bool can_rebuild_voice_states_realtime(
        const FractalChromaticPitchParameters& parameters) const noexcept;
    void rebuild_voice_state_realtime(std::size_t voice) noexcept;
    void update_wet_filter_coefficients() noexcept;
    void update_output_balance_gains() noexcept;
    void update_dry_gain_target(float previous_target,
                                bool previous_kill_dry) noexcept;
    [[nodiscard]] float filter_wet_sample(float input, std::size_t channel,
                                          bool low_cut_enabled,
                                          bool high_cut_enabled) noexcept;
    void update_voice_pitch(std::size_t voice, float lfo_cents) noexcept;
    [[nodiscard]] float process_voice_delay(std::size_t voice,
                                            float input) noexcept;
    void update_lfo_rate() noexcept;
    void process_impl(std::span<float> interleaved,
                      std::uint16_t channels,
                      bool mute_pitch_input) noexcept;

    float sample_rate_ = 48000.0F;
    float input_gain_ = 1.0F;
    float wet_low_cut_alpha_ = 1.0F;
    float wet_high_cut_alpha_ = 1.0F;
    std::array<float, 2> wet_low_cut_state_{};
    std::array<float, 2> wet_high_cut_state_{};
    float dry_gain_ = 0.65F;
    std::uint32_t dry_gain_ramp_remaining_ = 0U;
    std::uint8_t reserved_voice_count_ = 4U;
    bool reserve_post_delay_storage_ = true;
    FractalChromaticPitchParameters parameters_{};
    std::array<VoiceState, 4> voice_state_{};
    std::array<std::unique_ptr<PolyPitchShifter>, 4> pitch_shifters_{};
    std::array<std::vector<float>, 4> post_delay_history_{};
    float master_level_ = 1.0F;
    float output_balance_left_gain_ = 1.0F;
    float output_balance_right_gain_ = 1.0F;
    float block_level_current_ = 1.0F;
    float block_level_target_ = 1.0F;
    std::uint32_t block_level_ramp_remaining_ = 0U;
    std::array<float, 2> feedback_last_{};
    float lfo_sine_ = 0.0F;
    float lfo_cosine_ = 1.0F;
    float lfo_step_sine_ = 0.0F;
    float lfo_step_cosine_ = 1.0F;
    std::uint32_t lfo_normalize_counter_ = 0U;
    std::size_t pitch_update_counter_ = 0U;
};

} // namespace tabletfx
