#include "tabletfx/effects/convolution_reverb.hpp"

#include <algorithm>
#include <cmath>
#include <new>
#include <numbers>
#include <stdexcept>

namespace tabletfx {
namespace {

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate < 8000.0F ||
        sample_rate > 192000.0F) {
        throw std::invalid_argument(
            "ConvolutionReverb sample rate must be between 8 kHz and 192 kHz");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels != 1 && channels != 2) {
        throw std::invalid_argument(
            "ConvolutionReverb supports mono or stereo only");
    }
    return channels;
}

float finite_internal_sample(float value) noexcept {
    return std::isfinite(value) ? std::clamp(value, -16.0F, 16.0F) : 0.0F;
}

} // namespace

ConvolutionReverb::ConvolutionReverb(float sample_rate, std::uint16_t channels,
                                     ConvolutionReverbParameters parameters)
    : sample_rate_(checked_sample_rate(sample_rate)),
      channels_(checked_channels(channels)) {
    const double ramp_frames = static_cast<double>(sample_rate_) *
                               static_cast<double>(kControlSmoothingMs) / 1000.0;
    ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::llround(ramp_frames)));

    for (std::size_t index = 0; index < kFftFrames; ++index) {
        std::size_t value = index;
        std::size_t reversed = 0;
        for (std::size_t bits = kFftFrames; bits > 1; bits >>= 1U) {
            reversed = (reversed << 1U) | (value & 1U);
            value >>= 1U;
        }
        bit_reversed_[index] = static_cast<std::uint16_t>(reversed);
    }
    for (std::size_t index = 0; index < kMiddleFftFrames; ++index) {
        std::size_t value = index;
        std::size_t reversed = 0;
        for (std::size_t bits = kMiddleFftFrames; bits > 1; bits >>= 1U) {
            reversed = (reversed << 1U) | (value & 1U);
            value >>= 1U;
        }
        middle_bit_reversed_[index] = static_cast<std::uint16_t>(reversed);
    }
    for (std::size_t index = 0; index < middle_twiddles_.size(); ++index) {
        const float phase = -2.0F * std::numbers::pi_v<float> *
                            static_cast<float>(index) /
                            static_cast<float>(kMiddleFftFrames);
        middle_twiddles_[index] = Complex(std::cos(phase), std::sin(phase));
    }
    for (std::size_t index = 0; index < twiddles_.size(); ++index) {
        const float phase = -2.0F * std::numbers::pi_v<float> *
                            static_cast<float>(index) /
                            static_cast<float>(kFftFrames);
        twiddles_[index] = Complex(std::cos(phase), std::sin(phase));
    }

    configure(parameters);
    reset();
}

std::size_t ConvolutionReverb::memory_bytes() const noexcept {
    return sizeof(*this) +
           head_impulse_.capacity() * sizeof(float) +
           (middle_impulse_spectra_.capacity() +
            middle_input_spectra_.capacity() + impulse_spectra_.capacity() +
            input_spectra_.capacity()) * sizeof(Complex);
}

void ConvolutionReverb::configure(ConvolutionReverbParameters parameters) noexcept {
    const ConvolutionReverbParameters defaults{};
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.level_db = bounded(parameters.level_db, defaults.level_db,
                                  -24.0F, 12.0F);
    parameters.high_pass_hz = bounded(parameters.high_pass_hz,
                                      defaults.high_pass_hz, 0.0F, 10000.0F);
    parameters.low_pass_hz = bounded(parameters.low_pass_hz,
                                     defaults.low_pass_hz, 0.0F, 20000.0F);

    const float previous_mix = mix_;
    const float previous_level = level_;
    const float previous_high_pass = high_pass_hz_;
    const float previous_low_pass = low_pass_hz_;
    parameters_ = parameters;
    const float ramp = static_cast<float>(ramp_total_);
    const float target_mix = parameters_.mix;
    target_level_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    const float target_high_pass = parameters_.high_pass_hz;
    const float target_low_pass = parameters_.low_pass_hz;
    mix_step_ = (target_mix - previous_mix) / ramp;
    level_step_ = (target_level_ - previous_level) / ramp;
    high_pass_step_ = (target_high_pass - previous_high_pass) / ramp;
    low_pass_step_ = (target_low_pass - previous_low_pass) / ramp;
    ramp_remaining_ = ramp_total_;
}

bool ConvolutionReverb::load_impulse_response(
    std::span<const float> interleaved, std::uint16_t ir_channels,
    std::uint32_t ir_sample_rate) noexcept {
    if ((ir_channels != 1 && ir_channels != 2) || ir_sample_rate < 8000 ||
        ir_sample_rate > 192000 || interleaved.empty() ||
        interleaved.size() % ir_channels != 0) {
        return false;
    }

    const std::size_t source_frames = interleaved.size() / ir_channels;
    const double scaled_frames = static_cast<double>(source_frames) *
                                 static_cast<double>(sample_rate_) /
                                 static_cast<double>(ir_sample_rate);
    if (source_frames == 0 || !std::isfinite(scaled_frames) ||
        scaled_frames < 1.0 ||
        scaled_frames > static_cast<double>(kMaximumImpulseFrames) + 0.5) {
        return false;
    }
    const std::size_t target_frames = std::max<std::size_t>(
        1U, static_cast<std::size_t>(std::llround(scaled_frames)));
    if (target_frames > kMaximumImpulseFrames) return false;
    for (float sample : interleaved) {
        if (!std::isfinite(sample)) return false;
    }

    const std::size_t partitions =
        (target_frames + kPartitionFrames - 1) / kPartitionFrames;
    const std::size_t head_frames = std::min(target_frames, kHeadFrames);
    const std::size_t middle_frames = target_frames > kHeadFrames
        ? std::min(target_frames - kHeadFrames,
                   kPartitionFrames - kHeadFrames)
        : 0;
    const std::size_t middle_partitions = middle_frames == 0
        ? 0
        : (middle_frames + kMiddlePartitionFrames - 1) /
              kMiddlePartitionFrames;
    const std::size_t tail_frames = target_frames > kPartitionFrames
        ? target_frames - kPartitionFrames
        : 0;
    const std::size_t tail_partitions = tail_frames == 0
        ? 0
        : (tail_frames + kPartitionFrames - 1) / kPartitionFrames;
    const std::uint16_t stored_ir_channels =
        (ir_channels == 1 || channels_ == 1) ? 1U : 2U;
    std::vector<float> head_impulse;
    std::vector<Complex> middle_impulse_spectra;
    std::vector<Complex> middle_input_spectra;
    std::vector<Complex> impulse_spectra;
    std::vector<Complex> input_spectra;
    try {
        head_impulse.resize(static_cast<std::size_t>(stored_ir_channels) *
                            head_frames);
        middle_impulse_spectra.resize(
            static_cast<std::size_t>(stored_ir_channels) * middle_partitions *
            kMiddleSpectrumBins);
        middle_input_spectra.resize(
            static_cast<std::size_t>(channels_) * middle_partitions *
            kMiddleSpectrumBins);
        impulse_spectra.resize(
            static_cast<std::size_t>(stored_ir_channels) * tail_partitions *
            kSpectrumBins);
        input_spectra.resize(static_cast<std::size_t>(channels_) *
                             tail_partitions * kSpectrumBins);
    } catch (const std::bad_alloc&) {
        return false;
    } catch (const std::length_error&) {
        return false;
    }

    for (std::uint16_t channel = 0; channel < stored_ir_channels; ++channel) {
        const std::size_t head_offset =
            static_cast<std::size_t>(channel) * head_frames;
        for (std::size_t frame = 0; frame < head_frames; ++frame) {
            const double source_position =
                static_cast<double>(frame) *
                static_cast<double>(ir_sample_rate) /
                static_cast<double>(sample_rate_);
            head_impulse[head_offset + head_frames - frame - 1] =
                impulse_sample(interleaved, source_position, source_frames,
                               ir_channels, channel);
        }

        const std::size_t middle_channel_offset =
            static_cast<std::size_t>(channel) * middle_partitions *
            kMiddleSpectrumBins;
        for (std::size_t partition = 0; partition < middle_partitions;
             ++partition) {
            middle_transform_buffer_.fill(Complex{});
            for (std::size_t frame = 0; frame < kMiddlePartitionFrames; ++frame) {
                const std::size_t target_frame = kHeadFrames +
                    partition * kMiddlePartitionFrames + frame;
                if (target_frame >= target_frames) break;
                const double source_position =
                    static_cast<double>(target_frame) *
                    static_cast<double>(ir_sample_rate) /
                    static_cast<double>(sample_rate_);
                middle_transform_buffer_[frame] = impulse_sample(
                    interleaved, source_position, source_frames, ir_channels,
                    channel);
            }
            transform_middle(middle_transform_buffer_, false);
            const std::size_t offset = middle_channel_offset +
                partition * kMiddleSpectrumBins;
            std::copy_n(middle_transform_buffer_.begin(), kMiddleSpectrumBins,
                        middle_impulse_spectra.begin() +
                            static_cast<std::ptrdiff_t>(offset));
        }

        const std::size_t tail_channel_offset =
            static_cast<std::size_t>(channel) * tail_partitions * kSpectrumBins;
        for (std::size_t partition = 0; partition < tail_partitions; ++partition) {
            transform_buffer_.fill(Complex{});
            for (std::size_t frame = 0; frame < kPartitionFrames; ++frame) {
                const std::size_t target_frame = kPartitionFrames +
                    partition * kPartitionFrames + frame;
                if (target_frame >= target_frames) break;
                const double source_position =
                    static_cast<double>(target_frame) *
                    static_cast<double>(ir_sample_rate) /
                    static_cast<double>(sample_rate_);
                transform_buffer_[frame] = impulse_sample(
                    interleaved, source_position, source_frames, ir_channels,
                    channel);
            }
            transform(transform_buffer_, false);
            const std::size_t offset = tail_channel_offset +
                partition * kSpectrumBins;
            std::copy_n(transform_buffer_.begin(), kSpectrumBins,
                        impulse_spectra.begin() +
                            static_cast<std::ptrdiff_t>(offset));
        }
    }

    head_impulse_.swap(head_impulse);
    middle_impulse_spectra_.swap(middle_impulse_spectra);
    middle_input_spectra_.swap(middle_input_spectra);
    impulse_spectra_.swap(impulse_spectra);
    input_spectra_.swap(input_spectra);
    impulse_frames_ = target_frames;
    partition_count_ = partitions;
    head_frames_ = head_frames;
    middle_partition_count_ = middle_partitions;
    tail_partition_count_ = tail_partitions;
    impulse_channels_ = stored_ir_channels;
    reset();
    return true;
}

void ConvolutionReverb::clear_impulse_response() noexcept {
    std::vector<float>().swap(head_impulse_);
    std::vector<Complex>().swap(middle_impulse_spectra_);
    std::vector<Complex>().swap(middle_input_spectra_);
    std::vector<Complex>().swap(impulse_spectra_);
    std::vector<Complex>().swap(input_spectra_);
    impulse_frames_ = 0;
    partition_count_ = 0;
    head_frames_ = 0;
    middle_partition_count_ = 0;
    tail_partition_count_ = 0;
    impulse_channels_ = 0;
    history_write_middle_partition_ = 0;
    history_write_partition_ = 0;
    reset();
}

void ConvolutionReverb::process(std::span<float> interleaved,
                                std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0 || partition_count_ == 0) return;
    bypassed_ = false;
    tail_frames_remaining_ = 0;
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        advance_controls();
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t middle_index =
                middle_frame_cursor_ * channels_ + channel;
            const std::size_t tail_index = frame_cursor_ * channels_ + channel;
            const float input = finite_internal_sample(
                interleaved[frame * channels_ + channel]);
            middle_input_block_[middle_index] = input;
            input_block_[tail_index] = input;
            const float wet_unfiltered = process_head(input, channel) +
                (middle_partition_count_ == 0
                    ? 0.0F
                    : middle_output_block_[middle_index]) +
                (tail_partition_count_ == 0 ? 0.0F : output_block_[tail_index]);
            const float wet = filter_wet_sample(wet_unfiltered, channel);
            const float output = input * (1.0F - mix_) +
                                 wet * mix_ * level_;
            interleaved[frame * channels_ + channel] =
                finite_internal_sample(output);
        }
        head_history_write_frame_ =
            (head_history_write_frame_ + 1) % kHeadFrames;
        ++middle_frame_cursor_;
        if (middle_frame_cursor_ == kMiddlePartitionFrames) {
            if (middle_partition_count_ > 0) process_middle_partition();
            middle_frame_cursor_ = 0;
        }
        ++frame_cursor_;
        if (tail_partition_count_ > 0 &&
            frame_cursor_ % kMiddlePartitionFrames == 0) {
            accumulate_tail_slice(frame_cursor_ / kMiddlePartitionFrames - 1);
        }
        if (frame_cursor_ == kPartitionFrames) {
            if (tail_partition_count_ > 0) process_partition();
            frame_cursor_ = 0;
        }
    }
}

void ConvolutionReverb::process_bypassed(std::span<float> interleaved,
                                         std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) return;
    if (!parameters_.tails) {
        if (!bypassed_ || tail_frames_remaining_ != 0) reset();
        bypassed_ = true;
        return;
    }
    if (!bypassed_) {
        bypassed_ = true;
        tail_frames_remaining_ = impulse_frames_ > 0 ? impulse_frames_ - 1 : 0;
    }
    if (partition_count_ == 0 || tail_frames_remaining_ == 0) return;

    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (tail_frames_remaining_ == 0) break;
        advance_controls();
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t middle_index =
                middle_frame_cursor_ * channels_ + channel;
            const std::size_t tail_index = frame_cursor_ * channels_ + channel;
            middle_input_block_[middle_index] = 0.0F;
            input_block_[tail_index] = 0.0F;
            const float wet_unfiltered = process_head(0.0F, channel) +
                (middle_partition_count_ == 0
                    ? 0.0F
                    : middle_output_block_[middle_index]) +
                (tail_partition_count_ == 0 ? 0.0F : output_block_[tail_index]);
            const float wet = filter_wet_sample(wet_unfiltered, channel);
            interleaved[frame * channels_ + channel] = finite_internal_sample(
                interleaved[frame * channels_ + channel] + wet * mix_ * level_);
        }
        head_history_write_frame_ =
            (head_history_write_frame_ + 1) % kHeadFrames;
        ++middle_frame_cursor_;
        if (middle_frame_cursor_ == kMiddlePartitionFrames) {
            if (middle_partition_count_ > 0) process_middle_partition();
            middle_frame_cursor_ = 0;
        }
        ++frame_cursor_;
        if (tail_partition_count_ > 0 &&
            frame_cursor_ % kMiddlePartitionFrames == 0) {
            accumulate_tail_slice(frame_cursor_ / kMiddlePartitionFrames - 1);
        }
        if (frame_cursor_ == kPartitionFrames) {
            if (tail_partition_count_ > 0) process_partition();
            frame_cursor_ = 0;
        }
        --tail_frames_remaining_;
    }
}

void ConvolutionReverb::reset() noexcept {
    std::fill(middle_input_spectra_.begin(), middle_input_spectra_.end(),
              Complex{});
    std::fill(input_spectra_.begin(), input_spectra_.end(), Complex{});
    tail_sum_spectra_.fill(Complex{});
    head_history_.fill(0.0F);
    middle_input_block_.fill(0.0F);
    middle_output_block_.fill(0.0F);
    middle_overlap_.fill(0.0F);
    input_block_.fill(0.0F);
    output_block_.fill(0.0F);
    overlap_.fill(0.0F);
    high_pass_previous_input_.fill(0.0F);
    high_pass_previous_output_.fill(0.0F);
    low_pass_previous_output_.fill(0.0F);
    history_write_middle_partition_ = 0;
    history_write_partition_ = 0;
    head_history_write_frame_ = 0;
    middle_frame_cursor_ = 0;
    frame_cursor_ = 0;
    mix_ = parameters_.mix;
    level_ = target_level_;
    high_pass_hz_ = parameters_.high_pass_hz;
    low_pass_hz_ = parameters_.low_pass_hz;
    mix_step_ = 0.0F;
    level_step_ = 0.0F;
    high_pass_step_ = 0.0F;
    low_pass_step_ = 0.0F;
    ramp_remaining_ = 0;
    tail_frames_remaining_ = 0;
    bypassed_ = false;
}

float ConvolutionReverb::bounded(float value, float fallback,
                                 float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

float ConvolutionReverb::impulse_sample(
    std::span<const float> interleaved, double source_position,
    std::size_t source_frames, std::uint16_t ir_channels,
    std::uint16_t output_channel) const noexcept {
    const double bounded_position = std::clamp(
        source_position, 0.0, static_cast<double>(source_frames - 1));
    const std::size_t first = static_cast<std::size_t>(bounded_position);
    const std::size_t second = std::min(first + 1, source_frames - 1);
    const float fraction = static_cast<float>(bounded_position -
                                              static_cast<double>(first));

    auto channel_sample = [&](std::size_t frame, std::uint16_t channel) noexcept {
        return interleaved[frame * ir_channels + channel];
    };
    float first_sample = 0.0F;
    float second_sample = 0.0F;
    if (channels_ == 1 && ir_channels == 2) {
        first_sample = 0.5F * (channel_sample(first, 0) +
                                channel_sample(first, 1));
        second_sample = 0.5F * (channel_sample(second, 0) +
                                 channel_sample(second, 1));
    } else {
        const std::uint16_t source_channel = ir_channels == 1 ? 0 : output_channel;
        first_sample = channel_sample(first, source_channel);
        second_sample = channel_sample(second, source_channel);
    }
    return finite_internal_sample(first_sample +
                                  (second_sample - first_sample) * fraction);
}

void ConvolutionReverb::transform(
    std::array<Complex, kFftFrames>& values, bool inverse) const noexcept {
    for (std::size_t index = 0; index < kFftFrames; ++index) {
        const std::size_t reversed = bit_reversed_[index];
        if (reversed > index) std::swap(values[index], values[reversed]);
    }

    for (std::size_t length = 2; length <= kFftFrames; length <<= 1U) {
        const std::size_t half = length / 2;
        const std::size_t twiddle_stride = kFftFrames / length;
        for (std::size_t base = 0; base < kFftFrames; base += length) {
            for (std::size_t offset = 0; offset < half; ++offset) {
                const Complex twiddle = inverse
                    ? std::conj(twiddles_[offset * twiddle_stride])
                    : twiddles_[offset * twiddle_stride];
                const Complex even = values[base + offset];
                const Complex odd = values[base + offset + half] * twiddle;
                values[base + offset] = even + odd;
                values[base + offset + half] = even - odd;
            }
        }
    }

    if (inverse) {
        constexpr float scale = 1.0F / static_cast<float>(kFftFrames);
        for (Complex& value : values) value *= scale;
    }
}

void ConvolutionReverb::transform_middle(
    std::array<Complex, kMiddleFftFrames>& values, bool inverse) const noexcept {
    for (std::size_t index = 0; index < kMiddleFftFrames; ++index) {
        const std::size_t reversed = middle_bit_reversed_[index];
        if (reversed > index) std::swap(values[index], values[reversed]);
    }

    for (std::size_t length = 2; length <= kMiddleFftFrames; length <<= 1U) {
        const std::size_t half = length / 2;
        const std::size_t twiddle_stride = kMiddleFftFrames / length;
        for (std::size_t base = 0; base < kMiddleFftFrames; base += length) {
            for (std::size_t offset = 0; offset < half; ++offset) {
                const Complex twiddle = inverse
                    ? std::conj(middle_twiddles_[offset * twiddle_stride])
                    : middle_twiddles_[offset * twiddle_stride];
                const Complex even = values[base + offset];
                const Complex odd = values[base + offset + half] * twiddle;
                values[base + offset] = even + odd;
                values[base + offset + half] = even - odd;
            }
        }
    }

    if (inverse) {
        constexpr float scale = 1.0F / static_cast<float>(kMiddleFftFrames);
        for (Complex& value : values) value *= scale;
    }
}

float ConvolutionReverb::process_head(float input,
                                     std::uint16_t channel) noexcept {
    const std::size_t channel_history_offset =
        static_cast<std::size_t>(channel) * 2 * kHeadFrames;
    const std::size_t write_frame = head_history_write_frame_;
    head_history_[channel_history_offset + write_frame] = input;
    head_history_[channel_history_offset + write_frame + kHeadFrames] = input;

    const std::size_t impulse_channel = impulse_channels_ == 1 ? 0 : channel;
    const float* samples = head_history_.data() + channel_history_offset +
        write_frame + kHeadFrames - head_frames_ + 1;
    const float* impulse = head_impulse_.data() + impulse_channel * head_frames_;
    float output = 0.0F;
    for (std::size_t frame = 0; frame < head_frames_; ++frame) {
        output += samples[frame] * impulse[frame];
    }
    return finite_internal_sample(output);
}

void ConvolutionReverb::process_middle_partition() noexcept {
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        middle_transform_buffer_.fill(Complex{});
        for (std::size_t frame = 0; frame < kMiddlePartitionFrames; ++frame) {
            middle_transform_buffer_[frame] =
                middle_input_block_[frame * channels_ + channel];
        }
        transform_middle(middle_transform_buffer_, false);

        const std::size_t channel_offset =
            static_cast<std::size_t>(channel) * middle_partition_count_ *
            kMiddleSpectrumBins;
        const std::size_t history_offset = channel_offset +
            history_write_middle_partition_ * kMiddleSpectrumBins;
        std::copy_n(middle_transform_buffer_.begin(), kMiddleSpectrumBins,
                    middle_input_spectra_.begin() +
                        static_cast<std::ptrdiff_t>(history_offset));

        middle_sum_buffer_.fill(Complex{});
        const std::size_t impulse_channel_offset =
            static_cast<std::size_t>(impulse_channels_ == 1 ? 0 : channel) *
            middle_partition_count_ * kMiddleSpectrumBins;
        for (std::size_t partition = 0;
             partition < middle_partition_count_; ++partition) {
            const std::size_t history_partition =
                (history_write_middle_partition_ + middle_partition_count_ -
                 partition) % middle_partition_count_;
            const std::size_t input_offset = channel_offset +
                history_partition * kMiddleSpectrumBins;
            const std::size_t impulse_offset = impulse_channel_offset +
                partition * kMiddleSpectrumBins;
            for (std::size_t bin = 0; bin < kMiddleSpectrumBins; ++bin) {
                middle_sum_buffer_[bin] +=
                    middle_impulse_spectra_[impulse_offset + bin] *
                    middle_input_spectra_[input_offset + bin];
            }
        }
        middle_sum_buffer_[0] =
            Complex(middle_sum_buffer_[0].real(), 0.0F);
        middle_sum_buffer_[kMiddleFftFrames / 2] =
            Complex(middle_sum_buffer_[kMiddleFftFrames / 2].real(), 0.0F);
        for (std::size_t bin = 1; bin < kMiddleFftFrames / 2; ++bin) {
            middle_sum_buffer_[kMiddleFftFrames - bin] =
                std::conj(middle_sum_buffer_[bin]);
        }
        transform_middle(middle_sum_buffer_, true);

        for (std::size_t frame = 0; frame < kMiddlePartitionFrames; ++frame) {
            const std::size_t overlap_index =
                static_cast<std::size_t>(channel) * kMiddlePartitionFrames + frame;
            const std::size_t output_index = frame * channels_ + channel;
            middle_output_block_[output_index] = finite_internal_sample(
                middle_sum_buffer_[frame].real() + middle_overlap_[overlap_index]);
            middle_overlap_[overlap_index] = finite_internal_sample(
                middle_sum_buffer_[frame + kMiddlePartitionFrames].real());
        }
    }
    history_write_middle_partition_ =
        (history_write_middle_partition_ + 1) % middle_partition_count_;
}

void ConvolutionReverb::accumulate_tail_slice(std::size_t slice) noexcept {
    if (tail_partition_count_ < 2 || slice >= kTailSliceCount) return;
    const std::size_t delayed_partitions = tail_partition_count_ - 1;
    const std::size_t partitions_per_slice =
        (delayed_partitions + kTailSliceCount - 1) / kTailSliceCount;
    const std::size_t first_partition = 1 + slice * partitions_per_slice;
    const std::size_t end_partition =
        std::min(tail_partition_count_, first_partition + partitions_per_slice);
    if (first_partition >= end_partition) return;

    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        const std::size_t channel_offset =
            static_cast<std::size_t>(channel) * tail_partition_count_ *
            kSpectrumBins;
        const std::size_t impulse_channel_offset =
            static_cast<std::size_t>(impulse_channels_ == 1 ? 0 : channel) *
            tail_partition_count_ * kSpectrumBins;
        Complex* sum = tail_sum_spectra_.data() +
            static_cast<std::size_t>(channel) * kFftFrames;
        for (std::size_t partition = first_partition;
             partition < end_partition; ++partition) {
            const std::size_t history_partition =
                (history_write_partition_ + tail_partition_count_ - partition) %
                tail_partition_count_;
            const std::size_t input_offset = channel_offset +
                history_partition * kSpectrumBins;
            const std::size_t impulse_offset = impulse_channel_offset +
                partition * kSpectrumBins;
            for (std::size_t bin = 0; bin < kSpectrumBins; ++bin) {
                sum[bin] += impulse_spectra_[impulse_offset + bin] *
                            input_spectra_[input_offset + bin];
            }
        }
    }
}

void ConvolutionReverb::process_partition() noexcept {
    for (std::uint16_t channel = 0; channel < channels_; ++channel) {
        transform_buffer_.fill(Complex{});
        for (std::size_t frame = 0; frame < kPartitionFrames; ++frame) {
            transform_buffer_[frame] = input_block_[frame * channels_ + channel];
        }
        transform(transform_buffer_, false);

        const std::size_t channel_offset =
            static_cast<std::size_t>(channel) * tail_partition_count_ *
            kSpectrumBins;
        const std::size_t history_offset = channel_offset +
            history_write_partition_ * kSpectrumBins;
        std::copy_n(transform_buffer_.begin(), kSpectrumBins,
                    input_spectra_.begin() +
                        static_cast<std::ptrdiff_t>(history_offset));

        const std::size_t impulse_channel_offset =
            static_cast<std::size_t>(impulse_channels_ == 1 ? 0 : channel) *
            tail_partition_count_ * kSpectrumBins;
        const Complex* accumulated_sum = tail_sum_spectra_.data() +
            static_cast<std::size_t>(channel) * kFftFrames;
        const std::size_t current_impulse_offset = impulse_channel_offset;
        for (std::size_t bin = 0; bin < kSpectrumBins; ++bin) {
            sum_buffer_[bin] = accumulated_sum[bin] +
                impulse_spectra_[current_impulse_offset + bin] *
                input_spectra_[history_offset + bin];
        }
        sum_buffer_[0] = Complex(sum_buffer_[0].real(), 0.0F);
        sum_buffer_[kFftFrames / 2] =
            Complex(sum_buffer_[kFftFrames / 2].real(), 0.0F);
        for (std::size_t bin = 1; bin < kFftFrames / 2; ++bin) {
            sum_buffer_[kFftFrames - bin] = std::conj(sum_buffer_[bin]);
        }
        transform(sum_buffer_, true);

        for (std::size_t frame = 0; frame < kPartitionFrames; ++frame) {
            const std::size_t overlap_index =
                static_cast<std::size_t>(channel) * kPartitionFrames + frame;
            const std::size_t output_index = frame * channels_ + channel;
            output_block_[output_index] = finite_internal_sample(
                sum_buffer_[frame].real() + overlap_[overlap_index]);
            overlap_[overlap_index] = finite_internal_sample(
                sum_buffer_[frame + kPartitionFrames].real());
        }
        const std::size_t tail_sum_offset =
            static_cast<std::size_t>(channel) * kFftFrames;
        std::fill_n(tail_sum_spectra_.data() + tail_sum_offset,
                    kFftFrames, Complex{});
    }
    history_write_partition_ =
        (history_write_partition_ + 1) % tail_partition_count_;
}

void ConvolutionReverb::advance_controls() noexcept {
    if (ramp_remaining_ == 0) return;
    --ramp_remaining_;
    if (ramp_remaining_ == 0) {
        mix_ = parameters_.mix;
        level_ = target_level_;
        high_pass_hz_ = parameters_.high_pass_hz;
        low_pass_hz_ = parameters_.low_pass_hz;
        mix_step_ = 0.0F;
        level_step_ = 0.0F;
        high_pass_step_ = 0.0F;
        low_pass_step_ = 0.0F;
        return;
    }
    mix_ += mix_step_;
    level_ += level_step_;
    high_pass_hz_ += high_pass_step_;
    low_pass_hz_ += low_pass_step_;
}

float ConvolutionReverb::filter_wet_sample(float sample,
                                          std::uint16_t channel) noexcept {
    constexpr float kTwoPi = 6.28318530717958647692F;
    float filtered = finite_internal_sample(sample);
    if (high_pass_hz_ > 0.0F) {
        const float cutoff = std::min(high_pass_hz_, sample_rate_ * 0.45F);
        const float coefficient = std::exp(-kTwoPi * cutoff / sample_rate_);
        const float output = coefficient *
            (high_pass_previous_output_[channel] + filtered -
             high_pass_previous_input_[channel]);
        high_pass_previous_input_[channel] = filtered;
        high_pass_previous_output_[channel] = finite_internal_sample(output);
        filtered = high_pass_previous_output_[channel];
    } else {
        high_pass_previous_input_[channel] = 0.0F;
        high_pass_previous_output_[channel] = 0.0F;
    }
    if (low_pass_hz_ > 0.0F) {
        const float cutoff = std::min(low_pass_hz_, sample_rate_ * 0.45F);
        const float coefficient = std::exp(-kTwoPi * cutoff / sample_rate_);
        const float output = (1.0F - coefficient) * filtered +
                             coefficient * low_pass_previous_output_[channel];
        low_pass_previous_output_[channel] = finite_internal_sample(output);
        filtered = low_pass_previous_output_[channel];
    } else {
        low_pass_previous_output_[channel] = 0.0F;
    }
    return filtered;
}

} // namespace tabletfx
