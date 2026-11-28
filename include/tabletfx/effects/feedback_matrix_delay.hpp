#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

inline constexpr std::size_t feedback_matrix_delay_max_lines = 8U;
inline constexpr std::size_t feedback_matrix_delay_storage_limit_bytes =
    3U * 1024U * 1024U;

using FeedbackMatrixDelayMatrix =
    std::array<std::array<float, feedback_matrix_delay_max_lines>,
               feedback_matrix_delay_max_lines>;

enum class FeedbackMatrixDelayMode : std::uint8_t {
    Normal,
    Stack,
    Hold,
};

[[nodiscard]] constexpr FeedbackMatrixDelayMatrix
feedback_matrix_delay_default_matrix() noexcept {
    FeedbackMatrixDelayMatrix matrix{};
    for (std::size_t destination = 0U;
         destination < feedback_matrix_delay_max_lines; ++destination) {
        for (std::size_t source = 0U;
             source < feedback_matrix_delay_max_lines; ++source) {
            matrix[destination][source] =
                destination == source ? 0.25F : 0.02F;
        }
    }
    return matrix;
}

struct FeedbackMatrixDelayParameters {
    // Four active lines is the project-authored, lower-cost default. The
    // processor reserves bounded storage for up to eight lines at construction.
    std::uint8_t line_count = 4U;
    std::array<float, feedback_matrix_delay_max_lines> time_ms{
        375.0F, 550.0F, 750.0F, 1000.0F,
        1250.0F, 1500.0F, 1750.0F, 2000.0F};
    float master_time_percent = 100.0F;
    std::array<float, feedback_matrix_delay_max_lines> level_percent{
        35.0F, 30.0F, 25.0F, 20.0F, 0.0F, 0.0F, 0.0F, 0.0F};
    std::array<float, feedback_matrix_delay_max_lines> pan_percent{
        -75.0F, -25.0F, 25.0F, 75.0F, 0.0F, 0.0F, 0.0F, 0.0F};
    // Row is the destination line; column is the line being fed back.
    FeedbackMatrixDelayMatrix feedback_matrix =
        feedback_matrix_delay_default_matrix();
    float master_feedback_percent = 100.0F;
    // Project-authored blend between each delayed signal and the mean of all
    // active delayed signals before the feedback matrix.
    float matrix_diffusion_percent = 0.0F;
    float mix_percent = 25.0F;
    float level_db = 0.0F;
    FeedbackMatrixDelayMode mode = FeedbackMatrixDelayMode::Normal;
};

/*
 * Project-authored delay with up to eight delay lines and a stable, configurable
 * all-to-all feedback matrix. The Fractal Audio Blocks Guide (November 2026,
 * printed pp. 87-90) describes Plex Delay as an interacting delay matrix and
 * documents line count, decay/diffusion, line time/tempo/level/pan, pre-delay,
 * filtering, modulation, envelope controls, and Stack/Hold roles. It does not
 * publish most numeric limits, defaults, or matrix coefficients.
 *
 * Project defaults are four active lines at 375/550/750/1000 ms, 35/30/25/20%
 * line levels, alternating pans, 25% wet mix, and a conservative diagonal/
 * cross-line matrix. Project time bounds are 1-2000 ms per line, Master Time
 * 25-400%, line level 0-200%, pan -100..+100%, each matrix coefficient -1..+1,
 * Master Feedback 0-200%, matrix diffusion 0-100%, Mix 0-100%, and output level
 * -24..+12 dB. Effective feedback rows are normalized
 * to an absolute coefficient sum no greater than 0.95 to keep the loop bounded.
 *
 * Matrix Diffusion is a project-authored blend toward the mean of active delay
 * returns, not a reconstruction of Fractal's implementation. Project-authored
 * Hold stops input and recirculates each line's delayed sample at unity gain;
 * Stack overdubs input into that per-line loop through a bounded soft limiter.
 * Both modes bypass the normal feedback matrix and matrix diffusion. The source
 * describes Hold/Stack roles but does not specify this implementation.
 * Modulation, filters, envelope following, and tempo-sync controls are not part
 * of this first processor version. This class does not claim Fractal DSP,
 * settings, sound, or firmware parity.
 *
 * Pre-Delay is documented by the source but not implemented: adding it only to
 * input rather than to every feedback cycle needs a separate input history
 * path. The eight mono delay rings share a 3 MiB storage cap; the default
 * one-second request uses about 1.54 MB at 48 kHz. An explicit two-second
 * request uses about 3.08 MB at 48 kHz; higher sample rates shorten the maximum.
 * Processing is in-place, supports mono/stereo, and performs no allocations.
 * Delay-head, matrix, line-level, and line-count changes ramp over 10 ms.
 */
class FeedbackMatrixDelay final : public Effect {
public:
    explicit FeedbackMatrixDelay(
        float sample_rate = 48000.0F,
        float requested_max_delay_ms = 1000.0F,
        FeedbackMatrixDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "feedback-matrix-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] FeedbackMatrixDelayParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float maximum_delay_ms() const noexcept;
    [[nodiscard]] std::size_t delay_frames(std::size_t line) const noexcept {
        return line < feedback_matrix_delay_max_lines
                   ? target_delay_frames_[line]
                   : 0U;
    }
    [[nodiscard]] float effective_feedback_row_abs_sum(
        std::size_t destination) const noexcept;

    void set_parameters(FeedbackMatrixDelayParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kMaximumRequestedDelayMs = 2000.0F;
    static constexpr float kMaximumFeedbackRowAbsSum = 0.95F;
    static constexpr float kMaximumSampleMagnitude = 16.0F;
    static constexpr float kMaximumOutputMagnitude = 8.0F;
    static constexpr std::size_t kParameterRampMs = 10U;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static float safe_sample(float value) noexcept;
    [[nodiscard]] static float stack_limited_sample(float value) noexcept;
    [[nodiscard]] std::size_t to_frames(float milliseconds) const noexcept;
    [[nodiscard]] float read_delay(std::size_t line,
                                   float delay_frames) const noexcept;
    void update_targets(bool ramp) noexcept;
    void advance_controls() noexcept;
    void clear_storage() noexcept;

    float sample_rate_ = 48000.0F;
    float requested_max_delay_ms_ = 1000.0F;
    std::size_t capacity_frames_ = 0U;
    std::size_t write_frame_ = 0U;
    std::vector<float> storage_;
    FeedbackMatrixDelayParameters parameters_{};

    std::array<std::size_t, feedback_matrix_delay_max_lines>
        target_delay_frames_{};
    std::array<float, feedback_matrix_delay_max_lines> current_delay_frames_{};
    std::array<float, feedback_matrix_delay_max_lines> delay_steps_{};
    std::array<float, feedback_matrix_delay_max_lines> target_left_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> target_right_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> target_mono_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> current_left_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> current_right_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> current_mono_gain_{};
    std::array<float, feedback_matrix_delay_max_lines> left_gain_steps_{};
    std::array<float, feedback_matrix_delay_max_lines> right_gain_steps_{};
    std::array<float, feedback_matrix_delay_max_lines> mono_gain_steps_{};
    std::array<std::size_t, feedback_matrix_delay_max_lines> history_frames_{};
    std::uint8_t processing_line_count_ = 0U;

    FeedbackMatrixDelayMatrix target_feedback_{};
    FeedbackMatrixDelayMatrix current_feedback_{};
    FeedbackMatrixDelayMatrix feedback_steps_{};
    float target_diffusion_ = 0.0F;
    float current_diffusion_ = 0.0F;
    float diffusion_step_ = 0.0F;
    float target_mix_ = 0.25F;
    float current_mix_ = 0.25F;
    float mix_step_ = 0.0F;
    float target_level_gain_ = 1.0F;
    float current_level_gain_ = 1.0F;
    float level_gain_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;
};

} // namespace tabletfx
