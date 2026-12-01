#include "tabletfx/effects/crisscross_delay.hpp"

#include <algorithm>
#include <cmath>
#include <utility>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kTwoPi = 2.0F * kPi;
constexpr float kSqrtTwo = 1.41421356237309504880F;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMinimumDelayMs = 1.0F;
constexpr float kMinimumModRateHz = 0.05F;
constexpr float kMaximumModRateHz = 20.0F;
constexpr float kMinimumBitDepth = 4.0F;
constexpr float kMaximumBitDepth = 24.0F;

} // namespace

CrisscrossDelay::CrisscrossDelay(float sample_rate,
                                 CrisscrossDelayParameters parameters) {
    configure(sample_rate, parameters);
}

std::size_t CrisscrossDelay::memory_bytes() const noexcept {
    return sizeof(*this) + storage_sample_count_ * sizeof(float);
}

void CrisscrossDelay::configure(
    float sample_rate, CrisscrossDelayParameters parameters) {
    const float configured_sample_rate = std::isfinite(sample_rate) &&
                                                 sample_rate >= kMinimumSampleRate &&
                                                 sample_rate <= maximum_sample_rate
                                             ? sample_rate
                                             : 48000.0F;

    const auto maximum_frames = static_cast<std::size_t>(std::ceil(
        static_cast<double>(configured_sample_rate) *
        static_cast<double>(maximum_delay_ms) / 1000.0));
    const std::size_t configured_capacity_frames = maximum_frames + 2U;
    const std::size_t configured_storage_samples =
        kLineCount * kRingChannels * configured_capacity_frames;
    auto storage = std::make_unique<float[]>(configured_storage_samples);
    std::fill_n(storage.get(), configured_storage_samples, 0.0F);
    storage_ = std::move(storage);
    sample_rate_ = configured_sample_rate;
    capacity_frames_ = configured_capacity_frames;
    storage_sample_count_ = configured_storage_samples;
    write_frame_ = 0U;
    frames_since_reset_ = 0U;
    set_parameters(parameters);
    reset();
}

void CrisscrossDelay::set_parameters(
    CrisscrossDelayParameters parameters) noexcept {
    parameters.time_a_ms = bounded(parameters.time_a_ms, 320.0F,
                                   kMinimumDelayMs, maximum_delay_ms);
    parameters.time_b_ms = bounded(parameters.time_b_ms, 480.0F,
                                   kMinimumDelayMs, maximum_delay_ms);
    parameters.feedback_a = bounded(parameters.feedback_a, 0.35F, 0.0F, 0.98F);
    parameters.feedback_b = bounded(parameters.feedback_b, 0.35F, 0.0F, 0.98F);
    parameters.pan_a = bounded(parameters.pan_a, -0.75F, -1.0F, 1.0F);
    parameters.pan_b = bounded(parameters.pan_b, 0.75F, -1.0F, 1.0F);
    parameters.crossfeed = bounded(parameters.crossfeed, 0.20F, 0.0F, 0.98F);
    parameters.headroom_db = bounded(parameters.headroom_db, 0.0F,
                                     -18.0F, 12.0F);
    parameters.mod_rate_hz = bounded(parameters.mod_rate_hz, 0.25F,
                                      kMinimumModRateHz, kMaximumModRateHz);
    parameters.mod_depth_ms = bounded(parameters.mod_depth_ms, 0.0F,
                                      0.0F, 5.0F);
    parameters.shape = sanitize_shape(parameters.shape);
    parameters.phase_degrees = bounded(parameters.phase_degrees, 180.0F,
                                       0.0F, 180.0F);
    parameters.bit_depth = static_cast<std::uint8_t>(std::clamp(
        static_cast<float>(parameters.bit_depth), kMinimumBitDepth,
        kMaximumBitDepth));
    parameters.sample_rate_hz = bounded(
        parameters.sample_rate_hz, sample_rate_, 1000.0F, sample_rate_);
    const float maximum_cut_hz = std::max(100.0F, sample_rate_ * 0.45F);
    parameters.low_cut_hz = bounded(parameters.low_cut_hz, 20.0F,
                                    20.0F, maximum_cut_hz);
    parameters.high_cut_hz = bounded(parameters.high_cut_hz, 20000.0F,
                                     100.0F, maximum_cut_hz);
    parameters.level_db = bounded(parameters.level_db, 0.0F, -24.0F, 12.0F);
    parameters.mix_percent = bounded(parameters.mix_percent, 25.0F,
                                     0.0F, 100.0F);
    parameters_ = parameters;

    delay_frames_[0] = std::clamp(
        parameters_.time_a_ms * sample_rate_ / 1000.0F, 1.0F,
        static_cast<float>(capacity_frames_ - 2U));
    delay_frames_[1] = std::clamp(
        parameters_.time_b_ms * sample_rate_ / 1000.0F, 1.0F,
        static_cast<float>(capacity_frames_ - 2U));

    // Keep each feedback row below unity. Preserve both self-feedback controls
    // and limit the shared, symmetric crossfeed to the smaller row margin.
    const float shared_crossfeed = std::min(
        parameters_.crossfeed,
        std::max(0.0F, kFeedbackRowLimit -
                           std::max(parameters_.feedback_a,
                                    parameters_.feedback_b)));
    for (std::size_t line = 0U; line < kLineCount; ++line) {
        const float feedback = line == 0U
                                   ? parameters_.feedback_a
                                   : parameters_.feedback_b;
        feedback_gain_[line] = feedback;
        crossfeed_gain_[line] = shared_crossfeed;

        const float pan = line == 0U ? parameters_.pan_a : parameters_.pan_b;
        const float angle = (pan + 1.0F) * (kPi * 0.25F);
        pan_left_gain_[line] = std::cos(angle) * kSqrtTwo;
        pan_right_gain_[line] = std::sin(angle) * kSqrtTwo;
        pan_width_[line] = 1.0F - std::abs(pan);

        const float low_frequency = std::min(parameters_.low_cut_hz,
                                             maximum_cut_hz);
        const float high_frequency = std::min(parameters_.high_cut_hz,
                                              maximum_cut_hz);
        low_cut_alpha_[line] = std::exp(
            -kTwoPi * low_frequency / sample_rate_);
        high_cut_alpha_[line] = 1.0F - std::exp(
            -kTwoPi * high_frequency / sample_rate_);
    }

    output_gain_ = std::pow(10.0F, parameters_.level_db / 20.0F);
    modulation_depth_frames_ =
        parameters_.mod_depth_ms * sample_rate_ / 1000.0F;
    modulation_phase_increment_ = parameters_.mod_rate_hz / sample_rate_;
    modulation_sine_increment_ = std::sin(
        kTwoPi * modulation_phase_increment_);
    modulation_cosine_increment_ = std::cos(
        kTwoPi * modulation_phase_increment_);
    const float phase_offset = parameters_.phase_degrees / 360.0F;
    modulation_phase_sine_ = std::sin(kTwoPi * phase_offset);
    modulation_phase_cosine_ = std::cos(kTwoPi * phase_offset);
    sample_rate_period_ = static_cast<std::size_t>(
        std::max(1LL, std::llround(static_cast<double>(sample_rate_) /
                                   static_cast<double>(parameters_.sample_rate_hz))));
    for (auto& phase : sample_rate_phase_) {
        phase %= sample_rate_period_;
    }
    headroom_grit_ = std::clamp(-parameters_.headroom_db / 18.0F, 0.0F, 1.0F);
    bit_depth_scale_ = static_cast<float>(
        (1U << (static_cast<unsigned int>(parameters_.bit_depth) - 1U)) - 1U);
}

void CrisscrossDelay::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    process_internal(interleaved, channels, false);
}

void CrisscrossDelay::process_bypassed(std::span<float> interleaved,
                                       std::uint16_t channels) noexcept {
    if (channels != 1U && channels != 2U) {
        return;
    }
    if (!parameters_.trails) {
        reset();
        return;
    }
    process_internal(interleaved, channels, true);
}

void CrisscrossDelay::process_internal(std::span<float> interleaved,
                                       std::uint16_t channels,
                                       bool bypassed) noexcept {
    if ((channels != 1U && channels != 2U) || capacity_frames_ < 4U) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels;
    const float mix = parameters_.mix_percent * 0.01F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const float dry_left = safe_signal(interleaved[offset]);
        const float dry_right = channels == 2U
                                    ? safe_signal(interleaved[offset + 1U])
                                    : dry_left;
        const std::array<float, kRingChannels> source = bypassed
            ? std::array<float, kRingChannels>{0.0F, 0.0F}
            : std::array<float, kRingChannels>{dry_left, dry_right};
        std::array<std::array<float, kRingChannels>, kLineCount> repeats{};

        for (std::size_t line = 0U; line < kLineCount; ++line) {
            const bool update_held = sample_rate_phase_[line] == 0U;
            const float delay = delay_frames_[line] +
                                modulation_offset_frames(line);
            for (std::size_t channel = 0U; channel < kRingChannels; ++channel) {
                const float raw = read_interpolated(line, channel, delay);
                if (update_held) {
                    held_repeat_[line][channel] = process_repeat_sample(
                        line, channel, raw);
                }
                repeats[line][channel] = held_repeat_[line][channel];
            }
            ++sample_rate_phase_[line];
            if (sample_rate_phase_[line] >= sample_rate_period_) {
                sample_rate_phase_[line] = 0U;
            }
        }

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        for (std::size_t line = 0U; line < kLineCount; ++line) {
            const float mid = 0.5F * (repeats[line][0] + repeats[line][1]);
            const float side = 0.5F * (repeats[line][0] - repeats[line][1]);
            wet_left += pan_left(mid, side, line);
            wet_right += pan_right(mid, side, line);
        }

        for (std::size_t channel = 0U; channel < kRingChannels; ++channel) {
            const float input = source[channel];
            const float next_a = input + feedback_gain_[0] * repeats[0][channel] +
                                 crossfeed_gain_[0] * repeats[1][channel];
            const float next_b = input + feedback_gain_[1] * repeats[1][channel] +
                                 crossfeed_gain_[1] * repeats[0][channel];
            storage_[(0U * kRingChannels + channel) * capacity_frames_ +
                     write_frame_] = safe_signal(next_a);
            storage_[(1U * kRingChannels + channel) * capacity_frames_ +
                     write_frame_] = safe_signal(next_b);
        }

        write_frame_ = (write_frame_ + 1U) % capacity_frames_;
        frames_since_reset_ = std::min(frames_since_reset_ + 1U,
                                       capacity_frames_);
        advance_modulation();

        if (bypassed) {
            interleaved[offset] = safe_signal(
                dry_left + wet_left * mix * output_gain_);
            if (channels == 2U) {
                interleaved[offset + 1U] = safe_signal(
                    dry_right + wet_right * mix * output_gain_);
            }
        } else if (channels == 1U) {
            const float wet_mono = 0.5F * (wet_left + wet_right);
            interleaved[offset] = safe_signal(
                (dry_left * (1.0F - mix) + wet_mono * mix) * output_gain_);
        } else {
            interleaved[offset] = safe_signal(
                (dry_left * (1.0F - mix) + wet_left * mix) * output_gain_);
            interleaved[offset + 1U] = safe_signal(
                (dry_right * (1.0F - mix) + wet_right * mix) * output_gain_);
        }
    }
}

void CrisscrossDelay::reset() noexcept {
    // Logical invalidation avoids clearing up to 6 MiB of ring memory in a
    // bypass/reset callback. Old ring slots are ignored until rewritten.
    write_frame_ = 0U;
    frames_since_reset_ = 0U;
    sample_rate_phase_.fill(0U);
    held_repeat_ = {};
    clear_filter_state();
    modulation_phase_ = 0.0F;
    modulation_sine_ = 0.0F;
    modulation_cosine_ = 1.0F;
    modulation_normalization_counter_ = 0U;
}

float CrisscrossDelay::bounded(float value, float fallback,
                               float minimum, float maximum) noexcept {
    return std::clamp(std::isfinite(value) ? value : fallback,
                      minimum, maximum);
}

CrisscrossWaveform CrisscrossDelay::sanitize_shape(
    CrisscrossWaveform shape) noexcept {
    switch (shape) {
    case CrisscrossWaveform::Sine:
    case CrisscrossWaveform::Triangle:
        return shape;
    }
    return CrisscrossWaveform::Sine;
}

float CrisscrossDelay::read_interpolated(std::size_t line,
                                         std::size_t channel,
                                         float delay_frames) const noexcept {
    const float bounded_delay = std::clamp(
        delay_frames, 1.0F, static_cast<float>(capacity_frames_ - 2U));
    const std::size_t whole = static_cast<std::size_t>(bounded_delay);
    const float fraction = bounded_delay - static_cast<float>(whole);
    const std::size_t required_history = whole + (fraction > 0.0F ? 1U : 0U);
    if (frames_since_reset_ < required_history) {
        return 0.0F;
    }
    const float nearer = storage_[read_frame(line, channel, whole)];
    if (fraction <= 0.0F) {
        return nearer;
    }
    const float farther = storage_[read_frame(line, channel, whole + 1U)];
    return nearer + fraction * (farther - nearer);
}

std::size_t CrisscrossDelay::read_frame(std::size_t line,
                                        std::size_t channel,
                                        std::size_t delay_frames) const noexcept {
    const std::size_t delay = std::min(delay_frames, capacity_frames_ - 1U);
    const std::size_t frame = write_frame_ >= delay
                                  ? write_frame_ - delay
                                  : write_frame_ + capacity_frames_ - delay;
    return (line * kRingChannels + channel) * capacity_frames_ + frame;
}

float CrisscrossDelay::process_repeat_sample(std::size_t line,
                                              std::size_t channel,
                                              float input) noexcept {
    float filtered = safe_signal(input);
    const float low_alpha = low_cut_alpha_[line];
    const float high_alpha = high_cut_alpha_[line];
    const float high_pass = low_alpha *
        (low_cut_output_[line][channel] + filtered -
         low_cut_input_[line][channel]);
    low_cut_input_[line][channel] = filtered;
    low_cut_output_[line][channel] = safe_signal(high_pass);
    // The one-pole low-pass uses its own state; preserve the high-pass result
    // separately from that state to avoid aliasing the two recurrences.
    const float high_pass_output = low_cut_output_[line][channel];
    const float low_pass_output = high_cut_output_[line][channel] + high_alpha *
        (high_pass_output - high_cut_output_[line][channel]);
    high_cut_output_[line][channel] = safe_signal(low_pass_output);
    filtered = apply_headroom(high_cut_output_[line][channel]);
    return quantize(filtered);
}

float CrisscrossDelay::modulation_offset_frames(std::size_t line) const noexcept {
    if (modulation_depth_frames_ <= 0.0F) {
        return 0.0F;
    }
    float wave = 0.0F;
    if (parameters_.shape == CrisscrossWaveform::Sine) {
        wave = line == 0U
                   ? modulation_sine_
                   : modulation_sine_ * modulation_phase_cosine_ +
                         modulation_cosine_ * modulation_phase_sine_;
    } else {
        float phase = modulation_phase_;
        if (line != 0U) {
            phase += parameters_.phase_degrees / 360.0F;
            if (phase >= 1.0F) {
                phase -= 1.0F;
            }
        }
        wave = 1.0F - 4.0F * std::abs(phase - 0.5F);
    }
    return wave * modulation_depth_frames_;
}

void CrisscrossDelay::advance_modulation() noexcept {
    if (modulation_depth_frames_ <= 0.0F ||
        modulation_phase_increment_ <= 0.0F) {
        return;
    }
    modulation_phase_ += modulation_phase_increment_;
    if (modulation_phase_ >= 1.0F) {
        modulation_phase_ -= 1.0F;
    }
    const float next_sine = modulation_sine_ * modulation_cosine_increment_ +
                            modulation_cosine_ * modulation_sine_increment_;
    const float next_cosine = modulation_cosine_ * modulation_cosine_increment_ -
                              modulation_sine_ * modulation_sine_increment_;
    modulation_sine_ = next_sine;
    modulation_cosine_ = next_cosine;
    if (++modulation_normalization_counter_ >= 256U) {
        const float magnitude = std::sqrt(
            modulation_sine_ * modulation_sine_ +
            modulation_cosine_ * modulation_cosine_);
        if (magnitude > 0.0F) {
            modulation_sine_ /= magnitude;
            modulation_cosine_ /= magnitude;
        }
        modulation_normalization_counter_ = 0U;
    }
}

float CrisscrossDelay::pan_left(float mid, float side,
                                std::size_t line) const noexcept {
    return mid * pan_left_gain_[line] + side * pan_width_[line];
}

float CrisscrossDelay::pan_right(float mid, float side,
                                 std::size_t line) const noexcept {
    return mid * pan_right_gain_[line] - side * pan_width_[line];
}

float CrisscrossDelay::safe_signal(float value) noexcept {
    return std::isfinite(value)
               ? std::clamp(value, -kSignalLimit, kSignalLimit)
               : 0.0F;
}

float CrisscrossDelay::apply_headroom(float value) const noexcept {
    if (headroom_grit_ <= 0.0F) {
        return value;
    }
    const float magnitude = std::abs(value);
    return safe_signal(value * (1.0F + headroom_grit_) /
                       (1.0F + headroom_grit_ * magnitude));
}

float CrisscrossDelay::quantize(float value) const noexcept {
    if (parameters_.bit_depth >= 24U) {
        return value;
    }
    return std::round(value * bit_depth_scale_) / bit_depth_scale_;
}

void CrisscrossDelay::clear_filter_state() noexcept {
    low_cut_input_ = {};
    low_cut_output_ = {};
    high_cut_output_ = {};
}

} // namespace tabletfx
