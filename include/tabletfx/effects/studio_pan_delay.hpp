#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

enum class StudioDelayPanMode : std::uint8_t {
    Sine,
    Triangle,
    Envelope,
};

// Project-authored modulation choices; Fender names Mod Mode but does not
// publish its selectable values.
enum class StudioDelayModMode : std::uint8_t {
    Sine,
    Triangle,
    Random,
    Triggered,
};

// Project-authored beat divisions; Fender documents Tap Division but does not
// publish the selectable division list.
enum class StudioDelayTapDivision : std::uint8_t {
    Whole,
    DottedHalf,
    Half,
    DottedQuarter,
    Quarter,
    QuarterTriplet,
    DottedEighth,
    Eighth,
    EighthTriplet,
    DottedSixteenth,
    Sixteenth,
    SixteenthTriplet,
    DottedThirtySecond,
    ThirtySecond,
    DottedSixtyFourth,
    SixtyFourth,
};

struct StudioPanDelayParameters {
    // Free time is retained while sync is enabled. Its default, tempo range,
    // and note divisions below are project-authored choices.
    float delay_time_ms = 350.0F;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F; // project range 20..300 BPM
    StudioDelayTapDivision tap_division = StudioDelayTapDivision::Quarter;
    float feedback = 0.25F; // project range 0..0.9
    float mix = 0.25F;      // project range 0..1, linear dry/wet

    // Fender documents Low Cut and High Cut on the delay repeats but publishes
    // no numeric ranges/defaults. Zero disables each project-authored one-pole
    // filter; enabled values use 20 Hz..min(20 kHz, 0.45 * sample rate).
    float low_cut_hz = 0.0F;
    float high_cut_hz = 0.0F;

    // Fender documents Mod Rate, Mod Depth, and Mod Mode but publishes no
    // values/defaults. These bounds/defaults are project choices. Depth is
    // the peak delay-time excursion on either side of the selected delay.
    float mod_rate_hz = 0.8F; // project range 0.05..10 Hz
    float mod_depth_ms = 0.0F; // project range 0..10 ms
    StudioDelayModMode mod_mode = StudioDelayModMode::Sine;

    // Project-authored bypass tail behavior, default off.
    bool spillover = false;

    // Fender documents Pan Rate, Pan Depth, and these three modes, but not
    // numeric ranges or defaults. These ranges/defaults are project choices.
    float pan_rate_hz = 0.5F; // project range 0.05..20 Hz
    float pan_depth = 0.75F;  // project range 0..1 excursion
    StudioDelayPanMode pan_mode = StudioDelayPanMode::Sine;

    // Project-authored hard bypass. It passes dry audio and stops new input
    // entering the delay line while feedback tails decay silently.
    bool bypass = false;
};

/*
 * Project-authored stereo delay informed by the Studio Delay controls in the
 * Fender Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 50. That
 * guide lists Time, Tap Division, Feedback, Mix, Low Cut, High Cut, Mod Rate,
 * Mod Depth, Mod Mode, Pan Rate, Pan Depth, Pan Mode (Sine/Tri/Env),
 * and Spillover. Fender firmware v1.6.34 later documents Studio Delay Time
 * from 30 to 2000 ms. This implementation uses that documented current time
 * span; its 350 ms default, Feedback range/default, Mix default, Pan Rate/Depth
 * bounds/defaults, envelope interpretation, panning law, and smoothing are
 * project-authored choices, not Fender defaults or DSP.
 *
 * This implementation uses project-authored Mod Rate/Depth/Mode and Spillover
 * controls. Modulation changes the wet delay read position independently of
 * Pan Rate/Depth/Mode. Project Mod Rate is 0.05..10 Hz (default 0.8 Hz), Mod
 * Depth is 0..10 ms peak excursion (default 0), and Mod Mode offers
 * Sine/Triangle/Random/Triggered (default Sine); Fender publishes no curves,
 * range, or defaults. Triggered mode restarts its modulation phase on an input
 * crossing above a project-authored -36 dBFS threshold and rearms below
 * -42 dBFS. Spillover defaults off; when enabled, bypass passes dry at unity,
 * adds the stored wet tail at the current Mix level, and stops feeding new
 * input to the ring. These controls do not claim Fender settings or DSP parity.
 *
 * The implemented effect is a stereo feedback delay with wet-repeat panning,
 * optional project-authored Low/High Cut filters on the repeat feedback path,
 * optional tempo sync, and delay-time modulation. The cut controls default
 * off and use one-pole project filters; their ranges, topology, and defaults
 * are not Fender values.
 * Tempo sync is disabled by default;
 * its 20–300 BPM range, 120 BPM default, and whole-through-1/64 division list
 * are project choices because the guide does not publish them. The project
 * does not reproduce Fender DSP or sound. The guide does not define Envelope behavior;
 * here it means a smoothed input-level detector reduces Pan Depth as input
 * level rises. Mono input is
 * accepted but cannot produce stereo panning. The dry path has zero fixed
 * latency. An active instance allocates its ring during construction; a
 * bypassed instance defers allocation until prepare() or activation. process()
 * performs no allocation.
 *
 * Sources:
 * https://www.fmicassets.com/Damroot/Original/10018/
 * OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf
 * https://support.fender.com/hc/en-us/articles/46768129660315-
 * Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates
 */
class StudioPanDelay final : public Effect {
public:
    explicit StudioPanDelay(float sample_rate = 48000.0F,
                            StudioPanDelayParameters parameters = {});
    StudioPanDelay(float sample_rate, float max_delay_ms,
                   StudioPanDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "studio-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] std::size_t fixed_latency_frames() const noexcept {
        return 0U;
    }
    [[nodiscard]] float maximum_delay_ms() const noexcept;
    [[nodiscard]] float effective_delay_ms() const noexcept;
    [[nodiscard]] float effective_feedback() const noexcept {
        return current_feedback_;
    }
    [[nodiscard]] float effective_mix() const noexcept {
        return current_mix_;
    }
    [[nodiscard]] StudioPanDelayParameters parameters() const noexcept {
        return parameters_;
    }

    void configure(StudioPanDelayParameters parameters) noexcept;
    // Allocate and clear the fixed ring before enabling processing. Safe to
    // call repeatedly; never allocates from process().
    [[nodiscard]] bool prepare() noexcept;
    void set_delay_time_ms(float delay_time_ms) noexcept;
    void set_tempo_sync(bool enabled) noexcept;
    void set_tempo_bpm(float tempo_bpm) noexcept;
    void set_tap_division(StudioDelayTapDivision division) noexcept;
    void set_feedback(float feedback) noexcept;
    void set_mix(float mix) noexcept;
    void set_low_cut_hz(float frequency_hz) noexcept;
    void set_high_cut_hz(float frequency_hz) noexcept;
    void set_mod_rate_hz(float rate_hz) noexcept;
    void set_mod_depth_ms(float depth_ms) noexcept;
    void set_mod_mode(StudioDelayModMode mode) noexcept;
    void set_spillover(bool enabled) noexcept;
    void set_pan_rate_hz(float rate_hz) noexcept;
    void set_pan_depth(float depth) noexcept;
    void set_pan_mode(StudioDelayPanMode mode) noexcept;
    void set_bypass(bool bypass) noexcept;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumDelayMs = 30.0F;
    static constexpr float kMaximumDelayMs = 2000.0F;
    static constexpr float kMinimumFeedback = 0.0F;
    static constexpr float kMaximumFeedback = 0.9F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 20.0F;
    static constexpr float kMinimumModRateHz = 0.05F;
    static constexpr float kMaximumModRateHz = 10.0F;
    static constexpr float kMinimumModDepthMs = 0.0F;
    static constexpr float kMaximumModDepthMs = 10.0F;
    // Trigger threshold and rearm hysteresis are project-authored choices.
    static constexpr float kModTriggerThreshold = 0.015848932F; // -36 dBFS
    static constexpr float kModTriggerRearmThreshold = 0.007943282F; // -42 dBFS
    static constexpr float kMinimumCutHz = 20.0F;
    static constexpr float kMaximumCutHz = 20000.0F;
    static constexpr float kMinimumTempoBpm = 20.0F;
    static constexpr float kMaximumTempoBpm = 300.0F;
    static constexpr float kDefaultTempoBpm = 120.0F;
    static constexpr float kDefaultDelayMs = 350.0F;
    static constexpr float kDefaultFeedback = 0.25F;
    static constexpr float kDefaultMix = 0.25F;
    static constexpr float kParameterRampMs = 10.0F;
    static constexpr float kEnvelopeAttackMs = 8.0F;
    static constexpr float kEnvelopeReleaseMs = 120.0F;
    static constexpr float kEnvelopeFullScale = 0.5F;
    static constexpr float kMaximumSignal = 8.0F;
    static constexpr std::size_t kMaximumStorageBytes = 2U * 1024U * 1024U;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] float bounded_cutoff(float value,
                                       float fallback) const noexcept;
    [[nodiscard]] static StudioDelayPanMode sanitize_mode(
        StudioDelayPanMode mode) noexcept;
    [[nodiscard]] static StudioDelayModMode sanitize_mod_mode(
        StudioDelayModMode mode) noexcept;
    [[nodiscard]] static float safe_signal(float sample) noexcept;
    [[nodiscard]] static std::array<float, 3U> mode_weights(
        StudioDelayPanMode mode) noexcept;
    [[nodiscard]] static std::array<float, 4U> mod_mode_weights(
        StudioDelayModMode mode) noexcept;
    [[nodiscard]] float waveform_value() const noexcept;
    [[nodiscard]] float modulation_value() const noexcept;
    [[nodiscard]] float delay_frames_for_ms(float milliseconds) const noexcept;
    [[nodiscard]] float selected_delay_time_ms() const noexcept;
    void update_delay_target() noexcept;
    [[nodiscard]] std::size_t control_ramp_frames() const noexcept;
    [[nodiscard]] float read_delayed(float delay_frames,
                                     std::size_t channel) const noexcept;
    void update_envelope_coefficients() noexcept;
    void update_repeat_filter_coefficients() noexcept;
    [[nodiscard]] float filter_repeat_sample(float sample,
                                             std::size_t channel) noexcept;
    void prepare_oscillator() noexcept;
    void prepare_mod_oscillator() noexcept;
    void start_delay_ramp(float target) noexcept;
    void start_feedback_ramp(float target) noexcept;
    void start_mix_ramp(float target) noexcept;
    void start_depth_ramp(float target) noexcept;
    void start_mode_ramp(StudioDelayPanMode mode) noexcept;
    void start_mod_depth_ramp(float target) noexcept;
    void start_mod_mode_ramp(StudioDelayModMode mode) noexcept;
    void advance_controls() noexcept;
    void advance_oscillator() noexcept;
    void advance_modulation() noexcept;
    [[nodiscard]] float next_random_modulation() noexcept;

    float sample_rate_ = 48000.0F;
    float requested_max_delay_ms_ = kMaximumDelayMs;
    std::size_t capacity_frames_ = 0U;
    std::size_t write_frame_ = 0U;
    std::vector<float> storage_;
    StudioPanDelayParameters parameters_{};

    float current_delay_frames_ = 0.0F;
    float target_delay_frames_ = 0.0F;
    float delay_frames_step_ = 0.0F;
    std::size_t delay_ramp_remaining_ = 0U;
    float current_feedback_ = 0.25F;
    float target_feedback_ = 0.25F;
    float feedback_step_ = 0.0F;
    std::size_t feedback_ramp_remaining_ = 0U;
    float current_mix_ = kDefaultMix;
    float target_mix_ = kDefaultMix;
    float mix_step_ = 0.0F;
    std::size_t mix_ramp_remaining_ = 0U;

    float low_cut_coefficient_ = 0.0F;
    float high_cut_coefficient_ = 0.0F;
    std::array<float, 2U> low_cut_previous_input_{};
    std::array<float, 2U> low_cut_previous_output_{};
    std::array<float, 2U> high_cut_previous_output_{};

    float mod_phase_increment_ = 0.0F;
    float mod_phase_ = 0.0F;
    float mod_sine_increment_ = 0.0F;
    float mod_cosine_increment_ = 1.0F;
    float mod_sine_phase_ = 0.0F;
    float mod_cosine_phase_ = 1.0F;
    float triggered_mod_phase_ = 0.0F;
    float triggered_mod_sine_phase_ = 0.0F;
    float triggered_mod_cosine_phase_ = 1.0F;
    float held_random_modulation_ = 0.0F;
    std::uint32_t modulation_random_state_ = 0x6D2B79F5U;
    bool modulation_trigger_armed_ = true;
    float current_mod_depth_ms_ = 0.0F;
    float mod_depth_target_ms_ = 0.0F;
    float mod_depth_step_ms_ = 0.0F;
    std::size_t mod_depth_ramp_remaining_ = 0U;
    std::array<float, 4U> mod_mode_weights_{1.0F, 0.0F, 0.0F, 0.0F};
    std::array<float, 4U> mod_mode_steps_{};
    std::array<float, 4U> mod_mode_targets_{1.0F, 0.0F, 0.0F, 0.0F};
    std::size_t mod_mode_ramp_remaining_ = 0U;
    std::uint32_t mod_normalization_counter_ = 0U;

    float effective_pan_rate_hz_ = 0.5F;
    float phase_increment_ = 0.0F;
    float phase_ = 0.0F;
    float sine_increment_ = 0.0F;
    float cosine_increment_ = 1.0F;
    float sine_phase_ = 0.0F;
    float cosine_phase_ = 1.0F;
    float envelope_level_ = 0.0F;
    float attack_coefficient_ = 0.0F;
    float release_coefficient_ = 0.0F;
    float current_depth_ = 0.75F;
    float depth_target_ = 0.75F;
    float depth_step_ = 0.0F;
    std::size_t depth_ramp_remaining_ = 0U;
    std::array<float, 3U> mode_weights_{1.0F, 0.0F, 0.0F};
    std::array<float, 3U> mode_steps_{};
    std::array<float, 3U> mode_targets_{1.0F, 0.0F, 0.0F};
    std::size_t mode_ramp_remaining_ = 0U;
    std::uint32_t normalization_counter_ = 0U;
    bool initialized_ = false;
};

} // namespace tabletfx
