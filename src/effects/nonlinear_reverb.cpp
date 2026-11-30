#include "tabletfx/effects/nonlinear_reverb.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

namespace tabletfx::effects {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 192000.0F;
constexpr float kTwoPi = 2.0F * std::numbers::pi_v<float>;
constexpr float kOnsetThreshold = 0.005F;
constexpr float kSilenceThreshold = 0.001F;
constexpr float kSilenceRearmSeconds = 0.05F;

float safe_sample_rate(float value) noexcept {
    if (!std::isfinite(value) || value < kMinimumSampleRate ||
        value > kMaximumSampleRate) {
        return kDefaultSampleRate;
    }
    return value;
}

bool valid_shape(NonlinearReverbShape shape) noexcept {
    const auto value = static_cast<std::uint8_t>(shape);
    return value <= static_cast<std::uint8_t>(NonlinearReverbShape::Full);
}

float bounded(float value, float fallback, float minimum,
              float maximum) noexcept {
    if (!std::isfinite(value)) return fallback;
    return std::clamp(value, minimum, maximum);
}

} // namespace

NonlinearReverb::NonlinearReverb(float sample_rate, std::uint16_t channels,
                                 NonlinearReverbParameters parameters)
    : sample_rate_(safe_sample_rate(sample_rate)),
      channels_(channels == 1U ? 1U : 2U) {
    const auto predelay_frames = static_cast<std::size_t>(std::ceil(
        sample_rate_ * kMaximumPredelayStorageMs / 1000.0F));
    predelay_buffer_.assign((predelay_frames + 1U) * channels_, 0.0F);

    for (std::size_t line = 0U; line < kLineCount; ++line) {
        const float right_offset = line >= kLinesPerChannel ? 0.0017F : 0.0F;
        const auto length = std::max<std::size_t>(
            2U, static_cast<std::size_t>(std::lround(
                    sample_rate_ * (kLineSeconds[line] + right_offset))));
        line_lengths_[line] = length;
        delay_lines_[line].assign(length, 0.0F);
    }
    configure(parameters);
}

std::string_view NonlinearReverb::id() const noexcept {
    return "nonlinear-reverb";
}

std::size_t NonlinearReverb::memory_bytes() const noexcept {
    std::size_t samples = predelay_buffer_.capacity();
    for (const auto& line : delay_lines_) samples += line.capacity();
    return sizeof(*this) + samples * sizeof(float);
}

std::uint32_t NonlinearReverb::fixed_latency_samples() const noexcept {
    return 0U;
}

const NonlinearReverbParameters& NonlinearReverb::parameters() const noexcept {
    return parameters_;
}

float NonlinearReverb::sample_rate() const noexcept { return sample_rate_; }

std::uint16_t NonlinearReverb::channels() const noexcept { return channels_; }

std::size_t NonlinearReverb::tail_age_frames() const noexcept {
    return tail_age_frames_;
}

float NonlinearReverb::shape_envelope(NonlinearReverbShape shape,
                                      float phase) noexcept {
    const float x = std::clamp(phase, 0.0F, 1.0F);
    const float triangle = std::max(0.0F, 1.0F - std::abs(2.0F * x - 1.0F));
    const float gaussian = std::exp(-0.5F * std::pow((x - 0.5F) / 0.18F, 2.0F));
    switch (shape) {
    case NonlinearReverbShape::Linear:
        return x;
    case NonlinearReverbShape::Log:
        return x * x;
    case NonlinearReverbShape::InverseLog:
        return std::sqrt(x);
    case NonlinearReverbShape::Gaussian:
        return gaussian;
    case NonlinearReverbShape::InverseGaussian:
        return 1.0F - gaussian;
    case NonlinearReverbShape::Triangle:
        return triangle;
    case NonlinearReverbShape::InverseTriangle:
        return 1.0F - triangle;
    case NonlinearReverbShape::Full:
        return 1.0F;
    }
    return 1.0F;
}

float NonlinearReverb::finite_sample(float sample) const noexcept {
    if (!std::isfinite(sample)) return 0.0F;
    return std::clamp(sample, -kMaximumInputMagnitude,
                      kMaximumInputMagnitude);
}

std::size_t NonlinearReverb::predelay_samples() const noexcept {
    const float requested = sample_rate_ * parameters_.predelay_ms / 1000.0F;
    return static_cast<std::size_t>(std::lround(requested));
}

void NonlinearReverb::update_filter_coefficients() noexcept {
    const float low_cut = bounded(parameters_.low_cut_hz, 80.0F,
                                  20.0F, kMaximumLowCutHz);
    const float nyquist_limit = sample_rate_ * 0.49F;
    const float high_cut = std::clamp(parameters_.high_cut_hz,
                                      kMinimumHighCutHz, kMaximumHighCutHz);
    const float safe_high_cut = std::min(high_cut, nyquist_limit);
    low_cut_alpha_ = std::exp(-kTwoPi * low_cut / sample_rate_);
    high_cut_alpha_ = 1.0F - std::exp(-kTwoPi * safe_high_cut / sample_rate_);
}

void NonlinearReverb::configure(NonlinearReverbParameters requested) noexcept {
    const auto previous = parameters_;
    parameters_.decay_seconds = bounded(
        requested.decay_seconds, previous.decay_seconds,
        kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters_.predelay_ms = bounded(
        requested.predelay_ms, previous.predelay_ms,
        kMinimumPredelayMs, kMaximumPredelayMs);
    parameters_.shape = valid_shape(requested.shape)
                            ? requested.shape
                            : previous.shape;
    parameters_.late_dry = bounded(requested.late_dry, previous.late_dry,
                                    0.0F, 1.0F);
    parameters_.mix = bounded(requested.mix, previous.mix, 0.0F, 1.0F);
    parameters_.level_db = bounded(requested.level_db, previous.level_db,
                                   kMinimumLevelDb, kMaximumLevelDb);
    parameters_.diffusion = bounded(requested.diffusion, previous.diffusion,
                                    0.0F, 1.0F);
    parameters_.low_cut_hz = bounded(requested.low_cut_hz,
                                     previous.low_cut_hz, 20.0F,
                                     kMaximumLowCutHz);
    parameters_.high_cut_hz = bounded(requested.high_cut_hz,
                                      previous.high_cut_hz,
                                      kMinimumHighCutHz,
                                      kMaximumHighCutHz);
    parameters_.mod = bounded(requested.mod, previous.mod, 0.0F, 1.0F);
    parameters_.rate_hz = bounded(requested.rate_hz, previous.rate_hz,
                                  kMinimumRateHz, kMaximumRateHz);
    parameters_.spread = bounded(requested.spread, previous.spread,
                                 0.0F, 1.0F);
    parameters_.trails = requested.trails;
    update_filter_coefficients();
    for (std::size_t line = 0U; line < kLineCount; ++line) {
        const float seconds = static_cast<float>(line_lengths_[line]) / sample_rate_;
        feedback_gains_[line] = std::pow(
            0.001F, seconds / parameters_.decay_seconds);
    }
}

void NonlinearReverb::clear_state() noexcept {
    for (auto& line : delay_lines_) std::fill(line.begin(), line.end(), 0.0F);
    std::fill(predelay_buffer_.begin(), predelay_buffer_.end(), 0.0F);
    line_positions_.fill(0U);
    predelay_position_ = 0U;
    previous_filter_input_.fill(0.0F);
    high_pass_state_.fill(0.0F);
    low_pass_state_.fill(0.0F);
    modulation_phase_ = 0.0F;
    tail_age_frames_ = 0U;
    silence_frames_ = 0U;
    onset_armed_ = true;
    has_tail_ = false;
}

void NonlinearReverb::reset() noexcept { clear_state(); }

void NonlinearReverb::process_frame(float input_left, float input_right,
                                    float& wet_left, float& wet_right,
                                    bool detect_onset) noexcept {
    const std::size_t predelay_capacity = predelay_buffer_.size() / channels_;
    const std::size_t delay = predelay_samples();
    float predelayed[2] = {input_left, input_right};
    if (delay > 0U) {
        const std::size_t read_frame =
            (predelay_position_ + predelay_capacity - delay) % predelay_capacity;
        predelayed[0] = predelay_buffer_[read_frame * channels_];
        if (channels_ == 2U) {
            predelayed[1] = predelay_buffer_[read_frame * channels_ + 1U];
        }
    }
    predelay_buffer_[predelay_position_ * channels_] = input_left;
    if (channels_ == 2U) {
        predelay_buffer_[predelay_position_ * channels_ + 1U] = input_right;
    }
    predelay_position_ = (predelay_position_ + 1U) % predelay_capacity;

    const float peak = std::max(std::abs(input_left), std::abs(input_right));
    if (detect_onset) {
        if (onset_armed_ && peak >= kOnsetThreshold) {
            tail_age_frames_ = 0U;
            has_tail_ = true;
            onset_armed_ = false;
        }
        if (peak < kSilenceThreshold) {
            ++silence_frames_;
            if (silence_frames_ >= static_cast<std::size_t>(
                                      sample_rate_ * kSilenceRearmSeconds)) {
                onset_armed_ = true;
            }
        } else {
            silence_frames_ = 0U;
        }
        if (tail_age_frames_ >= static_cast<std::size_t>(
                                    sample_rate_ * parameters_.decay_seconds) &&
            peak >= kOnsetThreshold) {
            tail_age_frames_ = 0U;
            has_tail_ = true;
        }
    }

    float filtered[2] = {0.0F, 0.0F};
    const float source[2] = {predelayed[0], predelayed[1]};
    for (std::size_t channel = 0U; channel < channels_; ++channel) {
        const float high_pass = low_cut_alpha_ *
            (high_pass_state_[channel] + source[channel] -
             previous_filter_input_[channel]);
        high_pass_state_[channel] = high_pass;
        previous_filter_input_[channel] = source[channel];
        low_pass_state_[channel] += high_cut_alpha_ *
            (high_pass - low_pass_state_[channel]);
        filtered[channel] = low_pass_state_[channel];
    }

    float line_outputs[kLineCount]{};
    float sums[2] = {0.0F, 0.0F};
    for (std::size_t line = 0U; line < kLineCount; ++line) {
        const auto position = line_positions_[line];
        line_outputs[line] = delay_lines_[line][position];
        const std::size_t channel = line / kLinesPerChannel;
        sums[channel] += line_outputs[line];
    }

    const float feedback_mix = parameters_.diffusion;
    const float average[2] = {
        sums[0] * 0.25F,
        channels_ == 2U ? sums[1] * 0.25F : sums[0] * 0.25F,
    };
    for (std::size_t line = 0U; line < kLineCount; ++line) {
        const std::size_t channel = line / kLinesPerChannel;
        const float tap = line_outputs[line];
        const float householder = 2.0F * average[channel] - tap;
        const float scattered = tap + feedback_mix * (householder - tap);
        const float input_feed = channels_ == 1U
                                     ? filtered[0] * 0.5F
                                     : filtered[channel] * 0.5F;
        const float next = input_feed + feedback_gains_[line] * scattered;
        const auto position = line_positions_[line];
        delay_lines_[line][position] = std::isfinite(next) ? next : 0.0F;
        line_positions_[line] = (position + 1U) % line_lengths_[line];
    }

    const float late_l = line_outputs[3U];
    const float late_r = channels_ == 2U ? line_outputs[7U] : late_l;
    wet_left = sums[0] * 0.25F * (1.0F - parameters_.late_dry) +
               late_l * parameters_.late_dry;
    wet_right = channels_ == 2U
                    ? sums[1] * 0.25F * (1.0F - parameters_.late_dry) +
                          late_r * parameters_.late_dry
                    : wet_left;

    const float phase = has_tail_
        ? static_cast<float>(tail_age_frames_) /
              std::max(1.0F, sample_rate_ * parameters_.decay_seconds)
        : 1.0F;
    const float envelope = has_tail_ && phase < 1.0F
        ? shape_envelope(parameters_.shape, phase) *
              std::pow(0.001F, 1.0F - phase)
        : 0.0F;
    const float modulation = 1.0F - parameters_.mod * 0.1F *
        (0.5F + 0.5F * std::sin(modulation_phase_));
    wet_left *= envelope * modulation;
    wet_right *= envelope * modulation;

    if (channels_ == 2U) {
        const float mid = (wet_left + wet_right) * 0.5F;
        const float side = (wet_left - wet_right) * 0.5F * parameters_.spread;
        wet_left = mid + side;
        wet_right = mid - side;
    }

    modulation_phase_ += kTwoPi * parameters_.rate_hz / sample_rate_;
    if (modulation_phase_ >= kTwoPi) modulation_phase_ -= kTwoPi;
    if (has_tail_) {
        ++tail_age_frames_;
        if (tail_age_frames_ >= static_cast<std::size_t>(
                                    sample_rate_ * parameters_.decay_seconds) &&
            peak < kOnsetThreshold) {
            has_tail_ = false;
        }
    }
}

void NonlinearReverb::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U) {
        return;
    }

    const float level = std::pow(10.0F, parameters_.level_db / 20.0F);
    for (std::size_t frame = 0U; frame < interleaved.size() / channels_;
         ++frame) {
        const std::size_t offset = frame * channels_;
        const float dry_left = finite_sample(interleaved[offset]);
        const float dry_right = channels_ == 2U
                                    ? finite_sample(interleaved[offset + 1U])
                                    : dry_left;
        float wet_left = 0.0F;
        float wet_right = 0.0F;
        process_frame(dry_left, dry_right, wet_left, wet_right, true);
        const float output_left =
            ((1.0F - parameters_.mix) * dry_left +
             parameters_.mix * wet_left) * level;
        interleaved[offset] = std::isfinite(output_left) ? output_left : 0.0F;
        if (channels_ == 2U) {
            const float output_right =
                ((1.0F - parameters_.mix) * dry_right +
                 parameters_.mix * wet_right) * level;
            interleaved[offset + 1U] =
                std::isfinite(output_right) ? output_right : 0.0F;
        }
    }
}

void NonlinearReverb::process_bypassed(std::span<float> interleaved,
                                       std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U) {
        return;
    }
    if (!parameters_.trails) {
        clear_state();
        return;
    }

    const float level = std::pow(10.0F, parameters_.level_db / 20.0F);
    for (std::size_t frame = 0U; frame < interleaved.size() / channels_;
         ++frame) {
        const std::size_t offset = frame * channels_;
        const float dry_left = finite_sample(interleaved[offset]);
        const float dry_right = channels_ == 2U
                                    ? finite_sample(interleaved[offset + 1U])
                                    : dry_left;
        float wet_left = 0.0F;
        float wet_right = 0.0F;
        process_frame(0.0F, 0.0F, wet_left, wet_right, false);
        const float output_left = dry_left + wet_left * level;
        interleaved[offset] = std::isfinite(output_left) ? output_left : 0.0F;
        if (channels_ == 2U) {
            const float output_right = dry_right + wet_right * level;
            interleaved[offset + 1U] =
                std::isfinite(output_right) ? output_right : 0.0F;
        }
    }
}

} // namespace tabletfx::effects
