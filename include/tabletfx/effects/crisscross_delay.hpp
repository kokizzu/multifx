#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>

namespace tabletfx {

enum class CrisscrossWaveform : std::uint8_t {
    Sine,
    Triangle,
};

// Project-authored Crisscross-inspired controls. Line 6 documents the named
// controls and behavior, but does not publish most bounds or defaults. These
// settings are bounded implementation choices, not Line 6 settings or DSP.
// Times are milliseconds in this core; the Helix ms/note-sync toggle is not
// modeled here. Helix Stadium firmware parity remains unverified.
struct CrisscrossDelayParameters {
    float time_a_ms = 320.0F;
    float time_b_ms = 480.0F;
    float feedback_a = 0.35F;
    float feedback_b = 0.35F;
    float pan_a = -0.75F;
    float pan_b = 0.75F;
    float crossfeed = 0.20F;
    float headroom_db = 0.0F;
    float mod_rate_hz = 0.25F;
    float mod_depth_ms = 0.0F;
    CrisscrossWaveform shape = CrisscrossWaveform::Sine;
    float phase_degrees = 180.0F;
    std::uint8_t bit_depth = 24U;
    float sample_rate_hz = 48000.0F;
    float low_cut_hz = 20.0F;
    float high_cut_hz = 20000.0F;
    float level_db = 0.0F;
    float mix_percent = 25.0F;
    bool trails = false;
};

// A two-line, mutual A<->B delay. The dry path is immediate. Delay storage is
// allocated during construction/configure(), never in process(). Both lines
// retain independent left/right rings; Pan A/B position each stereo return.
class CrisscrossDelay final : public Effect {
public:
    static constexpr float maximum_delay_ms = 2000.0F;
    static constexpr float maximum_sample_rate = 192000.0F;

    explicit CrisscrossDelay(float sample_rate = 48000.0F,
                             CrisscrossDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "crisscross-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    // configure() may resize delay storage and must be called outside the
    // audio callback. set_parameters() is allocation-free and preserves tails.
    void configure(float sample_rate,
                   CrisscrossDelayParameters parameters);
    void set_parameters(CrisscrossDelayParameters parameters) noexcept;

    [[nodiscard]] CrisscrossDelayParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::size_t capacity_frames() const noexcept {
        return capacity_frames_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kLineCount = 2U;
    static constexpr std::size_t kRingChannels = 2U;
    static constexpr float kFeedbackRowLimit = 0.98F;
    static constexpr float kSignalLimit = 8.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static CrisscrossWaveform sanitize_shape(
        CrisscrossWaveform shape) noexcept;
    void prepare_parameters() noexcept;
    void process_internal(std::span<float> interleaved,
                          std::uint16_t channels,
                          bool bypassed) noexcept;
    [[nodiscard]] float read_interpolated(std::size_t line,
                                          std::size_t channel,
                                          float delay_frames) const noexcept;
    [[nodiscard]] std::size_t read_frame(std::size_t line,
                                         std::size_t channel,
                                         std::size_t delay_frames) const noexcept;
    [[nodiscard]] float process_repeat_sample(std::size_t line,
                                             std::size_t channel,
                                             float input) noexcept;
    [[nodiscard]] float modulation_offset_frames(std::size_t line) const noexcept;
    void advance_modulation() noexcept;
    [[nodiscard]] float pan_left(float mid, float side,
                                 std::size_t line) const noexcept;
    [[nodiscard]] float pan_right(float mid, float side,
                                  std::size_t line) const noexcept;
    [[nodiscard]] static float safe_signal(float value) noexcept;
    [[nodiscard]] float apply_headroom(float value) const noexcept;
    [[nodiscard]] float quantize(float value) const noexcept;
    void clear_filter_state() noexcept;

    float sample_rate_ = 48000.0F;
    std::size_t capacity_frames_ = 0U;
    std::size_t write_frame_ = 0U;
    std::size_t frames_since_reset_ = 0U;
    std::size_t storage_sample_count_ = 0U;
    std::unique_ptr<float[]> storage_{};
    CrisscrossDelayParameters parameters_{};

    std::array<float, kLineCount> delay_frames_{};
    std::array<float, kLineCount> feedback_gain_{};
    std::array<float, kLineCount> crossfeed_gain_{};
    std::array<float, kLineCount> pan_left_gain_{};
    std::array<float, kLineCount> pan_right_gain_{};
    std::array<float, kLineCount> pan_width_{};
    std::array<float, kLineCount> low_cut_alpha_{};
    std::array<float, kLineCount> high_cut_alpha_{};
    std::array<std::array<float, kRingChannels>, kLineCount> low_cut_input_{};
    std::array<std::array<float, kRingChannels>, kLineCount> low_cut_output_{};
    std::array<std::array<float, kRingChannels>, kLineCount> high_cut_output_{};
    std::array<std::array<float, kRingChannels>, kLineCount> held_repeat_{};
    std::array<std::size_t, kLineCount> sample_rate_phase_{};
    std::size_t sample_rate_period_ = 1U;
    float output_gain_ = 1.0F;
    float modulation_depth_frames_ = 0.0F;
    float modulation_phase_increment_ = 0.0F;
    float modulation_sine_increment_ = 0.0F;
    float modulation_cosine_increment_ = 1.0F;
    float modulation_phase_ = 0.0F;
    float modulation_sine_ = 0.0F;
    float modulation_cosine_ = 1.0F;
    float modulation_phase_sine_ = 0.0F;
    float modulation_phase_cosine_ = 1.0F;
    float headroom_grit_ = 0.0F;
    float bit_depth_scale_ = 8388607.0F;
    std::uint32_t modulation_normalization_counter_ = 0U;
};

} // namespace tabletfx
