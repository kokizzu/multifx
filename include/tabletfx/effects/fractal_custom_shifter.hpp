#pragma once

#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/fractal_diatonic_harmonizer.hpp"
#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx::effects {

struct FractalCustomShifterVoiceParameters {
    // Index order is C, C#, D, ... B. A single entry is applied to every
    // octave of that pitch class. These are project-authored editable maps.
    std::array<std::int8_t, 12> note_shift_semitones{
        7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7};
    float detune_cents = 0.0F;
    float delay_ms = 0.0F;
    float level_db = -9.0F;
    float pan_percent = 0.0F;
};

struct FractalCustomShifterConfig {
    // Fractal's custom scales use A as the reference root. Key transposes both
    // maps relative to that root; C=0, ..., B=11 in this project control.
    int key = 9;
    // Fractal names Glide Time but does not publish bounds/defaults. Project
    // range is 0–500 ms and the project default is immediate note changes.
    float glide_ms = 0.0F;
    float mix = 0.35F;
    // Project-authored common Pitch-block Level range/default.
    float master_level_db = 0.0F;
    // Project-authored cepstral formant correction and envelope shift. These
    // controls are independent of input pitch transposition and default off/0.
    bool formant_correction_enabled = false;
    float formant_shift_semitones = 0.0F;
    std::array<FractalCustomShifterVoiceParameters, 2> voices{{
        {},
        {{12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12},
         0.0F, 0.0F, -9.0F, 0.0F},
    }};
};

// Project-authored, monophonic-tracked two-voice custom-scale pitch shifter.
// The detector and audio pitch shifter are shared algorithms from the existing
// Fractal-family project effects; this class does not claim Fractal DSP or
// input-chord tracking. Dry audio remains immediate. Wet shifting reads from
// bounded history, and optional per-voice delay is separate from tracker
// response and fixed dry-path latency.
class FractalCustomShifter final : public tabletfx::Effect {
public:
    explicit FractalCustomShifter(float sample_rate = 48000.0F,
                                  std::uint16_t channels = 2);
    ~FractalCustomShifter() override = default;

    FractalCustomShifter(const FractalCustomShifter&) = delete;
    FractalCustomShifter& operator=(const FractalCustomShifter&) = delete;
    FractalCustomShifter(FractalCustomShifter&&) = delete;
    FractalCustomShifter& operator=(FractalCustomShifter&&) = delete;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "fractal-custom-shifter";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::uint32_t latency_samples() const noexcept { return 0U; }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] float detected_input_frequency_hz() const noexcept {
        return detected_input_frequency_hz_;
    }
    [[nodiscard]] int detected_input_midi_note() const noexcept {
        return detected_input_midi_note_;
    }
    [[nodiscard]] bool has_valid_pitch() const noexcept { return has_valid_pitch_; }
    [[nodiscard]] const FractalCustomShifterConfig& config() const noexcept {
        return config_;
    }

    [[nodiscard]] bool configure(
        const FractalCustomShifterConfig& config) noexcept;
    void set_enabled(bool enabled) noexcept;
    [[nodiscard]] bool enabled() const noexcept { return enabled_; }
    void reset() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

    [[nodiscard]] static FractalCustomShifterConfig sanitize(
        FractalCustomShifterConfig config) noexcept;
    [[nodiscard]] static int shift_for_note(
        const FractalCustomShifterConfig& config, std::size_t voice,
        int input_midi_note) noexcept;

private:
    [[nodiscard]] static FractalChromaticPitchParameters reserve_shifter_state(
        float sample_rate) noexcept;
    void accept_pitch(float frequency_hz) noexcept;
    void update_voice_shifts(int input_midi_note) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    FractalDiatonicHarmonizer::PitchTracker tracker_;
    // PitchTracker scratch is caller-owned so multiple trackers can share it
    // sequentially without allocating in the audio callback. Keep the shifter
    // footprint unchanged from when these arrays lived inside PitchTracker.
    std::array<float, 4096> tracker_frame_scratch_{};
    std::array<float, 4096> tracker_difference_scratch_{};
    FractalChromaticPitch shifter_;
    FractalCustomShifterConfig config_{};
    std::array<float, 2> current_shift_semitones_{};
    std::array<float, 2> target_shift_semitones_{};
    float glide_alpha_per_sample_ = 1.0F;
    float detected_input_frequency_hz_ = 0.0F;
    float pending_input_frequency_hz_ = 0.0F;
    int detected_input_midi_note_ = 0;
    std::uint8_t pending_pitch_observations_ = 0U;
    bool has_valid_pitch_ = false;
    bool enabled_ = true;
};

}  // namespace tabletfx::effects
