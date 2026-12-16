#pragma once

namespace tabletfx::audio::preset {

// Native preset processors store numeric parameters as float. Hosts that
// calculate a tail budget must use the same effective value before rounding
// the required frame count upward.
[[nodiscard]] constexpr double canonical_runtime_number(
    const double value) noexcept {
    return static_cast<double>(static_cast<float>(value));
}

} // namespace tabletfx::audio::preset
