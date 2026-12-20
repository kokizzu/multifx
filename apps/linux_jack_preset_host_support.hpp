#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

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
