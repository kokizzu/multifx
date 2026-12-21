#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx::audio::detail {

// Bounded, streaming float32 rate converter for the two audio-device
// boundaries. The graph stays at one rate; no effect performs its own PCM or
// sample-rate conversion. Coefficients and storage are prepared before the
// audio thread starts, and push()/pull() allocate nothing.
class FloatRateBoundaryAdapter final {
public:
    static constexpr std::size_t kTapCount = 12U;
    static constexpr std::size_t kPhaseCount = 64U;
    static constexpr std::size_t kLeftTaps = 5U;
    static constexpr std::size_t kRightTaps = 6U;

    [[nodiscard]] bool configure(std::uint32_t input_rate_hz,
                                 std::uint32_t output_rate_hz,
                                 std::uint16_t channels,
                                 std::size_t capacity_frames) {
        configured_ = false;
        if (input_rate_hz < 8000U || input_rate_hz > 192000U ||
            output_rate_hz < 8000U || output_rate_hz > 192000U ||
            channels == 0U || channels > 8U || capacity_frames < kTapCount + 2U ||
            capacity_frames > fifo_.max_size() / channels) {
            return false;
        }
        input_rate_hz_ = input_rate_hz;
        output_rate_hz_ = output_rate_hz;
        channels_ = channels;
        capacity_frames_ = capacity_frames;
        step_ = static_cast<double>(input_rate_hz) / output_rate_hz;
        phase_ = 0.0;
        read_frame_ = 0U;
        write_frame_ = 0U;
        count_frames_ = 0U;
        bypass_ = input_rate_hz == output_rate_hz;
        fifo_.assign(capacity_frames_ * channels_, 0.0F);
        if (!bypass_) {
            coefficients_.assign(kTapCount * kPhaseCount, 0.0F);
            prepare_coefficients();
        } else {
            std::vector<float>().swap(coefficients_);
        }
        configured_ = true;
        return true;
    }

    void disable() noexcept {
        configured_ = false;
        bypass_ = true;
        input_rate_hz_ = 0U;
        output_rate_hz_ = 0U;
        channels_ = 0U;
        capacity_frames_ = 0U;
        reset();
        std::vector<float>().swap(fifo_);
        std::vector<float>().swap(coefficients_);
    }

    void reset() noexcept {
        phase_ = 0.0;
        read_frame_ = 0U;
        write_frame_ = 0U;
        count_frames_ = 0U;
    }

    // Enqueue input frames. When the bounded FIFO fills, discard its oldest
    // frames, matching the backend's existing capture-overrun policy. Returns
    // the number discarded so the host can report overruns.
    [[nodiscard]] std::size_t push(const float* interleaved,
                                   std::size_t frames) noexcept {
        if (!configured_ || interleaved == nullptr || frames == 0U) {
            return frames;
        }
        std::size_t dropped = 0U;
        if (frames > capacity_frames_) {
            const std::size_t skip = frames - capacity_frames_;
            interleaved += skip * channels_;
            frames = capacity_frames_;
            dropped += skip;
        }
        const std::size_t overflow =
            count_frames_ + frames > capacity_frames_
                ? count_frames_ + frames - capacity_frames_
                : 0U;
        if (overflow > 0U) {
            discard_oldest(overflow);
            dropped += overflow;
        }
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t destination = write_frame_ * channels_;
            std::copy_n(interleaved + frame * channels_, channels_,
                        fifo_.data() + destination);
            write_frame_ = (write_frame_ + 1U) % capacity_frames_;
            ++count_frames_;
        }
        return dropped;
    }

    // Produce as many output frames as the current input and lookahead permit.
    [[nodiscard]] std::size_t pull(float* interleaved,
                                   std::size_t max_frames) noexcept {
        if (!configured_ || interleaved == nullptr || max_frames == 0U) {
            return 0U;
        }
        if (bypass_) {
            const std::size_t frames = std::min(max_frames, count_frames_);
            for (std::size_t frame = 0U; frame < frames; ++frame) {
                const std::size_t source = read_frame_ * channels_;
                std::copy_n(fifo_.data() + source, channels_,
                            interleaved + frame * channels_);
                read_frame_ = (read_frame_ + 1U) % capacity_frames_;
                --count_frames_;
            }
            return frames;
        }

        std::size_t output_frames = 0U;
        while (output_frames < max_frames) {
            const auto center = static_cast<std::size_t>(phase_);
            if (center + kRightTaps >= count_frames_) break;
            const double fractional = phase_ - static_cast<double>(center);
            const std::size_t phase_index = std::min(
                kPhaseCount - 1U,
                static_cast<std::size_t>(fractional * kPhaseCount));
            const std::size_t coefficient_offset = phase_index * kTapCount;
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                double value = 0.0;
                for (std::size_t tap = 0U; tap < kTapCount; ++tap) {
                    const auto relative = static_cast<std::ptrdiff_t>(center) +
                        static_cast<std::ptrdiff_t>(tap) -
                        static_cast<std::ptrdiff_t>(kLeftTaps);
                    if (relative < 0 ||
                        static_cast<std::size_t>(relative) >= count_frames_) {
                        continue;
                    }
                    const auto frame = static_cast<std::size_t>(relative);
                    std::size_t fifo_frame = read_frame_ + frame;
                    if (fifo_frame >= capacity_frames_) fifo_frame -= capacity_frames_;
                    const std::size_t source =
                        fifo_frame * channels_ + channel;
                    value += static_cast<double>(fifo_[source]) *
                        coefficients_[coefficient_offset + tap];
                }
                interleaved[output_frames * channels_ + channel] =
                    static_cast<float>(value);
            }
            ++output_frames;
            phase_ += step_;
        }

        const std::size_t center = static_cast<std::size_t>(phase_);
        const std::size_t discard = center > kLeftTaps
            ? std::min(center - kLeftTaps, count_frames_)
            : 0U;
        if (discard > 0U) discard_oldest(discard);
        return output_frames;
    }

    [[nodiscard]] std::size_t input_frames_needed(
        std::size_t desired_output_frames) const noexcept {
        if (!configured_ || desired_output_frames == 0U) return 0U;
        if (bypass_) {
            return desired_output_frames > count_frames_
                ? desired_output_frames - count_frames_
                : 0U;
        }
        const double last_position = phase_ +
            static_cast<double>(desired_output_frames - 1U) * step_;
        const std::size_t last_center = static_cast<std::size_t>(last_position);
        const std::size_t required_frames = last_center + kRightTaps + 1U;
        return required_frames > count_frames_
            ? required_frames - count_frames_
            : 0U;
    }

    [[nodiscard]] bool converting() const noexcept {
        return configured_ && !bypass_;
    }

    // Filter lookahead in this converter's output-rate frames. A host route
    // sums the input and output boundary values; device periods are separate.
    [[nodiscard]] std::size_t latency_output_frames() const noexcept {
        if (!configured_ || bypass_) return 0U;
        return static_cast<std::size_t>(std::ceil(
            static_cast<double>(kRightTaps + 1U) * output_rate_hz_ /
            input_rate_hz_));
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return fifo_.capacity() * sizeof(float) +
               coefficients_.capacity() * sizeof(float);
    }

private:
    [[nodiscard]] static double sinc(double value) noexcept {
        if (std::abs(value) < 1.0e-12) return 1.0;
        constexpr double pi = 3.14159265358979323846;
        return std::sin(pi * value) / (pi * value);
    }

    void prepare_coefficients() noexcept {
        const double rate_cutoff = std::min(
            1.0, static_cast<double>(output_rate_hz_) / input_rate_hz_);
        const double cutoff = rate_cutoff * 0.94;
        for (std::size_t phase = 0U; phase < kPhaseCount; ++phase) {
            const double fraction = static_cast<double>(phase) / kPhaseCount;
            double sum = 0.0;
            for (std::size_t tap = 0U; tap < kTapCount; ++tap) {
                const double offset = static_cast<double>(tap) - kLeftTaps;
                const double distance = offset - fraction;
                const double window = sinc(distance / 6.0);
                const double coefficient = cutoff * sinc(cutoff * distance) * window;
                coefficients_[phase * kTapCount + tap] =
                    static_cast<float>(coefficient);
                sum += coefficient;
            }
            if (std::abs(sum) > 1.0e-12) {
                for (std::size_t tap = 0U; tap < kTapCount; ++tap) {
                    coefficients_[phase * kTapCount + tap] = static_cast<float>(
                        coefficients_[phase * kTapCount + tap] / sum);
                }
            }
        }
    }

    void discard_oldest(std::size_t frames) noexcept {
        frames = std::min(frames, count_frames_);
        read_frame_ = (read_frame_ + frames) % capacity_frames_;
        count_frames_ -= frames;
        phase_ = std::max(0.0, phase_ - static_cast<double>(frames));
    }

    std::vector<float> fifo_;
    std::vector<float> coefficients_;
    double phase_ = 0.0;
    double step_ = 1.0;
    std::size_t capacity_frames_ = 0U;
    std::size_t read_frame_ = 0U;
    std::size_t write_frame_ = 0U;
    std::size_t count_frames_ = 0U;
    std::uint32_t input_rate_hz_ = 0U;
    std::uint32_t output_rate_hz_ = 0U;
    std::uint16_t channels_ = 0U;
    bool bypass_ = true;
    bool configured_ = false;
};

} // namespace tabletfx::audio::detail
