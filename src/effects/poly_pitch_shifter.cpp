#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <StftPitchShift/RFFT.h>
#include <StftPitchShift/STFT.h>
#include <StftPitchShift/StftPitchShiftCore.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <vector>

namespace tabletfx {
namespace {

constexpr std::size_t kDftSize = 1024;
constexpr std::size_t kAnalysisSamples = 2 * kDftSize;
constexpr std::size_t kProcessFrames = 128;
constexpr std::size_t kOverlap = 2;
constexpr std::size_t kAnalysisHop = kProcessFrames / kOverlap;
constexpr std::size_t kProcessorBufferSamples = kAnalysisSamples + kProcessFrames;
constexpr std::size_t kOutputQueueFrames = 2 * kProcessFrames;
constexpr float kMinimumLevelDb = -24.0F;
constexpr float kMaximumLevelDb = 12.0F;
constexpr float kMinimumFormantShiftSemitones = -12.0F;
constexpr float kMaximumFormantShiftSemitones = 12.0F;
constexpr double kFormantCorrectionQuefrencySeconds = 0.001;

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate < 8000.0F ||
        sample_rate > 384000.0F) {
        throw std::invalid_argument("PolyPitchShifter sample rate must be 8–384 kHz");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels == 0 || channels > 2) {
        throw std::invalid_argument("PolyPitchShifter supports one or two channels");
    }
    return channels;
}

float checked_max_shift(float semitones) {
    if (!std::isfinite(semitones) ||
        (semitones != 12.0F && semitones != 24.0F &&
         semitones != 60.0F)) {
        throw std::invalid_argument(
            "PolyPitchShifter maximum range must be 12, 24, or 60 semitones");
    }
    return semitones;
}

} // namespace

struct PolyPitchShifter::Impl {
    struct ChannelProcessor {
        using Core = stftpitchshift::StftPitchShiftCore<double>;
        using Transform = stftpitchshift::STFT<double>;

        ChannelProcessor(std::shared_ptr<stftpitchshift::FFT> fft,
                         double sample_rate)
            : input(kProcessorBufferSamples, 0.0),
              output(kProcessorBufferSamples, 0.0),
              transform(fft, std::make_tuple(kAnalysisSamples, kProcessFrames),
                        kAnalysisHop),
              core(std::move(fft), std::make_tuple(kAnalysisSamples, kProcessFrames),
                   kAnalysisHop, sample_rate) {
            core.factors(factor);
            prewarm();
        }

        void set_factor(double value) {
            factor[0] = value;
            core.factors(factor);
        }

        void set_formant_controls(bool correction_enabled,
                                  double envelope_factor) noexcept {
            core.quefrency(correction_enabled
                               ? kFormantCorrectionQuefrencySeconds
                               : 0.0);
            core.distortion(envelope_factor);
        }

        void reset() noexcept {
            std::fill(input.begin(), input.end(), 0.0);
            std::fill(output.begin(), output.end(), 0.0);
            core.reset();
        }

        void process(std::span<const float, kProcessFrames> source,
                     std::span<float, kProcessFrames> destination) {
            std::copy(input.begin() + static_cast<std::ptrdiff_t>(kProcessFrames),
                      input.end(), input.begin());
            std::transform(source.begin(), source.end(),
                           input.begin() + static_cast<std::ptrdiff_t>(kAnalysisSamples),
                           [](float value) { return static_cast<double>(value); });

            transform(input, output, [this](std::span<std::complex<double>> spectrum) {
                core.shiftpitch(spectrum);
            });

            const auto output_begin = output.begin() +
                static_cast<std::ptrdiff_t>(kAnalysisSamples - kProcessFrames);
            std::transform(output_begin, output_begin +
                               static_cast<std::ptrdiff_t>(kProcessFrames),
                           destination.begin(),
                           [](double value) {
                               return std::isfinite(value) ? static_cast<float>(value) : 0.0F;
                           });

            std::copy(output.begin() + static_cast<std::ptrdiff_t>(kProcessFrames),
                      output.end(), output.begin());
            std::fill(output.begin() + static_cast<std::ptrdiff_t>(kAnalysisSamples),
                      output.end(), 0.0);
        }

        std::size_t storage_bytes() const noexcept {
            constexpr std::size_t bins = kAnalysisSamples / 2 + 1;
            const std::size_t channel_buffers =
                2 * input.capacity() * sizeof(double) +
                2 * kAnalysisSamples * sizeof(double) +
                kAnalysisSamples * sizeof(double) +
                bins * sizeof(std::complex<double>) +
                3 * bins * sizeof(double) +
                bins * sizeof(double) +
                bins * sizeof(std::complex<double>) +
                kAnalysisSamples * sizeof(double) +
                bins * sizeof(std::complex<double>) +
                sizeof(factor[0]);
            return sizeof(*this) + channel_buffers;
        }

    private:
        void prewarm() {
            std::array<double, kProcessorBufferSamples> warm_input{};
            std::array<double, kProcessorBufferSamples> warm_output{};
            transform(warm_input, warm_output,
                      [this](std::span<std::complex<double>> spectrum) {
                          core.shiftpitch(spectrum);
                      });
            core.factors(factor);
        }

        std::vector<double> input;
        std::vector<double> output;
        Transform transform;
        Core core;
        std::vector<double> factor{1.0};
    };

    explicit Impl(float sample_rate, std::uint16_t channel_count)
        : channels(channel_count), fft(std::make_shared<stftpitchshift::RFFT>()) {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            processors[channel] = std::make_unique<ChannelProcessor>(fft, sample_rate);
        }
        output_count = kProcessFrames;
    }

    void set_factor(double factor) {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            processors[channel]->set_factor(factor);
        }
    }

    void set_formant_controls(bool correction_enabled,
                              double envelope_factor) noexcept {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            processors[channel]->set_formant_controls(correction_enabled,
                                                     envelope_factor);
        }
    }

    void reset() noexcept {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            processors[channel]->reset();
        }
        input_block.fill(0.0F);
        output_block.fill(0.0F);
        channel_input.fill(0.0F);
        channel_output.fill(0.0F);
        output_queue.fill(0.0F);
        dry_delay.fill(0.0F);
        input_count = 0;
        output_head = 0;
        output_count = kProcessFrames;
        dry_delay_head = 0;
    }

    void process_block() {
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            for (std::size_t frame = 0; frame < kProcessFrames; ++frame) {
                channel_input[frame] = input_block[frame * channels + channel];
            }
            processors[channel]->process(channel_input, channel_output);
            for (std::size_t frame = 0; frame < kProcessFrames; ++frame) {
                output_block[frame * channels + channel] = channel_output[frame];
            }
        }

        for (std::size_t frame = 0; frame < kProcessFrames; ++frame) {
            const std::size_t tail = (output_head + output_count) % kOutputQueueFrames;
            for (std::uint16_t channel = 0; channel < channels; ++channel) {
                output_queue[tail * channels + channel] =
                    output_block[frame * channels + channel];
            }
            ++output_count;
        }
    }

    std::size_t storage_bytes() const noexcept {
        std::size_t total = sizeof(*this);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            total += processors[channel]->storage_bytes();
        }
        constexpr std::size_t fft_size = kAnalysisSamples / 2;
        total += fft_size * (sizeof(std::complex<double>) + sizeof(std::size_t) +
                             6 * sizeof(std::complex<double>));
        return total;
    }

    std::uint16_t channels;
    std::shared_ptr<stftpitchshift::FFT> fft;
    std::array<std::unique_ptr<ChannelProcessor>, 2> processors{};
    std::array<float, kProcessFrames * 2> input_block{};
    std::array<float, kProcessFrames * 2> output_block{};
    std::array<float, kProcessFrames> channel_input{};
    std::array<float, kProcessFrames> channel_output{};
    std::array<float, kOutputQueueFrames * 2> output_queue{};
    std::array<float, kOutputQueueFrames * 2> dry_delay{};
    std::size_t input_count = 0;
    std::size_t output_head = 0;
    std::size_t output_count = 0;
    std::size_t dry_delay_head = 0;
};

PolyPitchShifter::PolyPitchShifter(float sample_rate, std::uint16_t channels,
                                   float max_shift_semitones)
    : impl_(std::make_unique<Impl>(checked_sample_rate(sample_rate),
                                  checked_channels(channels))),
      sample_rate_(sample_rate), channels_(channels),
      max_shift_semitones_(checked_max_shift(max_shift_semitones)) {}

PolyPitchShifter::~PolyPitchShifter() = default;

std::size_t PolyPitchShifter::memory_bytes() const noexcept {
    return sizeof(*this) + impl_->storage_bytes();
}

float PolyPitchShifter::algorithmic_latency_ms() const noexcept {
    return 1000.0F * static_cast<float>(2 * kProcessFrames) / sample_rate_;
}

std::uint32_t PolyPitchShifter::analysis_block_samples() const noexcept {
    return static_cast<std::uint32_t>(kAnalysisSamples);
}

std::uint32_t PolyPitchShifter::analysis_interval_samples() const noexcept {
    return static_cast<std::uint32_t>(kAnalysisHop);
}

void PolyPitchShifter::set_expression_position(float target_semitones,
                                               float position) noexcept {
    if (std::isnan(target_semitones) || std::isnan(position)) return;

    const float target = std::clamp(target_semitones, -max_shift_semitones_,
                                    max_shift_semitones_);
    const float clamped_position = std::clamp(position, 0.0F, 1.0F);
    set_pitch_semitones(target * clamped_position);
}

void PolyPitchShifter::set_pitch_semitones(float semitones) noexcept {
    if (!std::isfinite(semitones)) return;
    const float clamped = std::clamp(semitones, -max_shift_semitones_,
                                     max_shift_semitones_);
    if (clamped == pitch_semitones_) return;
    pitch_semitones_ = clamped;
    impl_->set_factor(std::exp2(static_cast<double>(pitch_semitones_) / 12.0));
}

void PolyPitchShifter::set_mix(float mix) noexcept {
    if (!std::isfinite(mix)) return;
    mix_ = std::clamp(mix, 0.0F, 1.0F);
    update_effective_mix();
}

void PolyPitchShifter::set_mix_smoothed(
    float mix, std::uint32_t ramp_frames) noexcept {
    if (!std::isfinite(mix)) return;
    mix_ = std::clamp(mix, 0.0F, 1.0F);
    const float offset = global_mix_enabled_
        ? global_mix_offset_percentage_points_ * 0.01F
        : 0.0F;
    const float target = std::clamp(mix_ + offset, 0.0F, 1.0F);
    if (target == effective_mix_target_) return;
    effective_mix_target_ = target;
    if (ramp_frames == 0U || target == effective_mix_) {
        effective_mix_ = target;
        mix_ramp_step_ = 0.0F;
        mix_ramp_remaining_ = 0U;
        return;
    }
    mix_ramp_step_ = (target - effective_mix_) /
                      static_cast<float>(ramp_frames);
    mix_ramp_remaining_ = ramp_frames;
}

void PolyPitchShifter::set_level_db(float level_db) noexcept {
    if (!std::isfinite(level_db)) return;
    level_db_ = std::clamp(level_db, kMinimumLevelDb, kMaximumLevelDb);
    // Preserve the old processing path bit-for-bit at the neutral default.
    level_gain_ = level_db_ == 0.0F
        ? 1.0F
        : std::pow(10.0F, level_db_ / 20.0F);
}

void PolyPitchShifter::set_formant_controls(
    bool correction_enabled, float formant_shift_semitones) noexcept {
    const float sanitized_shift = std::clamp(
        std::isfinite(formant_shift_semitones)
            ? formant_shift_semitones
            : formant_shift_semitones_,
        kMinimumFormantShiftSemitones, kMaximumFormantShiftSemitones);
    if (formant_correction_enabled_ == correction_enabled &&
        formant_shift_semitones_ == sanitized_shift) {
        return;
    }
    formant_correction_enabled_ = correction_enabled;
    formant_shift_semitones_ = sanitized_shift;
    const double envelope_factor = std::exp2(
        static_cast<double>(formant_shift_semitones_) / 12.0);
    impl_->set_formant_controls(formant_correction_enabled_, envelope_factor);
}

void PolyPitchShifter::set_global_mix_enabled(bool enabled) noexcept {
    global_mix_enabled_ = enabled;
    update_effective_mix();
}

void PolyPitchShifter::set_global_mix_offset_percentage_points(
    float percentage_points) noexcept {
    if (!std::isfinite(percentage_points)) return;
    global_mix_offset_percentage_points_ =
        std::clamp(percentage_points, -50.0F, 50.0F);
    update_effective_mix();
}

void PolyPitchShifter::update_effective_mix() noexcept {
    const float offset = global_mix_enabled_
        ? global_mix_offset_percentage_points_ * 0.01F
        : 0.0F;
    effective_mix_target_ = std::clamp(mix_ + offset, 0.0F, 1.0F);
    effective_mix_ = effective_mix_target_;
    mix_ramp_step_ = 0.0F;
    mix_ramp_remaining_ = 0U;
}

void PolyPitchShifter::process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0) {
        return;
    }

    const std::size_t total_frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < total_frames; ++frame) {
        if (mix_ramp_remaining_ > 0U) {
            effective_mix_ += mix_ramp_step_;
            if (--mix_ramp_remaining_ == 0U) {
                effective_mix_ = effective_mix_target_;
                mix_ramp_step_ = 0.0F;
            }
        }
        const float frame_mix = effective_mix_;
        const std::size_t dry_offset = impl_->dry_delay_head * channels_;
        const std::size_t output_offset = impl_->output_head * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t sample_index = frame * channels_ + channel;
            const float input = interleaved[sample_index];
            const float dry = impl_->dry_delay[dry_offset + channel];
            impl_->dry_delay[dry_offset + channel] = input;
            impl_->input_block[impl_->input_count * channels_ + channel] =
                input;

            const float wet = impl_->output_queue[output_offset + channel];
            if (frame_mix >= 1.0F) {
                interleaved[sample_index] = wet;
            } else if (frame_mix <= 0.0F) {
                interleaved[sample_index] = dry;
            } else {
                interleaved[sample_index] = frame_mix * wet +
                    (1.0F - frame_mix) * dry;
            }
            if (level_db_ != 0.0F) {
                interleaved[sample_index] *= level_gain_;
            }
        }
        ++impl_->input_count;
        if (impl_->input_count == kProcessFrames) {
            impl_->process_block();
            impl_->input_count = 0;
        }

        impl_->output_head = (impl_->output_head + 1) % kOutputQueueFrames;
        --impl_->output_count;
        impl_->dry_delay_head = (impl_->dry_delay_head + 1) % kOutputQueueFrames;
    }
}

void PolyPitchShifter::reset() noexcept {
    impl_->reset();
}

} // namespace tabletfx
