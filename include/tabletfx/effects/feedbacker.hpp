#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx::effects {

enum class FeedbackerType : std::uint8_t {
    OctaveDown,
    Unison,
    OctaveUp,
    OctaveAndFifth,
    TwoOctaves,
    TwoOctavesAndThird,
    TwoOctavesAndFifth,
    TwoOctavesAndSeventh,
    MidToLow,
    HighToLow,
    RandomOnset,
    RandomTrigger,
};

enum class FeedbackerDryKill : std::uint8_t {
    Off,
    On,
    Always,
};

// Project-authored controls. Line 6's public model descriptions do not publish
// numeric bounds or defaults for Stadium Feedbacker. These values are not
// claimed to match Line 6 settings, DSP, or sound.
struct FeedbackerParameters {
    FeedbackerType type = FeedbackerType::Unison;
    float feedback_gain = 0.18F;            // [0, 1].
    float attack_ms = 35.0F;                 // [0, 2000] ms.
    float release_ms = 750.0F;               // [0, 5000] ms.
    FeedbackerDryKill dry_kill = FeedbackerDryKill::Off;
    float dry_level = 0.85F;                 // Linear gain, [0, 1].
    float silence_threshold_db = -54.0F;      // [−90, 0] dBFS.
    float onset_threshold_db = -32.0F;        // [−72, −6] dBFS.
    float offset_threshold_db = 12.0F;        // Rapid-drop threshold [0, 36] dB.
    bool trails_on_bypass = false;
};

/*
 * Project-authored, low-latency feedback-tone effect. It estimates one note
 * from positive-going input crossings and generates one phase-continuous
 * oscillator. Processing adds no fixed sample delay, uses fixed object state,
 * and does not allocate in process(). Pitch response depends on input period
 * (about one cycle after an onset); the value is exposed for measurement.
 *
 * The fixed interval modes generate one note relative to a monophonic estimate.
 * Mid/High-to-Low choose a harmonic below a project-selected ceiling and step
 * downward as the input envelope falls. Random Onset chooses a project interval
 * on a detected attack; Random Trigger changes interval on retrigger(). This
 * implementation does not analyze chords, choose the lowest/loudest note in a
 * chord, reproduce Line 6's Feedbacker algorithm, or claim its settings/DSP.
 *
 * Configure parameters and call retrigger() on the audio thread or while
 * processing is stopped. The host should bypass this effect by default.
 */
class Feedbacker final : public tabletfx::Effect {
public:
    explicit Feedbacker(float sample_rate = 48000.0F,
                        std::uint16_t channels = 1U,
                        FeedbackerParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "feedbacker";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] const FeedbackerParameters& parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] std::size_t fixed_dry_path_latency_samples() const noexcept {
        return 0U;
    }
    [[nodiscard]] std::size_t last_pitch_response_samples() const noexcept {
        return last_pitch_response_samples_;
    }

    void configure(FeedbackerParameters parameters) noexcept;
    void retrigger() noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kMinimumTrackedHz = 55.0F;
    static constexpr float kMaximumTrackedHz = 1600.0F;
    static constexpr float kCrossingFloor = 1.0e-4F;
    static constexpr std::uint32_t kNormalizePeriod = 256U;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static FeedbackerType sanitize_type(
        FeedbackerType type) noexcept;
    [[nodiscard]] static FeedbackerDryKill sanitize_dry_kill(
        FeedbackerDryKill mode) noexcept;
    [[nodiscard]] static float db_to_linear(float db) noexcept;
    [[nodiscard]] static float envelope_alpha(float milliseconds,
                                               float sample_rate) noexcept;
    [[nodiscard]] static int interval_semitones(
        FeedbackerType type) noexcept;
    [[nodiscard]] static bool is_descending_type(
        FeedbackerType type) noexcept;

    void update_input_state(float analysis_sample) noexcept;
    void update_pitch(float analysis_sample) noexcept;
    void handle_onset() noexcept;
    void handle_retrigger() noexcept;
    void choose_random_interval(bool require_change) noexcept;
    void set_oscillator_frequency() noexcept;
    [[nodiscard]] float next_oscillator_sample() noexcept;
    void process_bypassed_frame(float dry_left, float dry_right,
                                float* output_left,
                                float* output_right) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 1U;
    FeedbackerParameters parameters_{};

    float silence_threshold_linear_ = 0.00199526F;
    float onset_threshold_linear_ = 0.0251189F;
    float offset_drop_ratio_ = 0.251189F;
    float fast_envelope_alpha_ = 0.00692F;
    float slow_envelope_alpha_ = 0.0005207F;
    float attack_alpha_ = 0.000595F;
    float release_alpha_ = 0.0000278F;

    std::size_t sample_index_ = 0U;
    std::size_t onset_sample_index_ = 0U;
    std::size_t last_crossing_sample_ = 0U;
    std::size_t smoothed_period_samples_ = 0U;
    std::size_t last_pitch_response_samples_ = 0U;
    std::uint32_t normalization_counter_ = 0U;
    std::uint32_t random_state_ = 0x4D595DF4U;

    float previous_analysis_sample_ = 0.0F;
    float fast_envelope_ = 0.0F;
    float slow_envelope_ = 0.0F;
    float voice_envelope_ = 0.0F;
    float tracked_frequency_hz_ = 0.0F;
    float oscillator_frequency_hz_ = 0.0F;
    float oscillator_phase_sine_ = 0.0F;
    float oscillator_phase_cosine_ = 1.0F;
    float oscillator_step_sine_ = 0.0F;
    float oscillator_step_cosine_ = 1.0F;
    float harmonic_descent_threshold_ = 0.0F;

    int selected_interval_semitones_ = 0;
    std::uint32_t harmonic_multiplier_ = 1U;
    bool have_crossing_ = false;
    bool have_tracked_pitch_ = false;
    bool response_pending_ = false;
    bool onset_armed_ = true;
    bool offset_killed_ = false;
    bool retrigger_pending_ = false;
};

} // namespace tabletfx::effects
