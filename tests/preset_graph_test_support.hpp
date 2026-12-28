#pragma once

#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/wav.hpp"

#include <array>
#include <cmath>
#include <filesystem>
#include <string>
#include <string_view>
#include <utility>

namespace maximum_graph_test {

using tabletfx::audio::preset::ChannelLayout;
using tabletfx::audio::preset::AssetKind;
using tabletfx::audio::preset::AssetProvenance;
using tabletfx::audio::preset::AssetRef;
using tabletfx::audio::preset::Parameter;
using tabletfx::audio::preset::ParameterType;
using tabletfx::audio::preset::PresetDocument;
using tabletfx::audio::preset::QualityProfile;
using tabletfx::audio::preset::Scene;
using tabletfx::audio::preset::SceneOverride;
using tabletfx::audio::preset::Stage;

inline constexpr std::size_t kBlockFrames = 128U;
inline constexpr std::size_t kChannels = 2U;
inline constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
inline constexpr std::string_view kEffectOffScene = "scene.dattorro-off";

inline const std::array<std::string_view, 18U> kMaximumGraphEffects{
    "clean-boost", tabletfx::GruntBoost::kStableId, "compressor", "delay",
    "dattorro-reverb", "envelope-wah", "guitar-graphic-eq", "clean-boost",
    "compressor", "delay", "dattorro-reverb", "envelope-wah",
    "tone-tilt", "clean-boost", "clean-boost", "clean-boost", "clean-boost", "clean-boost"};

inline Parameter number(std::string id, const double value) {
    return Parameter{std::move(id), ParameterType::number, value};
}

inline Parameter choice(std::string id, std::string value) {
    return Parameter{std::move(id), ParameterType::choice, std::move(value)};
}

inline PresetDocument make_document(std::string id,
                                    const double first_boost_db) {
    PresetDocument result;
    result.id = std::move(id);
    result.name = "Maximum supported preset graph test";
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages.reserve(kMaximumGraphEffects.size());

    for (std::size_t index = 0U; index < kMaximumGraphEffects.size(); ++index) {
        Stage stage;
        stage.id = "stage.slot." + std::to_string(index);
        stage.effect_id = std::string(kMaximumGraphEffects[index]);
        stage.effect_version = 1U;
        stage.enabled = true;
        if (index == 0U) {
            stage.parameters.push_back(number("gain_db", first_boost_db));
        } else if (stage.effect_id == "clean-boost" ||
                   stage.effect_id == tabletfx::GruntBoost::kStableId) {
            stage.parameters.push_back(number("gain_db", 0.0));
        } else if (stage.effect_id == "delay") {
            stage.parameters = {
                number("time_ms", 180.0), number("feedback", 0.18),
                number("mix", 0.12)};
        } else if (stage.effect_id == "dattorro-reverb") {
            stage.parameters = {
                choice("mode", "room"), number("time_seconds", 0.8),
                number("predelay_ms", 8.0), number("color_percent", 40.0),
                number("mix_percent", 12.0)};
        } else if (stage.effect_id == "tone-tilt") {
            stage.parameters = {number("gain_db", 0.0)};
        }
        result.stages.push_back(std::move(stage));
    }

    Scene effect_off;
    effect_off.id = std::string(kEffectOffScene);
    effect_off.name = "Dattorro bypass regression";
    effect_off.overrides.push_back(
        SceneOverride{"stage.slot.4", false, {}});
    result.scenes.push_back(std::move(effect_off));
    return result;
}

inline PresetDocument make_nine_nam_slot_document(
    std::string id, const std::filesystem::path& model_path) {
    using tabletfx::audio::preset::Quality;
    using tabletfx::audio::preset::SceneOverride;

    PresetDocument result;
    result.id = std::move(id);
    result.name = "Nine NAM slots and four pedal slots";
    result.revision = 1U;
    result.routing = {ChannelLayout::stereo, ChannelLayout::stereo};
    result.tempo = {120.0, false};
    result.quality = Quality{QualityProfile::balanced, 1U};
    result.stages.reserve(13U);
    for (std::size_t slot = 1U; slot <= 9U; ++slot) {
        result.stages.push_back(Stage{
            "stage.nam.slot." + std::to_string(slot), "nam-amp", 1U,
            slot == 1U,
            {Parameter{"model", ParameterType::asset,
                       std::string{"asset.capture"}},
             Parameter{"input_compensation_db", ParameterType::number, 0.0},
             Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0}}});
    }
    result.stages.push_back(
        Stage{"stage.pedal.wah", "envelope-wah", 1U, true, {}});
    result.stages.push_back(
        Stage{"stage.pedal.compressor", "compressor", 1U, true, {}});
    result.stages.push_back(
        Stage{"stage.pedal.graphic-eq", "guitar-graphic-eq", 1U, true, {}});
    result.stages.push_back(Stage{
        "stage.pedal.clean-boost", "clean-boost", 1U, true,
        {Parameter{"gain_db", ParameterType::number, 0.0}}});

    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    result.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, model_path.filename().string(),
        inspection.file_sha256,
        AssetProvenance{"repository-local A2 test fixture",
                        "fixture terms remain external",
                        "NeuralAmpModelerCore example_models/A2.nam"}});
    for (std::size_t slot = 2U; slot <= 9U; ++slot) {
        Scene scene;
        scene.id = "scene.nam.slot." + std::to_string(slot);
        scene.name = "NAM slot " + std::to_string(slot);
        scene.overrides.push_back(SceneOverride{
            "stage.nam.slot.1", false, {}});
        scene.overrides.push_back(SceneOverride{
            "stage.nam.slot." + std::to_string(slot), true, {}});
        result.scenes.push_back(std::move(scene));
    }
    return result;
}

inline tabletfx::AudioBuffer read_reference_guitar() {
#ifndef TABLETFX_SOURCE_DIR
#error "Preset graph tests require TABLETFX_SOURCE_DIR"
#else
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    return tabletfx::read_wav(
        root / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
              "directinput/directinput_01.wav");
#endif
}

inline double block_rms(const tabletfx::AudioBuffer& audio,
                        const std::size_t first_frame,
                        const std::size_t frames) noexcept {
    if (audio.channels != kChannels || first_frame + frames > audio.frames()) {
        return 0.0;
    }
    double square_sum = 0.0;
    for (std::size_t frame = first_frame; frame < first_frame + frames; ++frame) {
        for (std::size_t channel = 0U; channel < kChannels; ++channel) {
            const double sample = audio.interleaved[frame * kChannels + channel];
            square_sum += sample * sample;
        }
    }
    return std::sqrt(square_sum / static_cast<double>(frames * kChannels));
}

inline std::size_t find_active_window(const tabletfx::AudioBuffer& audio,
                                      const std::size_t block_count,
                                      const double minimum_rms = 0.0005) noexcept {
    if (audio.sample_rate != 48000U || audio.channels != kChannels ||
        block_count == 0U || block_count * kBlockFrames > audio.frames()) {
        return audio.frames();
    }
    const std::size_t required_frames = block_count * kBlockFrames;
    for (std::size_t start = 0U;
         start + required_frames <= audio.frames(); start += kBlockFrames) {
        bool active = true;
        for (std::size_t block = 0U; block < block_count; ++block) {
            if (block_rms(audio, start + block * kBlockFrames, kBlockFrames) <
                minimum_rms) {
                active = false;
                break;
            }
        }
        if (active) return start;
    }
    return audio.frames();
}

} // namespace maximum_graph_test
