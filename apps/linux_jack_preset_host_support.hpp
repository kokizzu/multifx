#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"

#include <array>
#include <cmath>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <string_view>

namespace tabletfx::audio::linux_jack {

inline constexpr std::array<std::string_view, 2U> kCaptureInputKeys{
    "jack/capture/channel-0", "jack/capture/channel-1"};

// JACK has no portable persistent hardware identifier at this host boundary.
// Use only the names of explicitly selected capture ports as session keys;
// automatic routing remains neutral. The NAM runtime accepts one calibration
// value for the whole signal, so stereo activates only when both channel
// profiles match exactly and resolve to the same reference.
[[nodiscard]] inline std::optional<double>
input_calibration_reference_for_capture(
    const input_calibration::ProfileStore& profiles,
    const std::span<const std::string> capture_port_names,
    const bool automatic_routing,
    const std::uint16_t input_channels) noexcept {
    if (automatic_routing || input_channels == 0U ||
        input_channels > kCaptureInputKeys.size() ||
        capture_port_names.size() != input_channels) {
        return std::nullopt;
    }
    std::optional<double> common_reference;
    for (std::size_t channel = 0U; channel < input_channels; ++channel) {
        if (capture_port_names[channel].empty()) return std::nullopt;
        const auto reference = input_calibration::full_scale_reference_db_u(
            profiles, capture_port_names[channel], kCaptureInputKeys[channel]);
        if (!reference.has_value()) return std::nullopt;
        if (common_reference.has_value() &&
            std::abs(*common_reference - *reference) > 1.0e-9) {
            return std::nullopt;
        }
        common_reference = reference;
    }
    return common_reference;
}

} // namespace tabletfx::audio::linux_jack
