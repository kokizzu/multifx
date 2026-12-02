#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/delay_timing.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace tabletfx {

enum class BarberPoleSweepDirection : std::uint8_t {
    Up,
    Down,
};

// Project-authored control ranges and defaults. The FM9 Blocks Guide lists
// Rate/Tempo, Depth, Feedback, Manual, Filter Q, and sweep direction, but does
// not establish numeric ranges or defaults for this implementation.
struct BarberPolePhaserParameters {
    float rate_hz = 0.25F;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    DelayDivision tap_division = DelayDivision::quarter;
    // Project mapping: scales both notch blend and the logarithmic sweep span.
    float depth = 0.65F;
    float feedback = 0.2F;
    float manual = 0.5F;
    float filter_q = 0.707F;
    BarberPoleSweepDirection sweep_direction = BarberPoleSweepDirection::Up;
};

// Project-authored parallel all-pass sweep intended for the Modulation
// category. The moving notches wrap with faded branch weights to suggest a
// Shepard-like rise or fall. UI registration and bypass are separate from the
// processor. This does not claim Fractal DSP, settings, or audible-result
// parity. The dry path is immediate (zero fixed latency), and all process
// state is fixed-size.
class BarberPolePhaser final : public Effect {
public:
    explicit BarberPolePhaser(float sample_rate = 48000.0F,
                              std::uint16_t channels = 2,
                              BarberPolePhaserParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "barber_pole_phaser";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void set_parameters(BarberPolePhaserParameters parameters) noexcept;
    [[nodiscard]] BarberPolePhaserParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float effective_rate_hz() const noexcept;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset_modulation_phase() noexcept override;
    void reset() noexcept override;

private:
    struct AllPassCoefficients {
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct AllPassState {
        float previous_input_1 = 0.0F;
        float previous_input_2 = 0.0F;
        float previous_output_1 = 0.0F;
        float previous_output_2 = 0.0F;
    };

    static constexpr std::size_t kBranchCount = 4;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumTempoBpm = 20.0F;
    static constexpr float kMaximumTempoBpm = 300.0F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 8.0F;
    static constexpr float kMaximumSynchronizedRateHz = 80.0F;
    static constexpr float kMinimumSweepHz = 30.0F;
    static constexpr float kMaximumSweepHz = 12000.0F;
    static constexpr float kMinimumFilterQ = 0.25F;
    static constexpr float kMaximumFilterQ = 6.0F;
    static constexpr float kMaximumFeedback = 0.7F;
    static constexpr std::uint32_t kControlIntervalFrames = 16;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static bool valid_tap_division(DelayDivision division) noexcept;
    [[nodiscard]] static float beats_for_tap_division(DelayDivision division) noexcept;
    void update_phase_increment() noexcept;
    void calculate_targets() noexcept;
    void begin_control_interval() noexcept;
    void advance_coefficients() noexcept;
    void advance_phase() noexcept;
    void set_current_to_targets() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    BarberPolePhaserParameters parameters_{};
    std::array<std::array<AllPassState, kBranchCount>, 2> state_{};
    std::array<AllPassCoefficients, kBranchCount> current_coefficients_{};
    std::array<AllPassCoefficients, kBranchCount> target_coefficients_{};
    std::array<AllPassCoefficients, kBranchCount> coefficient_steps_{};
    std::array<float, kBranchCount> current_weights_{};
    std::array<float, kBranchCount> target_weights_{};
    std::array<float, kBranchCount> weight_steps_{};
    std::array<float, 2> previous_wet_{};
    float phase_ = 0.0F;
    float phase_increment_ = 0.0F;
    std::uint32_t control_frames_remaining_ = 0;
};

} // namespace tabletfx
