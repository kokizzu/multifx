#pragma once

#include "tabletfx/effect.hpp"

#include <cmath>

namespace tabletfx::audio {

// Chain-owned, allocation-free phase clock shared by effects that opt into
// LFO1 Sync. Configure it before audio processing starts. A callback takes one
// immutable block snapshot, then advances the clock once regardless of which
// effects are enabled or consume it.
class Lfo1Controller final {
public:
    static constexpr float kMinimumRateHz = 0.05F;
    static constexpr float kMaximumRateHz = 8.0F;
    static constexpr float kDefaultRateHz = 0.8F;
    static constexpr float kMinimumSampleRateHz = 8000.0F;
    static constexpr float kMaximumSampleRateHz = 384000.0F;

    explicit Lfo1Controller(float sample_rate_hz = 48000.0F,
                            float rate_hz = kDefaultRateHz) noexcept {
        (void)configure(sample_rate_hz, rate_hz);
    }

    [[nodiscard]] bool configure(float sample_rate_hz,
                                 float rate_hz) noexcept {
        if (!std::isfinite(sample_rate_hz) ||
            sample_rate_hz < kMinimumSampleRateHz ||
            sample_rate_hz > kMaximumSampleRateHz ||
            !std::isfinite(rate_hz) || rate_hz < kMinimumRateHz ||
            rate_hz > kMaximumRateHz) {
            return false;
        }
        sample_rate_hz_ = sample_rate_hz;
        rate_hz_ = rate_hz;
        return true;
    }

    [[nodiscard]] bool set_rate_hz(float rate_hz) noexcept {
        if (!std::isfinite(rate_hz) || rate_hz < kMinimumRateHz ||
            rate_hz > kMaximumRateHz) {
            return false;
        }
        rate_hz_ = rate_hz;
        return true;
    }

    [[nodiscard]] float rate_hz() const noexcept { return rate_hz_; }
    [[nodiscard]] float sample_rate_hz() const noexcept {
        return sample_rate_hz_;
    }
    [[nodiscard]] double phase_cycles() const noexcept { return phase_cycles_; }

    [[nodiscard]] Lfo1Block begin_block(std::size_t frames) noexcept {
        const double cycles_per_sample =
            static_cast<double>(rate_hz_) / static_cast<double>(sample_rate_hz_);
        const Lfo1Block block{phase_cycles_, cycles_per_sample, rate_hz_, frames};
        phase_cycles_ = wrap_cycles(
            phase_cycles_ + cycles_per_sample * static_cast<double>(frames));
        return block;
    }

    void reset() noexcept { phase_cycles_ = 0.0; }

private:
    [[nodiscard]] static double wrap_cycles(double cycles) noexcept {
        cycles -= std::floor(cycles);
        return cycles < 0.0 ? cycles + 1.0 : cycles;
    }

    float sample_rate_hz_ = 48000.0F;
    float rate_hz_ = kDefaultRateHz;
    double phase_cycles_ = 0.0;
};

} // namespace tabletfx::audio
