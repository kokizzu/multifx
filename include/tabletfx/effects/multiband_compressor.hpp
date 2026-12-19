#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class MultibandCrossoverSlope : std::uint8_t {
    TwelveDbPerOctave,
    TwentyFourDbPerOctave,
};

enum class MultibandDetector : std::uint8_t {
    Rms,
    Peak,
};

enum class MultibandHarmonicMode : std::uint8_t {
    Clean,
    Dist2,
    Dist3,
};

enum class MultibandBypassMode : std::uint8_t {
    Thru,
    Mute,
};

struct MultibandBandParameters {
    // Fractal documents these controls but not numeric ranges or defaults.
    // The following project bounds/defaults are threshold -60..0 dB (-18),
    // ratio 1..20 (1), attack 0.1..200 ms (10), release 5..2000 ms (100),
    // level -24..24 dB (0), and knee 0..18 dB (6). RMS and unmuted are
    // project defaults; detector/sidechain linking details are not specified.
    float threshold_db = -18.0F;
    float ratio = 1.0F;
    float attack_ms = 10.0F;
    float release_ms = 100.0F;
    float level_db = 0.0F;
    float knee_db = 6.0F;
    MultibandDetector detector = MultibandDetector::Rms;
    // Project-authored per-band harmonic coloration. Clean is bit-identical
    // to the established path; Dist2/Dist3 are distinct bounded shapers and
    // do not claim ToneGrid DSP or sound parity.
    MultibandHarmonicMode harmonic_mode = MultibandHarmonicMode::Clean;
    bool muted = false;
};

struct MultibandCompressorParameters {
    // The November 2026 Fractal Blocks Guide documents 50–5000 Hz for Low/Mid
    // and 100–10,000 Hz for Mid/High. It does not document defaults. These
    // defaults and the 10 Hz minimum separation are project choices.
    float low_mid_crossover_hz = 250.0F;
    float mid_high_crossover_hz = 2500.0F;
    // Project-authored phase-aligned dry/wet blend. 100% preserves the
    // established fully processed output; live changes ramp over 12 ms.
    float mix = 1.0F;
    // Project-authored Bass TRI-COMP-inspired control. 0 preserves independent
    // bands; 1 moves each band's gain reduction toward the largest reduction.
    // It is not a ToneGrid DSP or sound-parity claim.
    float cross_band_link = 0.0F;
    // Project-authored fixed 80 Hz, second-order Butterworth high-pass on the
    // processed Low-band audio only. The detector paths are unchanged. Off is
    // the default; live changes crossfade over 8 ms.
    bool low_band_audio_high_pass = false;
    MultibandCrossoverSlope crossover_slope =
        MultibandCrossoverSlope::TwentyFourDbPerOctave;
    std::array<MultibandBandParameters, 3> bands{};

    // Project-authored transient adaptation: a short/slow detector pair tracks
    // envelope changes and shortens both band time constants for fast changes.
    // The Fractal guide documents only that faster transients use faster times;
    // it does not publish this law, an algorithm, or a default. Off is a project
    // default; when enabled, the shortest time is 20% of the manual setting.
    bool auto_attack_release = false;

    // Project-authored adaptive sample-peak maximizer. It aims for 0 dBFS with
    // linked stereo gain, instant peak limiting, 250 ms recovery, and at most
    // +24 dB boost. Off preserves the existing output. This is not a ToneGrid
    // control or a true-peak limiter.
    bool peak_maximize = false;

    // These block-level roles are documented for Fractal MBC, but its guide
    // does not publish their ranges, defaults, or bypass choices. These values
    // and their behavior are project-authored.
    float output_level_db = 0.0F;
    float balance_percent = 0.0F;
    MultibandBypassMode bypass_mode = MultibandBypassMode::Thru;
};

// Project-authored, zero-fixed-latency three-band compressor. Complementary
// low/high IIR splits produce Low, Mid, and High bands; with neutral settings,
// their recombination is an all-pass response with no fixed sample delay. Each
// band has a stereo-linked detector and independent compression controls. The
// linked detector, crossover design, parameter bounds/defaults, and ±4 output
// safety ceiling are implementation choices, not claims of Fractal Audio
// algorithm parity. The project-authored optional peak maximizer applies
// stereo-linked sample-peak gain toward 0 dBFS, capped at +24 dB, with no
// lookahead or fixed latency; true-peak oversampling is not provided. An
// optional synchronized detector input is split through the same crossovers
// and drives each matching band detector without changing the program signal;
// its extra filter state is reserved in the object even when the route is off.
// All state is fixed in the object; process() performs no allocations and uses
// no lookahead buffer.
class MultibandCompressor final : public Effect {
public:
    explicit MultibandCompressor(
        float sample_rate = 48000.0F, std::uint16_t channels = 2,
        MultibandCompressorParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "multiband_compressor";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    // Maximum current reduction across unmuted bands; band/output level is excluded.
    [[nodiscard]] float gain_reduction_db() const noexcept override;
    // Current per-band reduction after the configured cross-band link. A muted
    // band's detector remains visible, matching the detector behavior used by
    // the audio path; the caller may present mute state separately.
    [[nodiscard]] std::array<float, 3> gain_reduction_db_by_band() const noexcept;

    void configure(float sample_rate,
                   MultibandCompressorParameters parameters) noexcept;
    void set_parameters(MultibandCompressorParameters parameters) noexcept;
    [[nodiscard]] MultibandCompressorParameters parameters() const noexcept {
        return parameters_;
    }

    // Reports the most recently selected effective time. This exposes the
    // project-authored auto law for UI/tests; manual mode always reports the
    // unchanged configured value.
    [[nodiscard]] float effective_attack_ms(std::size_t band) const noexcept;
    [[nodiscard]] float effective_release_ms(std::size_t band) const noexcept;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_with_detector(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector,
        std::uint16_t detector_channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kBandCount = 3;
    static constexpr std::size_t kCrossoverCount = 2;
    static constexpr std::size_t kCrossoverInputCount = 4;
    static constexpr std::size_t kMaximumChannels = 2;
    static constexpr std::size_t kProgramLowMidPath = 0;
    static constexpr std::size_t kProgramMidHighPath = 1;
    static constexpr std::size_t kDetectorLowMidPath = 2;
    static constexpr std::size_t kDetectorMidHighPath = 3;
    static constexpr std::size_t kAutoCoefficientSegments = 32;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kInputLimit = 1000000.0F;
    static constexpr float kOutputLimit = 4.0F;
    static constexpr float kMinimumAutoTimeScale = 0.2F;
    static constexpr float kAutoFastProbeMs = 3.0F;
    static constexpr float kAutoSlowProbeMs = 100.0F;
    static constexpr float kAutoHoldMs = 40.0F;
    static constexpr float kLowBandAudioHighPassHz = 80.0F;
    static constexpr float kLowBandAudioHighPassRampMs = 8.0F;
    static constexpr float kMixRampMs = 12.0F;
    static constexpr float kHarmonicModeRampMs = 8.0F;
    static constexpr float kHarmonicDcBlockerHz = 5.0F;
    static constexpr float kPeakMaximizerCeiling = 0.99999F;
    static constexpr float kPeakMaximizerMaximumGain = 15.848932F;
    static constexpr float kPeakMaximizerReleaseMs = 250.0F;
    static constexpr float kPeakMaximizerDisableRampMs = 8.0F;
    static constexpr float kDenormalGuard = 1.0e-20F;
    static constexpr float kPi = 3.14159265358979323846F;

    struct BandState {
        float envelope = 0.0F;
        float auto_fast_probe = 0.0F;
        float auto_slow_probe = 0.0F;
        float transient_strength = 0.0F;
    };

    struct BiquadState {
        float z1 = 0.0F;
        float z2 = 0.0F;
    };

    struct BiquadCoefficients {
        float b0 = 0.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct OnePoleCoefficients {
        float b0 = 0.0F;
        float b1 = 0.0F;
        float a1 = 0.0F;
    };

    struct CrossoverChannelState {
        std::array<float, 2> lowpass_output{};
        std::array<float, 2> lowpass_previous_input{};
        std::array<float, 2> highpass_previous_input{};
        std::array<float, 2> highpass_previous_output{};
        std::array<BiquadState, 2> low_biquad{};
        std::array<BiquadState, 2> high_biquad{};
    };

    using CrossoverState =
        std::array<std::array<
                       std::array<CrossoverChannelState, kCrossoverInputCount>,
                       kMaximumChannels>,
                   kCrossoverCount>;
    using TimeCoefficientTable =
        std::array<std::array<float, kAutoCoefficientSegments + 1U>,
                   kBandCount>;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static float time_coefficient(float milliseconds,
                                                float sample_rate) noexcept;
    [[nodiscard]] static float db_to_linear(float decibels) noexcept;
    [[nodiscard]] static float compression_reduction_db(
        float detector_level, const MultibandBandParameters& parameters) noexcept;
    [[nodiscard]] float run_crossover_low(std::size_t crossover, float input,
                                          std::uint16_t channel,
                                          std::size_t input_path) noexcept;
    [[nodiscard]] float run_crossover_high(std::size_t crossover, float input,
                                           std::uint16_t channel,
                                           std::size_t input_path) noexcept;
    [[nodiscard]] float run_crossover_allpass(
        std::size_t crossover, float input, std::uint16_t channel,
        std::size_t input_path) noexcept;
    [[nodiscard]] static float run_biquad(
        float input, BiquadState& state,
        const BiquadCoefficients& coefficients) noexcept;
    [[nodiscard]] float time_coefficient_for(
        const TimeCoefficientTable& table, std::size_t band,
        float transient_strength) const noexcept;
    [[nodiscard]] float run_harmonic_mode(
        std::size_t band, std::uint16_t channel, float input,
        MultibandHarmonicMode mode) noexcept;
    [[nodiscard]] float process_harmonic_mode(
        std::size_t band, std::uint16_t channel, float input) noexcept;
    void advance_harmonic_mode(std::size_t band) noexcept;
    void restart_harmonic_modes_from_clean() noexcept;
    void prepare_crossover() noexcept;
    void prepare_low_band_audio_high_pass() noexcept;
    void prepare_time_coefficients() noexcept;
    void prepare_band_levels() noexcept;
    void advance_mix() noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      std::span<const float> detector,
                      std::uint16_t detector_channels) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    MultibandCompressorParameters parameters_{};
    CrossoverState crossover_state_{};
    std::array<OnePoleCoefficients, kCrossoverCount>
        one_pole_low_coefficients_{};
    std::array<OnePoleCoefficients, kCrossoverCount>
        one_pole_high_coefficients_{};
    std::array<std::array<BiquadCoefficients, 2>, kCrossoverCount>
        low_biquad_coefficients_{};
    std::array<std::array<BiquadCoefficients, 2>, kCrossoverCount>
        high_biquad_coefficients_{};
    std::array<BiquadState, kMaximumChannels>
        low_band_audio_high_pass_state_{};
    BiquadCoefficients low_band_audio_high_pass_coefficients_{};
    std::array<BandState, kBandCount> band_state_{};
    TimeCoefficientTable attack_coefficient_{};
    TimeCoefficientTable release_coefficient_{};
    std::array<float, kBandCount> band_level_gain_{};
    std::array<float, kBandCount> effective_attack_ms_{};
    std::array<float, kBandCount> effective_release_ms_{};
    std::array<std::array<float, 3U>, kBandCount> harmonic_mode_mix_{{
        {{1.0F, 0.0F, 0.0F}}, {{1.0F, 0.0F, 0.0F}},
        {{1.0F, 0.0F, 0.0F}}}};
    std::array<std::array<float, 3U>, kBandCount> harmonic_mode_step_{};
    std::array<std::size_t, kBandCount> harmonic_mode_ramp_remaining_{};
    std::array<std::array<float, kMaximumChannels>, kBandCount>
        harmonic_dc_x1_{};
    std::array<std::array<float, kMaximumChannels>, kBandCount>
        harmonic_dc_y1_{};
    std::array<std::array<bool, kMaximumChannels>, kBandCount>
        harmonic_dc_initialized_{};
    float harmonic_dc_blocker_coefficient_ = 0.0F;
    bool was_bypassed_ = false;
    float auto_fast_probe_coefficient_ = 0.0F;
    float auto_slow_probe_coefficient_ = 0.0F;
    float auto_hold_decay_coefficient_ = 0.0F;
    float low_band_audio_high_pass_mix_ = 0.0F;
    float low_band_audio_high_pass_target_mix_ = 0.0F;
    float low_band_audio_high_pass_mix_step_ = 0.0F;
    std::size_t low_band_audio_high_pass_ramp_remaining_ = 0U;
    float mix_ = 1.0F;
    float mix_target_ = 1.0F;
    float mix_step_ = 0.0F;
    std::size_t mix_ramp_remaining_ = 0U;
    float peak_maximizer_envelope_ = 0.0F;
    float peak_maximizer_target_gain_ = 1.0F;
    float peak_maximizer_gain_ = 1.0F;
    float peak_maximizer_release_coefficient_ = 0.0F;
    float peak_maximizer_inverse_release_coefficient_ = 0.0F;
    float peak_maximizer_disable_gain_step_ = 0.0F;
    std::size_t peak_maximizer_disable_ramp_remaining_ = 0U;
};

} // namespace tabletfx
