#pragma once

#include "tabletfx/effects/guitar_graphic_eq.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx::effects {

enum class GuitarGraphicEQVoice : std::uint8_t {
    Flat,
    MidPush,
    TightRhythm,
    WarmLead,
    Scoop,
    BrightClean,
    TameBite,
    Hollowbody,
};

struct GuitarGraphicEQVoicePreset {
    GuitarGraphicEQVoice voice;
    std::string_view id;
    std::string_view name;
    std::array<float, 7> gains_db;
};

// Project-authored comparison curves using source-derived numeric values from
// the pinned ToneGrid GraphicEqProcessor.h snapshot. The bank targets only
// the seven-band layout. DSP and integration are independently implemented;
// this provenance does not assert a separate license classification for the
// numeric vectors. No ToneGrid source code or preset file is copied.
inline constexpr std::array<GuitarGraphicEQVoicePreset, 8>
    kGuitarGraphicEQVoicePresets{{
        {GuitarGraphicEQVoice::Flat, "flat", "Flat",
         {{0, 0, 0, 0, 0, 0, 0}}},
        {GuitarGraphicEQVoice::MidPush, "mid-push", "Mid push",
         {{-2, -1, 1, 4, 2, 0, -1}}},
        {GuitarGraphicEQVoice::TightRhythm, "tight-rhythm", "Tight rhythm",
         {{-6, -3, 0, 1, 2, 1, -2}}},
        {GuitarGraphicEQVoice::WarmLead, "warm-lead", "Warm lead",
         {{0, 1, 2, 3, 1, -2, -4}}},
        {GuitarGraphicEQVoice::Scoop, "scoop", "Scoop",
         {{2, 1, -2, -4, -2, 1, 2}}},
        {GuitarGraphicEQVoice::BrightClean, "bright-clean", "Bright clean",
         {{-2, -1, 0, 0, 1, 2, 3}}},
        {GuitarGraphicEQVoice::TameBite, "tame-bite", "Tame bite",
         {{0, 0, 1, 1, 0, -3, -5}}},
        {GuitarGraphicEQVoice::Hollowbody, "hollowbody", "Hollowbody",
         {{-5, -3, -1, 1, 2, 1, -1}}},
    }};

[[nodiscard]] constexpr std::span<const GuitarGraphicEQVoicePreset>
guitar_graphic_eq_voice_presets() noexcept {
    return kGuitarGraphicEQVoicePresets;
}

[[nodiscard]] inline bool apply_guitar_graphic_eq_voice(
    GuitarGraphicEQ& eq, GuitarGraphicEQVoice voice,
    bool smooth = true) noexcept {
    const auto index = static_cast<std::size_t>(voice);
    if (index >= kGuitarGraphicEQVoicePresets.size() ||
        kGuitarGraphicEQVoicePresets[index].voice != voice) {
        return false;
    }

    GuitarGraphicEQParameters parameters;
    parameters.layout = GuitarGraphicEQLayout::SevenBand;
    parameters.bandwidth_mode = GuitarGraphicEQBandwidthMode::ConstantQ;
    parameters.outer_band_mode = GuitarGraphicEQOuterBandMode::Peaking;
    parameters.master_q = 1.0F;
    for (std::size_t band = 0; band <
         kGuitarGraphicEQVoicePresets[index].gains_db.size(); ++band) {
        parameters.gains_db[band] =
            kGuitarGraphicEQVoicePresets[index].gains_db[band];
    }
    eq.set_parameters(parameters, smooth);
    return true;
}

} // namespace tabletfx::effects
