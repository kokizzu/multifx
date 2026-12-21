#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/wasapi_backend.hpp"
#include "tabletfx/effects/multiband_compressor_profiles.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <filesystem>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <utility>

namespace tabletfx::audio::preset_host {

inline constexpr std::string_view kWasapiCaptureChannelZeroInputKey =
    "wasapi/capture/channel-0";

// Project-authored MBC profile snapshots follow the saved graph's typed 38
// parameter schema. They are built on the control thread and never enter the
// real-time callback as a profile object.
inline std::array<preset::Parameter,
                  multiband_compressor_profiles::kBrowserParameterValueCount>
multiband_profile_parameter_snapshot(
    const MultibandCompressorParameters& parameters) {
    using multiband_compressor_profiles::browser_parameter_values;
    using multiband_compressor_profiles::kBrowserParameterValueCount;
    constexpr std::array<std::string_view, kBrowserParameterValueCount> ids{
        "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
        "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
        "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
        "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
        "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
        "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
        "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
        "high_muted", "output_level_db", "balance_percent", "bypass_mode",
        "cross_band_link", "low_band_audio_high_pass", "peak_maximize", "mix",
        "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
    const auto values = browser_parameter_values(parameters);
    std::array<preset::Parameter, kBrowserParameterValueCount> result{};
    for (std::size_t index = 0U; index < result.size(); ++index) {
        auto& parameter = result[index];
        parameter.id.assign(ids[index]);
        if (index == 2U) {
            parameter.type = preset::ParameterType::choice;
            parameter.value = values[index] == 0.0F
                ? std::string{"12db-per-octave"}
                : std::string{"24db-per-octave"};
        } else if (index == 3U || index == 11U || index == 19U ||
                   index == 27U || index == 32U || index == 33U) {
            parameter.type = preset::ParameterType::boolean;
            parameter.value = values[index] != 0.0F;
        } else if (index == 10U || index == 18U || index == 26U) {
            parameter.type = preset::ParameterType::choice;
            parameter.value = values[index] == 0.0F
                ? std::string{"peak"} : std::string{"rms"};
        } else if (index == 30U) {
            parameter.type = preset::ParameterType::choice;
            parameter.value = values[index] == 0.0F
                ? std::string{"thru"} : std::string{"mute"};
        } else if (index >= 35U) {
            parameter.type = preset::ParameterType::choice;
            const auto mode = static_cast<unsigned>(values[index]);
            parameter.value = mode == 1U ? std::string{"dist2"}
                : mode == 2U ? std::string{"dist3"}
                             : std::string{"clean"};
        } else {
            parameter.type = preset::ParameterType::number;
            parameter.value = static_cast<double>(values[index]);
        }
    }
    return result;
}

// Apply the next project-authored MBC snapshot to the selected scene (or base
// graph) as one transaction. Exactly one supported MBC stage is required.
// Parameter documents, strings, and validation stay on the host control path;
// the caller uses the existing prepared graph handoff to make the change.
inline bool cycle_multiband_compressor_profile(
    preset::PresetDocument& document, const std::string_view scene_id,
    std::string& selected_profile_id, std::string& error) {
    using multiband_compressor_profiles::profile_at;
    using multiband_compressor_profiles::profiles;
    using preset::Parameter;
    using preset::ParameterType;
    using preset::SceneOverride;

    selected_profile_id.clear();
    error.clear();
    std::size_t mbc_index = document.stages.size();
    std::size_t mbc_count = 0U;
    for (std::size_t index = 0U; index < document.stages.size(); ++index) {
        if (document.stages[index].effect_id == "multiband-compressor") {
            mbc_index = index;
            ++mbc_count;
        }
    }
    if (mbc_count != 1U) {
        error = "MBC profile selection requires exactly one multiband-compressor stage";
        return false;
    }

    const auto& mbc_stage = document.stages[mbc_index];
    if (mbc_stage.effect_version != 2U || mbc_stage.parameters.size() !=
                                              multiband_compressor_profiles::
                                                  kBrowserParameterValueCount) {
        error = "MBC profile selection requires one complete supported v2 stage";
        return false;
    }
    const auto canonical_parameters =
        multiband_profile_parameter_snapshot(profiles().front().parameters);
    for (const auto& expected : canonical_parameters) {
        const auto found = std::find_if(
            mbc_stage.parameters.begin(), mbc_stage.parameters.end(),
            [&expected](const Parameter& item) { return item.id == expected.id; });
        if (found == mbc_stage.parameters.end() || found->type != expected.type ||
            std::count_if(mbc_stage.parameters.begin(), mbc_stage.parameters.end(),
                          [&expected](const Parameter& item) {
                              return item.id == expected.id;
                          }) != 1) {
            error = "MBC profile selection requires all 38 unique supported parameters";
            return false;
        }
    }

    const preset::Scene* scene = nullptr;
    const SceneOverride* active_override = nullptr;
    if (!scene_id.empty()) {
        const auto scene_found = std::find_if(
            document.scenes.begin(), document.scenes.end(),
            [scene_id](const preset::Scene& item) { return item.id == scene_id; });
        if (scene_found == document.scenes.end()) {
            error = "MBC profile selection refers to an unknown scene";
            return false;
        }
        scene = &*scene_found;
        const auto override_found = std::find_if(
            scene->overrides.begin(), scene->overrides.end(),
            [&mbc_stage](const SceneOverride& item) {
                return item.stage_id == mbc_stage.id;
            });
        if (override_found != scene->overrides.end()) {
            active_override = &*override_found;
        }
    }

    const auto current_parameter = [&](const std::string_view id) -> const Parameter* {
        if (active_override != nullptr) {
            const auto override_parameter = std::find_if(
                active_override->parameters.begin(), active_override->parameters.end(),
                [id](const Parameter& item) { return item.id == id; });
            if (override_parameter != active_override->parameters.end()) {
                return &*override_parameter;
            }
        }
        const auto base_parameter = std::find_if(
            mbc_stage.parameters.begin(), mbc_stage.parameters.end(),
            [id](const Parameter& item) { return item.id == id; });
        return base_parameter == mbc_stage.parameters.end() ? nullptr : &*base_parameter;
    };

    std::optional<std::size_t> current_profile_index;
    for (std::size_t index = 0U; index < profiles().size(); ++index) {
        const auto profile = profile_at(index);
        if (!profile.has_value()) continue;
        const auto expected = multiband_profile_parameter_snapshot(
            profile->parameters);
        const bool matches = std::all_of(
            expected.begin(), expected.end(), [&](const Parameter& value) {
                const Parameter* current = current_parameter(value.id);
                if (current == nullptr || current->type != value.type) return false;
                if (value.type != ParameterType::number) {
                    return current->value == value.value;
                }
                const double* current_number = std::get_if<double>(&current->value);
                const double* expected_number = std::get_if<double>(&value.value);
                // Profile constants originate as float DSP parameters while
                // saved JSON commonly round-trips their short decimal forms
                // as doubles (for example 0.85 versus 0.8500000238).
                return current_number != nullptr && expected_number != nullptr &&
                       std::abs(*current_number - *expected_number) <= 1.0e-7;
            });
        if (matches) {
            current_profile_index = index;
            break;
        }
    }

    const std::size_t next_index = current_profile_index.has_value()
        ? (*current_profile_index + 1U) % profiles().size() : 0U;
    const auto next_profile = profile_at(next_index);
    if (!next_profile.has_value()) {
        error = "project MBC profile bank does not contain the next entry";
        return false;
    }
    const auto next_parameters =
        multiband_profile_parameter_snapshot(next_profile->parameters);

    preset::PresetDocument candidate = document;
    if (scene_id.empty()) {
        candidate.stages[mbc_index].parameters.assign(
            next_parameters.begin(), next_parameters.end());
    } else {
        auto candidate_scene = std::find_if(
            candidate.scenes.begin(), candidate.scenes.end(),
            [scene_id](const preset::Scene& item) { return item.id == scene_id; });
        if (candidate_scene == candidate.scenes.end()) {
            error = "MBC profile selection refers to an unknown scene";
            return false;
        }
        auto candidate_override = std::find_if(
            candidate_scene->overrides.begin(), candidate_scene->overrides.end(),
            [&mbc_stage](const SceneOverride& item) {
                return item.stage_id == mbc_stage.id;
            });
        if (candidate_override == candidate_scene->overrides.end()) {
            candidate_scene->overrides.push_back(SceneOverride{
                mbc_stage.id, std::nullopt,
                std::vector<Parameter>(next_parameters.begin(), next_parameters.end())});
        } else {
            candidate_override->parameters.assign(
                next_parameters.begin(), next_parameters.end());
        }
    }
    if (!preset::validate(candidate, error)) return false;
    document = std::move(candidate);
    selected_profile_id.assign(next_profile->id);
    error.clear();
    return true;
}

// Resolve only on the host control thread. WASAPI's opaque endpoint ID is not
// logged or sent to the callback; missing identity/profile stays neutral.
inline std::optional<double> input_calibration_reference_for_capture(
    const input_calibration::ProfileStore& profiles,
    const WasapiRuntimeInfo& runtime) {
    const std::string_view endpoint = runtime.capture_endpoint_identity();
    if (endpoint.empty()) return std::nullopt;
    return input_calibration::full_scale_reference_db_u(
        profiles, endpoint, kWasapiCaptureChannelZeroInputKey);
}

inline bool add_wasapi_input_calibration_from_recording(
    input_calibration::ProfileStore& profiles,
    const WasapiRuntimeInfo& runtime, const AudioBuffer& recording,
    const std::size_t recording_channel,
    const double expected_frequency_hz, const double reference_level_dbu,
    const input_calibration::ReferenceSource reference_source,
    input_calibration::Measurement& measurement,
    double& full_scale_reference_db_u, std::string& error) {
    const auto endpoint = runtime.capture_endpoint_identity();
    if (endpoint.empty()) {
        error = "opened WASAPI capture endpoint has no usable identity";
        return false;
    }

    input_calibration::Profile profile;
    input_calibration::Measurement measured;
    double full_scale = 0.0;
    if (!input_calibration::make_profile_from_reference_tone(
            recording, recording_channel, expected_frequency_hz, endpoint,
            kWasapiCaptureChannelZeroInputKey, reference_level_dbu,
            reference_source, profile, measured, full_scale, error) ||
        !profiles.upsert(profile, error)) {
        return false;
    }
    measurement = measured;
    full_scale_reference_db_u = full_scale;
    error.clear();
    return true;
}

inline std::optional<std::pair<double, double>> supported_parameter_range(
    const preset::Stage& stage, const std::string_view parameter_id) noexcept {
    if (stage.effect_id == "clean-boost" && parameter_id == "gain_db") {
        return std::pair{0.0, 24.0};
    }
    if (stage.effect_id == "tone-tilt" && parameter_id == "gain_db") {
        return std::pair{-6.0, 6.0};
    }
    if (stage.effect_id == "compressor") {
        if (parameter_id == "threshold_db") return std::pair{-60.0, 0.0};
        if (parameter_id == "ratio") return std::pair{1.0, 20.0};
        if (parameter_id == "knee_db") return std::pair{0.0, 18.0};
        if (parameter_id == "attack_ms") return std::pair{0.1, 200.0};
        if (parameter_id == "release_ms") return std::pair{5.0, 2000.0};
        if (parameter_id == "makeup_db") return std::pair{-12.0, 18.0};
        if (parameter_id == "mix") return std::pair{0.0, 1.0};
    }
    if (stage.effect_id == "delay") {
        if (parameter_id == "time_ms") return std::pair{1.0, 2000.0};
        if (parameter_id == "feedback") return std::pair{0.0, 0.95};
        if (parameter_id == "mix") return std::pair{0.0, 1.0};
    }
    if (stage.effect_id == "dattorro-reverb") {
        if (parameter_id == "time_seconds") return std::pair{0.2, 10.0};
        if (parameter_id == "predelay_ms") return std::pair{0.0, 100.0};
        if (parameter_id == "color_percent") return std::pair{0.0, 100.0};
        if (parameter_id == "mix_percent") return std::pair{0.0, 100.0};
    }
    if (stage.effect_id == "envelope-wah") {
        if (parameter_id == "sensitivity") return std::pair{0.0, 1.0};
        if (parameter_id == "minimum_hz") return std::pair{20.0, 5000.0};
        if (parameter_id == "maximum_hz") return std::pair{20.0, 30000.0};
        if (parameter_id == "resonance_q") return std::pair{0.7, 10.0};
        if (parameter_id == "level_db") return std::pair{-24.0, 12.0};
        if (parameter_id == "attack_ms") return std::pair{0.0, 2000.0};
        if (parameter_id == "release_ms") return std::pair{0.0, 5000.0};
        if (parameter_id == "smoothing_ms") return std::pair{0.0, 1000.0};
    }
    if (stage.effect_id == "guitar-graphic-eq") {
        if (parameter_id == "master_q") return std::pair{0.25, 4.0};
        constexpr std::array<std::string_view, 10U> band_parameters{
            "band_1_db", "band_2_db", "band_3_db", "band_4_db",
            "band_5_db", "band_6_db", "band_7_db", "band_8_db",
            "band_9_db", "band_10_db"};
        if (std::find(band_parameters.begin(), band_parameters.end(),
                      parameter_id) != band_parameters.end()) {
            return std::pair{-12.0, 12.0};
        }
    }
    if (stage.effect_id == "nam-amp" &&
        parameter_id == "input_compensation_db") {
        return std::pair{-24.0, 24.0};
    }
    if (stage.effect_id == "nam-amp" &&
        parameter_id == "tone_tilt_gain_db") {
        return std::pair{-6.0, 6.0};
    }
    return std::nullopt;
}

inline std::span<const std::string_view> supported_choice_values(
    const preset::Stage& stage, const std::string_view parameter_id) noexcept {
    static constexpr std::array<std::string_view, 3U> dattorro_modes{
        "room", "plate", "large"};
    static constexpr std::array<std::string_view, 2U> wah_directions{
        "up", "down"};
    static constexpr std::array<std::string_view, 3U> wah_filter_modes{
        "lowpass", "bandpass", "highpass"};
    static constexpr std::array<std::string_view, 9U> wah_voicings{
        "custom", "classic-funk", "soft-soul", "fast-quack", "wide-sweep",
        "dark-vowel", "reverse-funk", "single-coils", "humbuckers"};
    static constexpr std::array<std::string_view, 3U> graphic_eq_layouts{
        "five", "seven", "ten"};
    static constexpr std::array<std::string_view, 2U> graphic_eq_bandwidth_modes{
        "constant", "variable"};
    static constexpr std::array<std::string_view, 2U> graphic_eq_outer_band_modes{
        "peaking", "shelving"};

    if (stage.effect_id == "dattorro-reverb" && parameter_id == "mode") {
        return dattorro_modes;
    }
    if (stage.effect_id == "envelope-wah") {
        if (parameter_id == "direction") return wah_directions;
        if (parameter_id == "filter_mode") return wah_filter_modes;
        if (parameter_id == "voicing") return wah_voicings;
    }
    if (stage.effect_id == "guitar-graphic-eq") {
        if (parameter_id == "layout") return graphic_eq_layouts;
        if (parameter_id == "bandwidth_mode") return graphic_eq_bandwidth_modes;
        if (parameter_id == "outer_band_mode") return graphic_eq_outer_band_modes;
    }
    return {};
}

inline bool numeric_parameter_value_supported(
    const preset::Stage& stage, const std::string_view parameter_id,
    const double value) noexcept {
    const auto range = supported_parameter_range(stage, parameter_id);
    return range.has_value() && std::isfinite(value) &&
           value >= range->first && value <= range->second;
}

inline bool choice_parameter_value_supported(
    const preset::Stage& stage, const std::string_view parameter_id,
    const std::string_view value) noexcept {
    const auto choices = supported_choice_values(stage, parameter_id);
    return std::find(choices.begin(), choices.end(), value) != choices.end();
}

inline bool asset_root_for_preset(const std::filesystem::path& preset_path,
                                  std::filesystem::path& asset_root,
                                  std::string& error) {
    error.clear();
    if (preset_path.empty() || preset_path.filename().empty()) {
        error = "preset path must name a file";
        return false;
    }
    std::error_code filesystem_error;
    auto parent = preset_path.parent_path();
    if (parent.empty()) {
        parent = std::filesystem::current_path(filesystem_error);
        if (filesystem_error) {
            error = "could not resolve current directory for preset asset root: " +
                    filesystem_error.message();
            return false;
        }
    }
    asset_root = std::filesystem::weakly_canonical(parent, filesystem_error);
    if (filesystem_error) {
        error = "could not resolve preset asset root: " +
                filesystem_error.message();
        asset_root.clear();
        return false;
    }
    return true;
}

inline bool validate_asset_save_as_destination(
    const std::filesystem::path& source,
    const std::filesystem::path& destination,
    const preset::PresetDocument& document, std::string& error) {
    error.clear();
    if (document.assets.empty()) return true;

    std::filesystem::path source_root;
    if (!asset_root_for_preset(source, source_root, error)) return false;
    std::filesystem::path destination_root;
    if (!asset_root_for_preset(destination, destination_root, error)) {
        return false;
    }
    if (source_root == destination_root) return true;
    std::error_code filesystem_error;
    const bool same_root = std::filesystem::equivalent(
        source_root, destination_root, filesystem_error);
    if (!filesystem_error && same_root) return true;
    error = "asset-backed presets can only be saved in their current asset root";
    return false;
}

} // namespace tabletfx::audio::preset_host
