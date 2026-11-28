#include "tabletfx/effects/feedback_matrix_delay.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr float kPiOverTwo = 1.57079632679489661923F;
constexpr float kStackSoftLimit = 8.0F;

} // namespace

FeedbackMatrixDelay::FeedbackMatrixDelay(
    float sample_rate, float requested_max_delay_ms,
    FeedbackMatrixDelayParameters parameters)
    : sample_rate_(sample_rate),
      requested_max_delay_ms_(requested_max_delay_ms) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate ||
        !std::isfinite(requested_max_delay_ms_) ||
        requested_max_delay_ms_ < 1.0F ||
        requested_max_delay_ms_ > kMaximumRequestedDelayMs) {
        throw std::invalid_argument(
            "Feedback Matrix Delay requires 8-192 kHz and 1-2000 ms storage");
    }

    constexpr std::size_t maximum_storage_samples =
        feedback_matrix_delay_storage_limit_bytes / sizeof(float);
    constexpr std::size_t maximum_frames_by_memory =
        maximum_storage_samples / feedback_matrix_delay_max_lines;
    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(requested_max_delay_ms_) / 1000.0);
    if (!std::isfinite(requested_frames) || requested_frames < 1.0 ||
        requested_frames >=
            static_cast<double>(std::numeric_limits<std::size_t>::max())) {
        throw std::length_error(
            "Feedback Matrix Delay storage size is invalid");
    }
    capacity_frames_ = std::min(
        static_cast<std::size_t>(requested_frames) + 1U,
        maximum_frames_by_memory);
    if (capacity_frames_ < 2U ||
        capacity_frames_ >
            storage_.max_size() / feedback_matrix_delay_max_lines) {
        throw std::length_error(
            "Feedback Matrix Delay exceeds its fixed memory cap");
    }

    storage_.assign(capacity_frames_ * feedback_matrix_delay_max_lines, 0.0F);
    if (storage_.capacity() > maximum_storage_samples) {
        throw std::length_error(
            "Feedback Matrix Delay allocator exceeded its 3 MiB storage cap");
    }
    set_parameters(parameters);
}

float FeedbackMatrixDelay::bounded(float value, float fallback, float minimum,
                                   float maximum) noexcept {
    if (!std::isfinite(value)) value = fallback;
    return std::clamp(value, minimum, maximum);
}

float FeedbackMatrixDelay::safe_sample(float value) noexcept {
    if (!std::isfinite(value)) return 0.0F;
    return std::clamp(value, -kMaximumSampleMagnitude,
                      kMaximumSampleMagnitude);
}

float FeedbackMatrixDelay::stack_limited_sample(float value) noexcept {
    if (!std::isfinite(value)) return 0.0F;
    return value / (1.0F + std::abs(value) / kStackSoftLimit);
}

float FeedbackMatrixDelay::maximum_delay_ms() const noexcept {
    if (capacity_frames_ < 2U) return 0.0F;
    const double available =
        static_cast<double>(capacity_frames_ - 1U) * 1000.0 /
        static_cast<double>(sample_rate_);
    return static_cast<float>(std::min(
        static_cast<double>(requested_max_delay_ms_), available));
}

float FeedbackMatrixDelay::effective_feedback_row_abs_sum(
    std::size_t destination) const noexcept {
    if (destination >= feedback_matrix_delay_max_lines) return 0.0F;
    float sum = 0.0F;
    const std::size_t active_lines =
        processing_line_count_ == 0U ? parameters_.line_count
                                     : processing_line_count_;
    for (std::size_t source = 0U; source < active_lines; ++source) {
        sum += std::abs(target_feedback_[destination][source]);
    }
    return sum;
}

std::size_t FeedbackMatrixDelay::to_frames(float milliseconds) const noexcept {
    const float maximum = std::max(1.0F, maximum_delay_ms());
    milliseconds = bounded(milliseconds, 375.0F, 1.0F, maximum);
    const double requested = static_cast<double>(milliseconds) *
                             static_cast<double>(sample_rate_) / 1000.0;
    const auto rounded = static_cast<std::size_t>(std::llround(requested));
    return std::clamp<std::size_t>(rounded, 1U, capacity_frames_ - 1U);
}

float FeedbackMatrixDelay::read_delay(std::size_t line,
                                      float requested_delay_frames) const noexcept {
    const float maximum = static_cast<float>(capacity_frames_ - 1U);
    const float delay =
        std::clamp(requested_delay_frames, 1.0F, maximum);
    const auto whole = static_cast<std::size_t>(delay);
    const float fraction = delay - static_cast<float>(whole);
    const auto first_frame =
        (write_frame_ + capacity_frames_ - whole) % capacity_frames_;
    const auto second_frame =
        (first_frame + capacity_frames_ - 1U) % capacity_frames_;
    if (whole > history_frames_[line]) return 0.0F;
    const std::size_t line_offset = line * capacity_frames_;
    const float first = storage_[line_offset + first_frame];
    const float second =
        whole + 1U <= history_frames_[line]
            ? storage_[line_offset + second_frame]
            : 0.0F;
    return first + (second - first) * fraction;
}

void FeedbackMatrixDelay::set_parameters(
    FeedbackMatrixDelayParameters parameters) noexcept {
    const auto previous = parameters_;
    parameters.line_count = static_cast<std::uint8_t>(
        std::clamp<unsigned int>(
            parameters.line_count, 1U,
            static_cast<unsigned int>(feedback_matrix_delay_max_lines)));
    parameters.master_time_percent = bounded(
        parameters.master_time_percent, previous.master_time_percent,
        25.0F, 400.0F);
    parameters.master_feedback_percent = bounded(
        parameters.master_feedback_percent,
        previous.master_feedback_percent, 0.0F, 200.0F);
    parameters.matrix_diffusion_percent = bounded(
        parameters.matrix_diffusion_percent,
        previous.matrix_diffusion_percent, 0.0F, 100.0F);
    parameters.mix_percent =
        bounded(parameters.mix_percent, previous.mix_percent, 0.0F, 100.0F);
    parameters.level_db =
        bounded(parameters.level_db, previous.level_db, -24.0F, 12.0F);
    switch (parameters.mode) {
    case FeedbackMatrixDelayMode::Normal:
    case FeedbackMatrixDelayMode::Stack:
    case FeedbackMatrixDelayMode::Hold:
        break;
    default:
        parameters.mode = previous.mode;
        break;
    }

    const float maximum_time =
        std::max(1.0F, std::min(kMaximumRequestedDelayMs,
                               maximum_delay_ms()));
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        parameters.time_ms[line] =
            bounded(parameters.time_ms[line], previous.time_ms[line], 1.0F,
                    maximum_time);
        parameters.level_percent[line] =
            bounded(parameters.level_percent[line],
                    previous.level_percent[line], 0.0F, 200.0F);
        parameters.pan_percent[line] =
            bounded(parameters.pan_percent[line],
                    previous.pan_percent[line], -100.0F, 100.0F);
        for (std::size_t source = 0U;
             source < feedback_matrix_delay_max_lines; ++source) {
            parameters.feedback_matrix[line][source] = bounded(
                parameters.feedback_matrix[line][source],
                previous.feedback_matrix[line][source], -1.0F, 1.0F);
        }
    }

    const bool initialized =
        current_delay_frames_[0] > 0.0F && capacity_frames_ > 0U;
    const std::uint8_t old_processing_count = processing_line_count_;
    parameters_ = parameters;
    if (!initialized) {
        processing_line_count_ = parameters_.line_count;
        history_frames_.fill(0U);
        update_targets(false);
        return;
    }

    processing_line_count_ =
        std::max(old_processing_count, parameters_.line_count);
    // Compare with the previous target count, not the still-fading processing
    // count. A rapid reactivation during a line-count fade must start with a
    // fresh logical history even though those lines have not finished fading.
    if (parameters_.line_count > previous.line_count) {
        for (std::size_t line = previous.line_count;
             line < parameters_.line_count; ++line) {
            history_frames_[line] = 0U;
            current_left_gain_[line] = 0.0F;
            current_right_gain_[line] = 0.0F;
            current_mono_gain_[line] = 0.0F;
        }
    }
    update_targets(true);
}

void FeedbackMatrixDelay::update_targets(bool ramp) noexcept {
    const float maximum_time =
        std::max(1.0F, std::min(kMaximumRequestedDelayMs,
                               maximum_delay_ms()));
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        const float scaled_time = parameters_.time_ms[line] *
                                  parameters_.master_time_percent / 100.0F;
        const float bounded_time =
            bounded(scaled_time, parameters_.time_ms[line], 1.0F,
                    maximum_time);
        target_delay_frames_[line] = to_frames(bounded_time);

        if (line < parameters_.line_count) {
            const float angle =
                (parameters_.pan_percent[line] + 100.0F) *
                (kPiOverTwo / 200.0F);
            const float linear_level =
                parameters_.level_percent[line] / 100.0F;
            target_left_gain_[line] = linear_level * std::cos(angle);
            target_right_gain_[line] = linear_level * std::sin(angle);
            target_mono_gain_[line] = linear_level;
        } else {
            target_left_gain_[line] = 0.0F;
            target_right_gain_[line] = 0.0F;
            target_mono_gain_[line] = 0.0F;
        }
    }

    const float master_feedback =
        parameters_.master_feedback_percent / 100.0F;
    for (std::size_t destination = 0U;
         destination < feedback_matrix_delay_max_lines; ++destination) {
        float row_sum = 0.0F;
        for (std::size_t source = 0U;
             source < feedback_matrix_delay_max_lines; ++source) {
            if (source < parameters_.line_count) {
                target_feedback_[destination][source] =
                    parameters_.feedback_matrix[destination][source] *
                    master_feedback;
                row_sum +=
                    std::abs(target_feedback_[destination][source]);
            } else {
                target_feedback_[destination][source] = 0.0F;
            }
        }
        if (row_sum > kMaximumFeedbackRowAbsSum) {
            const float normalization =
                kMaximumFeedbackRowAbsSum / row_sum;
            for (std::size_t source = 0U;
                 source < feedback_matrix_delay_max_lines; ++source) {
                target_feedback_[destination][source] *= normalization;
            }
        }
    }

    target_diffusion_ = parameters_.matrix_diffusion_percent / 100.0F;
    target_mix_ = parameters_.mix_percent / 100.0F;
    target_level_gain_ = std::pow(10.0F, parameters_.level_db / 20.0F);

    if (!ramp) {
        for (std::size_t line = 0U;
             line < feedback_matrix_delay_max_lines; ++line) {
            current_delay_frames_[line] =
                static_cast<float>(target_delay_frames_[line]);
            current_left_gain_[line] = target_left_gain_[line];
            current_right_gain_[line] = target_right_gain_[line];
            current_mono_gain_[line] = target_mono_gain_[line];
        }
        current_feedback_ = target_feedback_;
        current_diffusion_ = target_diffusion_;
        current_mix_ = target_mix_;
        current_level_gain_ = target_level_gain_;
        delay_steps_.fill(0.0F);
        left_gain_steps_.fill(0.0F);
        right_gain_steps_.fill(0.0F);
        mono_gain_steps_.fill(0.0F);
        feedback_steps_ = {};
        diffusion_step_ = 0.0F;
        mix_step_ = 0.0F;
        level_gain_step_ = 0.0F;
        ramp_remaining_ = 0U;
        return;
    }

    const double requested_ramp_frames =
        static_cast<double>(sample_rate_) *
        static_cast<double>(kParameterRampMs) / 1000.0;
    ramp_remaining_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::llround(requested_ramp_frames)));
    const float ramp_frames = static_cast<float>(ramp_remaining_);
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        delay_steps_[line] =
            (static_cast<float>(target_delay_frames_[line]) -
             current_delay_frames_[line]) /
            ramp_frames;
        left_gain_steps_[line] =
            (target_left_gain_[line] - current_left_gain_[line]) /
            ramp_frames;
        right_gain_steps_[line] =
            (target_right_gain_[line] - current_right_gain_[line]) /
            ramp_frames;
        mono_gain_steps_[line] =
            (target_mono_gain_[line] - current_mono_gain_[line]) /
            ramp_frames;
        for (std::size_t source = 0U;
             source < feedback_matrix_delay_max_lines; ++source) {
            feedback_steps_[line][source] =
                (target_feedback_[line][source] -
                 current_feedback_[line][source]) /
                ramp_frames;
        }
    }
    diffusion_step_ =
        (target_diffusion_ - current_diffusion_) / ramp_frames;
    mix_step_ = (target_mix_ - current_mix_) / ramp_frames;
    level_gain_step_ =
        (target_level_gain_ - current_level_gain_) / ramp_frames;
}

void FeedbackMatrixDelay::advance_controls() noexcept {
    if (ramp_remaining_ == 0U) return;
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        current_delay_frames_[line] += delay_steps_[line];
        current_left_gain_[line] += left_gain_steps_[line];
        current_right_gain_[line] += right_gain_steps_[line];
        current_mono_gain_[line] += mono_gain_steps_[line];
        for (std::size_t source = 0U;
             source < feedback_matrix_delay_max_lines; ++source) {
            current_feedback_[line][source] +=
                feedback_steps_[line][source];
        }
    }
    current_diffusion_ += diffusion_step_;
    current_mix_ += mix_step_;
    current_level_gain_ += level_gain_step_;
    --ramp_remaining_;
    if (ramp_remaining_ != 0U) return;

    const std::uint8_t previous_processing_count = processing_line_count_;
    processing_line_count_ = parameters_.line_count;
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        current_delay_frames_[line] =
            static_cast<float>(target_delay_frames_[line]);
        current_left_gain_[line] = target_left_gain_[line];
        current_right_gain_[line] = target_right_gain_[line];
        current_mono_gain_[line] = target_mono_gain_[line];
        if (line >= processing_line_count_ &&
            line < previous_processing_count) {
            history_frames_[line] = 0U;
        }
    }
    current_feedback_ = target_feedback_;
    current_diffusion_ = target_diffusion_;
    current_mix_ = target_mix_;
    current_level_gain_ = target_level_gain_;
    delay_steps_.fill(0.0F);
    left_gain_steps_.fill(0.0F);
    right_gain_steps_.fill(0.0F);
    mono_gain_steps_.fill(0.0F);
    feedback_steps_ = {};
    diffusion_step_ = 0.0F;
    mix_step_ = 0.0F;
    level_gain_step_ = 0.0F;
}

void FeedbackMatrixDelay::process(std::span<float> interleaved,
                                  std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) || interleaved.empty()) return;
    const std::size_t frames = interleaved.size() / channels;
    std::array<float, feedback_matrix_delay_max_lines> delayed{};
    std::array<float, feedback_matrix_delay_max_lines> diffused{};

    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_controls();
        const std::size_t active_lines = processing_line_count_;
        const float dry_left =
            safe_sample(interleaved[frame * channels]);
        const float dry_right =
            channels == 2U
                ? safe_sample(interleaved[frame * channels + 1U])
                : dry_left;
        const float mono_input =
            channels == 1U ? dry_left : 0.5F * (dry_left + dry_right);

        for (std::size_t line = 0U; line < active_lines; ++line) {
            delayed[line] =
                read_delay(line, current_delay_frames_[line]);
        }
        if (parameters_.mode == FeedbackMatrixDelayMode::Normal &&
            current_diffusion_ > 0.0F) {
            float delayed_mean = 0.0F;
            for (std::size_t line = 0U; line < active_lines; ++line) {
                delayed_mean += delayed[line];
            }
            delayed_mean /= static_cast<float>(active_lines);
            for (std::size_t line = 0U; line < active_lines; ++line) {
                diffused[line] =
                    delayed[line] * (1.0F - current_diffusion_) +
                    delayed_mean * current_diffusion_;
            }
        } else if (parameters_.mode == FeedbackMatrixDelayMode::Normal) {
            std::copy_n(delayed.begin(), active_lines, diffused.begin());
        }

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        float wet_mono = 0.0F;
        for (std::size_t line = 0U; line < active_lines; ++line) {
            wet_left += delayed[line] * current_left_gain_[line];
            wet_right += delayed[line] * current_right_gain_[line];
            wet_mono += delayed[line] * current_mono_gain_[line];

            float write = 0.0F;
            if (parameters_.mode == FeedbackMatrixDelayMode::Normal) {
                float feedback = 0.0F;
                for (std::size_t source = 0U; source < active_lines; ++source) {
                    feedback +=
                        current_feedback_[line][source] * diffused[source];
                }
                write = safe_sample(mono_input + feedback);
            } else if (parameters_.mode == FeedbackMatrixDelayMode::Hold) {
                // A line loops its own delayed samples and ignores new input.
                write = safe_sample(delayed[line]);
            } else {
                // Stack adds new input to each loop and uses a bounded,
                // project-authored soft limiter to prevent runaway buildup.
                write = safe_sample(
                    stack_limited_sample(delayed[line] + mono_input));
            }
            const std::size_t offset =
                line * capacity_frames_ + write_frame_;
            storage_[offset] = write;
            history_frames_[line] =
                std::min(history_frames_[line] + 1U, capacity_frames_);
        }
        for (std::size_t line = active_lines;
             line < feedback_matrix_delay_max_lines; ++line) {
            storage_[line * capacity_frames_ + write_frame_] = 0.0F;
            history_frames_[line] = 0U;
        }

        if (channels == 1U) {
            const float output =
                (dry_left * (1.0F - current_mix_) +
                 wet_mono * current_mix_) *
                current_level_gain_;
            interleaved[frame] =
                std::clamp(safe_sample(output), -kMaximumOutputMagnitude,
                           kMaximumOutputMagnitude);
        } else {
            const float output_left =
                (dry_left * (1.0F - current_mix_) +
                 wet_left * current_mix_) *
                current_level_gain_;
            const float output_right =
                (dry_right * (1.0F - current_mix_) +
                 wet_right * current_mix_) *
                current_level_gain_;
            interleaved[frame * 2U] =
                std::clamp(safe_sample(output_left),
                           -kMaximumOutputMagnitude, kMaximumOutputMagnitude);
            interleaved[frame * 2U + 1U] =
                std::clamp(safe_sample(output_right),
                           -kMaximumOutputMagnitude, kMaximumOutputMagnitude);
        }

        ++write_frame_;
        if (write_frame_ == capacity_frames_) write_frame_ = 0U;
    }
}

void FeedbackMatrixDelay::clear_storage() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    write_frame_ = 0U;
}

void FeedbackMatrixDelay::reset() noexcept {
    clear_storage();
    processing_line_count_ = parameters_.line_count;
    history_frames_.fill(0U);
    for (std::size_t line = 0U;
         line < feedback_matrix_delay_max_lines; ++line) {
        current_delay_frames_[line] =
            static_cast<float>(target_delay_frames_[line]);
        current_left_gain_[line] = target_left_gain_[line];
        current_right_gain_[line] = target_right_gain_[line];
        current_mono_gain_[line] = target_mono_gain_[line];
    }
    current_feedback_ = target_feedback_;
    current_diffusion_ = target_diffusion_;
    current_mix_ = target_mix_;
    current_level_gain_ = target_level_gain_;
    delay_steps_.fill(0.0F);
    left_gain_steps_.fill(0.0F);
    right_gain_steps_.fill(0.0F);
    mono_gain_steps_.fill(0.0F);
    feedback_steps_ = {};
    diffusion_step_ = 0.0F;
    mix_step_ = 0.0F;
    level_gain_step_ = 0.0F;
    ramp_remaining_ = 0U;
}

} // namespace tabletfx
