#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

struct ConvolutionReverbParameters {
    // Wet controls shared with documented convolution-reverb workflows.
    // Slider ranges/defaults remain project-authored where the source is silent.
    float mix = 0.25F;
    float level_db = 0.0F;
    // Zero disables the corresponding wet-path filter.
    float high_pass_hz = 0.0F;
    float low_pass_hz = 0.0F;
    bool tails = false;
};

// User-IR convolution reverb using a direct 128-frame head followed by
// 128-frame and 4096-frame overlap-add partitions. Loading and FFT preparation
// happen outside process(); the aligned direct/partitioned stages add no
// algorithmic latency. The 10 s 48 kHz limit is intended to cover the HeadRush
// Prime C-Verb IR ceiling; longer native sample rates retain the same frame
// ceiling, so duration falls.
// Mono IRs are applied independently to each output channel. Stereo IRs use
// the corresponding left/right IR on each channel; cross-channel matrix
// convolution is not implemented.
class ConvolutionReverb final : public Effect {
public:
    static constexpr std::size_t kMaximumImpulseFrames = 480000;
    static constexpr std::size_t kPartitionFrames = 4096;
    static constexpr std::size_t kHeadFrames = 128;
    static constexpr std::size_t kMiddlePartitionFrames = 128;
    static constexpr std::size_t kTailSliceCount =
        kPartitionFrames / kMiddlePartitionFrames;
    static constexpr std::size_t kMiddleFftFrames = 2 * kMiddlePartitionFrames;
    static constexpr std::size_t kMiddleMaximumPartitions =
        (kPartitionFrames - kHeadFrames) / kMiddlePartitionFrames;
    static constexpr std::size_t kMiddleSpectrumBins = kMiddleFftFrames / 2 + 1;
    static constexpr std::size_t kFftFrames = 2 * kPartitionFrames;
    static constexpr std::size_t kAlgorithmicLatencyFrames = 0;
    static constexpr std::size_t kMaximumPartitions =
        (kMaximumImpulseFrames + kPartitionFrames - 1) / kPartitionFrames;
    static constexpr std::size_t kSpectrumBins = kFftFrames / 2 + 1;

    explicit ConvolutionReverb(float sample_rate = 48000.0F,
                               std::uint16_t channels = 2,
                               ConvolutionReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "convolution-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] ConvolutionReverbParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] std::size_t impulse_frames() const noexcept {
        return impulse_frames_;
    }
    [[nodiscard]] std::size_t partition_count() const noexcept {
        return partition_count_;
    }
    [[nodiscard]] static constexpr std::size_t maximum_impulse_frames() noexcept {
        return kMaximumImpulseFrames;
    }

    void configure(ConvolutionReverbParameters parameters) noexcept;
    // IR input is interleaved 1–8-channel float PCM. Mono is duplicated to
    // stereo; only the first two source channels are used for stereo output.
    // Returns false without replacing the current IR for invalid shape, rate,
    // length, or samples.
    [[nodiscard]] bool load_impulse_response(std::span<const float> interleaved,
                                             std::uint16_t ir_channels,
                                             std::uint32_t ir_sample_rate) noexcept;
    void clear_impulse_response() noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    using Complex = std::complex<float>;
    static constexpr float kControlSmoothingMs = 10.0F;
    static constexpr float kMaximumInternalSample = 16.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] float impulse_sample(std::span<const float> interleaved,
                                       double source_position,
                                       std::size_t source_frames,
                                       std::uint16_t ir_channels,
                                       std::uint16_t output_channel) const noexcept;
    void transform(std::array<Complex, kFftFrames>& values,
                   bool inverse) const noexcept;
    void transform_middle(std::array<Complex, kMiddleFftFrames>& values,
                          bool inverse) const noexcept;
    [[nodiscard]] float process_head(float input,
                                     std::uint16_t channel) noexcept;
    void process_middle_partition() noexcept;
    void accumulate_tail_slice(std::size_t slice) noexcept;
    void process_partition() noexcept;
    void advance_controls() noexcept;
    [[nodiscard]] float filter_wet_sample(float sample,
                                          std::uint16_t channel) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    ConvolutionReverbParameters parameters_{};
    std::vector<float> head_impulse_;
    std::vector<Complex> middle_impulse_spectra_;
    std::vector<Complex> middle_input_spectra_;
    std::vector<Complex> impulse_spectra_;
    std::vector<Complex> input_spectra_;
    std::array<Complex, kMiddleFftFrames> middle_transform_buffer_{};
    std::array<Complex, kMiddleFftFrames> middle_sum_buffer_{};
    std::array<Complex, kMiddleFftFrames / 2> middle_twiddles_{};
    std::array<std::uint16_t, kMiddleFftFrames> middle_bit_reversed_{};
    std::array<Complex, kFftFrames> transform_buffer_{};
    std::array<Complex, kFftFrames> sum_buffer_{};
    std::array<Complex, 2 * kFftFrames> tail_sum_spectra_{};
    std::array<Complex, kFftFrames / 2> twiddles_{};
    std::array<std::uint16_t, kFftFrames> bit_reversed_{};
    std::array<float, 4 * kHeadFrames> head_history_{};
    std::array<float, 2 * kMiddlePartitionFrames> middle_input_block_{};
    std::array<float, 2 * kMiddlePartitionFrames> middle_output_block_{};
    std::array<float, 2 * kMiddlePartitionFrames> middle_overlap_{};
    std::array<float, 2 * kPartitionFrames> input_block_{};
    std::array<float, 2 * kPartitionFrames> output_block_{};
    std::array<float, 2 * kPartitionFrames> overlap_{};
    std::size_t impulse_frames_ = 0;
    std::size_t partition_count_ = 0;
    std::size_t head_frames_ = 0;
    std::size_t middle_partition_count_ = 0;
    std::size_t tail_partition_count_ = 0;
    std::uint16_t impulse_channels_ = 0;
    std::size_t history_write_middle_partition_ = 0;
    std::size_t history_write_partition_ = 0;
    std::size_t head_history_write_frame_ = 0;
    std::size_t middle_frame_cursor_ = 0;
    std::size_t frame_cursor_ = 0;
    float mix_ = 0.25F;
    float mix_step_ = 0.0F;
    float level_ = 1.0F;
    float target_level_ = 1.0F;
    float level_step_ = 0.0F;
    float high_pass_hz_ = 0.0F;
    float high_pass_step_ = 0.0F;
    float low_pass_hz_ = 0.0F;
    float low_pass_step_ = 0.0F;
    std::array<float, 2> high_pass_previous_input_{};
    std::array<float, 2> high_pass_previous_output_{};
    std::array<float, 2> low_pass_previous_output_{};
    std::size_t ramp_total_ = 1;
    std::size_t ramp_remaining_ = 0;
    std::size_t tail_frames_remaining_ = 0;
    bool bypassed_ = false;
};

} // namespace tabletfx
