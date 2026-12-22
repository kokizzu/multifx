#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

struct MeterReading {
    float peak = 0.0F;
    float rms = 0.0F;
    float correlation = 1.0F;
    std::uint32_t frames = 0;
    std::uint32_t channels = 0;
    std::uint32_t invalid_samples = 0;
    std::uint32_t blocks = 0;
    std::uint32_t clipped_blocks = 0;
    bool block_clipped = false;
    bool clip_latched = false;
};

// Fixed-state, lock-free publication of the 300 ms smoothed L/R correlation.
// Hosts fold the three stereo sums into their existing final-output scan.
class StereoCorrelationMeter final {
public:
    explicit StereoCorrelationMeter(float sample_rate_hz = 48000.0F) noexcept;

    [[nodiscard]] std::size_t memory_bytes() const noexcept { return sizeof(*this); }
    void configure(float sample_rate_hz) noexcept;
    void update(double lr_sum, double ll_sum, double rr_sum,
                std::size_t frames, std::uint16_t channels) noexcept;
    [[nodiscard]] float value() const noexcept;
    void reset() noexcept;

private:
    double sample_rate_hz_ = 48000.0;
    double lr_ = 0.0;
    double ll_ = 0.0;
    double rr_ = 0.0;
    std::atomic<std::uint32_t> value_bits_{0x3f800000U};
};

// Lock-free, allocation-free block level meter. Readings are individually
// atomic, so a concurrent UI snapshot can straddle two adjacent blocks.
class LevelMeter final {
public:
    explicit LevelMeter(float clip_threshold = 0.999F,
                        float sample_rate_hz = 48000.0F,
                        bool track_correlation = true) noexcept;

    [[nodiscard]] std::size_t memory_bytes() const noexcept { return sizeof(*this); }
    void process(std::span<const float> interleaved, std::uint16_t channels) noexcept;
    [[nodiscard]] float peak() const noexcept;
    [[nodiscard]] float rms() const noexcept;
    [[nodiscard]] float correlation() const noexcept {
        return correlation_.value();
    }
    [[nodiscard]] std::uint32_t invalid_samples() const noexcept;
    [[nodiscard]] std::uint32_t clip_flags() const noexcept;
    [[nodiscard]] MeterReading snapshot() const noexcept;
    void clear_clip_latch() noexcept;
    void reset() noexcept;

private:
    static constexpr std::uint32_t kBlockClipped = 1U << 0U;
    static constexpr std::uint32_t kClipLatched = 1U << 1U;

    float clip_threshold_;
    StereoCorrelationMeter correlation_;
    bool track_correlation_ = true;
    std::atomic<std::uint32_t> peak_bits_{0};
    std::atomic<std::uint32_t> rms_bits_{0};
    std::atomic<std::uint32_t> frames_{0};
    std::atomic<std::uint32_t> channels_{0};
    std::atomic<std::uint32_t> invalid_samples_{0};
    std::atomic<std::uint32_t> blocks_{0};
    std::atomic<std::uint32_t> clipped_blocks_{0};
    std::atomic<std::uint32_t> flags_{0};
};

} // namespace tabletfx
