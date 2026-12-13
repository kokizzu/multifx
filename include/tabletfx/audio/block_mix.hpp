#pragma once

#include <algorithm>
#include <cstdint>
#include <span>

namespace tabletfx::audio {

inline constexpr std::uint8_t kDefaultBlockMixPercent = 100U;

// Linearly blend a stage's original input into its processed output. The
// caller owns the dry buffer; this function never allocates or stores audio.
[[nodiscard]] inline bool apply_linear_block_mix(
    std::span<const float> dry, std::span<float> wet,
    std::uint32_t wet_percent) noexcept {
    if (dry.size() != wet.size() || wet_percent > 100U) {
        return false;
    }
    if (wet_percent == 100U) {
        return true;
    }
    if (wet_percent == 0U) {
        std::copy(dry.begin(), dry.end(), wet.begin());
        return true;
    }

    const float wet_gain = static_cast<float>(wet_percent) * 0.01F;
    const float dry_gain = 1.0F - wet_gain;
    for (std::size_t index = 0U; index < wet.size(); ++index) {
        wet[index] = dry[index] * dry_gain + wet[index] * wet_gain;
    }
    return true;
}

} // namespace tabletfx::audio
