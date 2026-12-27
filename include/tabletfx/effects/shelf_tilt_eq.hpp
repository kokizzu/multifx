#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/live_eq.hpp"

#include <array>
#include <cstdint>
#include <span>

namespace tabletfx::nam {
class PostProcessor;
}

namespace tabletfx {

enum class ShelfTiltMode : std::uint8_t {
    LowShelf,
    HighShelf,
    Tilt,
    ToneTilt,
};

// A project-authored low-shelf, high-shelf, and complementary tilt EQ.
// Shelf parameter changes rebuild coefficients and reset fixed filter state.
// ToneTilt gain changes are smoothed and keep its fixed filter state.
class ShelfTiltEQ final : public Effect {
public:
    static constexpr float kMinimumFrequencyHz = 20.0F;
    static constexpr float kMinimumGainDb = -12.0F;
    static constexpr float kMaximumGainDb = 12.0F;
    static constexpr float kToneTiltPivotHz = 1000.0F;
    static constexpr float kToneTiltMinimumGainDb = -6.0F;
    static constexpr float kToneTiltMaximumGainDb = 6.0F;
    static constexpr float kToneTiltRampMilliseconds = 20.0F;

    explicit ShelfTiltEQ(float sample_rate = 48000.0F,
                         std::uint16_t channels = 2,
                         ShelfTiltMode mode = ShelfTiltMode::LowShelf,
                         float frequency_hz = 200.0F,
                         float gain_db = 0.0F) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    [[nodiscard]] float sample_rate() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept;
    [[nodiscard]] ShelfTiltMode mode() const noexcept;
    [[nodiscard]] float frequency_hz() const noexcept;
    [[nodiscard]] float gain_db() const noexcept;

    // Frequencies are bounded to [20 Hz, 0.45 * sample rate], gain to
    // +/-12 dB. Non-finite frequency and gain values use safe defaults.
    // In Tilt mode, the low shelf uses gain_db and the high shelf uses its
    // inverse, creating a neutral crossing at frequency_hz. ToneTilt is a
    // separate first-order complementary tilt with a fixed 1 kHz pivot and
    // a smoothed +/-6 dB control.
    void configure(ShelfTiltMode mode, float frequency_hz,
                   float gain_db) noexcept;
    void set_mode(ShelfTiltMode mode) noexcept;
    void set_frequency_hz(float frequency_hz) noexcept;
    void set_gain_db(float gain_db) noexcept;

    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    friend class nam::PostProcessor;

    struct Coefficients {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct SectionState {
        float z1 = 0.0F;
        float z2 = 0.0F;
    };

    struct ChannelState {
        SectionState low{};
        SectionState high{};
        float tone_tilt_integrator = 0.0F;
    };

    [[nodiscard]] static ShelfTiltMode valid_mode(ShelfTiltMode mode) noexcept;
    [[nodiscard]] static Coefficients make_shelf(float frequency_hz,
                                                 float gain_db,
                                                 float sample_rate,
                                                 bool high_shelf) noexcept;
    [[nodiscard]] static bool process_section(float& sample,
                                              const Coefficients& coefficients,
                                              SectionState& state) noexcept;
    [[nodiscard]] float process_tone_tilt(float input,
                                          ChannelState& state) noexcept;
    void update_tone_tilt_coefficients() noexcept;

    void rebuild_coefficients() noexcept;
    void set_tone_tilt_target(float gain_db) noexcept;
    void set_tone_tilt_target_gain(float gain) noexcept;
    [[nodiscard]] float next_tone_tilt_gain() noexcept;
    void reset_channel(std::uint16_t channel) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    ShelfTiltMode mode_ = ShelfTiltMode::LowShelf;
    float frequency_hz_ = 200.0F;
    float gain_db_ = 0.0F;
    Coefficients low_coefficients_{};
    Coefficients high_coefficients_{};
    std::array<ChannelState, 2> states_{};
    float tone_tilt_warp_ = 0.0F;
    float tone_tilt_current_gain_ = 1.0F;
    float tone_tilt_target_gain_ = 1.0F;
    float tone_tilt_coefficient_ = 0.0F;
    float tone_tilt_low_output_scale_ = 0.0F;
    float tone_tilt_gain_step_ = 0.0F;
    std::uint32_t tone_tilt_ramp_remaining_ = 0;
};

class LiveShelfTiltEQ final : public LiveEQ<ShelfTiltEQ> {
public:
    using LiveEQ::LiveEQ;

    void configure(ShelfTiltMode mode, float frequency, float gain) noexcept {
        auto& target = latest_bank();
        if (mode == ShelfTiltMode::ToneTilt && target.mode() == mode) {
            // Keep the first-order integrator and its native 20 ms ramp.
            target.set_gain_db(gain);
            return;
        }
        if (target.mode() == mode && target.frequency_hz() == frequency &&
            target.gain_db() == gain) return;
        prepare_bank([&](ShelfTiltEQ& bank) {
            bank.configure(mode, frequency, gain);
            // A reused bank may already have these settings and stale history.
            bank.reset();
        });
    }

    void process_bypassed(std::span<float> audio, std::uint16_t channels) noexcept override {
        settle_bypass(audio, channels);
    }
};

} // namespace tabletfx
