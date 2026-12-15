#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/delay_timing.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

inline constexpr std::size_t multi_delay_line_count = 4U;
inline constexpr std::size_t multi_delay_time_lfo_count = 2U;
inline constexpr std::size_t multi_delay_max_sample_rate_hz = 384000U;
inline constexpr std::size_t multi_delay_max_time_ms = 2000U;
// Four mono-derived stage rings, each covering the complete project delay
// range at the maximum supported rate, including one guard frame per line.
inline constexpr std::size_t multi_delay_storage_limit_bytes =
    multi_delay_line_count *
    (multi_delay_max_sample_rate_hz * multi_delay_max_time_ms / 1000U + 1U) *
    sizeof(float);
// Project-authored maximum effective Comb delay: 5 ms per tap × 4× Master Time.
inline constexpr std::size_t multi_delay_comb_max_time_ms = 20U;
inline constexpr std::size_t multi_delay_comb_storage_limit_bytes =
    multi_delay_line_count *
    (384000U * multi_delay_comb_max_time_ms / 1000U + 1U) * sizeof(float);

enum class MultiDelayTopology : std::uint32_t {
    quad_parallel,
    quad_series,
    quad_diffusor,
    quad_tap,
    quad_tap_band,
    quad_tape,
};

// Fractal's November 2026 Blocks Guide names LEFT, RIGHT, and SUM L+R for
// Multitap Delay, with SUM as its default. These selector values and their
// routing through the project-authored Multi-Delay remain project choices.
enum class MultiDelayInputSelect : std::uint32_t {
    left = 0U,
    right = 1U,
    sum = 2U,
};

// Preserve Sine/Triangle/Square raw IDs 0–2. The guide also names Saw Up,
// Saw Down, Random, Log, Exponential, Trapezoid, and Astable; the exact shape
// transfer functions below remain project-authored.
enum class MultiDelayLfoWaveform : std::uint32_t {
    sine = 0,
    triangle = 1,
    square = 2,
    saw_up = 3,
    saw_down = 4,
    random = 5,
    log = 6,
    exponential = 7,
    trapezoid = 8,
    astable = 9,
};

enum class MultiDelayCombType : std::uint32_t {
    feedback,
    feedforward,
};

struct MultiDelayTimeLfoParameters {
    MultiDelayLfoWaveform waveform = MultiDelayLfoWaveform::sine;
    // Project range 0–180 degrees; this is the phase offset for tap 2.
    float phase_degrees = 90.0F;
    // Project-authored free-rate range 0.05–20 Hz.
    float rate_hz = 0.5F;
    // False is the Fractal-style NONE/free-rate setting; true derives rate from
    // shared BPM and this division (up to a project-derived 80 Hz). NONE is
    // not a DelayDivision enum value.
    bool tempo_sync = false;
    DelayDivision division = DelayDivision::quarter;
    // Project-authored peak delay-time deviation in milliseconds, 0–20 ms.
    // Zero disables modulation and preserves the legacy Multi-Delay output.
    float depth_ms = 0.0F;
};

struct MultiDelayChorusLfoParameters {
    // Project-authored free-rate range 0.05–10 Hz; Fractal publishes no range.
    float rate_hz = 0.5F;
    // Project-authored one-sided modulation span 0–5 ms; zero is transparent.
    float depth_ms = 0.0F;
};

struct MultiDelayFilterLfoParameters {
    MultiDelayLfoWaveform waveform = MultiDelayLfoWaveform::sine;
    // Project range 0–180 degrees; tap 2 uses it as its phase offset, while
    // Diffusor uses it as the right output filter's offset from the left.
    float phase_degrees = 90.0F;
    // Project-authored free-rate range 0.05–10 Hz.
    float rate_hz = 0.5F;
    bool tempo_sync = false;
    DelayDivision division = DelayDivision::quarter;
    // Project-authored peak deviation in octaves, 0–1; zero is identity.
    float depth_octaves = 0.0F;
};

struct MultiDelayParameters {
    MultiDelayTopology topology = MultiDelayTopology::quad_parallel;
    std::array<float, multi_delay_line_count> time_ms{
        250.0F, 375.0F, 500.0F, 750.0F};
    std::array<DelayTimeMode, multi_delay_line_count> time_mode{
        DelayTimeMode::milliseconds, DelayTimeMode::milliseconds,
        DelayTimeMode::milliseconds, DelayTimeMode::milliseconds};
    std::array<DelayDivision, multi_delay_line_count> division{
        DelayDivision::quarter, DelayDivision::dotted_quarter,
        DelayDivision::half, DelayDivision::whole};
    float tempo_bpm = 120.0F;
    // A line feeds itself; cross_feedback[i] routes line i to line (i + 1) % 4.
    std::array<float, multi_delay_line_count> feedback{};
    std::array<float, multi_delay_line_count> cross_feedback{};
    // Series topology sends one tap back to a selected delay-line input.
    // Selectors are zero-based in C++ and map to documented lines 1–4 in UI.
    float series_feedback = 0.0F;
    std::uint32_t series_feedback_send = 3U;
    std::uint32_t series_feedback_return = 0U;
    float master_time = 1.0F;
    float master_feedback = 0.5F;
    // Project-selected 0.8–1.2x range; 1.0x is normal motor speed.
    float motor_speed = 1.0F;
    // Project-authored linear tap gains and equal-power pan positions.
    std::array<float, multi_delay_line_count> level{1.0F, 1.0F, 1.0F, 1.0F};
    std::array<float, multi_delay_line_count> pan{0.1F, 0.35F, 0.65F, 0.9F};
    float low_cut_hz = 20.0F;
    float high_cut_hz = 20000.0F;
    float input_gain_db = 0.0F;
    float mix = 0.25F;
    float level_db = 0.0F;
    // Trailing fields preserve existing aggregate/config field order. Zero
    // depth keeps all older presets and callers sonically unchanged.
    std::array<MultiDelayTimeLfoParameters, multi_delay_time_lfo_count> time_lfo{};
    // Project-only opt-in for an additive percentage-point offset to Mix.
    // The base Mix remains stored independently, and the option is neutral off.
    bool global_mix_enabled = false;
    float global_mix_offset = 0.0F;
    // Project-authored ring modulation on Quad Parallel/Quad Series taps only.
    // Fractal's November 2026 guide names per-tap Frequency and Mix controls,
    // but does not publish bounds/defaults. A 440 Hz frequency is a neutral
    // stored value while all four mixes default to zero (disabled).
    std::array<float, multi_delay_line_count> ring_mod_frequency_hz{
        440.0F, 440.0F, 440.0F, 440.0F};
    std::array<float, multi_delay_line_count> ring_mod_mix{};
    // Fractal's Master Ring Mod Frequency/Mix scale the four per-tap controls.
    // These project-authored values use a 1.0x neutral frequency scale and a
    // 0.0 Mix default, matching the guide's note that Master Mix defaults to
    // zero and must be raised to hear the per-tap modulators.
    float master_ring_mod_frequency_scale = 1.0F;
    float master_ring_mod_mix = 0.0F;
    // Four project-authored chorus LFOs, one per delay voice. These are
    // unavailable on Quad Tape and disabled by default for legacy presets.
    std::array<MultiDelayChorusLfoParameters, multi_delay_line_count>
        chorus_lfo{};
    // Project-authored neutral scales for Fractal's documented master controls.
    float master_chorus_rate_scale = 1.0F;
    float master_chorus_depth_scale = 1.0F;
    // Project-authored second-order band-pass filters for the four delay taps.
    // The Master Q scale at zero disables them; 1.0 enables the per-tap Q.
    // Quad Tap Band applies these to audible outputs, outside its feedback.
    std::array<float, multi_delay_line_count> bandpass_frequency_hz{
        1000.0F, 1000.0F, 1000.0F, 1000.0F};
    std::array<float, multi_delay_line_count> bandpass_q{
        1.0F, 1.0F, 1.0F, 1.0F};
    float master_filter_frequency_scale = 1.0F;
    float master_filter_q_scale = 0.0F;
    MultiDelayFilterLfoParameters bandpass_lfo{};
    // Project-authored comb stages on the audible tap returns, enabled only
    // for Quad Parallel/Series. Fractal documents FEEDBACK/FEEDFORWARD and
    // per-line Time/Feedback controls but no numeric ranges or exact routing.
    // 0% Master Comb Depth is a hard-off default for legacy identity.
    MultiDelayCombType comb_type = MultiDelayCombType::feedback;
    std::array<float, multi_delay_line_count> comb_time_ms{
        2.0F, 2.0F, 2.0F, 2.0F};
    std::array<float, multi_delay_line_count> comb_feedback{
        0.5F, 0.5F, 0.5F, 0.5F};
    float master_comb_time_scale = 1.0F;
    float master_comb_depth = 0.0F;
    // Project-authored wet-output ducker for Quad-Tap, Quad Parallel, and
    // Quad Series. Zero attenuation is an exact disabled/default state.
    float ducker_threshold_db = -30.0F;
    float ducker_attenuation_db = 0.0F;
    float ducker_release_ms = 250.0F;
    // Project-authored separate left/right output band-pass filters and
    // mid/side spread for Quad Diffusor. The Filters are disabled by default.
    std::array<float, 2U> diffusor_filter_frequency_hz{1000.0F, 1000.0F};
    std::array<float, 2U> diffusor_filter_q{};
    float diffusor_master_filter_frequency_scale = 1.0F;
    float diffusor_master_filter_q_scale = 1.0F;
    float diffusor_stereo_spread = 0.0F;
    // Project-authored L/R output-filter modulation. Zero depth is neutral;
    // these settings are independent of the per-tap feedback-filter LFO.
    MultiDelayFilterLfoParameters diffusor_filter_lfo{};
    // Project-authored input-envelope swell before the four Diffusor stages.
    // Disabled by default so existing presets retain exact output identity.
    bool diffusor_swell_enabled = false;
    float diffusor_swell_threshold_db = -70.0F;
    float diffusor_swell_attack_ms = 400.0F;
    float diffusor_swell_release_ms = 15.0F;
    // Selects the source for wet delay excitation and input-driven detectors.
    // The stereo dry path is unchanged. Mono input uses its sole channel for
    // every selection. SUM preserves the existing half-sum default behavior.
    MultiDelayInputSelect input_select = MultiDelayInputSelect::sum;
    // Project-authored Butterworth cut slopes, quantized to 6 dB/octave
    // steps. Six preserves the pre-existing one-pole response exactly.
    std::uint32_t low_cut_slope_db_per_octave = 6U;
    std::uint32_t high_cut_slope_db_per_octave = 6U;
    // Project-authored wet-only echo saturation. The stored 6 dB amount is
    // neutral while disabled; enabling the effect remains opt-in.
    bool echo_drive_enabled = false;
    float echo_drive_db = 6.0F;
    // Project-authored removal of the immediate dry path. Intended for a
    // parallel wet/dry route; Off preserves the serial-chain default exactly.
    bool kill_dry = false;
};

/*
 * Project-authored four-line delay. Fractal's November 2026 Blocks Guide,
 * printed pp. 62–68, lists the FM9 Multi-Delay core types Quad-Tap, Quad
 * Parallel, Quad-Series, Quad Diffusor, Quad Tape, and Quad Tap Band. This
 * class offers limited project-authored analogues: Quad Parallel-like
 * independent lines with self/cyclic cross-feedback links 1->2, 2->3, 3->4,
 * 4->1; Quad Series-like cumulative tap times with one selected output tap
 * feeding one selected delay-line input; a four-stage all-pass diffusor; four
 * independent Quad-Tap-like delay lines; Quad Tap Band-like output filtering
 * outside the feedback loop; and four Quad-Tape-like delay heads. The tape
 * mode's project-authored Motor Speed control scales echo spacing and slews
 * fractional read heads so stored echoes bend pitch as speed changes. Per-line
 * Time/Tempo applies to each mode. Per-line Feedback is available in Parallel,
 * Quad-Tap, Quad Tap Band, and Quad Tape; Series and Diffusor use one shared
 * feedback control each. The documented 1–2,000 ms delay-time span informs the
 * project upper bound. Negative feedback supports polarity inversion where
 * the guide documents it.
 *
 * Project choices are explicit: the lines use a summed mono effect input,
 * each delay is clamped to 1 ms minimum, tempo is shared at 20–300 BPM, the
 * available divisions come from this project, parallel self/cross feedback
 * is limited to ±0.45 per link, and series feedback is limited to ±0.90.
 * Series send/return selectors are zero-based in code (lines 1–4 in UI);
 * level is linear −2…+2 and pan is 0…1. Diffusor Master Time is 0.1…2 and its
 * Master Feedback value is 0…0.90, applied equally to all four stages. Quad
 * Tape Motor Speed is clamped to 0.8…1.2 (1.0 normal), a project-selected
 * range because the guide gives no numeric limit for this control. Each of
 * the four mono-derived delay lines supports up to 2,000 ms through the
 * project's 384 kHz maximum rate. At 48 kHz the ring storage is 1,536,016 B;
 * at 384 kHz the fixed storage cap is 12,288,016 B. This remains a mono wet
 * all-pass chain with optional stereo output processing, not Fractal's
 * undocumented internal stereo topology.
 * Project-authored one-pole low/high cuts, input gain, mix, and output level
 * are included. The manual does not publish numeric ranges for most controls;
 * these project limits are not Fractal settings.
 *
 * The tape interpolation and speed bounds are project-authored, not Fractal's
 * proprietary tape model. Per-tap tape coloration, Fractal's four two-second
 * Diffusor topology/DSP, per-stage stereo filters, and the full EQ page are not
 * implemented. The existing two project-authored Time LFOs do modulate the
 * Diffusor's four stage reads, but their number, routing, and combined
 * parameter model are not claimed to match the guide's Diffusor controls.
 * Project-authored 2nd-order
 * constant-peak BPFs now shape the
 * feedback taps, with the documented Quad Tap Band exception kept outside its
 * feedback loop. They use bounded project ranges and do not reproduce
 * Fractal's constant-power filter gain. A project-authored Filter LFO is
 * implemented below; it does not reproduce Fractal's modulation DSP/routing.
 * The guide names two LFOs and ten waveform types and describes
 * Phase at Tap 2 with Tap 3/4 inversions. This implementation applies each LFO
 * to all four taps using offsets [0, phase, 180, phase+180] and sums both
 * contributions; that routing, the waveform transfer functions, phase bounds
 * (0–180 degrees), free-rate bounds (0.05–20 Hz), the sync ceiling derived
 * from the project's tempo/division range (80 Hz), 0–20 ms peak depth units,
 * and fractional interpolation are project-authored, not Fractal parity.
 *
 * Project-authored short Comb filters support FEEDBACK and FEEDFORWARD modes
 * on Quad Parallel/Series. They use a separate, preallocated history of at
 * most 20 ms per tap. The mode equations, 0.25–5 ms per-tap time, 0.25–4×
 * Master Time, ±0.9 effective feedback ceiling, tap-return placement, and
 * disabled-by-default Master Depth are project choices because the guide
 * publishes no numeric values or exact routing. The Comb stage is processed
 * on the audible tap return after the existing per-tap BPF/Ring Mod path and
 * before level/pan; its output does not feed the outer Multi-Delay feedback
 * network. This does not claim Fractal DSP or routing parity. Comb storage is separate
 * from the existing delay ring and is capped at about 120 KiB at
 * 384 kHz. Processing allocates nothing and adds no fixed latency.
 * A project-authored Echo Drive saturates only the final wet output, after
 * feedback has been written, so enabling it colors existing repeats without
 * changing feedback history. It defaults off, uses a 0–24 dB input-gain range,
 * and crossfades state/amount changes over 256 frames. This adds scalar state
 * only: no delay storage or fixed latency. Fractal documents Drive on some
 * Multitap Delay types, but not its transfer function/range/default, so this
 * processing is not a vendor-parity claim.
 * This class does not reproduce Fractal DSP, presets,
 * controls, or sound. Mono/stereo
 * input is accepted; the wet path is generated
 * from a mono average and can be panned in stereo. Processing uses a
 * preallocated ring and performs no allocations.
 *
 * The November 2026 guide names FM9 but is family-level, and the guide itself
 * says product features can vary. Fractal's downloads page, checked
 * 2026-11-22, lists firmware v12.0 dated 2026-07-07 for “FM9 Original and FM9
 * Turbo”; it does not separately name FM9 Mark II Turbo. This source
 * supports an FM9-family comparison, not a separate Mark II firmware claim.
 * Sources:
 * https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf
 * https://www.fractalaudio.com/fm9-downloads/
 */
class MultiDelay final : public Effect {
public:
    explicit MultiDelay(float sample_rate = 48000.0F,
                        float max_delay_ms = 2000.0F,
                        MultiDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "multi-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) +
               (storage_.capacity() + comb_history_.capacity()) * sizeof(float);
    }
    [[nodiscard]] MultiDelayParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float maximum_delay_ms() const noexcept;
    [[nodiscard]] std::size_t delay_samples(std::size_t line) const noexcept;

    // Storage remains fixed after construction; all bounds are project-owned.
    void configure(MultiDelayParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct BandpassCoefficients {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };
    struct BandpassState {
        float z1 = 0.0F;
        float z2 = 0.0F;
    };

    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumDelayMs = 1.0F;
    static constexpr float kMaximumDelayMs = 2000.0F;
    static constexpr float kMinimumTempoBpm = 20.0F;
    static constexpr float kMaximumTempoBpm = 300.0F;
    static constexpr float kMinimumTimeLfoRateHz = 0.05F;
    static constexpr float kMaximumTimeLfoRateHz = 20.0F;
    // Project-derived ceiling: 300 BPM at a 64th-note division is 80 Hz.
    static constexpr float kMaximumTimeLfoSyncRateHz = 80.0F;
    static constexpr float kMinimumTimeLfoPhaseDegrees = 0.0F;
    static constexpr float kMaximumTimeLfoPhaseDegrees = 180.0F;
    static constexpr float kMaximumTimeLfoDepthMs = 20.0F;
    static constexpr float kMinimumRingModFrequencyHz = 20.0F;
    static constexpr float kMinimumMasterRingModFrequencyScale = 0.25F;
    static constexpr float kMaximumMasterRingModFrequencyScale = 4.0F;
    static constexpr float kMinimumChorusLfoRateHz = 0.05F;
    static constexpr float kMaximumChorusLfoRateHz = 10.0F;
    static constexpr float kMaximumChorusLfoDepthMs = 5.0F;
    static constexpr float kMinimumMasterChorusRateScale = 0.25F;
    static constexpr float kMaximumMasterChorusRateScale = 4.0F;
    static constexpr float kMinimumMasterChorusDepthScale = 0.0F;
    static constexpr float kMaximumMasterChorusDepthScale = 2.0F;
    static constexpr float kMinimumBandpassFrequencyHz = 100.0F;
    static constexpr float kMaximumBandpassFrequencyHz = 10000.0F;
    static constexpr float kMinimumBandpassQ = 0.5F;
    static constexpr float kMaximumBandpassQ = 8.0F;
    static constexpr float kMinimumMasterFilterFrequencyScale = 0.25F;
    static constexpr float kMaximumMasterFilterFrequencyScale = 4.0F;
    static constexpr float kMaximumMasterFilterQScale = 2.0F;
    static constexpr float kMaximumEffectiveBandpassQ = 12.0F;
    static constexpr float kMinimumBandpassLfoRateHz = 0.05F;
    static constexpr float kMaximumBandpassLfoRateHz = 10.0F;
    static constexpr float kMaximumBandpassLfoDepthOctaves = 1.0F;
    static constexpr std::uint32_t kBandpassLfoCoefficientUpdateFrames = 8U;
    static constexpr float kMinimumCombTimeMs = 0.25F;
    static constexpr float kMaximumCombTimeMs = 5.0F;
    static constexpr float kMinimumMasterCombTimeScale = 0.25F;
    static constexpr float kMaximumMasterCombTimeScale = 4.0F;
    static constexpr float kMaximumCombFeedback = 1.0F;
    static constexpr float kMaximumEffectiveCombFeedback = 0.9F;
    static constexpr float kMinimumDuckerThresholdDb = -90.0F;
    static constexpr float kMaximumDuckerThresholdDb = 0.0F;
    static constexpr float kMaximumDuckerAttenuationDb = 36.0F;
    static constexpr float kMinimumDuckerReleaseMs = 1.0F;
    static constexpr float kMaximumDuckerReleaseMs = 5000.0F;
    static constexpr float kDuckerAttackSeconds = 0.005F;
    static constexpr float kMinimumDiffusorSwellThresholdDb = -100.0F;
    static constexpr float kMaximumDiffusorSwellThresholdDb = 0.0F;
    static constexpr float kMinimumDiffusorSwellTimeMs = 1.0F;
    static constexpr float kMaximumDiffusorSwellTimeMs = 5000.0F;
    static constexpr float kMaximumLinkFeedback = 0.45F;
    static constexpr float kMinimumMotorSpeed = 0.8F;
    static constexpr float kMaximumMotorSpeed = 1.2F;
    static constexpr float kMaximumReadHeadSlewPerSample = 0.2F;
    static constexpr float kMaximumLevel = 2.0F;
    static constexpr float kMaximumSignal = 8.0F;
    static constexpr std::uint32_t kEchoDriveTransitionFrames = 256U;
    static constexpr float kMaximumEchoDriveDb = 24.0F;
    static constexpr std::uint32_t kKillDryTransitionFrames = 256U;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static bool valid_time_mode(DelayTimeMode mode) noexcept;
    [[nodiscard]] static bool valid_division(DelayDivision division) noexcept;
    [[nodiscard]] static float beats_for_division(DelayDivision division) noexcept;
    [[nodiscard]] static bool valid_lfo_waveform(
        MultiDelayLfoWaveform waveform) noexcept;
    [[nodiscard]] std::size_t read_frame(std::size_t delay,
                                         std::size_t line) const noexcept;
    [[nodiscard]] float read_interpolated(float delay,
                                          std::size_t line) const noexcept;
    [[nodiscard]] float read_voice_delay(std::size_t line) const noexcept;
    [[nodiscard]] float filter_line(float input, std::size_t line) noexcept;
    void prepare_cut_filter_coefficients() noexcept;
    [[nodiscard]] static float apply_cut_filter(
        float input, const std::array<BandpassCoefficients, 3U>& coefficients,
        std::array<BandpassState, 3U>& states,
        std::uint8_t section_count) noexcept;
    [[nodiscard]] float apply_bandpass(float input,
                                       std::size_t line) noexcept;
    [[nodiscard]] float apply_comb_filter(float input,
                                          std::size_t line) noexcept;
    void prepare_bandpass_filters() noexcept;
    void prepare_diffusor_output_filters() noexcept;
    void update_diffusor_filter_coefficients(std::size_t side) noexcept;
    [[nodiscard]] float apply_diffusor_output_filter(
        float input, std::size_t side) noexcept;
    void prepare_bandpass_filter_lfo(bool phase_changed = false) noexcept;
    void advance_bandpass_filter_lfo() noexcept;
    [[nodiscard]] float bandpass_lfo_waveform_value(
        std::size_t line) const noexcept;
    void update_bandpass_coefficients(std::size_t line) noexcept;
    [[nodiscard]] static float lfo_waveform_value(
        MultiDelayLfoWaveform waveform, float phase, float sine,
        float random_value) noexcept;
    [[nodiscard]] static float safe_signal(float value) noexcept;
    [[nodiscard]] static float saturate_echo(float value,
                                             float drive_gain) noexcept;
    void update_line_times(bool initialize_tape_heads = false) noexcept;
    void prepare_time_lfos() noexcept;
    void reset_time_lfos() noexcept;
    void prepare_chorus_lfos() noexcept;
    void advance_chorus_lfos() noexcept;
    [[nodiscard]] float chorus_lfo_offset_frames(
        std::size_t line) const noexcept;
    [[nodiscard]] float time_lfo_waveform_value(std::size_t lfo,
                                                std::size_t line) const noexcept;
    [[nodiscard]] float time_lfo_offset_frames(std::size_t line) const noexcept;
    void advance_time_lfos() noexcept;
    void advance_ring_modulators() noexcept;
    [[nodiscard]] float apply_ring_modulation(float input,
                                              std::size_t line) const noexcept;

    float sample_rate_ = 48000.0F;
    float requested_max_delay_ms_ = kMaximumDelayMs;
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    std::vector<float> storage_;
    std::size_t comb_capacity_frames_ = 0;
    std::size_t comb_write_frame_ = 0;
    std::vector<float> comb_history_;

    MultiDelayParameters parameters_{};
    std::array<std::size_t, multi_delay_line_count> delay_frames_{};
    std::array<float, multi_delay_line_count> read_delay_frames_{};
    float read_head_slew_per_sample_ = kMaximumReadHeadSlewPerSample;
    std::array<float, multi_delay_line_count> line_gains_{};
    std::array<float, multi_delay_line_count> left_gains_{};
    std::array<float, multi_delay_line_count> right_gains_{};
    std::array<float, multi_delay_line_count> low_cut_input_{};
    std::array<float, multi_delay_line_count> low_cut_output_{};
    std::array<float, multi_delay_line_count> high_cut_output_{};
    std::array<BandpassCoefficients, 3U> low_cut_slope_coefficients_{};
    std::array<BandpassCoefficients, 3U> high_cut_slope_coefficients_{};
    std::array<std::array<BandpassState, 3U>, multi_delay_line_count>
        low_cut_slope_state_{};
    std::array<std::array<BandpassState, 3U>, multi_delay_line_count>
        high_cut_slope_state_{};
    std::uint8_t low_cut_slope_section_count_ = 0U;
    std::uint8_t high_cut_slope_section_count_ = 0U;
    std::array<BandpassCoefficients, multi_delay_line_count>
        bandpass_coefficients_{};
    std::array<BandpassState, multi_delay_line_count> bandpass_state_{};
    std::array<bool, multi_delay_line_count> bandpass_enabled_{};
    std::array<bool, multi_delay_line_count> bandpass_feedback_enabled_{};
    bool bandpass_output_only_ = false;
    std::array<BandpassCoefficients, 2U>
        diffusor_filter_coefficients_{};
    std::array<BandpassState, 2U> diffusor_filter_state_{};
    std::array<bool, 2U> diffusor_filter_enabled_{};
    bool diffusor_filter_active_ = false;
    std::array<std::size_t, multi_delay_line_count> comb_delay_frames_{};
    std::array<float, multi_delay_line_count> comb_feedback_gain_{};
    std::array<bool, multi_delay_line_count> comb_line_active_{};
    bool comb_filter_active_ = false;
    float ducker_threshold_linear_ = 0.0316227776F;
    float ducker_attenuation_linear_ = 1.0F;
    float ducker_attack_coefficient_ = 0.0F;
    float ducker_release_coefficient_ = 0.0F;
    float ducker_envelope_ = 0.0F;
    float ducker_gain_ = 1.0F;
    bool ducker_active_ = false;
    float diffusor_swell_threshold_linear_ = 0.00031622777F;
    float diffusor_swell_gain_inverse_range_ = 4.0038F;
    float diffusor_swell_attack_coefficient_ = 0.0F;
    float diffusor_swell_release_coefficient_ = 0.0F;
    float diffusor_swell_envelope_ = 0.0F;
    bool diffusor_swell_active_ = false;
    float bandpass_lfo_phase_increment_ = 0.0F;
    float bandpass_lfo_base_phase_ = 0.0F;
    std::array<float, multi_delay_line_count> bandpass_lfo_tap_phase_{};
    std::array<std::uint32_t, multi_delay_line_count>
        bandpass_lfo_random_state_{};
    std::array<float, multi_delay_line_count> bandpass_lfo_random_value_{};
    std::uint32_t bandpass_lfo_update_counter_ = 0U;
    bool bandpass_lfo_initialized_ = false;
    bool bandpass_lfo_active_ = false;
    bool bandpass_lfo_uses_diffusor_ = false;
    float low_cut_alpha_ = 0.0F;
    bool low_cut_enabled_ = false;
    float high_cut_coefficient_ = 0.0F;
    float input_gain_linear_ = 1.0F;
    float output_level_linear_ = 1.0F;
    float effective_mix_ = 0.25F;
    float effective_dry_gain_ = 0.75F;
    float echo_drive_mix_ = 0.0F;
    float echo_drive_target_mix_ = 0.0F;
    float echo_drive_mix_step_ = 0.0F;
    float echo_drive_gain_ = 1.0F;
    float echo_drive_target_gain_ = 1.0F;
    float echo_drive_gain_step_ = 0.0F;
    std::uint32_t echo_drive_transition_remaining_ = 0U;
    float direct_path_gain_ = 1.0F;
    float direct_path_gain_step_ = 0.0F;
    std::uint32_t kill_dry_transition_remaining_ = 0U;
    bool processing_started_ = false;
    std::array<float, multi_delay_time_lfo_count> time_lfo_depth_frames_{};
    std::array<float, multi_delay_time_lfo_count> time_lfo_phase_increment_{};
    std::array<float, multi_delay_time_lfo_count> time_lfo_sine_increment_{};
    std::array<float, multi_delay_time_lfo_count> time_lfo_cosine_increment_{};
    std::array<float, multi_delay_time_lfo_count> time_lfo_base_phase_{};
    std::array<std::array<float, multi_delay_line_count>,
               multi_delay_time_lfo_count> time_lfo_tap_phase_{};
    std::array<std::array<float, multi_delay_line_count>,
               multi_delay_time_lfo_count> time_lfo_tap_sine_{};
    std::array<std::array<float, multi_delay_line_count>,
               multi_delay_time_lfo_count> time_lfo_tap_cosine_{};
    std::array<std::array<std::uint32_t, multi_delay_line_count>,
               multi_delay_time_lfo_count> time_lfo_random_state_{};
    std::array<std::array<float, multi_delay_line_count>,
               multi_delay_time_lfo_count> time_lfo_random_value_{};
    std::array<std::uint32_t, multi_delay_time_lfo_count>
        time_lfo_normalization_counter_{};
    bool time_lfo_active_ = false;
    std::array<float, multi_delay_line_count> ring_mod_effective_mix_{};
    std::array<float, multi_delay_line_count> ring_mod_sine_increment_{};
    std::array<float, multi_delay_line_count> ring_mod_cosine_increment_{};
    std::array<float, multi_delay_line_count> ring_mod_sine_{};
    std::array<float, multi_delay_line_count> ring_mod_cosine_{
        1.0F, 1.0F, 1.0F, 1.0F};
    std::uint32_t ring_mod_normalization_counter_ = 0U;
    bool ring_mod_active_ = false;
    std::array<float, multi_delay_line_count> chorus_lfo_depth_frames_{};
    std::array<float, multi_delay_line_count> chorus_lfo_sine_{};
    std::array<float, multi_delay_line_count> chorus_lfo_cosine_{};
    std::array<float, multi_delay_line_count> chorus_lfo_sine_increment_{};
    std::array<float, multi_delay_line_count> chorus_lfo_cosine_increment_{};
    std::array<std::uint32_t, multi_delay_line_count>
        chorus_lfo_normalization_counter_{};
    bool chorus_lfo_initialized_ = false;
    bool chorus_lfo_active_ = false;
};

} // namespace tabletfx
