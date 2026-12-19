#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string_view>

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
};

class ThreeBandDrive final : public Effect {
public:
    explicit ThreeBandDrive(float sample_rate = 48000.0F,
                            std::uint16_t channels = 2U);

    [[nodiscard]] std::string_view id() const noexcept override {
        return "three-band-drive";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    // Updates target controls in place; the prepared graph and allocated state
    // do not change. Values ramp over 10 ms of processed frames. Call from the
    // graph's owning control/audio thread, or while processing is stopped.
    void set_parameters(ThreeBandDriveParameters parameters) noexcept;
    [[nodiscard]] ThreeBandDriveParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct ChannelState {
        float low_first = 0.0F;
        float low_second = 0.0F;
        float upper_first = 0.0F;
        float upper_second = 0.0F;
    };

    static constexpr float kMinimumSampleRateHz = 8000.0F;
    static constexpr float kMaximumSampleRateHz = 192000.0F;
    static constexpr float kMaximumInputMagnitude = 8.0F;
    static constexpr float kMaximumOutputMagnitude = 32.0F;
    static constexpr float kMaximumDrive = 4.0F;
    static constexpr float kParameterRampMs = 10.0F;
    static constexpr std::size_t kCharacterCount = 5U;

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
    [[nodiscard]] static std::size_t character_index(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] static bool valid_mid_character(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] static bool valid_high_character(
        ThreeBandDriveCharacter character) noexcept;
    [[nodiscard]] bool parameters_are_neutral() const noexcept;
    void set_targets_from_parameters() noexcept;
    void advance_parameter_ramp() noexcept;
    void reset_channel(std::uint16_t channel) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2U;
    std::size_t ramp_total_ = 480U;
    std::size_t ramp_remaining_ = 0U;
    bool static_bypass_ = true;
    ThreeBandDriveParameters parameters_{};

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
