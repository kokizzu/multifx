#include "tabletfx/level_meter.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
              "LevelMeter requires lock-free 32-bit atomics");

float sanitize_threshold(float threshold) noexcept {
    if (!std::isfinite(threshold)) {
        return 0.999F;
    }
    return std::clamp(threshold, 0.01F, 1.0F);
}

std::uint32_t as_u32(std::size_t value) noexcept {
    return value > std::numeric_limits<std::uint32_t>::max()
               ? std::numeric_limits<std::uint32_t>::max()
               : static_cast<std::uint32_t>(value);
}

} // namespace

StereoCorrelationMeter::StereoCorrelationMeter(float sample_rate_hz) noexcept
    : sample_rate_hz_(48000.0) {
    configure(sample_rate_hz);
}

void StereoCorrelationMeter::configure(float sample_rate_hz) noexcept {
    sample_rate_hz_ = std::isfinite(sample_rate_hz) && sample_rate_hz > 0.0F
                          ? static_cast<double>(sample_rate_hz)
                          : 48000.0;
    reset();
}

void StereoCorrelationMeter::update(double lr_sum, double ll_sum, double rr_sum,
                                    std::size_t frames,
                                    std::uint16_t channels) noexcept {
    if (channels != 2U) {
        reset();
        return;
    }
    if (frames == 0U) return;
    if (!std::isfinite(lr_sum) || !std::isfinite(ll_sum) ||
        !std::isfinite(rr_sum)) {
        lr_sum = 0.0;
        ll_sum = 0.0;
        rr_sum = 0.0;
    }
    const double inverse_frames = 1.0 / static_cast<double>(frames);
    lr_sum *= inverse_frames;
    ll_sum *= inverse_frames;
    rr_sum *= inverse_frames;
    ll_sum = std::max(0.0, ll_sum);
    rr_sum = std::max(0.0, rr_sum);

    constexpr double kTimeConstantSeconds = 0.3;
    const double coefficient = 1.0 - std::exp(
        -static_cast<double>(frames) /
        (kTimeConstantSeconds * sample_rate_hz_));
    lr_ += coefficient * (lr_sum - lr_);
    ll_ += coefficient * (ll_sum - ll_);
    rr_ += coefficient * (rr_sum - rr_);

    const double power_product = ll_ * rr_;
    float result = 1.0F;
    if (std::isfinite(power_product) && power_product > 1.0e-20) {
        const double normalized = lr_ / std::sqrt(power_product);
        if (std::isfinite(normalized)) {
            result = static_cast<float>(std::clamp(normalized, -1.0, 1.0));
        }
    }
    value_bits_.store(std::bit_cast<std::uint32_t>(result),
                      std::memory_order_relaxed);
}

float StereoCorrelationMeter::value() const noexcept {
    return std::bit_cast<float>(value_bits_.load(std::memory_order_relaxed));
}

void StereoCorrelationMeter::reset() noexcept {
    lr_ = 0.0;
    ll_ = 0.0;
    rr_ = 0.0;
    value_bits_.store(std::bit_cast<std::uint32_t>(1.0F),
                      std::memory_order_relaxed);
}

LevelMeter::LevelMeter(float clip_threshold, float sample_rate_hz,
                       bool track_correlation) noexcept
    : clip_threshold_(sanitize_threshold(clip_threshold)),
      correlation_(sample_rate_hz),
      track_correlation_(track_correlation) {}

void LevelMeter::process(std::span<const float> interleaved,
                         std::uint16_t channels) noexcept {
    const std::size_t channel_count = channels;
    const std::size_t sample_count = channels == 0
                                         ? 0
                                         : interleaved.size() - (interleaved.size() % channel_count);
    const std::size_t frame_total = channels == 0 ? 0 : sample_count / channel_count;
    float peak = 0.0F;
    double square_sum = 0.0;
    double lr_sum = 0.0;
    double ll_sum = 0.0;
    double rr_sum = 0.0;
    std::size_t invalid = 0;
    bool clipped = false;

    float left_sample = 0.0F;
    for (std::size_t index = 0; index < sample_count; ++index) {
        const float raw_sample = interleaved[index];
        const float sample = std::isfinite(raw_sample) ? raw_sample : 0.0F;
        if (!std::isfinite(raw_sample)) ++invalid;
        const float magnitude = std::abs(sample);
        peak = std::max(peak, magnitude);
        square_sum += static_cast<double>(sample) * static_cast<double>(sample);
        clipped = clipped || magnitude >= clip_threshold_;
        if (track_correlation_ && channels == 2U) {
            if ((index & 1U) == 0U) {
                left_sample = sample;
            } else {
                const double left = static_cast<double>(left_sample);
                const double right = static_cast<double>(sample);
                lr_sum += left * right;
                ll_sum += left * left;
                rr_sum += right * right;
            }
        }
    }
    if (track_correlation_) {
        correlation_.update(lr_sum, ll_sum, rr_sum, frame_total, channels);
    }

    const float rms = sample_count == 0
                          ? 0.0F
                          : static_cast<float>(std::sqrt(square_sum /
                                                         static_cast<double>(sample_count)));
    peak_bits_.store(std::bit_cast<std::uint32_t>(peak), std::memory_order_relaxed);
    rms_bits_.store(std::bit_cast<std::uint32_t>(rms), std::memory_order_relaxed);
    frames_.store(as_u32(frame_total), std::memory_order_relaxed);
    channels_.store(channels, std::memory_order_relaxed);
    invalid_samples_.store(as_u32(invalid), std::memory_order_relaxed);
    blocks_.fetch_add(1, std::memory_order_relaxed);
    flags_.fetch_and(~kBlockClipped, std::memory_order_relaxed);
    if (clipped) {
        clipped_blocks_.fetch_add(1, std::memory_order_relaxed);
        flags_.fetch_or(kBlockClipped | kClipLatched, std::memory_order_relaxed);
    }
}

float LevelMeter::peak() const noexcept {
    return std::bit_cast<float>(peak_bits_.load(std::memory_order_relaxed));
}

float LevelMeter::rms() const noexcept {
    return std::bit_cast<float>(rms_bits_.load(std::memory_order_relaxed));
}

std::uint32_t LevelMeter::invalid_samples() const noexcept {
    return invalid_samples_.load(std::memory_order_relaxed);
}

std::uint32_t LevelMeter::clip_flags() const noexcept {
    return flags_.load(std::memory_order_relaxed);
}

MeterReading LevelMeter::snapshot() const noexcept {
    const std::uint32_t flags = clip_flags();
    return {
        .peak = peak(),
        .rms = rms(),
        .correlation = correlation(),
        .frames = frames_.load(std::memory_order_relaxed),
        .channels = channels_.load(std::memory_order_relaxed),
        .invalid_samples = invalid_samples_.load(std::memory_order_relaxed),
        .blocks = blocks_.load(std::memory_order_relaxed),
        .clipped_blocks = clipped_blocks_.load(std::memory_order_relaxed),
        .block_clipped = (flags & kBlockClipped) != 0,
        .clip_latched = (flags & kClipLatched) != 0,
    };
}

void LevelMeter::clear_clip_latch() noexcept {
    flags_.fetch_and(~kClipLatched, std::memory_order_relaxed);
}

void LevelMeter::reset() noexcept {
    peak_bits_.store(0, std::memory_order_relaxed);
    rms_bits_.store(0, std::memory_order_relaxed);
    frames_.store(0, std::memory_order_relaxed);
    channels_.store(0, std::memory_order_relaxed);
    invalid_samples_.store(0, std::memory_order_relaxed);
    blocks_.store(0, std::memory_order_relaxed);
    clipped_blocks_.store(0, std::memory_order_relaxed);
    flags_.store(0, std::memory_order_relaxed);
    correlation_.reset();
}

} // namespace tabletfx
