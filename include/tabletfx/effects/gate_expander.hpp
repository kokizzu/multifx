#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class GateExpanderMode : std::uint8_t {
    ClassicExpander,
    ClassicGate,
    ModernExpander,
    ModernGate,
};

enum class GateExpanderDetector : std::uint8_t {
    Peak,
    Rms,
};

enum class GateExpanderSidechain : std::uint8_t {
    BlockLPlusR,
    Left,
    Right,
};

// Project-authored gate/expander controls. Manufacturer model names and
// parameter roles are not a claim of Fractal algorithms, settings, or DSP.
struct GateExpanderParameters {
    GateExpanderMode mode = GateExpanderMode::ModernExpander;
    float threshold_db = -45.0F;
    float ratio = 2.0F;
    float attenuation_db = -72.0F;
    float attack_ms = 2.0F;
    float release_ms = 100.0F;
    float hold_ms = 20.0F;
    float knee_db = 6.0F;
    GateExpanderDetector detector = GateExpanderDetector::Rms;
    GateExpanderSidechain sidechain = GateExpanderSidechain::BlockLPlusR;
    float low_cut_hz = 20.0F;
    float high_cut_hz = 20000.0F;
};

class GateExpander final : public Effect {
public:
    static constexpr std::string_view kStableId = "gate-expander";

    explicit GateExpander(float sample_rate = 48000.0F,
                          GateExpanderParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return kStableId;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate, GateExpanderParameters parameters) noexcept;
    [[nodiscard]] GateExpanderParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_with_detector(std::span<float> interleaved,
                               std::uint16_t channels,
                               std::span<const float> detector,
                               std::uint16_t detector_channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] bool is_gate() const noexcept;
    [[nodiscard]] bool is_modern() const noexcept;
    [[nodiscard]] float detector_sample(float left, float right,
                                        std::uint16_t channels,
                                        bool external_detector) noexcept;
    [[nodiscard]] float target_gain(float envelope) const noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      std::span<const float> detector,
                      std::uint16_t detector_channels,
                      bool use_external_detector) noexcept;

    float sample_rate_ = 48000.0F;
    GateExpanderParameters parameters_{};
    std::array<float, 2> low_cut_state_{};
    std::array<float, 2> high_cut_state_{};
    std::array<float, 2> external_low_cut_state_{};
    std::array<float, 2> external_high_cut_state_{};
    float peak_envelope_ = 0.0F;
    float rms_power_ = 0.0F;
    float gain_ = 1.0F;
    float low_cut_coefficient_ = 0.0F;
    float high_cut_coefficient_ = 0.0F;
    float attack_coefficient_ = 0.0F;
    float modern_gate_attack_coefficient_ = 0.0F;
    float release_coefficient_ = 0.0F;
    float threshold_linear_ = 0.0F;
    float knee_floor_linear_ = 0.0F;
    float closed_gain_ = 0.0F;
    std::size_t hold_duration_samples_ = 0;
    std::size_t hold_remaining_samples_ = 0;
    bool gate_open_ = false;
};

inline constexpr std::array<EffectParameterDescriptor, 12>
    kGateExpanderParameterDescriptors{{
        {"mode", "Type", "", EffectParameterKind::choice, 2.0F,
         0.0F, 3.0F, 1.0F, EffectParameterSmoothing::immediate},
        {"threshold_db", "Threshold", "dB", EffectParameterKind::continuous,
         -45.0F, -90.0F, 0.0F, 0.5F, EffectParameterSmoothing::immediate},
        {"ratio", "Ratio", ":1", EffectParameterKind::continuous,
         2.0F, 1.0F, 10.0F, 0.1F, EffectParameterSmoothing::effect_controlled},
        {"attenuation_db", "Attenuation", "dB", EffectParameterKind::continuous,
         -72.0F, -96.0F, 0.0F, 1.0F, EffectParameterSmoothing::effect_controlled},
        {"attack_ms", "Attack", "ms", EffectParameterKind::continuous,
         2.0F, 0.05F, 500.0F, 0.05F, EffectParameterSmoothing::effect_controlled},
        {"release_ms", "Release", "ms", EffectParameterKind::continuous,
         100.0F, 1.0F, 1000.0F, 1.0F, EffectParameterSmoothing::effect_controlled},
        {"hold_ms", "Hold", "ms", EffectParameterKind::continuous,
         20.0F, 0.0F, 500.0F, 1.0F, EffectParameterSmoothing::immediate},
        {"knee_db", "Knee width", "dB", EffectParameterKind::continuous,
         6.0F, 0.0F, 24.0F, 0.5F, EffectParameterSmoothing::effect_controlled},
        {"detector", "Detector", "", EffectParameterKind::choice,
         1.0F, 0.0F, 1.0F, 1.0F, EffectParameterSmoothing::immediate},
        {"sidechain", "Sidechain source", "", EffectParameterKind::choice,
         0.0F, 0.0F, 2.0F, 1.0F, EffectParameterSmoothing::immediate},
        {"low_cut_hz", "Detector low cut", "Hz", EffectParameterKind::continuous,
         20.0F, 20.0F, 2000.0F, 1.0F, EffectParameterSmoothing::immediate},
        {"high_cut_hz", "Detector high cut", "Hz", EffectParameterKind::continuous,
         20000.0F, 1000.0F, 20000.0F, 10.0F, EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kGateExpanderDescriptor{
    GateExpander::kStableId,
    "Gate / Expander · project-authored",
    "dynamics",
    "Dynamics",
    kGateExpanderParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(GateExpander),
    0.0F,
    false,
    false,
    "Block Input is the default detector source; an optional project-authored synchronized external detector route is available.",
};

} // namespace tabletfx
