#pragma once

#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <fstream>
#include <span>
#include <string>
#include <system_error>
#include <utility>
#include <variant>
#include <vector>

namespace tabletfx::audio::preset_host {

inline constexpr std::uint32_t kThreeBandDriveCabinetFirHostRateHz = 48000U;

struct ThreeBandDriveCabinetFirEdit final {
    std::string stage_id;
    std::filesystem::path wav_path;
    bool enabled = false;
};

[[nodiscard]] inline bool read_three_band_drive_cabinet_fir_wav(
    const std::filesystem::path& path, std::vector<float>& coefficients,
    std::uint32_t& sample_rate_hz, std::string& error) {
    std::error_code filesystem_error;
    const auto file_size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error || file_size < 44U ||
        file_size > tabletfx::kMaximumCabinetIrWavBytes) {
        error = "custom cabinet FIR WAV must be a regular 44-byte–16-MiB local file";
        return false;
    }
    const auto status = std::filesystem::status(path, filesystem_error);
    if (filesystem_error || !std::filesystem::is_regular_file(status)) {
        error = "custom cabinet FIR WAV is not a regular local file";
        return false;
    }

    std::ifstream input(path, std::ios::binary);
    if (!input) {
        error = "custom cabinet FIR WAV could not be opened";
        return false;
    }
    std::vector<std::byte> encoded(static_cast<std::size_t>(file_size));
    input.read(reinterpret_cast<char*>(encoded.data()),
                static_cast<std::streamsize>(encoded.size()));
    if (input.gcount() != static_cast<std::streamsize>(encoded.size())) {
        error = "custom cabinet FIR WAV changed or ended while being read";
        return false;
    }
    char unexpected = '\0';
    if (input.read(&unexpected, 1)) {
        error = "custom cabinet FIR WAV changed while being read";
        return false;
    }
    if (!input.eof()) {
        error = "custom cabinet FIR WAV could not be checked for trailing bytes";
        return false;
    }

    tabletfx::AudioBuffer decoded;
    try {
        decoded = tabletfx::decode_cabinet_ir_wav(encoded);
    } catch (const std::exception& exception) {
        error = exception.what();
        return false;
    }
    if (decoded.channels != 1U) {
        error = "custom cabinet FIR WAV must be mono";
        return false;
    }
    if (decoded.sample_rate != kThreeBandDriveCabinetFirHostRateHz) {
        error = "custom cabinet FIR WAV must match the preset host's 48000 Hz graph; resampling is not performed";
        return false;
    }
    if (decoded.frames() == 0U || decoded.frames() > 512U) {
        error = "custom cabinet FIR WAV must contain 1–512 mono taps";
        return false;
    }
    coefficients = std::move(decoded.interleaved);
    sample_rate_hz = decoded.sample_rate;
    error.clear();
    return true;
}

[[nodiscard]] inline bool apply_three_band_drive_cabinet_fir_edits(
    preset::PresetDocument& document,
    const std::span<const ThreeBandDriveCabinetFirEdit> edits,
    const std::filesystem::path& asset_root, std::string& error) {
    if (edits.empty()) {
        error = "at least one custom cabinet FIR edit is required";
        return false;
    }

    std::vector<std::string> stage_ids;
    stage_ids.reserve(edits.size());
    for (const auto& edit : edits) {
        if (edit.stage_id.empty() ||
            std::find(stage_ids.begin(), stage_ids.end(), edit.stage_id) !=
                stage_ids.end()) {
            error = "custom cabinet FIR edits require unique non-empty stage IDs";
            return false;
        }
        stage_ids.push_back(edit.stage_id);
        const auto stage = std::find_if(
            document.stages.begin(), document.stages.end(),
            [&edit](const preset::Stage& item) { return item.id == edit.stage_id; });
        if (stage == document.stages.end()) {
            error = "custom cabinet FIR edit refers to an unknown stage: " +
                    edit.stage_id;
            return false;
        }
        if (stage->effect_id != "three-band-drive" ||
            (stage->effect_version != 1U && stage->effect_version != 2U)) {
            error = "custom cabinet FIR can only target a supported ThreeBandDrive stage";
            return false;
        }

        std::vector<float> coefficients;
        std::uint32_t sample_rate_hz = 0U;
        if (!read_three_band_drive_cabinet_fir_wav(
                edit.wav_path, coefficients, sample_rate_hz, error)) {
            error = edit.stage_id + ": " + error;
            return false;
        }

        auto& parameters = stage->parameters;
        const auto enabled_parameter = std::find_if(
            parameters.begin(), parameters.end(), [](const preset::Parameter& item) {
                return item.id == "custom_cabinet_ir_enabled";
            });
        if (enabled_parameter == parameters.end()) {
            if (stage->effect_version == 2U ||
                parameters.size() >= preset::kMaxParametersPerStage) {
                error = edit.stage_id +
                        ": ThreeBandDrive v2 is missing a valid FIR enable parameter";
                return false;
            }
            parameters.push_back(preset::Parameter{
                "custom_cabinet_ir_enabled", preset::ParameterType::boolean,
                edit.enabled});
        } else {
            if (enabled_parameter->type != preset::ParameterType::boolean ||
                !std::holds_alternative<bool>(enabled_parameter->value)) {
                error = edit.stage_id +
                        ": custom_cabinet_ir_enabled must be a boolean parameter";
                return false;
            }
            enabled_parameter->value = edit.enabled;
        }
        stage->effect_version = 2U;
        stage->cabinet_fir_coefficients = std::move(coefficients);
        stage->cabinet_fir_sample_rate_hz = sample_rate_hz;
    }

    if (!preset::validate(document, error)) {
        error = "custom cabinet FIR edit produced an invalid preset: " + error;
        return false;
    }
    const auto channels = static_cast<std::uint16_t>(
        document.routing.input_layout == preset::ChannelLayout::stereo ? 2U : 1U);
    PresetGraphRuntime validator;
    if (!validator.configure(
            static_cast<float>(kThreeBandDriveCabinetFirHostRateHz),
            channels, 512U, error) ||
        !validator.load_initial(document, {}, asset_root, error)) {
        error = "custom cabinet FIR would make the base preset graph invalid: " +
                error;
        return false;
    }
    error.clear();
    return true;
}

} // namespace tabletfx::audio::preset_host
