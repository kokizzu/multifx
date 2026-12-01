#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// Project-authored character choices, loosely informed by the broad acoustic
// voicing roles in BOSS's AC-3 documentation. They are not HeadRush controls
// or BOSS mode implementations. Each profile is a small fixed EQ offset.
enum class AcousticCharacter : std::uint8_t {
    Natural = 0U,
    FullBody = 1U,
    Attack = 2U,
    PiezoLike = 3U,
};

// Project-authored, low-latency tone shaping for magnetic-pickup guitar.
// HeadRush Prime's model catalog lists an Acoustic Sim and attributes it to
// BOSS AC-3 inspiration. This implementation does not reproduce Prime controls
// or DSP; its controls and filter choices are local design decisions. It is not
// an acoustic-body model, IR, HeadRush setting, or sound-parity claim.
struct AcousticSimulatorParameters {
    // Character profile adds small, project-authored offsets to the three EQ
    // trims below. Natural preserves the existing default voicing.
    AcousticCharacter character = AcousticCharacter::Natural;
    // Broad low body emphasis/cut around 180 Hz, in dB.
    float body_db = 2.0F;
    // Broad low-mid shaping around 650 Hz, in dB.
    float hollow_db = -3.0F;
    // High-shelf attack/brightness shaping above approximately 3.3 kHz, in dB.
    float attack_db = 2.0F;
    // Project-authored parallel dry/wet balance. A zero value is exact dry.
    float mix = 0.75F;
    // Gain on the processed branch, in dB.
    float level_db = 0.0F;
    // Parameter smoothing duration. Zero applies target coefficients immediately.
    float smoothing_ms = 10.0F;
};

class AcousticSimulator final : public Effect {
public:
    explicit AcousticSimulator(float sample_rate = 48000.0F,
                               AcousticSimulatorParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "acoustic-simulator";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   AcousticSimulatorParameters parameters) noexcept;
    void set_parameters(AcousticSimulatorParameters parameters) noexcept;
    [[nodiscard]] AcousticSimulatorParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kSectionCount = 3U;
    static constexpr std::size_t kMaximumChannels = 2U;

    struct Biquad {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct BiquadState {
        float x1 = 0.0F;
        float x2 = 0.0F;
        float y1 = 0.0F;
        float y2 = 0.0F;
    };

    [[nodiscard]] static AcousticSimulatorParameters sanitize(
        AcousticSimulatorParameters parameters) noexcept;
    [[nodiscard]] static float bounded_sample_rate(float sample_rate) noexcept;
    [[nodiscard]] static Biquad peaking_filter(float sample_rate,
                                               float frequency_hz,
                                               float quality,
                                               float gain_db) noexcept;
    [[nodiscard]] static Biquad high_shelf_filter(float sample_rate,
                                                  float frequency_hz,
                                                  float gain_db) noexcept;
    void set_targets() noexcept;
    void snap_to_targets() noexcept;
    void retarget() noexcept;
    void advance_ramp() noexcept;
    [[nodiscard]] float process_section(float input, std::size_t channel,
                                       std::size_t section) noexcept;

    float sample_rate_ = 48000.0F;
    AcousticSimulatorParameters parameters_{};
    std::array<Biquad, kSectionCount> current_{};
    std::array<Biquad, kSectionCount> target_{};
    std::array<Biquad, kSectionCount> step_{};
    std::array<std::array<BiquadState, kSectionCount>, kMaximumChannels> state_{};
    float target_mix_ = 0.75F;
    float mix_ = 0.75F;
    float mix_step_ = 0.0F;
    float target_wet_gain_ = 1.0F;
    float wet_gain_ = 1.0F;
    float wet_gain_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;
    bool initialized_ = false;
};

} // namespace tabletfx
