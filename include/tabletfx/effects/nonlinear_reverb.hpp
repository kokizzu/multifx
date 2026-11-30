#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace tabletfx::effects {

enum class NonlinearReverbShape : std::uint8_t {
    Linear = 0,
    Log = 1,
    InverseLog = 2,
    Gaussian = 3,
    InverseGaussian = 4,
    Triangle = 5,
    InverseTriangle = 6,
    Full = 7,
};

struct NonlinearReverbParameters {
    // Only Decay's 1 ms–2 s range is published in the legacy Helix 3.70/3.71
    // reference. The remaining bounds and all defaults below are project
    // choices; they do not claim to match Line 6 settings or DSP.
    float decay_seconds = 1.2F;
    float predelay_ms = 15.0F;
    NonlinearReverbShape shape = NonlinearReverbShape::Gaussian;
    float late_dry = 0.0F;
    float mix = 0.35F;
    float level_db = 0.0F;
    float diffusion = 0.55F;
    float low_cut_hz = 80.0F;
    float high_cut_hz = 12000.0F;
    float mod = 0.15F;
    float rate_hz = 0.5F;
    float spread = 0.7F;
    bool trails = true;
};

class NonlinearReverb final : public Effect {
public:
    static constexpr float kMinimumDecaySeconds = 0.001F;
    static constexpr float kMaximumDecaySeconds = 2.0F;
    static constexpr float kMinimumPredelayMs = 0.0F;
    static constexpr float kMaximumPredelayMs = 250.0F;
    static constexpr float kMinimumLevelDb = -24.0F;
    static constexpr float kMaximumLevelDb = 12.0F;
    static constexpr float kMaximumLowCutHz = 2000.0F;
    static constexpr float kMinimumHighCutHz = 2000.0F;
    static constexpr float kMaximumHighCutHz = 20000.0F;
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 8.0F;
    static constexpr float kMaximumPredelayStorageMs = 250.0F;
    static constexpr float kMaximumInputMagnitude = 1000000.0F;

    explicit NonlinearReverb(float sample_rate = 48000.0F,
                             std::uint16_t channels = 2U,
                             NonlinearReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] std::uint32_t fixed_latency_samples() const noexcept;
    [[nodiscard]] const NonlinearReverbParameters& parameters() const noexcept;
    [[nodiscard]] float sample_rate() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept;
    [[nodiscard]] std::size_t tail_age_frames() const noexcept;

    void configure(NonlinearReverbParameters parameters) noexcept;
    void reset() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
private:
    static constexpr std::size_t kLineCount = 8U;
    static constexpr std::size_t kLinesPerChannel = 4U;
    static constexpr std::array<float, kLineCount> kLineSeconds = {
        0.0297F, 0.0371F, 0.0411F, 0.0533F,
        0.0313F, 0.0397F, 0.0473F, 0.0599F,
    };

    [[nodiscard]] static float shape_envelope(NonlinearReverbShape shape,
                                               float phase) noexcept;
    [[nodiscard]] float finite_sample(float sample) const noexcept;
    void clear_state() noexcept;
    void update_filter_coefficients() noexcept;
    void process_frame(float input_left, float input_right,
                       float& wet_left, float& wet_right,
                       bool detect_onset) noexcept;
    [[nodiscard]] std::size_t predelay_samples() const noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    NonlinearReverbParameters parameters_{};
    std::array<std::vector<float>, kLineCount> delay_lines_{};
    std::array<std::size_t, kLineCount> line_positions_{};
    std::array<std::size_t, kLineCount> line_lengths_{};
    std::array<float, kLineCount> feedback_gains_{};
    std::vector<float> predelay_buffer_;
    std::size_t predelay_position_ = 0U;
    float low_cut_alpha_ = 0.0F;
    float high_cut_alpha_ = 1.0F;
    std::array<float, 2U> previous_filter_input_{};
    std::array<float, 2U> high_pass_state_{};
    std::array<float, 2U> low_pass_state_{};
    float modulation_phase_ = 0.0F;
    std::size_t tail_age_frames_ = 0U;
    std::size_t silence_frames_ = 0U;
    bool onset_armed_ = true;
    bool has_tail_ = false;
};

} // namespace tabletfx::effects
