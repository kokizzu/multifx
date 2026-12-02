#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

enum class FractalChromaticPitchMode : std::uint8_t {
    Dual,
    Quad,
    QuadDelay,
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
};

struct FractalChromaticPitchParameters {
    FractalChromaticPitchMode mode = FractalChromaticPitchMode::Dual;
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
    float master_level_db = 0.0F;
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
// This processor is not a Fractal algorithm or sound match. It uses a bounded
// 20 ms dual-tap crossfade shifter. The direct dry path is immediate; pitch
// voices read from a 1-sample minimum age through a 20 ms pitch window, plus
// each voice's optional delay. A single fixed two-channel history buffer is
// shared by all four voices. Quad Chromatic Delay allocates a separate mono
// delay line only for each enabled voice with a nonzero post-shifter delay;
// parameter updates may therefore allocate, while process() never does. The
// dual/quad names do not imply vendor parity.
class FractalChromaticPitch final : public Effect {
public:
    // The project-authored shifter reads at least one sample behind the frame
    // just written. Its 20 ms pitch window bounds shifted wet read ages to
    // roughly 0.021–20.021 ms at 48 kHz, before the per-voice delay. Exact
    // latency varies with the two-head crossfade phase; dry remains immediate.
    explicit FractalChromaticPitch(
        float sample_rate = 48000.0F,
        FractalChromaticPitchParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "fractal-chromatic-pitch";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    void configure(float sample_rate,
                   FractalChromaticPitchParameters parameters) noexcept;
    void set_parameters(FractalChromaticPitchParameters parameters) noexcept;
    // Control-thread update for a pre-reserved configuration. It preserves the
    // pitch and delay ring positions, performs no allocation, and fails if any
    // requested post-delay exceeds the allocated line capacity.
    [[nodiscard]] bool set_parameters_realtime(
        FractalChromaticPitchParameters parameters) noexcept;
    // Small allocation-free updates for tracker-driven pitch changes.
    [[nodiscard]] bool set_voice_pitch_realtime(
        std::size_t voice, float shift_semitones) noexcept;
    [[nodiscard]] bool set_voice_enabled_realtime(
        std::size_t voice, bool enabled) noexcept;
    [[nodiscard]] FractalChromaticPitchParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] static FractalChromaticPitchParameters sanitize(
        FractalChromaticPitchParameters parameters) noexcept;

private:
    struct VoiceState {
        float ratio = 1.0F;
        float phase = 0.0F;
        float window_frames = 960.0F;
        float delay_frames = 0.0F;
        float post_delay_frames = 0.0F;
        std::size_t post_delay_write_frame = 0U;
        float level = 0.0F;
        float pan_left = 0.70710678F;
        float pan_right = 0.70710678F;
        bool enabled = false;
    };

    static constexpr float kPitchWindowMs = 20.0F;
    static constexpr float kMaximumLfoRateHz = 10.0F;

    void rebuild_voice_states() noexcept;
    [[nodiscard]] bool can_rebuild_voice_states_realtime(
        const FractalChromaticPitchParameters& parameters) const noexcept;
    void rebuild_voice_state_realtime(std::size_t voice) noexcept;
    void rebuild_quad_delay_line(std::size_t voice,
                                 std::size_t required_frames) noexcept;
    [[nodiscard]] float process_quad_delay(std::size_t voice,
                                           float input) noexcept;
    [[nodiscard]] float read_interpolated(float delay_frames,
                                          std::size_t channel) const noexcept;
    [[nodiscard]] float process_voice(std::size_t voice,
                                      std::size_t input_channel,
                                      float lfo_cents) noexcept;
    void update_lfo_rate() noexcept;

    float sample_rate_ = 48000.0F;
    FractalChromaticPitchParameters parameters_{};
    std::array<VoiceState, 4> voice_state_{};
    std::vector<float> history_;
    std::array<std::vector<float>, 4> quad_delay_history_{};
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    float master_level_ = 1.0F;
    std::array<float, 2> feedback_last_{};
    float lfo_sine_ = 0.0F;
    float lfo_cosine_ = 1.0F;
    float lfo_step_sine_ = 0.0F;
    float lfo_step_cosine_ = 1.0F;
    std::uint32_t lfo_normalize_counter_ = 0U;
};

} // namespace tabletfx
