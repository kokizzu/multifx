#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <string>

namespace tabletfx::audio {

enum class OutputModulationType : std::uint8_t {
    Chorus,
    Tremolo,
    Phaser,
    Flanger,
};

enum class OutputReverbMode : std::uint8_t {
    Room,
    Plate,
    Large,
    Spring,
};

struct OutputModulationVoiceSettings final {
    float rate_hz = 1.0F;
    float depth_percent = 35.0F;
    float level_percent = 35.0F;

    bool operator==(const OutputModulationVoiceSettings&) const = default;
};

struct OutputModulationSettings final {
    bool enabled = false;
    OutputModulationType type = OutputModulationType::Chorus;
    // Each algorithm keeps its own controls and neutral source-derived defaults.
    std::array<OutputModulationVoiceSettings, 4U> voices{{
        {1.0F, 35.0F, 35.0F},
        {4.0F, 55.0F, 100.0F},
        {0.6F, 55.0F, 65.0F},
        {0.25F, 35.0F, 35.0F},
    }};

    bool operator==(const OutputModulationSettings&) const = default;
};

struct OutputDelaySettings final {
    bool enabled = false;
    float time_ms = 320.0F;
    float feedback_percent = 25.0F;
    float mix_percent = 18.0F;

    bool operator==(const OutputDelaySettings&) const = default;
};

struct OutputReverbSettings final {
    bool enabled = false;
    OutputReverbMode mode = OutputReverbMode::Room;
    float time_seconds = 1.5F;
    float predelay_ms = 12.0F;
    float color_percent = 40.0F;
    float mix_percent = 15.0F;

    bool operator==(const OutputReverbSettings&) const = default;
};

struct OutputSpreadSettings final {
    bool enabled = false;
    float offset_ms = 15.0F;
    float wobble_percent = 25.0F;
    float crossover_hz = 130.0F;
    float mix_percent = 100.0F;
    bool wobble_enabled = true;
    bool crossover_enabled = true;
    bool diffuse_enabled = true;

    bool operator==(const OutputSpreadSettings&) const = default;
};

struct OutputDspSettings final {
    OutputModulationSettings modulation;
    OutputDelaySettings delay;
    OutputReverbSettings reverb;
    OutputSpreadSettings spread;

    bool operator==(const OutputDspSettings&) const = default;
};

[[nodiscard]] constexpr std::size_t output_modulation_index(
    OutputModulationType type) noexcept {
    return static_cast<std::size_t>(type);
}

[[nodiscard]] bool validate_output_dsp_settings(
    const OutputDspSettings& settings, std::string& error);

// Prepared output processors for a preset graph. Configure and destroy this
// object on the control thread. process() is allocation-free, accepts the same
// Float32 stream as the pedal chain, and converts no samples or channel layouts.
class OutputDspProcessor final {
public:
    OutputDspProcessor() noexcept = default;
    ~OutputDspProcessor();
    OutputDspProcessor(const OutputDspProcessor&) = delete;
    OutputDspProcessor& operator=(const OutputDspProcessor&) = delete;
    OutputDspProcessor(OutputDspProcessor&&) = delete;
    OutputDspProcessor& operator=(OutputDspProcessor&&) = delete;

    [[nodiscard]] bool configure(float sample_rate_hz, std::uint16_t channels,
                                  const OutputDspSettings& settings,
                                  std::string& error);
    [[nodiscard]] bool process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept;

    [[nodiscard]] const OutputDspSettings& settings() const noexcept {
        return settings_;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept;
    [[nodiscard]] std::size_t delay_tail_lead_frames() const noexcept {
        return delay_tail_lead_frames_;
    }
    [[nodiscard]] std::size_t reverb_tail_lead_frames() const noexcept {
        return reverb_tail_lead_frames_;
    }
    [[nodiscard]] std::size_t spread_tail_lead_frames() const noexcept {
        return spread_tail_lead_frames_;
    }

private:
    float sample_rate_hz_ = 0.0F;
    std::uint16_t channels_ = 0U;
    float modulation_level_gain_ = 1.0F;
    std::size_t delay_tail_lead_frames_ = 0U;
    std::size_t reverb_tail_lead_frames_ = 0U;
    std::size_t spread_tail_lead_frames_ = 0U;
    OutputDspSettings settings_{};
    std::unique_ptr<Effect> modulation_;
    std::unique_ptr<Effect> delay_;
    std::unique_ptr<Effect> reverb_;
    std::unique_ptr<Effect> spread_;
};

} // namespace tabletfx::audio
