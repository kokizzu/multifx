#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

struct TwelveStringDoublerParameters {
    // The wet voice is additive; zero preserves the dry input exactly.
    // Project-authored amount, not a documented Line 6 setting.
    float wet_level = 0.0F;
    float delay_ms = 12.0F;
    float detune_depth_ms = 0.5F;
    float rate_hz = 0.4F;
};

// Low-cost, project-authored short modulated-delay doubler. It adds one
// unison-like delayed voice to the original, with opposite modulation phase
// between stereo channels. The dry path is immediate and the wet delay is
// bounded. This is not a note-aware 12-string emulator: it does not create
// octave strings for the lower four courses and does not claim Line 6 DSP,
// controls, latency, or sound parity.
class TwelveStringDoubler final : public Effect {
public:
    explicit TwelveStringDoubler(float sample_rate = 48000.0F,
                                 std::uint16_t channels = 2,
                                 TwelveStringDoublerParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "twelve-string-doubler";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] TwelveStringDoublerParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }

    void set_parameters(TwelveStringDoublerParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;
    void reset_modulation_phase() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumDelayMs = 6.0F;
    static constexpr float kMaximumDelayMs = 20.0F;
    static constexpr float kMaximumDepthMs = 2.0F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 2.0F;
    static constexpr float kMaximumWetLevel = 0.5F;
    static constexpr float kParameterRampMs = 10.0F;
    static constexpr float kTwoPi = 6.28318530717958647692F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    void update_lfo_increment() noexcept;
    void retarget_parameters() noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    std::vector<float> storage_;
    TwelveStringDoublerParameters parameters_{};

    float current_wet_level_ = 0.0F;
    float target_wet_level_ = 0.0F;
    float wet_level_step_ = 0.0F;
    float current_delay_ms_ = 12.0F;
    float target_delay_ms_ = 12.0F;
    float delay_step_ms_ = 0.0F;
    float current_depth_ms_ = 0.5F;
    float target_depth_ms_ = 0.5F;
    float depth_step_ms_ = 0.0F;
    std::size_t ramp_remaining_ = 0;

    float phase_sine_ = 0.0F;
    float phase_cosine_ = 1.0F;
    float sine_increment_ = 0.0F;
    float cosine_increment_ = 1.0F;
    std::uint32_t normalization_counter_ = 0;
};

} // namespace tabletfx
