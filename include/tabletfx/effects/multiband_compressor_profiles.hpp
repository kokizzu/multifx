#pragma once

#include "tabletfx/effects/multiband_compressor.hpp"

#include <array>
#include <cstddef>
#include <optional>
#include <string_view>

namespace tabletfx {

// Project-authored starting points for the existing multiband compressor.
// A profile is a complete parameter value, not a separate DSP mode. Applying
// one does not carry or modify an effect-stage enabled/bypassed state.
struct MultibandCompressorProfile {
    std::string_view id;
    std::string_view name;
    MultibandCompressorParameters parameters;
};

namespace multiband_compressor_profiles {

namespace detail {

constexpr bool within(float value, float minimum, float maximum) noexcept {
    return value >= minimum && value <= maximum;
}

constexpr MultibandBandParameters band(
    float threshold_db, float ratio, float attack_ms, float release_ms,
    float level_db, float knee_db,
    MultibandDetector detector = MultibandDetector::Rms) noexcept {
    MultibandBandParameters result;
    result.threshold_db = threshold_db;
    result.ratio = ratio;
    result.attack_ms = attack_ms;
    result.release_ms = release_ms;
    result.level_db = level_db;
    result.knee_db = knee_db;
    result.detector = detector;
    result.harmonic_mode = MultibandHarmonicMode::Clean;
    result.muted = false;
    return result;
}

constexpr MultibandCompressorParameters parameters(
    float low_mid_crossover_hz, float mid_high_crossover_hz,
    float mix, float cross_band_link,
    MultibandCrossoverSlope crossover_slope,
    std::array<MultibandBandParameters, 3> bands,
    float output_level_db, float balance_percent) noexcept {
    MultibandCompressorParameters result;
    result.low_mid_crossover_hz = low_mid_crossover_hz;
    result.mid_high_crossover_hz = mid_high_crossover_hz;
    result.mix = mix;
    result.cross_band_link = cross_band_link;
    result.low_band_audio_high_pass = false;
    result.crossover_slope = crossover_slope;
    result.bands = bands;
    result.auto_attack_release = false;
    result.peak_maximize = false;
    result.output_level_db = output_level_db;
    result.balance_percent = balance_percent;
    result.bypass_mode = MultibandBypassMode::Thru;
    return result;
}

constexpr bool bounded(const MultibandCompressorParameters& value) noexcept {
    if (!within(value.low_mid_crossover_hz, 50.0F, 5000.0F) ||
        !within(value.mid_high_crossover_hz, 100.0F, 10000.0F) ||
        !(value.mid_high_crossover_hz - value.low_mid_crossover_hz >= 10.0F) ||
        !within(value.mix, 0.0F, 1.0F) ||
        !within(value.cross_band_link, 0.0F, 1.0F) ||
        !within(value.output_level_db, -24.0F, 12.0F) ||
        !within(value.balance_percent, -100.0F, 100.0F) ||
        (value.crossover_slope != MultibandCrossoverSlope::TwelveDbPerOctave &&
         value.crossover_slope != MultibandCrossoverSlope::TwentyFourDbPerOctave) ||
        (value.bypass_mode != MultibandBypassMode::Thru &&
         value.bypass_mode != MultibandBypassMode::Mute)) {
        return false;
    }
    for (const auto& band_value : value.bands) {
        if (!within(band_value.threshold_db, -60.0F, 0.0F) ||
            !within(band_value.ratio, 1.0F, 20.0F) ||
            !within(band_value.attack_ms, 0.1F, 200.0F) ||
            !within(band_value.release_ms, 5.0F, 2000.0F) ||
            !within(band_value.level_db, -24.0F, 24.0F) ||
            !within(band_value.knee_db, 0.0F, 18.0F) ||
            (band_value.detector != MultibandDetector::Rms &&
             band_value.detector != MultibandDetector::Peak) ||
            band_value.harmonic_mode != MultibandHarmonicMode::Clean) {
            return false;
        }
    }
    return true;
}

} // namespace detail

// Independently chosen control snapshots; the bank is metadata only and is
// never consulted by process() or stored in MultibandCompressor instances.
inline constexpr std::array<MultibandCompressorProfile, 8> kProfiles{{
    {"neutral-default", "Neutral Default",
     detail::parameters(
         250.0F, 2500.0F, 1.0F, 0.0F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-18.0F, 1.0F, 10.0F, 100.0F, 0.0F, 6.0F),
          detail::band(-18.0F, 1.0F, 10.0F, 100.0F, 0.0F, 6.0F),
          detail::band(-18.0F, 1.0F, 10.0F, 100.0F, 0.0F, 6.0F)},
         0.0F, 0.0F)},
    {"low-anchor", "Low Anchor",
     detail::parameters(
         130.0F, 2100.0F, 1.0F, 0.35F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-30.0F, 3.0F, 28.0F, 150.0F, 1.0F, 5.0F),
          detail::band(-27.0F, 2.0F, 18.0F, 120.0F, 0.0F, 6.0F),
          detail::band(-25.0F, 1.6F, 12.0F, 100.0F, 0.0F, 6.0F)},
         -0.5F, 0.0F)},
    {"pick-clarity", "Pick Clarity",
     detail::parameters(
         230.0F, 3200.0F, 1.0F, 0.15F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-28.0F, 1.8F, 20.0F, 130.0F, 0.0F, 6.0F),
          detail::band(-26.0F, 2.4F, 8.0F, 90.0F, 0.0F, 5.0F),
          detail::band(-27.0F, 2.2F, 2.5F, 80.0F, 0.0F, 4.0F,
                       MultibandDetector::Peak)},
         0.0F, 0.0F)},
    {"long-sustain", "Long Sustain",
     detail::parameters(
         170.0F, 2600.0F, 1.0F, 0.10F,
         MultibandCrossoverSlope::TwelveDbPerOctave,
         {detail::band(-34.0F, 3.0F, 18.0F, 300.0F, 1.0F, 7.0F),
          detail::band(-32.0F, 3.5F, 14.0F, 280.0F, 1.0F, 7.0F),
          detail::band(-30.0F, 2.5F, 10.0F, 220.0F, 0.0F, 6.0F)},
         0.0F, 0.0F)},
    {"slap-headroom", "Slap Headroom",
     detail::parameters(
         190.0F, 3500.0F, 1.0F, 0.25F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-32.0F, 3.0F, 18.0F, 115.0F, -0.5F, 5.0F),
          detail::band(-29.0F, 2.3F, 8.0F, 100.0F, 0.0F, 5.0F),
          detail::band(-28.0F, 2.0F, 3.0F, 80.0F, 0.0F, 4.0F,
                       MultibandDetector::Peak)},
         -0.5F, 0.0F)},
    {"smooth-support", "Smooth Support",
     detail::parameters(
         210.0F, 3000.0F, 0.85F, 0.20F,
         MultibandCrossoverSlope::TwelveDbPerOctave,
         {detail::band(-27.0F, 2.2F, 40.0F, 240.0F, 0.0F, 8.0F),
          detail::band(-26.0F, 2.0F, 35.0F, 250.0F, 0.0F, 8.0F),
          detail::band(-25.0F, 1.8F, 30.0F, 220.0F, 0.0F, 7.0F)},
         0.0F, 0.0F)},
    {"bright-attack", "Bright Attack",
     detail::parameters(
         250.0F, 3800.0F, 1.0F, 0.0F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-28.0F, 2.0F, 28.0F, 130.0F, 0.0F, 6.0F),
          detail::band(-26.0F, 2.0F, 10.0F, 95.0F, 0.0F, 5.0F),
          detail::band(-28.0F, 2.2F, 1.5F, 85.0F, 0.0F, 4.0F,
                       MultibandDetector::Peak)},
         0.0F, 0.0F)},
    {"parallel-density", "Parallel Density",
     detail::parameters(
         160.0F, 2400.0F, 0.68F, 0.45F,
         MultibandCrossoverSlope::TwentyFourDbPerOctave,
         {detail::band(-36.0F, 4.0F, 8.0F, 95.0F, 1.5F, 4.0F),
          detail::band(-34.0F, 4.2F, 6.0F, 80.0F, 1.0F, 4.0F),
          detail::band(-31.0F, 3.2F, 3.0F, 70.0F, 0.5F, 3.0F)},
         -0.5F, 0.0F)},
}};

static_assert([] {
    for (const auto& profile : kProfiles) {
        if (!detail::bounded(profile.parameters)) {
            return false;
        }
    }
    return true;
}(), "multiband compressor profiles must stay within project bounds");

[[nodiscard]] constexpr const auto& profiles() noexcept {
    return kProfiles;
}

[[nodiscard]] constexpr std::optional<MultibandCompressorProfile>
profile_at(std::size_t index) noexcept {
    if (index >= kProfiles.size()) {
        return std::nullopt;
    }
    return kProfiles[index];
}

} // namespace multiband_compressor_profiles
} // namespace tabletfx
