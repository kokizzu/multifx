#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/wasapi_backend.hpp"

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
