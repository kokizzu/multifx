#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class ACLineFrequency : std::uint8_t {
    Hz50,
    Hz60,
};

// Project-authored adaptive line-frequency noise cancellation. Its controls
// are not a claim of Fractal's undocumented filtering algorithm or settings.
struct AdaptiveNoiseReducerParameters {
    ACLineFrequency line_frequency = ACLineFrequency::Hz50;
    float strength_percent = 75.0F;
    float learn_below_dbfs = -36.0F;
    float quiet_hold_ms = 250.0F;
};

class AdaptiveNoiseReducer final : public Effect {
public:
    static constexpr std::string_view kStableId = "adaptive-noise-reducer";

    explicit AdaptiveNoiseReducer(
        float sample_rate = 48000.0F,
        AdaptiveNoiseReducerParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   AdaptiveNoiseReducerParameters parameters) noexcept;
    [[nodiscard]] AdaptiveNoiseReducerParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kHarmonicCount = 8U;
    struct Coefficients {
        std::array<float, kHarmonicCount> sine{};
        std::array<float, kHarmonicCount> cosine{};
    };

    void configure_oscillators() noexcept;

    float sample_rate_ = 0.0F;
    AdaptiveNoiseReducerParameters parameters_{};
    std::array<double, kHarmonicCount> oscillator_sine_{};
    std::array<double, kHarmonicCount> oscillator_cosine_{};
    std::array<double, kHarmonicCount> sine_step_{};
    std::array<double, kHarmonicCount> cosine_step_{};
    std::array<Coefficients, 2> coefficients_{};
    float envelope_ = 0.0F;
    float envelope_attack_coefficient_ = 0.0F;
    float envelope_release_coefficient_ = 0.0F;
    float learn_threshold_linear_ = 0.0F;
    float strength_ = 0.0F;
    float strength_target_ = 0.0F;
    float strength_smoothing_coefficient_ = 0.0F;
    std::size_t quiet_hold_samples_ = 0U;
    std::size_t quiet_samples_ = 0U;
};

inline constexpr std::array<EffectParameterDescriptor, 4>
    kAdaptiveNoiseReducerParameterDescriptors{{
        {"line_frequency", "AC mains frequency", "Hz",
         EffectParameterKind::choice, 0.0F, 0.0F, 1.0F, 1.0F,
         EffectParameterSmoothing::immediate},
        {"strength_percent", "Reduction strength", "%",
         EffectParameterKind::continuous, 75.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled},
        {"learn_below_dbfs", "Learn below", "dBFS",
         EffectParameterKind::continuous, -36.0F, -72.0F, -12.0F, 0.5F,
         EffectParameterSmoothing::immediate},
        {"quiet_hold_ms", "Quiet before learning", "ms",
         EffectParameterKind::continuous, 250.0F, 50.0F, 2000.0F, 10.0F,
         EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kAdaptiveNoiseReducerDescriptor{
    AdaptiveNoiseReducer::kStableId,
    "Adaptive Mains Hum Reducer · project-authored",
    "dynamics",
    "Dynamics",
    kAdaptiveNoiseReducerParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(AdaptiveNoiseReducer),
    0.0F,
    false,
    false,
    "Learns coherent mains-frequency components only after the input stays below the project threshold; musical partials near mains harmonics can still be affected.",
};

} // namespace tabletfx
