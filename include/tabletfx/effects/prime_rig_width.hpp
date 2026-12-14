#pragma once

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

/*
 * Small project-authored output stereo-width control inspired by the
 * HeadRush Prime Rig Width endpoints. The Prime v4.1.0 manual documents
 * stereo-only behavior, full width at 100%, and mono at 0%, but not the
 * intermediate curve, current v5.2.0 behavior, DSP topology, latency, or
 * numeric implementation details. This control linearly scales the M/S side
 * signal; it does not claim Prime settings, DSP, or sound parity.
 *
 * The neutral 100% setting is an exact no-op. Mono is passed through. The
 * processor uses one cached float, no buffer, no callback allocation, and
 * zero fixed latency.
 */
class PrimeRigWidth final {
public:
    static constexpr float kMinimumPercent = 0.0F;
    static constexpr float kMaximumPercent = 100.0F;
    static constexpr float kDefaultPercent = 100.0F;

    [[nodiscard]] bool configure(float width_percent) noexcept {
        if (!std::isfinite(width_percent) ||
            width_percent < kMinimumPercent ||
            width_percent > kMaximumPercent) {
            return false;
        }
        side_scale_ = width_percent * 0.005F;
        return true;
    }

    [[nodiscard]] float width_percent() const noexcept {
        return side_scale_ * 200.0F;
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(*this);
    }

    void process(std::span<float> interleaved, std::uint16_t channels) const noexcept {
        if (channels != 2U || side_scale_ == 0.5F) {
            return;
        }

        const std::size_t frames = interleaved.size() / 2U;
        if (side_scale_ == 0.0F) {
            for (std::size_t frame = 0U; frame < frames; ++frame) {
                const std::size_t offset = frame * 2U;
                const float mono =
                    (interleaved[offset] + interleaved[offset + 1U]) * 0.5F;
                interleaved[offset] = mono;
                interleaved[offset + 1U] = mono;
            }
            return;
        }

        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t offset = frame * 2U;
            const float left = interleaved[offset];
            const float right = interleaved[offset + 1U];
            const float middle = (left + right) * 0.5F;
            const float side = (left - right) * side_scale_;
            interleaved[offset] = middle + side;
            interleaved[offset + 1U] = middle - side;
        }
    }

private:
    // 0.5 is the 100% no-op endpoint; zero sums stereo to mono.
    float side_scale_ = 0.5F;
};

} // namespace tabletfx
