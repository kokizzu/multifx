#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace tabletfx::effects {

// This kernel’s implementation and dynamic behavior are project-authored.
// Helix/HX 3.70/3.71 names Decay, Damping, Mot Rate, Rise Time, Mix, Low Freq,
// Low Gain, Low Cut, High Cut, Ducking, Level, and Trails. Those are family-
// level references only; they do not claim Stadium parameter or DSP parity.
// Line 6 publishes Decay 0.1–45 s or Infinity, Rise Time Short/Medium/Long
// (Medium default), Mix endpoint behavior, and that Dynamic Bloom ducking acts
// on feedback. Numeric ranges/defaults for the remaining controls are not in
// that guide. This project supplies and labels its own missing mappings below.
// Source: Helix/HX 3.70/3.71 release notes, Dynamic Bloom section:
// https://line6.com/support/page/kb/effects-controllers/helix/helixhx-370371-release-notes-r1052/
// Helix Stadium's model catalog lists Dynamic Bloom as Mono/Stereo, Line 6
// Original, initial appearance 1.0, but publishes no matching control table.
enum class DynamicBloomRiseTime : std::uint8_t {
    Short,
    Medium,
    Long,
};

struct DynamicBloomParameters {
    // The finite 0.1–45 s decay range and Short/Medium/Long rise choices are
    // documented in Helix/HX 3.70/3.71 references, not asserted as Stadium
    // parameter parity. Infinity uses unity feedback plus the hard state clamp.
    float decay_seconds = 2.4F;       // project default; finite range 0.1–45 s
    bool infinite_decay = false;      // project interpretation of Infinity
    DynamicBloomRiseTime rise_time = DynamicBloomRiseTime::Medium; // guide default
    // Rise-time seconds are project-authored: Short 0.15, Medium 0.45,
    // Long 1.2. Stadium does not publish these values.
    float duck_amount = 0.65F;        // project range: 0–1
    float duck_threshold_db = -24.0F; // project range: -60–-6 dBFS
    float duck_attack_ms = 8.0F;      // project range: 0.1–100 ms
    float duck_release_ms = 180.0F;   // project range: 5–2000 ms
    float predelay_ms = 12.0F;        // project range: 0–200 ms
    float damping_hz = 8000.0F;       // project range: 500–18000 Hz
    // Helix/HX calls this Mot Rate and describes echo-intensity motion. The
    // range, default, fixed 10% modulation depth, and LFO mapping are project
    // choices.
    float mot_rate_hz = 0.35F;        // project range: 0–10 Hz
    // The low band reverb-time controls are named in Helix/HX. This project
    // maps Low Gain to a decay-time multiplier of 2^(dB/6), so +6 dB doubles
    // and -6 dB halves low-band decay time. Numeric bounds are project choices.
    float low_freq_hz = 250.0F;       // project range: 20–20000 Hz
    float low_gain_db = 0.0F;         // project range: -12–+12 dB
    // Wet-output filters. Zero disables either filter; active frequency limits
    // are project-authored because Line 6 does not publish numeric ranges.
    float low_cut_hz = 0.0F;          // project range: 0 or 20–20000 Hz
    float high_cut_hz = 0.0F;         // project range: 0 or 20–20000 Hz
    float diffusion = 0.75F;          // project range: 0–1
    float mix = 0.25F;                // project range: 0–1
    float level_db = 0.0F;            // project range: -24–+12 dB
    bool trails = true;               // project bypass behavior
};

class DynamicBloomReverb final : public Effect {
public:
    static constexpr float kMinimumDecaySeconds = 0.1F;
    static constexpr float kMaximumDecaySeconds = 45.0F;
    static constexpr float kMaximumPredelayMs = 200.0F;
    static constexpr float kMinimumDampingHz = 500.0F;
    static constexpr float kMaximumDampingHz = 18000.0F;
    static constexpr float kMaximumMotionRateHz = 10.0F;
    static constexpr float kMinimumLowFrequencyHz = 20.0F;
    static constexpr float kMaximumLowFrequencyHz = 20000.0F;
    static constexpr float kMinimumLowGainDb = -12.0F;
    static constexpr float kMaximumLowGainDb = 12.0F;
    static constexpr float kMinimumCutHz = 20.0F;
    static constexpr float kMaximumCutHz = 20000.0F;
    static constexpr float kMaximumInputMagnitude = 1000000.0F;
    // Hard per-sample feedback-state ceiling; gives a strict finite state-energy
    // bound even when infinite_decay selects unity loop gain.
    static constexpr float kMaximumFeedbackState = 8.0F;

    explicit DynamicBloomReverb(float sample_rate = 48000.0F,
                                std::uint16_t channels = 2U,
                                DynamicBloomParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::uint32_t fixed_latency_samples() const noexcept;
    [[nodiscard]] const DynamicBloomParameters& parameters() const noexcept;
    [[nodiscard]] float sample_rate() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept;

    void configure(DynamicBloomParameters parameters) noexcept;
    void reset() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;

private:
    static constexpr std::size_t kLinesPerChannel = 4U;
    static constexpr std::size_t kLineCount = 8U;
    static constexpr std::array<float, kLinesPerChannel> kLineSeconds{
        0.0297F, 0.0371F, 0.0411F, 0.0533F,
    };

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] float finite_sample(float sample) const noexcept;
    [[nodiscard]] std::size_t predelay_samples() const noexcept;
    [[nodiscard]] float filter_wet(float sample,
                                   std::size_t channel) noexcept;
    void update_coefficients() noexcept;
    void clear_state() noexcept;
    void process_frame(float input_left, float input_right,
                       float& wet_left, float& wet_right,
                       bool accept_input) noexcept;
    [[nodiscard]] float rise_seconds() const noexcept;
    [[nodiscard]] float bloom_scale() const noexcept;
    [[nodiscard]] float duck_scale() const noexcept;
    [[nodiscard]] float motion_scale() const noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    DynamicBloomParameters parameters_{};
    std::array<std::vector<float>, kLineCount> delay_lines_{};
    std::array<std::size_t, kLineCount> line_positions_{};
    std::array<std::size_t, kLineCount> line_lengths_{};
    std::array<float, kLineCount> feedback_gains_{};
    std::array<float, kLineCount> low_feedback_gains_{};
    std::array<float, kLineCount> damping_state_{};
    std::array<float, kLineCount> low_gain_filter_state_{};
    std::vector<float> predelay_buffer_;
    std::size_t predelay_position_ = 0U;
    std::size_t predelay_capacity_frames_ = 0U;
    std::size_t bloom_age_frames_ = 0U;
    std::size_t silence_frames_ = 0U;
    float damping_alpha_ = 1.0F;
    float low_gain_filter_alpha_ = 0.0F;
    float low_cut_alpha_ = 0.0F;
    float high_cut_alpha_ = 0.0F;
    float motion_phase_ = 0.0F;
    float motion_phase_step_ = 0.0F;
    std::array<float, 2U> wet_highpass_input_{};
    std::array<float, 2U> wet_highpass_output_{};
    std::array<float, 2U> wet_lowpass_state_{};
    float duck_threshold_linear_ = 0.0630957F;
    float duck_envelope_ = 0.0F;
    float duck_attack_coefficient_ = 0.0F;
    float duck_release_coefficient_ = 0.0F;
    bool bloom_active_ = false;
    bool onset_armed_ = true;
};

} // namespace tabletfx::effects
