#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"
#include "tabletfx/effects/multiband_compressor_profiles.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <iterator>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace tabletfx::audio::linux_jack {

inline constexpr std::array<std::string_view, 2U> kCaptureInputKeys{
    "jack/capture/channel-0", "jack/capture/channel-1"};

// Apply one existing Multifx MBC snapshot to one explicitly selected stage.
// Scene changes are local to that scene and preserve its enabled override and
// every other stage override. The full candidate is validated before commit.
[[nodiscard]] inline bool apply_multiband_compressor_profile(
    preset::PresetDocument& document, const std::string_view scene_id,
    const std::string_view stage_id, const std::string_view profile_id,
    std::string& error) {
    error.clear();
    const auto profile = std::find_if(
        multiband_compressor_profiles::profiles().begin(),
        multiband_compressor_profiles::profiles().end(),
        [profile_id](const MultibandCompressorProfile& item) {
            return item.id == profile_id;
        });
    if (profile == multiband_compressor_profiles::profiles().end()) {
        error = "unknown project MBC profile ID";
        return false;
    }

    static constexpr std::array<std::string_view, 38U> kParameterIds{
        "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
        "auto_attack_release", "low_threshold_db", "low_ratio",
        "low_knee_db", "low_attack_ms", "low_release_ms", "low_level_db",
        "low_detector", "low_muted", "mid_threshold_db", "mid_ratio",
        "mid_knee_db", "mid_attack_ms", "mid_release_ms", "mid_level_db",
        "mid_detector", "mid_muted", "high_threshold_db", "high_ratio",
        "high_knee_db", "high_attack_ms", "high_release_ms", "high_level_db",
        "high_detector", "high_muted", "output_level_db", "balance_percent",
        "bypass_mode", "cross_band_link", "low_band_audio_high_pass",
        "peak_maximize", "mix", "low_harmonic_mode", "mid_harmonic_mode",
        "high_harmonic_mode"};
    const auto values = multiband_compressor_profiles::browser_parameter_values(
        profile->parameters);
    const auto parameter_type = [](const std::size_t index) noexcept {
        switch (index) {
            case 2U:
            case 10U:
            case 18U:
            case 26U:
            case 30U:
            case 35U:
            case 36U:
            case 37U:
                return preset::ParameterType::choice;
            case 3U:
            case 11U:
            case 19U:
            case 27U:
            case 32U:
            case 33U:
                return preset::ParameterType::boolean;
            default:
                return preset::ParameterType::number;
        }
    };
    const auto parameter_value = [&values, &parameter_type](const std::size_t index)
        -> preset::ParameterValue {
        const float value = values[index];
        if (index == 2U) {
            return std::string(value < 0.5F
                ? "12db-per-octave" : "24db-per-octave");
        }
        if (index == 10U || index == 18U || index == 26U) {
            return std::string(value < 0.5F ? "peak" : "rms");
        }
        if (index == 30U) {
            return std::string(value < 0.5F ? "thru" : "mute");
        }
        if (index >= 35U) {
            constexpr std::array<std::string_view, 3U> kHarmonicModes{
                "clean", "dist2", "dist3"};
            const auto mode = static_cast<std::size_t>(value);
            return mode < kHarmonicModes.size()
                ? std::string(kHarmonicModes[mode]) : std::string{};
        }
        if (parameter_type(index) == preset::ParameterType::boolean) {
            return value >= 0.5F;
        }
        return static_cast<double>(value);
    };

    auto candidate = document;
    const auto stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const preset::Stage& item) { return item.id == stage_id; });
    if (stage == candidate.stages.end() ||
        stage->effect_id != "multiband-compressor" ||
        stage->effect_version != 2U ||
        stage->parameters.size() != kParameterIds.size()) {
        error = "MBC profile target must be one complete v2 Multiband Compressor stage";
        return false;
    }
    for (std::size_t index = 0U; index < kParameterIds.size(); ++index) {
        const auto parameter = std::find_if(
            stage->parameters.begin(), stage->parameters.end(),
            [index](const preset::Parameter& item) {
                return item.id == kParameterIds[index];
            });
        if (parameter == stage->parameters.end() ||
            parameter->type != parameter_type(index)) {
            error = "MBC profile target has an incomplete or mismatched parameter set";
            return false;
        }
    }

    std::vector<preset::Parameter>* destination = &stage->parameters;
    if (!scene_id.empty()) {
        const auto scene = std::find_if(
            candidate.scenes.begin(), candidate.scenes.end(),
            [scene_id](const preset::Scene& item) { return item.id == scene_id; });
        if (scene == candidate.scenes.end()) {
            error = "MBC profile target scene does not exist";
            return false;
        }
        auto override_value = std::find_if(
            scene->overrides.begin(), scene->overrides.end(),
            [stage_id](const preset::SceneOverride& item) {
                return item.stage_id == stage_id;
            });
        if (override_value == scene->overrides.end()) {
            scene->overrides.push_back(
                preset::SceneOverride{std::string(stage_id), std::nullopt, {}});
            override_value = std::prev(scene->overrides.end());
        }
        destination = &override_value->parameters;
    }

    for (std::size_t index = 0U; index < kParameterIds.size(); ++index) {
        preset::Parameter replacement{
            std::string(kParameterIds[index]), parameter_type(index),
            parameter_value(index)};
        auto existing = std::find_if(
            destination->begin(), destination->end(),
            [&replacement](const preset::Parameter& item) {
                return item.id == replacement.id;
            });
        if (existing == destination->end()) {
            destination->push_back(std::move(replacement));
        } else {
            if (existing->type != replacement.type) {
                error = "MBC profile override has a mismatched parameter type";
                return false;
            }
            *existing = std::move(replacement);
        }
    }
    if (!preset::validate(candidate, error)) return false;
    document = std::move(candidate);
    error.clear();
    return true;
}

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

[[nodiscard]] inline bool add_input_calibration_from_recording(
    input_calibration::ProfileStore& profiles,
    const tabletfx::AudioBuffer& recording,
    const double expected_frequency_hz, const double reference_level_dbu,
    const input_calibration::ReferenceSource reference_source,
    const std::span<const std::string> capture_port_names,
    std::vector<input_calibration::Measurement>& measurements,
    std::string& error) {
    if (capture_port_names.empty() ||
        capture_port_names.size() > kCaptureInputKeys.size() ||
        recording.channels < capture_port_names.size()) {
        error = "reference recording must include one channel per selected JACK capture port";
        return false;
    }

    auto updated_profiles = profiles;
    std::vector<input_calibration::Measurement> updated_measurements;
    updated_measurements.reserve(capture_port_names.size());
    for (std::size_t channel = 0U; channel < capture_port_names.size(); ++channel) {
        if (capture_port_names[channel].empty()) {
            error = "selected JACK capture port name is empty";
            return false;
        }
        input_calibration::Profile profile;
        input_calibration::Measurement measurement;
        double full_scale_reference_db_u = 0.0;
        if (!input_calibration::make_profile_from_reference_tone(
                recording, channel, expected_frequency_hz,
                capture_port_names[channel], kCaptureInputKeys[channel],
                reference_level_dbu, reference_source, profile, measurement,
                full_scale_reference_db_u, error) ||
            !updated_profiles.upsert(profile, error)) {
            return false;
        }
        updated_measurements.push_back(measurement);
    }

    profiles = std::move(updated_profiles);
    measurements = std::move(updated_measurements);
    error.clear();
    return true;
}

// Build a live Cabinet IR replacement from the saved base document while
// retaining the currently active scene. The attachment helper transactionally
// rewrites the Cabinet IR reference in the base and every scene override.
[[nodiscard]] inline bool prepare_cabinet_ir_selection(
    const CabinetIrLibraryScan& library,
    const CabinetIrLibraryEntry& selected_entry,
    const preset::PresetDocument& base_document,
    const std::string_view active_scene,
    const std::filesystem::path& preset_asset_root,
    preset::PresetDocument& candidate,
    std::string& candidate_scene,
    std::string& error) {
    if (!active_scene.empty()) {
        const auto scene = std::find_if(
            base_document.scenes.begin(), base_document.scenes.end(),
            [active_scene](const auto& item) { return item.id == active_scene; });
        if (scene == base_document.scenes.end()) {
            error = "active scene is not present in the base preset";
            return false;
        }
    }
    auto replacement = base_document;
    const auto attached = attach_cabinet_ir_library_entry(
        library, selected_entry, replacement, preset_asset_root);
    if (!attached.committed) {
        error = attached.error;
        return false;
    }
    candidate = std::move(replacement);
    candidate_scene.assign(active_scene);
    error.clear();
    return true;
}

} // namespace tabletfx::audio::linux_jack
