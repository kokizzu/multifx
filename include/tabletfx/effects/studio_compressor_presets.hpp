#pragma once

#include "tabletfx/effects/compressor.hpp"

#include <array>
#include <span>
#include <string_view>

namespace tabletfx::effects {

// Project-authored comparison presets using the parameter tuples documented
// in the pinned ToneGrid source crosswalk. The knee is not part of those
// tuples, so each preset keeps this project's existing 6 dB knee choice.
struct StudioCompressorPreset {
    std::string_view name;
    float threshold_db;
    float ratio;
    float attack_ms;
    float release_ms;
    float mix;
    float makeup_db;
    float knee_db = 6.0F;

    [[nodiscard]] constexpr CompressorParameters parameters() const noexcept {
        return {threshold_db, ratio, knee_db, attack_ms, release_ms,
                makeup_db, mix};
    }
};

inline constexpr std::array<StudioCompressorPreset, 8>
    kStudioCompressorPresets{{
        {"Gentle", -18.0F, 2.0F, 25.0F, 150.0F, 1.0F, 2.0F},
        {"Picking", -24.0F, 3.0F, 15.0F, 120.0F, 0.7F, 3.0F},
        {"Funk", -28.0F, 4.0F, 8.0F, 80.0F, 0.8F, 4.0F},
        {"Country", -30.0F, 6.0F, 3.0F, 100.0F, 1.0F, 5.0F},
        {"Sustain", -32.0F, 5.0F, 10.0F, 240.0F, 0.9F, 6.0F},
        {"Parallel", -32.0F, 8.0F, 5.0F, 160.0F, 0.4F, 3.0F},
        {"Humbuckers", -14.0F, 3.0F, 20.0F, 120.0F, 0.75F, 2.0F},
        {"Fast control", -20.0F, 8.0F, 1.0F, 70.0F, 1.0F, 2.0F},
    }};

[[nodiscard]] constexpr std::span<const StudioCompressorPreset>
studio_compressor_presets() noexcept {
    return kStudioCompressorPresets;
}

} // namespace tabletfx::effects
