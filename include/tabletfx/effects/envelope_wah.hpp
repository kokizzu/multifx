#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

enum class EnvelopeWahDirection : std::uint8_t { Up, Down };
enum class EnvelopeWahFilterMode : std::uint8_t { Lowpass, Bandpass, Highpass };
enum class EnvelopeWahVoicing : std::uint8_t {
    Custom,
    ClassicFunk,
    SoftSoul,
    FastQuack,
    WideSweep,
    DarkVowel,
    ReverseFunk,
    SingleCoils,
    Humbuckers,
};

struct EnvelopeWahVoicingPreset {
    EnvelopeWahVoicing voicing = EnvelopeWahVoicing::Custom;
    std::string_view name{};
    float sensitivity_percent = 0.0F;
    float range_percent = 0.0F;
    float decay_ms = 0.0F;
    float resonance_q = 0.0F;
    float bandpass_blend = 0.0F;
    float bottom_frequency_hz = 0.0F;
    float attack_ms = 0.0F;
    bool reverse_sweep = false;
};

// Project-authored parameter presets informed by the pinned ToneGrid source.
// They are not ToneGrid DSP or sound-parity implementations.
[[nodiscard]] std::span<const EnvelopeWahVoicingPreset>
envelope_wah_voicing_presets() noexcept;

struct EnvelopeWahParameters {
    float sensitivity = 0.5F; // 0 = less sensitive; 1 = more sensitive
    float minimum_hz = 350.0F;
    float maximum_hz = 2200.0F;
    float resonance_q = 4.0F;
    float level_db = 0.0F;
    float attack_ms = 5.0F;
    float release_ms = 80.0F;
    float smoothing_ms = 5.0F;
    EnvelopeWahDirection direction = EnvelopeWahDirection::Up;
    EnvelopeWahFilterMode filter_mode = EnvelopeWahFilterMode::Bandpass;
    EnvelopeWahVoicing voicing = EnvelopeWahVoicing::Custom;
};

// Envelope-controlled resonant filter. Its log-frequency table is built
// during configure(), keeping trigonometry and allocation off the audio path.
class EnvelopeWah final : public Effect {
public:
    explicit EnvelopeWah(float sample_rate = 48000.0F,
                         std::uint16_t channels = 2,
                         EnvelopeWahParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override { return "envelope-wah"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }
    [[nodiscard]] EnvelopeWahParameters parameters() const noexcept { return parameters_; }
    [[nodiscard]] float current_frequency_hz() const noexcept;
    [[nodiscard]] float target_frequency_hz() const noexcept;

    void configure(float sample_rate, std::uint16_t channels,
                   EnvelopeWahParameters parameters) noexcept;
    // Updates controls without resetting the envelope or filter history. Call
    // from the control thread; frequency movement remains smoothed in process().
    void set_parameters(EnvelopeWahParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct State { float integrator1 = 0.0F; float integrator2 = 0.0F; };
    static constexpr std::size_t kTableEntries = 129;

    void apply_parameters(EnvelopeWahParameters parameters,
                          bool reset_state) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    EnvelopeWahParameters parameters_{};
    std::array<float, kTableEntries> g_table_{};
    std::array<State, 2> states_{};
    float threshold_ = 0.01F;
    float envelope_ = 0.0F;
    float attack_coefficient_ = 0.0F;
    float release_coefficient_ = 0.0F;
    float smoothing_coefficient_ = 0.0F;
    float bandpass_blend_ = 0.0F;
    float current_g_ = 0.0F;
    float k_ = 0.25F;
    float level_ = 1.0F;
    float target_k_ = 0.25F;
    float target_level_ = 1.0F;
    float target_bandpass_blend_ = 0.0F;
    float named_voicing_mix_ = 0.0F;
    float target_named_voicing_mix_ = 0.0F;
};

} // namespace tabletfx
