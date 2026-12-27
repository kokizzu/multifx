#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/delay_timing.hpp"
#include "tabletfx/effects/euclidean_delay.hpp"
#include "tabletfx/effects/formant_filter.hpp"
#include "tabletfx/effects/four_band_resonator.hpp"
#include "tabletfx/effects/resonator.hpp"
#include "tabletfx/effects/diatonic_harmonizer.hpp"
#include "tabletfx/effects/fractal_diatonic_harmonizer.hpp"
#include "tabletfx/effects/pitch_arpeggiator.hpp"
#include "tabletfx/effects/mono_guitar_synth.hpp"
#include "tabletfx/effects/audio_driven_synth.hpp"
#include "tabletfx/effects/note_generator.hpp"
#include "tabletfx/effects/octobot.hpp"
#include "tabletfx/effects/octave_fuzz.hpp"
#include "tabletfx/effects/octave_divider.hpp"
#include "tabletfx/effects/double_take.hpp"
#include "tabletfx/effects/eq5_graphic.hpp"
#include "tabletfx/effects/xr1_global_eq.hpp"
#include "tabletfx/effects/fractal_bias_trem.hpp"
#include "tabletfx/effects/vibratone.hpp"
#include "tabletfx/effects/optical_tremolo.hpp"
#include "tabletfx/effects/rock_box_dist.hpp"
#include "tabletfx/effects/greer_lightspeed.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/mice_distortion.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/reel_distorted.hpp"
#include "tabletfx/effects/brit_viceroy.hpp"
#include "tabletfx/effects/twelve_string_doubler.hpp"
#include "tabletfx/effects/rock_box_boost.hpp"
#include "tabletfx/effects/stereo_panner.hpp"
#include "tabletfx/effects/am_ring_mod.hpp"
#include "tabletfx/effects/tape_echo.hpp"
#include "tabletfx/effects/xr1_wow_flutter.hpp"
#include "tabletfx/effects/fractal_three_voice_synth.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/effects/resonant_delay.hpp"
#include "tabletfx/effects/pitch_feedback_delay.hpp"
#include "tabletfx/effects/feedback_generator.hpp"
#include "tabletfx/effects/feedbacker.hpp"
#include "tabletfx/effects/glooper.hpp"
#include "tabletfx/effects/ladder_filter.hpp"
#include "tabletfx/effects/fast_hard_gate.hpp"
#include "tabletfx/effects/gate_expander.hpp"
#include "tabletfx/effects/adaptive_noise_reducer.hpp"
#include "tabletfx/effects/shimmer_reverb.hpp"
#include "tabletfx/effects/shimmer_verb.hpp"
#include "tabletfx/effects/spectral_reverb.hpp"
#include "tabletfx/effects/dattorro_reverb.hpp"
#include "tabletfx/effects/grain_delay.hpp"
#include "tabletfx/effects/harmonic_resonator.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/bit_crusher.hpp"
#include "tabletfx/effects/harmonic_tremolo.hpp"
#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"
#include "tabletfx/effects/ratchet.hpp"
#include "tabletfx/effects/nonlinear_reverb.hpp"
#include "tabletfx/effects/heliosphere_delay.hpp"
#include "tabletfx/effects/dynamic_bloom.hpp"
#include "tabletfx/effects/crystal_echoes.hpp"
#include "tabletfx/effects/auto_swell_delay.hpp"
#include "tabletfx/effects/auto_pan.hpp"
#include "tabletfx/effects/megatap_delay.hpp"
#include "tabletfx/effects/de_esser.hpp"
#include "tabletfx/effects/pugilist.hpp"
#include "tabletfx/effects/vibe.hpp"
#include "tabletfx/effects/multi_delay.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/plex_verb.hpp"
#include "tabletfx/effects/celestial_reverb.hpp"
#include "tabletfx/effects/cloud_reverb.hpp"
#include "tabletfx/effects/chamber_reverb.hpp"
#include "tabletfx/effects/mercator_distortion.hpp"
#include "tabletfx/effects/porta_preamp.hpp"
#include "tabletfx/effects/pitch_sequence.hpp"
#include "tabletfx/effects/poly_sustain.hpp"
#include "tabletfx/effects/step_filter_delay.hpp"
#include "tabletfx/effects/step_tremolo.hpp"
#include "tabletfx/effects/stereo_filter.hpp"
#include "tabletfx/effects/volume_pan.hpp"
#include "tabletfx/effects/studio_pan_delay.hpp"
#include "tabletfx/effects/shuffling_looper.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"
#include "tabletfx/effects/dimension_chorus.hpp"
#include "tabletfx/effects/tone_master_pro_3d_chorus.hpp"
#include "tabletfx/effects/tone_master_modulated_large_hall.hpp"
#include "tabletfx/effects/pitch_ring_mod.hpp"
#include "tabletfx/effects/fractal_surround_delay.hpp"
#include "tabletfx/effects/poly_detune.hpp"
#include "tabletfx/effects/fractal_chromatic_harmonizer.hpp"
#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/triple_double_chorus.hpp"
#include "tabletfx/effects/modulated_delay.hpp"
#include "tabletfx/effects/five_band_eq.hpp"
#include "tabletfx/effects/stadium_seven_band_peq.hpp"
#include "tabletfx/effects/looper.hpp"
#include "tabletfx/effects/deluxe_looper.hpp"
#include "tabletfx/effects/chromatic_pitch_delay.hpp"
#include "tabletfx/effects/mutant_filter.hpp"
#include "tabletfx/effects/phase_invert.hpp"
#include "tabletfx/effects/pick_burst.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx {

class Gain final : public Effect {
public:
    explicit Gain(float gain_db = 0.0F, float sample_rate = 48000.0F,
                  float smoothing_ms = 10.0F) noexcept;
    [[nodiscard]] std::string_view id() const noexcept override { return "gain"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }
    void set_gain_db(float gain_db) noexcept;
    void set_gain_db_immediate(float gain_db) noexcept;
    [[nodiscard]] float gain_db() const noexcept { return gain_db_; }
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void reset() noexcept override;
    void configure_smoothing(float sample_rate, float smoothing_ms) noexcept;

private:
    float gain_db_;
    float gain_;
    float target_gain_;
    float ramp_step_;
    float sample_rate_;
    float smoothing_ms_;
    std::size_t ramp_remaining_ = 0;
};

// This is a project-authored source choice, not an assertion of Helix Stadium
// source-list or DSP parity. PreEffectDry is usable when the caller supplies
// the already-available pre-effect chain buffer to process_with_detector().
enum class NoiseGateDetectorSource : std::uint8_t {
    BlockInput,
    PreEffectDry,
};

struct NoiseGateParameters {
    float threshold_db = -60.0F;
    float attenuation_db = -72.0F;
    float hysteresis_db = 3.0F;
    float attack_ms = 2.0F;
    float hold_ms = 20.0F;
    float release_ms = 80.0F;
    NoiseGateDetectorSource detector_source = NoiseGateDetectorSource::BlockInput;
};

class NoiseGate final : public Effect {
public:
    using Effect::process_with_detector;

    NoiseGate(float sample_rate, float threshold_db = -60.0F,
              float attenuation_db = -72.0F, float attack_ms = 2.0F,
              float release_ms = 80.0F) noexcept;
    NoiseGate(float sample_rate, NoiseGateParameters parameters) noexcept;
    [[nodiscard]] std::string_view id() const noexcept override { return "noise-gate"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }
    void configure(float sample_rate, float threshold_db, float attenuation_db,
                   float attack_ms, float release_ms) noexcept;
    void configure(float sample_rate, NoiseGateParameters parameters) noexcept;
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    // Uses the selected detector source while applying gain only to program
    // audio. In BlockInput mode the detector argument is ignored. In
    // PreEffectDry mode callers must supply a pre-effect dry-chain span. The
    // spans may alias; only their shared complete frames are processed, with
    // detector samples read before the corresponding program frame is changed.
    // No scratch memory or allocations are used.
    void process_with_detector(std::span<float> interleaved,
                               std::span<const float> detector,
                               std::uint16_t channels) noexcept;
    // Process program audio using an independent mono or stereo detector bus.
    // The bus and program must have matching complete frame counts; invalid
    // layouts leave audio and gate state unchanged.
    void process_with_detector(std::span<float> interleaved,
                               std::uint16_t channels,
                               std::span<const float> detector,
                               std::uint16_t detector_channels) noexcept override;
    void reset() noexcept override;

private:
    void process_impl(std::span<float> interleaved,
                      std::span<const float> detector,
                      std::uint16_t channels,
                      std::uint16_t detector_channels,
                      bool require_matching_frames) noexcept;

    float sample_rate_;
    NoiseGateDetectorSource detector_source_ = NoiseGateDetectorSource::BlockInput;
    float threshold_;
    float close_threshold_;
    float closed_gain_;
    float attack_coefficient_;
    float release_coefficient_;
    float envelope_ = 0.0F;
    float gain_ = 0.0F;
    std::size_t hold_duration_samples_ = 0;
    std::size_t hold_remaining_samples_ = 0;
    bool gate_open_ = false;
};

class SoftDrive final : public Effect {
public:
    explicit SoftDrive(float drive = 1.0F) noexcept;
    [[nodiscard]] std::string_view id() const noexcept override { return "soft-drive"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }
    void set_drive(float drive) noexcept;
    void ramp_drive(float drive, std::uint32_t frames) noexcept;
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;

private:
    float drive_;
    float normalization_;
    float target_ = 1.0F;
    float step_ = 0.0F;
    std::uint32_t remaining_ = 0;
};

inline constexpr std::size_t maximum_delay_taps = 4;
// Project Standard Delay ID 21 capacity. Other Delay instances keep their
// explicitly supplied maximum or the generic two-second constructor default.
inline constexpr float standard_delay_maximum_ms = 16000.0F;

class Delay final : public Effect {
public:
    Delay(float sample_rate, std::uint16_t channels, float max_delay_ms = 2000.0F,
          float delay_ms = 350.0F, float feedback = 0.25F, float mix = 0.25F,
          bool reserve_dual_line = false);
    [[nodiscard]] std::string_view id() const noexcept override { return "delay"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] std::size_t delay_samples() const noexcept { return delay_samples_; }
    [[nodiscard]] float delay_time_ms() const noexcept {
        return static_cast<float>(static_cast<double>(delay_samples_) * 1000.0 /
                                  static_cast<double>(sample_rate_));
    }
    [[nodiscard]] float storage_peak() const noexcept;
    [[nodiscard]] float tap_sample(std::uint16_t channel) const noexcept;
    [[nodiscard]] std::size_t write_frame() const noexcept { return write_frame_; }
    [[nodiscard]] float feedback() const noexcept { return target_feedback_; }
    // Base Mix remains the per-effect project setting. The optional Global Mix
    // interpretation below is an additive project-authored percentage-point offset.
    [[nodiscard]] float mix() const noexcept { return target_mix_; }
    [[nodiscard]] float effective_mix() const noexcept { return mix_; }
    // Project-authored stereo wet mid/side scale: 0 is mono, 1 preserves the
    // wet stereo field, and 2 doubles the side signal. Mono processing ignores it.
    static constexpr float minimum_stereo_wet_width = 0.0F;
    static constexpr float maximum_stereo_wet_width = 2.0F;
    static constexpr float default_stereo_wet_width = 1.0F;
    [[nodiscard]] float stereo_wet_width() const noexcept {
        return target_stereo_wet_width_;
    }
    [[nodiscard]] bool global_mix_offset_enabled() const noexcept {
        return global_mix_offset_enabled_;
    }
    [[nodiscard]] float global_mix_offset() const noexcept { return global_mix_offset_; }
    [[nodiscard]] bool ping_pong_enabled() const noexcept { return target_ping_pong_; }
    [[nodiscard]] bool dual_enabled() const noexcept { return target_dual_; }
    [[nodiscard]] float tempo_bpm() const noexcept { return tempo_bpm_; }
    [[nodiscard]] DelayDivision division() const noexcept { return division_; }
    [[nodiscard]] DelayTimeMode time_mode() const noexcept { return time_mode_; }
    void configure(float delay_ms, float feedback, float mix) noexcept;
    void configure_stereo_wet_width(float width) noexcept;
    // Project interpretation of Fractal Global Mix for this Delay's shared Mix:
    // effective Mix = clamp(base Mix + offset, 0, 1). The offset is normalized
    // wet-ratio units, bounded to +/-0.50 (50 percentage points). Disabled/zero
    // is identity. Fractal's exact equation is not documented; this is not parity.
    void configure_global_mix_offset(bool enabled, float offset) noexcept;
    // Project-authored Trails on bypass. Disabled by default; when enabled, the
    // existing delay line drains its stored repeats under dry input passthrough.
    void configure_trails_on_bypass(bool enabled) noexcept;
    // Project-authored BBD-style coloration: bandwidth-limited, mildly saturated
    // repeats. This reuses the existing delay ring and adds no processor stage.
    void configure_bbd_style(bool enabled) noexcept;
    // Project-authored BBD repeat mode. MOD uses gentler saturation and a
    // small repeat-path gain match at 0.5 linear level. This does not claim
    // HeadRush DSP, control-curve, or active/bypass level-matching parity.
    void configure_bbd_mode(bool mod) noexcept;
    // Project-authored tape-style echo with bounded saturation and speed modulation.
    void configure_tape_echo(bool enabled, float saturation, float wow_depth_ms,
                             float wow_rate_hz, float flutter_depth_ms,
                             float flutter_rate_hz) noexcept;
    // Stereo wet routing crossfades over 10 ms. A mono instance keeps normal
    // same-channel delay behavior regardless of this setting.
    void configure_ping_pong(bool enabled) noexcept;
    // Independent stereo L/R delay lines. A mono instance needs the optional
    // second line reserved at construction and mixes both wet taps to mono.
    void configure_dual(float delay_a_ms, float feedback_a, float mix_a,
                        float delay_b_ms, float feedback_b, float mix_b) noexcept;
    // Four mono-derived taps with independent time, level and equal-power pan.
    // Panning is audible in stereo; mono output sums the taps at center.
    void configure_multitap(bool enabled, float feedback, float mix) noexcept;
    void configure_multitap_tap(std::size_t tap, float delay_ms,
                                float level, float pan) noexcept;
    // Selects up to four project-authored tape playback heads using the existing
    // multitap ring; this is not a model of a specific tape machine. Bit i selects
    // a head at (i + 1) times the spacing; selected
    // heads share normalized level and alternate stereo pan. This controls head
    // routing only; tape coloration remains independently controlled above.
    void configure_tape_heads(bool enabled, float head_spacing_ms = 110.0F,
                              std::uint8_t selected_heads = 0x0FU) noexcept;
    // Project-authored repeat-path high-pass/low-pass approximation; it is not
    // a claim about Axom firmware or DSP. At 48 kHz, project control bounds are
    // 20–1000 Hz (low cut) and 2–20 kHz (high cut), with sample-rate limits at
    // lower rates. Non-finite controls use 120 Hz / 6 kHz. Disabled by default;
    // affects repeats written into the delay ring, not the dry path.
    void configure_repeat_filters(bool enabled, float low_cut_hz,
                                  float high_cut_hz) noexcept;
    void configure_tempo(float bpm, DelayDivision division, float feedback,
                         float mix) noexcept;
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] std::size_t samples_for_ms(float delay_ms) const noexcept;
    [[nodiscard]] static float beats_for_division(DelayDivision division) noexcept;
    [[nodiscard]] float read_delay(std::size_t delay_samples,
                                   std::uint16_t channel) const noexcept;
    [[nodiscard]] float read_fractional_delay(float delay_samples,
                                              std::uint16_t channel) const noexcept;
    [[nodiscard]] float shape_delay_feedback(float value,
                                             std::uint16_t channel) noexcept;
    [[nodiscard]] float target_effective_mix() const noexcept;
    void set_delay_samples(std::size_t samples) noexcept;
    void set_dual_delay_samples(std::uint16_t line, std::size_t samples) noexcept;
    void retarget_parameters() noexcept;
    void advance_ramps() noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    std::size_t storage_channels_;
    bool dual_capable_;
    std::size_t delay_samples_;
    float transition_from_delay_samples_ = 1.0F;
    std::size_t delay_transition_remaining_ = 0;
    std::size_t delay_transition_total_ = 1;
    float feedback_;
    float target_feedback_;
    float feedback_step_ = 0.0F;
    float mix_;
    float target_mix_;
    float stereo_wet_width_ = default_stereo_wet_width;
    float target_stereo_wet_width_ = default_stereo_wet_width;
    float stereo_wet_width_step_ = 0.0F;
    std::size_t stereo_wet_width_ramp_remaining_ = 0;
    float global_mix_offset_ = 0.0F;
    bool global_mix_offset_enabled_ = false;
    float mix_step_ = 0.0F;
    std::size_t parameter_ramp_remaining_ = 0;
    std::size_t parameter_ramp_total_ = 1;
    float tempo_bpm_ = 120.0F;
    DelayDivision division_ = DelayDivision::quarter;
    DelayTimeMode time_mode_ = DelayTimeMode::milliseconds;
    std::size_t write_frame_ = 0;
    std::size_t capacity_frames_;
    std::vector<float> storage_;
    std::array<std::size_t, 2> dual_delay_samples_{1, 1};
    std::array<float, 2> dual_transition_from_delay_samples_{1.0F, 1.0F};
    std::array<std::size_t, 2> dual_delay_transition_remaining_{};
    std::array<float, 2> dual_feedback_{};
    std::array<float, 2> target_dual_feedback_{};
    std::array<float, 2> dual_feedback_step_{};
    std::array<float, 2> dual_mix_{};
    std::array<float, 2> target_dual_mix_{};
    std::array<float, 2> dual_mix_step_{};
    std::size_t dual_parameter_ramp_remaining_ = 0;
    std::array<std::size_t, maximum_delay_taps> multitap_delay_samples_{};
    std::array<float, maximum_delay_taps> multitap_transition_from_delay_samples_{};
    std::array<std::size_t, maximum_delay_taps> multitap_delay_transition_remaining_{};
    std::array<float, maximum_delay_taps> multitap_level_{};
    std::array<float, maximum_delay_taps> target_multitap_level_{};
    std::array<float, maximum_delay_taps> multitap_level_step_{};
    std::array<float, maximum_delay_taps> multitap_pan_left_{};
    std::array<float, maximum_delay_taps> target_multitap_pan_left_{};
    std::array<float, maximum_delay_taps> multitap_pan_left_step_{};
    std::array<float, maximum_delay_taps> multitap_pan_right_{};
    std::array<float, maximum_delay_taps> target_multitap_pan_right_{};
    std::array<float, maximum_delay_taps> multitap_pan_right_step_{};
    std::array<std::size_t, maximum_delay_taps> multitap_parameter_ramp_remaining_{};
    float bbd_mix_ = 0.0F;
    float target_bbd_mix_ = 0.0F;
    float bbd_mix_step_ = 0.0F;
    std::size_t bbd_ramp_remaining_ = 0;
    float bbd_filter_alpha_ = 0.5F;
    std::array<float, 2> bbd_filter_state_{};
    float bbd_mod_mix_ = 0.0F;
    float target_bbd_mod_mix_ = 0.0F;
    float bbd_mod_mix_step_ = 0.0F;
    std::size_t bbd_mode_ramp_remaining_ = 0;
    float tape_mix_ = 0.0F;
    float target_tape_mix_ = 0.0F;
    float tape_mix_step_ = 0.0F;
    std::size_t tape_ramp_remaining_ = 0;
    float tape_saturation_ = 0.45F;
    float target_tape_saturation_ = 0.45F;
    float tape_saturation_step_ = 0.0F;
    float tape_wow_depth_samples_ = 0.0F;
    float target_tape_wow_depth_samples_ = 0.0F;
    float tape_wow_depth_step_ = 0.0F;
    float tape_flutter_depth_samples_ = 0.0F;
    float target_tape_flutter_depth_samples_ = 0.0F;
    float tape_flutter_depth_step_ = 0.0F;
    float tape_wow_phase_increment_ = 0.0F;
    float target_tape_wow_phase_increment_ = 0.0F;
    float tape_wow_phase_step_ = 0.0F;
    float tape_flutter_phase_increment_ = 0.0F;
    float target_tape_flutter_phase_increment_ = 0.0F;
    float tape_flutter_phase_step_ = 0.0F;
    float tape_wow_phase_ = 0.0F;
    float tape_flutter_phase_ = 0.0F;
    float tape_modulation_samples_ = 0.0F;
    std::size_t tape_parameter_ramp_remaining_ = 0;
    float repeat_filter_mix_ = 0.0F;
    float target_repeat_filter_mix_ = 0.0F;
    float repeat_filter_mix_step_ = 0.0F;
    std::size_t repeat_filter_ramp_remaining_ = 0;
    float repeat_highpass_alpha_ = 0.0F;
    float target_repeat_highpass_alpha_ = 0.0F;
    float repeat_highpass_alpha_step_ = 0.0F;
    float repeat_lowpass_alpha_ = 1.0F;
    float target_repeat_lowpass_alpha_ = 1.0F;
    float repeat_lowpass_alpha_step_ = 0.0F;
    std::array<float, 2> repeat_highpass_previous_input_{};
    std::array<float, 2> repeat_highpass_previous_output_{};
    std::array<float, 2> repeat_lowpass_state_{};
    bool target_multitap_ = false;
    float multitap_route_mix_ = 0.0F;
    float multitap_route_step_ = 0.0F;
    std::size_t multitap_route_ramp_remaining_ = 0;
    bool target_ping_pong_ = false;
    float ping_pong_mix_ = 0.0F;
    float ping_pong_step_ = 0.0F;
    std::size_t ping_pong_ramp_remaining_ = 0;
    bool target_dual_ = false;
    float dual_routing_mix_ = 0.0F;
    float dual_routing_step_ = 0.0F;
    std::size_t dual_routing_ramp_remaining_ = 0;
    bool trails_on_bypass_ = false;
    bool bypassed_cleared_ = false;
};

struct FilteredDelayParameters {
    float time_ms = 350.0F;
    float feedback = 0.25F;
    float mix = 0.25F;
    float low_cut_hz = 120.0F;
    float high_cut_hz = 6000.0F;
    DelayTimeMode time_mode = DelayTimeMode::milliseconds;
    float tempo_bpm = 120.0F;
    DelayDivision division = DelayDivision::quarter;
};

// Project-authored static filtered-repeat delay. It reuses Delay's preallocated
// ring and filters only the signal re-entering that ring; dry audio is immediate.
class FilteredDelay final : public Effect {
public:
    explicit FilteredDelay(float sample_rate = 48000.0F,
                           std::uint16_t channels = 1,
                           float max_delay_ms = 2000.0F,
                           FilteredDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "filtered-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] FilteredDelayParameters parameters() const noexcept {
        return parameters_;
    }
    void configure(FilteredDelayParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    float sample_rate_;
    float max_delay_ms_;
    Delay delay_;
    FilteredDelayParameters parameters_{};
};

enum class SweepDelayWaveform : std::uint8_t {
    sine,
    triangle,
    square,
};

enum class SweepDelayFilterType : std::uint8_t {
    lowpass,
    bandpass,
    highpass,
};

struct SweepDelayParameters {
    float time_ms = 350.0F;
    float feedback = 0.25F;
    float mix = 0.25F;
    float start_hz = 250.0F;
    float stop_hz = 6000.0F;
    float resonance_q = 1.2F;
    float rate_hz = 0.5F;
    SweepDelayWaveform waveform = SweepDelayWaveform::sine;
    float phase_degrees = 90.0F;
    SweepDelayFilterType filter_type = SweepDelayFilterType::bandpass;
    DelayTimeMode sweep_rate_mode = DelayTimeMode::milliseconds;
    float sweep_tempo_bpm = 120.0F;
    DelayDivision sweep_tempo_division = DelayDivision::quarter;
};

// Project-authored delay with an LFO-swept low-pass, band-pass, or high-pass
// filter on the wet output only. Its numeric controls and DSP are project
// choices; it does not claim to reproduce a commercial Sweep Delay algorithm.
class SweepDelay final : public Effect {
public:
    explicit SweepDelay(float sample_rate = 48000.0F,
                        std::uint16_t channels = 1,
                        float max_delay_ms = 2000.0F,
                        SweepDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "sweep-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] SweepDelayParameters parameters() const noexcept {
        return parameters_;
    }
    void configure(SweepDelayParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kGooseStateFloats = 51;
    float sample_rate_;
    std::uint16_t channels_;
    float max_delay_ms_;
    std::vector<float> delay_ring_;
    std::array<float, kGooseStateFloats> goose_state_{};
    bool initialized_ = false;
    SweepDelayParameters parameters_{};
};

enum class RoomSize : std::uint8_t {
    small,
    large,
};

enum class RoomReverbTailMode : std::uint8_t {
    off,
    hold,
    stack,
    gated,
};

struct RoomReverbParameters {
    RoomSize size = RoomSize::small;
    // Project-authored scaling of the selected comb-delay geometry. 100% is
    // the established Small/Large timing; values below 100% shrink the room.
    float room_size_percent = 100.0F;
    float decay_seconds = 0.8F;
    float pre_delay_ms = 10.0F;
    float damping_hz = 6000.0F;
    float diffuse_percent = 68.0F;
    float mix = 0.2F;
    float level_db = 0.0F;
    bool spillover = false;
    RoomReverbTailMode tail_mode = RoomReverbTailMode::off;
    float gate_threshold_db = -36.0F;
    float gate_attenuation_db = -96.0F;
    float gate_hysteresis_db = 3.0F;
    float gate_attack_ms = 0.5F;
    float gate_hold_ms = 80.0F;
    float gate_release_ms = 20.0F;
    float low_eq_db = 0.0F;
    float high_eq_db = 0.0F;
    bool frequency_dependent_decay = false;
    float crossover_hz = 500.0F;
    float low_freq_time_seconds = 0.8F;
    float high_freq_time_seconds = 0.8F;
    bool dispersion_enabled = false;
};

// Project-authored Schroeder-style room reverb. The dry path has no added
// latency; predelay applies only to the wet path. All storage is allocated at
// construction and process() performs no allocation. Call reset() to clear
// the complete reverb tail while retaining the selected parameters. Changing
// room size while a tail is active changes the comb-delay geometry immediately;
// that tail may briefly change texture. Hold mutes new wet excitation and
// circulates the current tank state without damping. Stack keeps excitation
// open and uses a bounded ±8 internal signal cap to keep its unity-feedback
// state finite; this safety behavior is project-authored and may color loud
// input. Gated applies the existing linked NoiseGate detector to wet reverb
// only, driven by the input before reverb, and preserves the immediate dry
// path. Diffuse controls the two existing allpass stages with a project-authored
// 0–90% linear coefficient map and 20 ms ramp; its 68% default keeps the prior
// fixed 0.68 coefficient. Frequency-dependent decay is disabled by default;
// when enabled, a one-pole split weights the existing damped comb feedback
// with separate low/high T60 controls. Equal band times reconstruct the
// existing damped feedback response. Dispersion is a default-off,
// project-authored wet-only 250 Hz low-band split with a fixed 4 ms low-band
// delay and a 20 ms blend ramp. Its values and topology are not commercial-
// product settings or parity. Gate, Diffuse, decay, and dispersion settings
// are project-authored, not commercial-product settings or parity. Room Size
// scales the selected Small/Large comb delay times over a project-authored
// 50–100% range. Its 100% default preserves existing geometry; active tails
// inherit geometry changes immediately.
class RoomReverb final : public Effect {
public:
    RoomReverb(float sample_rate, std::uint16_t channels,
               RoomReverbParameters parameters = {});
    [[nodiscard]] std::string_view id() const noexcept override { return "room-reverb"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] RoomReverbParameters parameters() const noexcept { return parameters_; }
    void configure(RoomReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                         std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct DelayLine {
        std::size_t offset = 0;
        std::size_t length = 1;
        std::size_t index = 0;
        float damping_state = 0.0F;
        float crossover_state = 0.0F;
        float feedback = 0.0F;
        float feedback_target = 0.0F;
        float feedback_step = 0.0F;
        float high_feedback = 0.0F;
        float high_feedback_target = 0.0F;
        float high_feedback_step = 0.0F;
    };

    void configure_size(RoomSize size, float room_size_percent) noexcept;
    void update_targets() noexcept;
    void advance_parameters() noexcept;
    void process_internal(std::span<float> interleaved, bool bypassed) noexcept;
    [[nodiscard]] float read_predelay(std::uint16_t channel, float input) noexcept;
    [[nodiscard]] float process_comb(DelayLine& line, float input, float damping_alpha) noexcept;
    [[nodiscard]] float process_diffuser(DelayLine& line, float input) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    RoomReverbParameters parameters_;
    NoiseGate wet_gate_{48000.0F};
    float decay_seconds_ = 0.8F;
    float target_decay_seconds_ = 0.8F;
    float damping_alpha_ = 0.0F;
    float target_damping_alpha_ = 0.0F;
    float crossover_alpha_ = 0.0F;
    float target_crossover_alpha_ = 0.0F;
    float diffuser_coefficient_ = 0.68F;
    float target_diffuser_coefficient_ = 0.68F;
    float low_eq_alpha_ = 0.0F;
    float high_eq_alpha_ = 0.0F;
    float low_eq_gain_ = 1.0F;
    float target_low_eq_gain_ = 1.0F;
    float low_eq_gain_step_ = 0.0F;
    float high_eq_gain_ = 1.0F;
    float target_high_eq_gain_ = 1.0F;
    float high_eq_gain_step_ = 0.0F;
    std::array<float, 2> low_eq_state_{};
    std::array<float, 2> high_eq_state_{};
    bool tone_eq_active_ = false;
    bool tone_eq_reseed_ = false;
    float pre_delay_samples_ = 0.0F;
    float target_pre_delay_samples_ = 0.0F;
    float wet_mix_ = 0.2F;
    float target_wet_mix_ = 0.2F;
    float wet_level_ = 1.0F;
    float target_wet_level_ = 1.0F;
    float dispersion_alpha_ = 0.0F;
    float dispersion_mix_ = 0.0F;
    float target_dispersion_mix_ = 0.0F;
    float decay_step_ = 0.0F;
    float damping_step_ = 0.0F;
    float crossover_step_ = 0.0F;
    float diffuser_step_ = 0.0F;
    float predelay_step_ = 0.0F;
    float mix_step_ = 0.0F;
    float level_step_ = 0.0F;
    float dispersion_step_ = 0.0F;
    std::size_t parameter_ramp_remaining_ = 0;
    std::size_t parameter_ramp_total_ = 1;
    std::vector<float> storage_;
    std::vector<float> dispersion_storage_;
    std::array<std::size_t, 2> predelay_offset_{};
    std::size_t predelay_capacity_ = 1;
    std::array<std::size_t, 2> predelay_index_{};
    std::array<DelayLine, 8> combs_{};
    std::array<DelayLine, 4> diffusers_{};
    std::array<float, 2> dispersion_low_state_{};
    std::array<std::size_t, 2> dispersion_index_{};
    std::size_t dispersion_delay_samples_ = 1;
    std::size_t dispersion_capacity_ = 2;
    bool dispersion_active_ = false;
    bool bypass_cleared_ = true;
};

} // namespace tabletfx
