#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace tabletfx {

enum class ThreeBandDriveCharacter : std::uint8_t {
    Soft,
    Tube,
    Grind,
    Fuzz,
    Fizz,
};

// A low-latency, three-band drive with a clean low band and separately shaped
// mid/high bands. The two cascaded one-pole splits are complementary: low +
// mid + high reconstructs the input before per-band processing. No sample-rate
// conversion is used, so the algorithm adds zero fixed audio-path latency and
// does not suppress the aliasing produced by nonlinear shaping.
struct ThreeBandDriveParameters {
    static constexpr std::array<float, 7> kPostEqCenterFrequenciesHz{{
        80.0F, 180.0F, 400.0F, 800.0F, 1600.0F, 3000.0F, 5000.0F}};

    float low_mid_crossover_hz = 180.0F;
    float mid_high_crossover_hz = 2500.0F;
    float mid_drive = 0.0F;
    float high_drive = 0.0F;
    float low_level_db = 0.0F;
    float mid_level_db = 0.0F;
    float high_level_db = 0.0F;
    bool low_mute = false;
    bool mid_mute = false;
    bool high_mute = false;
    bool low_solo = false;
    bool mid_solo = false;
    bool high_solo = false;
    ThreeBandDriveCharacter mid_character = ThreeBandDriveCharacter::Soft;
    ThreeBandDriveCharacter high_character = ThreeBandDriveCharacter::Soft;
    // Optional linear-phase 4x processing for the nonlinear Mid/High stages.
    // Off by default to preserve the zero-latency, lowest-CPU path.
    bool oversampling_4x = false;
    // Optional custom mono FIR on the shaped Mid+High sum. The Low band stays
    // outside this filter. Off by default; arbitrary IR phase is not aligned
    // with the unfiltered Low band.
    bool custom_cabinet_ir_enabled = false;
    // Fixed-center project-authored peaking EQ after the complete band sum.
    // Gains are independently bounded to ±12 dB; zero is flat and default.
    std::array<float, 7> post_eq_gain_db{};
};

class ThreeBandDrive final : public Effect {
public:
    static constexpr std::size_t kOversamplingFIRLength = 17U;
    static constexpr std::size_t kMaximumCustomCabinetIrTaps = 512U;
    static constexpr float kMaximumCustomCabinetIrCoefficientMagnitude = 16.0F;
    static constexpr std::size_t kOversamplingLatencyFrames =
        (kOversamplingFIRLength - 1U) * 3U / 4U;
    static constexpr std::size_t kDryMixHistoryFrames =
        kMaximumCustomCabinetIrTaps + kOversamplingLatencyFrames;

    explicit ThreeBandDrive(float sample_rate = 48000.0F,
                            std::uint16_t channels = 2U);

    [[nodiscard]] std::string_view id() const noexcept override {
        return "three-band-drive";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) +
            (custom_low_delay_.capacity() +
             custom_dry_mix_history_.capacity() +
             custom_dry_mix_delay_.capacity()) * sizeof(float);
    }
    [[nodiscard]] std::size_t fixed_latency_frames() const noexcept {
        return custom_cabinet_ir_group_delay_frames_ +
            ((parameters_.oversampling_4x || oversampling_mix_ > 0.0F)
                 ? kOversamplingLatencyFrames
                 : 0U);
    }
    [[nodiscard]] std::size_t target_latency_frames() const noexcept {
        return custom_cabinet_ir_group_delay_frames_ +
            (parameters_.oversampling_4x
                 ? kOversamplingLatencyFrames
                 : 0U);
    }
    [[nodiscard]] bool needs_output_anchored_switch() const noexcept override {
        return fixed_latency_frames() > 0U;
    }

    // Updates target controls in place; the prepared graph and allocated state
    // do not change. Values ramp over 10 ms of processed frames. Call from the
    // graph's owning control/audio thread, or while processing is stopped.
    void set_parameters(ThreeBandDriveParameters parameters) noexcept;
    [[nodiscard]] ThreeBandDriveParameters parameters() const noexcept {
        return parameters_;
    }

    // Copy 1..512 finite, mono coefficients in [-16, 16] into fixed storage.
    // Invalid input leaves the current IR unchanged. Tap 0 multiplies the
    // current Mid+High sample. The group delay is estimated at the fixed
    // 180 Hz Low/Mid alignment reference and rounded to the nearest frame;
    // responses with undefined or unsupported delay are rejected. The caller
    // must prepare/resample coefficients for this processor's sample rate and
    // call only while audio processing is stopped. It must not race with
    // process(). Any alignment storage is prepared here, never in the callback.
    [[nodiscard]] bool set_custom_cabinet_ir(
        std::span<const float> coefficients) noexcept;
    // Clear a loaded IR only after it is disabled and its crossfade has ended.
    [[nodiscard]] bool clear_custom_cabinet_ir() noexcept;
    [[nodiscard]] std::size_t custom_cabinet_ir_tap_count() const noexcept {
        return custom_cabinet_ir_tap_count_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    [[nodiscard]] bool align_block_mix_dry(
        std::span<float> dry, std::uint16_t channels,
        std::uint32_t wet_percent) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kHalfBandTaps = kOversamplingFIRLength;
    static constexpr std::size_t kUpsamplerHistory = kHalfBandTaps / 2U;

    struct Upsampler2xState {
        std::array<float, kUpsamplerHistory> history{};
        std::size_t head = 0U;
    };

    struct Downsampler2xState {
        std::array<float, kHalfBandTaps> history{};
        std::size_t head = 0U;
        bool emit = true;
    };

    struct OversampledBandState {
        Upsampler2xState first_up{};
        Upsampler2xState second_up{};
        Downsampler2xState second_down{};
        Downsampler2xState first_down{};
    };

    struct ChannelState {
        float low_first = 0.0F;
        float low_second = 0.0F;
        float upper_first = 0.0F;
        float upper_second = 0.0F;
        OversampledBandState mid_oversampling{};
        OversampledBandState high_oversampling{};
        std::array<float, kOversamplingLatencyFrames> low_delay{};
        std::size_t low_delay_head = 0U;
    };

    struct CustomCabinetIrChannelState {
        std::array<float, kMaximumCustomCabinetIrTaps> history{};
        std::size_t head = 0U;
    };

    struct PostEqCoefficients {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct PostEqCoefficientStep {
        float b0 = 0.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct PostEqState {
        float z1 = 0.0F;
        float z2 = 0.0F;
    };

    static constexpr float kMinimumSampleRateHz = 8000.0F;
    static constexpr float kMaximumSampleRateHz = 192000.0F;
    static constexpr float kMaximumInputMagnitude = 8.0F;
    static constexpr float kMaximumOutputMagnitude = 32.0F;
    static constexpr float kMaximumDrive = 4.0F;
    static constexpr float kParameterRampMs = 10.0F;
    static constexpr float kPostEqMinimumGainDb = -12.0F;
    static constexpr float kPostEqMaximumGainDb = 12.0F;
    static constexpr float kPostEqQuality = 0.707F;
    static constexpr std::size_t kCharacterCount = 5U;
    static constexpr std::size_t kMaximumChannels = 2U;

    [[nodiscard]] ThreeBandDriveParameters sanitize(
        ThreeBandDriveParameters parameters) const noexcept;
    [[nodiscard]] float crossover_alpha(float frequency_hz) const noexcept;
    [[nodiscard]] static float linear_gain(float gain_db) noexcept;
    [[nodiscard]] static float fast_tanh(float value) noexcept;
    [[nodiscard]] static float shape(float value, float drive,
                                     float normalization,
                                     ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] float shape_mid(float value) const noexcept;
    [[nodiscard]] float shape_high(float value) const noexcept;
    [[nodiscard]] float oversample_mid(float value,
                                       OversampledBandState& state) noexcept;
    [[nodiscard]] float oversample_high(float value,
                                        OversampledBandState& state) noexcept;
    [[nodiscard]] float oversample_band(
        float value, OversampledBandState& state, bool high_band) noexcept;
    void store_dry_mix_history(std::span<const float> interleaved,
                               std::uint16_t channels) noexcept;
    void prepare_oversampling_coefficients() noexcept;
    [[nodiscard]] static std::size_t character_index(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] static bool valid_mid_character(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] static bool valid_high_character(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] bool parameters_are_neutral() const noexcept;
    [[nodiscard]] static bool estimate_custom_cabinet_ir_group_delay(
        std::span<const float> coefficients, float sample_rate_hz,
        std::size_t& delay_frames) noexcept;
    void set_targets_from_parameters() noexcept;
    void advance_parameter_ramp() noexcept;
    void reset_channel(std::uint16_t channel) noexcept;
    [[nodiscard]] float process_custom_cabinet_ir(
        float input, std::uint16_t channel, bool calculate_output,
        float* delayed_input) noexcept;
    [[nodiscard]] float delay_custom_low_band(
        float input, std::uint16_t channel) noexcept;
    [[nodiscard]] static PostEqCoefficients make_post_eq_coefficients(
        float frequency_hz, float gain_db, float q,
        float sample_rate) noexcept;
    [[nodiscard]] float process_post_eq(float input,
                                        std::uint16_t channel) noexcept;
    void warm_bypassed_state(float input,
                             std::uint16_t channel) noexcept;
    void snapshot_dry_mix_history() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2U;
    std::size_t ramp_total_ = 480U;
    std::size_t ramp_remaining_ = 0U;
    bool static_bypass_ = true;
    float oversampling_mix_ = 0.0F;
    float oversampling_mix_step_ = 0.0F;
    float custom_cabinet_ir_mix_ = 0.0F;
    float target_custom_cabinet_ir_mix_ = 0.0F;
    float custom_cabinet_ir_mix_step_ = 0.0F;
    float block_mix_start_ = 0.0F;
    float block_mix_step_ = 0.0F;
    std::size_t block_mix_ramp_frames_ = 0U;
    ThreeBandDriveParameters parameters_{};
    std::array<float, kHalfBandTaps> halfband_coefficients_{};
    std::array<std::array<float, kOversamplingLatencyFrames>,
               kMaximumChannels> dry_mix_history_{};
    std::array<std::array<float, kOversamplingLatencyFrames>,
               kMaximumChannels> dry_mix_delay_{};
    std::array<std::size_t, kMaximumChannels> dry_mix_delay_head_{};
    std::array<float, kMaximumCustomCabinetIrTaps>
        custom_cabinet_ir_coefficients_{};
    std::array<CustomCabinetIrChannelState, kMaximumChannels>
        custom_cabinet_ir_state_{};
    std::vector<float> custom_low_delay_;
    std::vector<float> custom_dry_mix_history_;
    std::vector<float> custom_dry_mix_delay_;
    std::array<std::size_t, kMaximumChannels> custom_low_delay_head_{};
    std::size_t custom_cabinet_ir_tap_count_ = 0U;
    std::size_t custom_cabinet_ir_group_delay_frames_ = 0U;
    std::size_t dry_mix_history_frames_ = 0U;
    std::array<float, 7> post_eq_gain_db_{};
    std::array<float, 7> post_eq_gain_step_{};
    std::array<PostEqCoefficients, 7> post_eq_coefficients_{};
    std::array<PostEqCoefficients, 7> target_post_eq_coefficients_{};
    std::array<PostEqCoefficientStep, 7> post_eq_coefficient_steps_{};
    std::array<std::array<PostEqState, 7>, kMaximumChannels> post_eq_state_{};
    std::array<bool, 7> post_eq_band_active_{};
    bool post_eq_ramping_ = false;

    float low_alpha_ = 0.0233F;
    float target_low_alpha_ = 0.0233F;
    float low_alpha_step_ = 0.0F;
    float upper_alpha_ = 0.279F;
    float target_upper_alpha_ = 0.279F;
    float upper_alpha_step_ = 0.0F;

    float low_gain_ = 1.0F;
    float target_low_gain_ = 1.0F;
    float low_gain_step_ = 0.0F;
    float mid_gain_ = 1.0F;
    float target_mid_gain_ = 1.0F;
    float mid_gain_step_ = 0.0F;
    float high_gain_ = 1.0F;
    float target_high_gain_ = 1.0F;
    float high_gain_step_ = 0.0F;

    float mid_drive_ = 0.0F;
    float target_mid_drive_ = 0.0F;
    float mid_drive_step_ = 0.0F;
    float mid_normalization_ = 1.0F;
    float target_mid_normalization_ = 1.0F;
    float mid_normalization_step_ = 0.0F;
    float high_drive_ = 0.0F;
    float target_high_drive_ = 0.0F;
    float high_drive_step_ = 0.0F;
    float high_normalization_ = 1.0F;
    float target_high_normalization_ = 1.0F;
    float high_normalization_step_ = 0.0F;

    std::array<float, kCharacterCount> mid_character_mix_{{1.0F, 0.0F, 0.0F,
                                                            0.0F, 0.0F}};
    std::array<float, kCharacterCount> mid_character_step_{};
    std::array<float, kCharacterCount> high_character_mix_{{1.0F, 0.0F, 0.0F,
                                                             0.0F, 0.0F}};
    std::array<float, kCharacterCount> high_character_step_{};
    bool mid_character_ramping_ = false;
    bool high_character_ramping_ = false;

    std::array<ChannelState, 2> state_{};
};

} // namespace tabletfx
