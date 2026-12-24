#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"
#include "tabletfx/audio/cabinet_ir_recommendations.hpp"
#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/global_audio_settings.hpp"
#include "tabletfx/audio/midi_binding_document.hpp"
#include "tabletfx/audio/midi_controller.hpp"
#include "tabletfx/audio/preset_tail_budget.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/audio/wasapi_backend.hpp"
#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"
#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/nam/model_library.hpp"
#include "tabletfx/nam/model_library_preset_attachment.hpp"
#include "tabletfx/wav.hpp"
#include "windows_preset_host_support.hpp"
#include "cabinet_ir_host_support.hpp"
#include "preset_share_cli.hpp"
#include "three_band_drive_cabinet_fir_preset_support.hpp"

#include <conio.h>

#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#include "windows_midi_input.hpp"
#include "windows_midi_input_support.hpp"

#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <iostream>
#include <limits>
#include <optional>
#include <string>
#include <string_view>
#include <system_error>
#include <thread>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;
using preset_host::supported_parameter_range;
using preset_host::supported_choice_values;
using preset_host::numeric_parameter_value_supported;
using preset_host::choice_parameter_value_supported;

constexpr std::size_t kMaximumPresetFiles = 16U;
constexpr std::size_t kTailQuietWindowMs = 100U;
volatile std::sig_atomic_t stop_requested = 0;

struct Options final {
    std::vector<std::filesystem::path> preset_paths;
    std::filesystem::path save_as_path;
    std::filesystem::path input_calibration_profile_path;
    std::filesystem::path global_audio_settings_path;
    std::filesystem::path midi_bindings_path;
    std::filesystem::path calibration_reference_recording_path;
    std::filesystem::path cabinet_ir_user_library_path;
    std::filesystem::path cabinet_ir_factory_library_path;
    std::filesystem::path cabinet_ir_recommendations_path;
    std::filesystem::path nam_user_library_path;
    std::string initial_scene;
    std::optional<std::pair<CabinetIrLibraryCollection, std::filesystem::path>>
        initial_cabinet_ir_selection;
    std::optional<bool> cabinet_ir_recommendations_lock_override;
    struct NamSelection final {
        std::size_t slot_index = 0U;
        std::filesystem::path relative_path;
        std::string stage_id;
    };
    struct NamImport final {
        std::size_t slot_index = 0U;
        std::filesystem::path source;
        std::string label;
        AssetProvenance provenance;
    };
    struct NamMetadataUpdate final {
        std::size_t slot_index = 0U;
        std::string model_sha256;
        std::string label;
        AssetProvenance provenance;
    };
    struct NamPackAssignment final {
        std::string pack_id;
        std::string model_sha256;
        std::string stage_id;
    };
    struct ParameterEdit final {
        std::string scene_id;
        std::string stage_id;
        std::string parameter_id;
        std::string value;
    };
    struct SceneCreate final {
        std::string scene_id;
        std::string name;
    };
    struct StageMove final {
        std::string stage_id;
        std::size_t target_position = 0U;
    };
    struct StageInsert final {
        std::filesystem::path source_path;
        std::string source_stage_id;
        std::string new_stage_id;
        std::size_t target_position = 0U;
    };
    std::optional<NamSelection> initial_nam_selection;
    std::optional<NamSelection> offline_nam_assignment;
    std::optional<NamPackAssignment> offline_nam_pack_assignment;
    std::optional<NamImport> nam_import;
    std::optional<NamMetadataUpdate> nam_metadata_update;
    std::vector<ParameterEdit> parameter_edits;
    std::vector<preset_host::ThreeBandDriveCabinetFirEdit> cabinet_fir_edits;
    std::vector<SceneCreate> scene_creations;
    std::vector<std::string> stage_removals;
    std::vector<StageMove> stage_moves;
    std::vector<StageInsert> stage_inserts;
    std::vector<tabletfx::nam::UserNamModelPackSource> nam_pack_sources;
    std::optional<std::string> nam_import_origin;
    std::optional<std::string> nam_import_license;
    std::optional<std::string> nam_import_attribution;
    std::string nam_runtime_stage_id;
    std::optional<std::size_t> midi_input_index;
    float input_gain_db = 0.0F;
    float output_gain_db = 0.0F;
    float input_gate_threshold_db = -62.0F;
    global_audio::Settings global_audio_settings;
    std::size_t calibration_recording_channel = 0U;
    double calibration_reference_level_dbu = 0.0;
    double calibration_tone_frequency_hz = 1000.0;
    input_calibration::ReferenceSource calibration_reference_source =
        input_calibration::ReferenceSource::manual;
    bool calibration_reference_level_set = false;
    bool list_cabinet_irs = false;
    bool list_midi_inputs = false;
    bool list_nam_models = false;
    bool import_nam_pack = false;
    bool list_nam_packs = false;
    bool input_gate_enabled = false;
    bool input_gain_cli_override = false;
    bool output_gain_cli_override = false;
    bool gate_enabled_cli_override = false;
    bool gate_threshold_cli_override = false;
    bool global_audio_settings_store_invalid = false;
    bool global_audio_settings_save_warning_printed = false;
    bool has_non_metadata_operation_option = false;
    bool has_non_parameter_edit_operation_option = false;
    bool help = false;
};

struct PendingTransition final {
    std::optional<PresetDocument> document;
    std::size_t preset_index = 0U;
    std::string scene_id;
    bool update_loaded_preset = false;
};

void request_stop(int) noexcept {
    stop_requested = 1;
}

void print_usage(const char* executable) {
    std::cout << "Usage: " << executable
              << " --preset-share-export SOURCE.preset SHARE.json\n"
              << "       " << executable
              << " --preset-share-import SHARE.json DESTINATION.preset\n"
              << " --preset FILE [--preset FILE ...] [--scene ID]"
                 " [--save-as FILE] [--input-calibration-profile FILE]\n"
                 " [--input-gain-db -24..12] [--output-gain-db -24..12]"
                 " [--input-gate on|off] [--input-gate-threshold-db -80..-20]\n"
                 " [--midi-input INDEX] [--midi-bindings FILE]"
                 " [--list-midi-inputs]\n"
                 " [--set-stage-parameter STAGE-ID PARAMETER-ID VALUE]"
                 " [--set-scene-parameter SCENE-ID STAGE-ID PARAMETER-ID VALUE]"
                 " [--set-stage-cabinet-fir STAGE-ID WAV on|off]"
                 " [--create-scene SCENE-ID NAME ...]"
                 " [--remove-stage STAGE-ID ...]"
                 " [--move-stage STAGE-ID POSITION ...]"
                 " [--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION ...]\n"
                 " [--cabinet-ir-library-user DIR]"
                 " [--cabinet-ir-library-factory DIR]"
                 " [--cabinet-ir-select user|factory RELATIVE_PATH]"
                 " [--cabinet-ir-recommendations FILE]"
                 " [--cabinet-ir-lock on|off] [--list-cabinet-irs]\n"
                 " [--nam-library-user DIR] [--nam-stage STAGE_ID]"
                 " [--nam-model-select SLOT_1_TO_9 RELATIVE_PATH STAGE_ID]"
                 " [--list-nam-models] [--list-nam-packs]\n"
                 " [--import-nam-pack --nam-pack-model SOURCE LABEL ...]"
                 " [--calibration-reference-recording WAV"
                 " --calibration-reference-dbu DBU]\n"
                 " [--calibration-recording-channel INDEX]"
                 " [--calibration-tone-hz HZ]"
                 " [--calibration-reference-source manual|manufacturer]\n"
              << "       " << executable
              << " --list-cabinet-irs --cabinet-ir-library-user DIR"
                 " [--cabinet-ir-library-factory DIR]\n"
              << "       " << executable
              << " --preset FILE --cabinet-ir-select user|factory RELATIVE_PATH"
                 " --cabinet-ir-library-user DIR"
                 " [--cabinet-ir-library-factory DIR]\n"
              << "       " << executable
              << " --cabinet-ir-lock on|off"
                 " [--cabinet-ir-recommendations FILE]\n"
              << "       " << executable
              << " --list-nam-models --nam-library-user DIR\n"
              << "       " << executable
              << " --list-nam-packs --nam-library-user DIR\n"
              << "       " << executable
              << " --import-nam-pack --nam-pack-model SOURCE LABEL"
                 " [--nam-pack-model SOURCE LABEL ...]"
                 " --nam-origin TEXT --nam-license TEXT"
                 " --nam-attribution TEXT --nam-library-user DIR\n"
              << "       " << executable
              << " --import-nam-model SLOT_1_TO_9 SOURCE LABEL"
                 " --nam-origin TEXT --nam-license TEXT"
                 " --nam-attribution TEXT --nam-library-user DIR\n"
              << "       " << executable
              << " --update-nam-model-metadata SLOT_1_TO_9 SHA256 LABEL"
                 " --nam-origin TEXT --nam-license TEXT"
                 " --nam-attribution TEXT --nam-library-user DIR\n"
              << "       " << executable
              << " --preset FILE --save-as FILE --nam-library-user DIR"
                 " --nam-model-assign SLOT_1_TO_9 RELATIVE_PATH STAGE_ID\n"
              << "       " << executable
              << " --preset FILE --save-as FILE --nam-library-user DIR"
                 " --nam-pack-assign PACK_ID SHA256 STAGE_ID\n"
              << "Offline graph edits (typed parameters, custom ThreeBandDrive cabinet FIR WAV, named scene creation, stage removal, stage moves, and stage insertion) require exactly one --preset and an explicit --save-as FILE.\n"
              << "Custom cabinet FIR WAV must be mono, 48000 Hz PCM/float32, and 1–512 taps; no normalization or resampling is performed.\n"
              << "Stage removal clears only matching scene/controller references and preserves the source preset.\n"
              << "Stage moves use zero-based final positions and apply in command order.\n"
              << "Stage insertion copies only the selected asset-free source stage, assigns a new ID, starts bypassed, and uses a zero-based target position.\n"
              << "NAM metadata updates use the exact model SHA256 and edit only\n"
              << "the user label and provenance sidecar; model bytes and embedded\n"
              << "calibration are preserved, and no preset or audio stream is opened.\n"
              << "Portable preset shares are offline, bounded to 1 MiB, and omit\n"
              << "external assets, controller assignments, and private names.\n"
              << "Loads up to 16 versioned preset JSON files. The first preset\n"
              << "starts by default; --scene applies only to that first file.\n\n"
              << "Controls:\n"
              << "  p       switch to the next loaded preset\n"
              << "  0       switch to the base scene\n"
              << "  1..9    switch to scene 1..9\n"
              << "  s       cycle through all scenes and the base scene\n"
              << "  [ / ]   select the previous / next stage\n"
              << "  , / .   move the selected stage left / right\n"
              << "  t       toggle the selected stage with a 256-frame fade\n"
              << "  e       edit a selected stage's numeric or choice parameter\n"
              << "  b       cycle the active MBC stage's project profile with a prepared graph crossfade\n"
              << "  w       save the active preset to the --save-as destination\n"
              << "  i       attach the next verified Cabinet IR and crossfade\n"
              << "  f       refresh the configured Cabinet IR library without changing the active graph\n"
              << "  n       attach the next exact-hash NAM model to --nam-stage and crossfade\n"
              << "  c       remember the active exact NAM/Cabinet pair\n"
              << "  l       toggle the persistent automatic Cabinet recommendation lock\n"
              << "  m       learn a MIDI message for the active preset slot\n"
              << "  k       learn a MIDI message for the selected stage slot\n"
              << "  r       reload MIDI bindings from disk when Learn is idle\n"
              << "  x       cancel MIDI Learn\n"
              << "  g       toggle the global input gate\n"
              << "  v       consume and display post-trim input / final output peaks\n"
              << "  q       stop audio and quit\n\n"
              << "The host accepts only the native preset graph's supported stages.\n"
              << "Failed preset or scene requests leave the active graph playing.\n"
              << "Calibration WAVs must be recorded from the known analog tone\n"
              << "through the same input, endpoint, and gain setting.\n";
    std::cout << "Input calibration defaults to %LOCALAPPDATA%\\Multifx\\input-calibration.json;\n"
              << "--input-calibration-profile FILE overrides that per-user file.\n"
              << "Missing or unreadable profiles keep calibration neutral.\n";
    std::cout << "Global gains and input gate default to %LOCALAPPDATA%\\Multifx\\global-audio.json;\n"
              << "CLI overrides and live gate changes are saved there.\n";
    std::cout << "Cabinet recommendations default to %LOCALAPPDATA%\\Multifx\\cabinet-ir-recommendations.json;\n"
              << "--cabinet-ir-recommendations FILE overrides that per-user file.\n";
    std::cout << "WinMM MIDI requires an explicit --midi-input INDEX. Bindings default to "
                 "%LOCALAPPDATA%\\Multifx\\midi-bindings.bin; "
                 "--midi-bindings FILE overrides it.\n";
    std::cout << "MIDI targets use zero-based slots: preset slots follow the "
                 "--preset argument order, and stage slots follow the active "
                 "preset's stage order. Moving stages changes which effect a "
                 "saved stage-slot binding controls.\n";
}

std::optional<std::filesystem::path> default_calibration_profile_path() {
    const DWORD required = GetEnvironmentVariableW(L"LOCALAPPDATA", nullptr, 0U);
    if (required == 0U || required > 32768U) return std::nullopt;
    std::wstring local_app_data(required, L'\0');
    const DWORD written = GetEnvironmentVariableW(
        L"LOCALAPPDATA", local_app_data.data(), required);
    if (written == 0U || written >= required) return std::nullopt;
    local_app_data.resize(written);
    return input_calibration::windows_default_profile_file_path(
        std::filesystem::path(local_app_data));
}

std::optional<std::filesystem::path> default_global_audio_settings_path() {
    const DWORD required = GetEnvironmentVariableW(L"LOCALAPPDATA", nullptr, 0U);
    if (required == 0U || required > 32768U) return std::nullopt;
    std::wstring local_app_data(required, L'\0');
    const DWORD written = GetEnvironmentVariableW(
        L"LOCALAPPDATA", local_app_data.data(), required);
    if (written == 0U || written >= required) return std::nullopt;
    local_app_data.resize(written);
    return global_audio::windows_default_file_path(
        std::filesystem::path(local_app_data));
}

std::optional<std::filesystem::path>
default_cabinet_ir_recommendations_path() {
    const auto global_audio_path = default_global_audio_settings_path();
    if (!global_audio_path || global_audio_path->parent_path().empty()) {
        return std::nullopt;
    }
    return global_audio_path->parent_path() /
           "cabinet-ir-recommendations.json";
}

bool load_cabinet_ir_recommendations_if_present(
    const std::filesystem::path& path,
    CabinetIrRecommendationStore& recommendations,
    bool& invalid_file, std::string& error) {
    invalid_file = false;
    error.clear();
    if (path.empty()) return true;
    std::error_code filesystem_error;
    const auto status = std::filesystem::symlink_status(path, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory ||
        (!filesystem_error && status.type() ==
                                  std::filesystem::file_type::not_found)) {
        filesystem_error.clear();
        return true;
    }
    if (filesystem_error || !std::filesystem::is_regular_file(status)) {
        invalid_file = true;
        error = "Cabinet IR recommendation file is not a regular local file";
        return false;
    }
    if (!load_cabinet_ir_recommendations(path, recommendations, error)) {
        invalid_file = true;
        return false;
    }
    return true;
}

bool persist_cabinet_ir_recommendations(
    const std::filesystem::path& path,
    const CabinetIrRecommendationStore& recommendations,
    const bool invalid_file, std::string& error) {
    if (path.empty()) {
        error = "no per-user Cabinet IR recommendation path is available; pass --cabinet-ir-recommendations FILE";
        return false;
    }
    if (invalid_file) {
        error = "the existing Cabinet IR recommendation file is invalid and was left untouched";
        return false;
    }
    if (!global_audio::ensure_parent_directory(path, error)) return false;
    return save_cabinet_ir_recommendations(path, recommendations, error);
}

void persist_global_audio_settings(
    Options& options, const global_audio::Settings& settings) {
    if (settings == options.global_audio_settings) return;
    options.global_audio_settings = settings;
    options.input_gain_db = static_cast<float>(settings.input_gain_db);
    options.output_gain_db = static_cast<float>(settings.output_gain_db);
    options.input_gate_enabled = settings.input_gate_enabled;
    options.input_gate_threshold_db =
        static_cast<float>(settings.input_gate_threshold_db);
    if (options.global_audio_settings_store_invalid ||
        options.global_audio_settings_path.empty()) {
        if (!options.global_audio_settings_save_warning_printed) {
            std::cerr << "Global audio settings changed for this session, but "
                         "the user settings file is unavailable or invalid; "
                         "the existing file was left untouched.\n";
            options.global_audio_settings_save_warning_printed = true;
        }
        return;
    }
    std::string error;
    if (!global_audio::save_file(options.global_audio_settings_path,
                                 settings, error) &&
        !options.global_audio_settings_save_warning_printed) {
        std::cerr << "Could not persist global audio settings: " << error << '\n';
        options.global_audio_settings_save_warning_printed = true;
    }
}

std::optional<std::filesystem::path> default_midi_bindings_path() {
    const auto calibration_path = default_calibration_profile_path();
    if (!calibration_path || calibration_path->parent_path().empty()) {
        return std::nullopt;
    }
    return calibration_path->parent_path() / "midi-bindings.bin";
}

int list_midi_inputs() {
    using tabletfx::audio::midi::windows_host::InputDevice;
    const UINT count = InputDevice::device_count();
    if (count == 0U) {
        std::cout << "No WinMM MIDI input devices found.\n";
        return 0;
    }
    for (UINT index = 0U; index < count; ++index) {
        MIDIINCAPSW capabilities{};
        const MMRESULT status = InputDevice::device_name(index, capabilities);
        if (status != MMSYSERR_NOERROR) {
            std::cout << '[' << index << "] <name unavailable; WinMM status "
                      << static_cast<unsigned int>(status) << ">\n";
            continue;
        }
        std::wcout << L'[' << index << L"] " << capabilities.szPname << L'\n';
    }
    return 0;
}

bool parse_finite_double(std::string_view text, double& value) noexcept {
    if (text.empty()) return false;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        value, std::chars_format::general);
    return result.ec == std::errc{} && result.ptr == text.data() + text.size() &&
           std::isfinite(value);
}

bool parse_size(std::string_view text, std::size_t& value) noexcept {
    if (text.empty()) return false;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        value);
    return result.ec == std::errc{} && result.ptr == text.data() + text.size();
}

std::optional<std::uint32_t> midi_target_slot_id(
    const std::size_t slot_index) noexcept {
    if (slot_index > std::numeric_limits<std::uint32_t>::max()) {
        return std::nullopt;
    }
    return static_cast<std::uint32_t>(slot_index);
}

bool is_sha256_hex(std::string_view text) noexcept {
    return text.size() == 64U &&
        std::all_of(text.begin(), text.end(), [](const char value) {
            return (value >= '0' && value <= '9') ||
                   (value >= 'a' && value <= 'f');
        });
}

bool parse_parameter_edit_value(const Parameter& existing,
                                const std::string_view text,
                                Parameter& replacement,
                                std::string& error) {
    replacement = existing;
    switch (existing.type) {
    case ParameterType::number: {
        double value = 0.0;
        if (!parse_finite_double(text, value)) {
            error = "numeric preset parameter value must be finite and fully numeric";
            return false;
        }
        replacement.value = value;
        return true;
    }
    case ParameterType::boolean:
        if (text == "true") {
            replacement.value = true;
            return true;
        }
        if (text == "false") {
            replacement.value = false;
            return true;
        }
        error = "boolean preset parameter value must be true or false";
        return false;
    case ParameterType::choice:
        if (text.empty()) {
            error = "choice preset parameter value must not be empty";
            return false;
        }
        replacement.value = std::string(text);
        return true;
    case ParameterType::asset:
        error = "asset parameters must be assigned through an asset library command";
        return false;
    case ParameterType::integer:
    case ParameterType::string:
        error = "integer and string preset parameters are not editable by this command";
        return false;
    }
    error = "preset parameter has an unsupported type";
    return false;
}

bool save_parameter_edits_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path,
    const std::filesystem::path& asset_root, std::string& error) {
    auto candidate = original;
    std::vector<std::string> affected_scenes;
    for (const auto& edit : options.parameter_edits) {
        const auto stage = std::find_if(
            candidate.stages.begin(), candidate.stages.end(),
            [&edit](const Stage& item) { return item.id == edit.stage_id; });
        if (stage == candidate.stages.end()) {
            error = "parameter edit refers to an unknown stage: " + edit.stage_id;
            return false;
        }
        const auto parameter = std::find_if(
            stage->parameters.begin(), stage->parameters.end(),
            [&edit](const Parameter& item) {
                return item.id == edit.parameter_id;
            });
        if (parameter == stage->parameters.end()) {
            error = "parameter edit refers to an unknown stage parameter: " +
                    edit.parameter_id;
            return false;
        }
        Parameter replacement;
        if (!parse_parameter_edit_value(
                *parameter, edit.value, replacement, error)) {
            error = "could not parse " + edit.stage_id + "." +
                    edit.parameter_id + ": " + error;
            return false;
        }
        if (!set_stage_parameter(candidate, edit.scene_id, edit.stage_id,
                                 replacement, error)) {
            return false;
        }
        if (std::find(affected_scenes.begin(), affected_scenes.end(),
                      edit.scene_id) == affected_scenes.end()) {
            affected_scenes.push_back(edit.scene_id);
        }
    }

    const auto channels = static_cast<std::uint16_t>(
        candidate.routing.input_layout == ChannelLayout::stereo ? 2U : 1U);
    for (const auto& scene_id : affected_scenes) {
        PresetGraphRuntime validator;
        if (!validator.configure(48000.0F, channels, 512U, error) ||
            !validator.load_initial(candidate, scene_id, asset_root, error)) {
            error = "parameter edit would make the " +
                    (scene_id.empty() ? std::string("base preset graph")
                                      : "scene '" + scene_id + "'") +
                    " invalid: " + error;
            return false;
        }
    }
    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error)) {
        return false;
    }
    if (!save_as_file(options.save_as_path, candidate, {source_path}, error)) {
        return false;
    }
    std::cout << "Saved " << options.parameter_edits.size()
              << " typed preset parameter edit(s) to "
              << options.save_as_path.string() << '\n';
    return true;
}

bool save_cabinet_fir_edits_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path,
    const std::filesystem::path& asset_root, std::string& error) {
    auto candidate = original;
    if (!preset_host::apply_three_band_drive_cabinet_fir_edits(
            candidate, options.cabinet_fir_edits, asset_root, error)) {
        return false;
    }
    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error)) {
        return false;
    }
    if (!save_as_file(options.save_as_path, candidate, {source_path}, error)) {
        return false;
    }
    std::cout << "Saved " << options.cabinet_fir_edits.size()
              << " ThreeBandDrive cabinet FIR edit(s) to "
              << options.save_as_path.string() << '\n';
    return true;
}

bool save_scene_creations_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path, std::string& error) {
    auto candidate = original;
    for (const auto& creation : options.scene_creations) {
        if (!create_scene(candidate, creation.scene_id, creation.name, error)) {
            error = "could not create scene '" + creation.scene_id + "': " + error;
            return false;
        }
    }
    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error)) {
        return false;
    }
    if (!save_as_file(options.save_as_path, candidate, {source_path}, error)) {
        return false;
    }
    std::cout << "Saved " << options.scene_creations.size()
              << " scene creation(s) to " << options.save_as_path.string()
              << '\n';
    return true;
}

bool save_stage_removals_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path, std::string& error) {
    auto candidate = original;
    for (const auto& stage_id : options.stage_removals) {
        if (!tabletfx::audio::preset::remove_stage(
                candidate, stage_id, error)) {
            error = "could not remove stage '" + stage_id + "': " + error;
            return false;
        }
    }
    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error)) {
        return false;
    }
    if (!save_as_file(options.save_as_path, candidate, {source_path}, error)) {
        return false;
    }
    std::cout << "Saved " << options.stage_removals.size()
              << " stage removal(s) to "
              << options.save_as_path.string() << '\n';
    return true;
}

bool save_stage_moves_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path, std::string& error) {
    auto candidate = original;
    for (const auto& move : options.stage_moves) {
        if (!tabletfx::audio::preset::move_stage(
                candidate, move.stage_id, move.target_position, error)) {
            error = "could not move stage '" + move.stage_id + "': " + error;
            return false;
        }
    }
    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error)) {
        return false;
    }
    if (!save_as_file(options.save_as_path, candidate, {source_path}, error)) {
        return false;
    }
    std::cout << "Saved " << options.stage_moves.size()
              << " stage reorder(s) to "
              << options.save_as_path.string() << '\n';
    return true;
}

bool save_stage_insertions_as_new_preset(
    const Options& options, const PresetDocument& original,
    const std::filesystem::path& source_path,
    const std::filesystem::path& asset_root, std::string& error) {
    auto candidate = original;
    std::vector<std::filesystem::path> protected_sources{source_path};
    protected_sources.reserve(options.stage_inserts.size() + 1U);
    for (const auto& insertion : options.stage_inserts) {
        PresetDocument donor;
        if (!tabletfx::audio::preset::load_file(
                insertion.source_path, donor, error)) {
            error = "could not load stage source preset '" +
                    insertion.source_path.string() + "': " + error;
            return false;
        }
        const auto source_stage = std::find_if(
            donor.stages.begin(), donor.stages.end(),
            [&insertion](const Stage& stage) {
                return stage.id == insertion.source_stage_id;
            });
        if (source_stage == donor.stages.end()) {
            error = "stage insertion refers to an unknown source stage: " +
                    insertion.source_stage_id;
            return false;
        }

        bool asset_backed = source_stage->effect_id == "nam-amp" ||
                            source_stage->effect_id == "cabinet-ir";
        for (const auto& parameter : source_stage->parameters) {
            if (parameter.type == ParameterType::asset) {
                asset_backed = true;
                break;
            }
            const auto* value = std::get_if<std::string>(&parameter.value);
            if (value != nullptr &&
                std::any_of(donor.assets.begin(), donor.assets.end(),
                            [value](const auto& asset) {
                                return asset.id == *value;
                            })) {
                asset_backed = true;
                break;
            }
        }
        if (asset_backed) {
            error = "asset-backed stages cannot be inserted from another preset; "
                    "add them with an asset-aware preset editor";
            return false;
        }

        auto stage = *source_stage;
        stage.id = insertion.new_stage_id;
        stage.enabled = false;
        if (!tabletfx::audio::preset::insert_stage(
                candidate, std::move(stage), insertion.target_position, error)) {
            error = "could not insert stage as '" + insertion.new_stage_id +
                    "': " + error;
            return false;
        }
        protected_sources.push_back(insertion.source_path);
    }

    const auto channels = static_cast<std::uint16_t>(
        candidate.routing.input_layout == ChannelLayout::stereo ? 2U : 1U);
    auto runtime_candidate = candidate;
    // Preserve controller assignments in the candidate; the live host has
    // a WinMM expression route. This temporary validator checks audio setup
    // with a controller-free copy, separate from live MIDI dispatch.
    runtime_candidate.controllers.clear();
    const auto validate_scene = [&](const std::string_view scene_id) {
        PresetGraphRuntime validator;
        if (!validator.configure(48000.0F, channels, 512U, error) ||
            !validator.load_initial(runtime_candidate, scene_id, asset_root,
                                    error)) {
            error = "stage insertion would make the " +
                    (scene_id.empty() ? std::string("base preset graph")
                                      : "scene '" + std::string(scene_id) + "'") +
                    " invalid: " + error;
            return false;
        }
        return true;
    };
    if (!validate_scene({})) return false;
    for (const auto& scene : candidate.scenes) {
        if (!validate_scene(scene.id)) return false;
    }

    if (!preset_host::validate_asset_save_as_destination(
            source_path, options.save_as_path, candidate, error) ||
        !validate_save_as_destination(
            options.save_as_path, protected_sources, error) ||
        !save_as_file(options.save_as_path, candidate, protected_sources,
                      error)) {
        return false;
    }
    std::cout << "Saved " << options.stage_inserts.size()
              << " stage insertion(s) to " << options.save_as_path.string()
              << '\n';
    return true;
}

const tabletfx::nam::UserNamModelLibraryEntry* find_nam_entry(
    const tabletfx::nam::UserNamModelLibraryScan& library,
    const std::size_t slot_index,
    const std::filesystem::path& relative_path) {
    const auto wanted = relative_path.lexically_normal();
    const auto found = std::find_if(
        library.entries.begin(), library.entries.end(),
        [&wanted, slot_index](const auto& entry) {
            return entry.slot_index == slot_index &&
                   entry.relative_path.lexically_normal() == wanted;
        });
    return found == library.entries.end() ? nullptr : &*found;
}

std::string_view nam_calibration_status_name(
    const tabletfx::nam::CalibrationMetadataStatus status) noexcept {
    switch (status) {
    case tabletfx::nam::CalibrationMetadataStatus::Missing: return "Missing";
    case tabletfx::nam::CalibrationMetadataStatus::Partial: return "Partial";
    case tabletfx::nam::CalibrationMetadataStatus::Complete: return "Complete";
    case tabletfx::nam::CalibrationMetadataStatus::Invalid: return "Invalid";
    }
    return "Invalid";
}

void print_nam_provenance_field(const std::string_view name,
                                const std::string& value) {
    std::cout << ' ' << name << '=';
    if (value.empty()) std::cout << "missing";
    else std::cout << value;
}

void print_nam_entry(const tabletfx::nam::UserNamModelLibraryEntry& entry) {
    std::cout << "slot=" << (entry.slot_index + 1U)
              << " path=" << entry.relative_path.generic_string()
              << " sha256=" << entry.sha256
              << " bytes=" << entry.byte_length
              << " label=" << entry.label
              << " calibration="
              << nam_calibration_status_name(
                     tabletfx::nam::calibration_metadata_status(
                         entry.inspection.metadata))
              << " input_dbu=";
    if (entry.inspection.metadata.input_level_dbu) {
        std::cout << *entry.inspection.metadata.input_level_dbu;
    } else {
        std::cout << "missing";
    }
    std::cout << " output_dbu=";
    if (entry.inspection.metadata.output_level_dbu) {
        std::cout << *entry.inspection.metadata.output_level_dbu;
    } else {
        std::cout << "missing";
    }
    print_nam_provenance_field("origin", entry.provenance.origin);
    print_nam_provenance_field("license", entry.provenance.license);
    print_nam_provenance_field("attribution", entry.provenance.attribution);
    std::cout << '\n';
}

void print_nam_pack(const tabletfx::nam::UserNamModelPack& pack) {
    std::cout << "pack=" << pack.id << " models=" << pack.entries.size() << '\n';
    for (const auto& entry : pack.entries) {
        std::cout << "  path=" << entry.relative_path.generic_string()
                  << " sha256=" << entry.sha256
                  << " bytes=" << entry.byte_length
                  << " label=" << entry.label;
        print_nam_provenance_field("origin", entry.provenance.origin);
        print_nam_provenance_field("license", entry.provenance.license);
        print_nam_provenance_field("attribution", entry.provenance.attribution);
        std::cout << '\n';
    }
}

bool scan_nam_library(const std::filesystem::path& root,
                      tabletfx::nam::UserNamModelLibraryScan& library,
                      std::string& error) {
    const auto refreshed = tabletfx::nam::scan_user_nam_model_library(root);
    if (!refreshed.committed || !refreshed.snapshot.complete) {
        error = refreshed.error.empty()
            ? (refreshed.snapshot.issues.empty()
                   ? "NAM library scan was incomplete"
                   : refreshed.snapshot.issues.front().message)
            : refreshed.error;
        return false;
    }
    library = refreshed.snapshot;
    error.clear();
    return true;
}

bool scan_nam_packs(const std::filesystem::path& root,
                    tabletfx::nam::UserNamModelPackScan& packs,
                    std::string& error) {
    const auto refreshed = tabletfx::nam::scan_user_nam_model_packs(root);
    if (!refreshed.committed || !refreshed.snapshot.complete) {
        error = refreshed.error.empty()
            ? (refreshed.snapshot.issues.empty()
                   ? "NAM pack scan was incomplete"
                   : refreshed.snapshot.issues.front().message)
            : refreshed.error;
        return false;
    }
    packs = refreshed.snapshot;
    error.clear();
    return true;
}

bool parse_options(int argc, char** argv, Options& options,
                   std::string& error) {
    for (int index = 1; index < argc; ++index) {
        const std::string_view argument(argv[index]);
        if (argument != "--nam-library-user" &&
            argument != "--update-nam-model-metadata" &&
            argument != "--nam-origin" && argument != "--nam-license" &&
            argument != "--nam-attribution") {
            options.has_non_metadata_operation_option = true;
        }
        if (argument != "--preset" && argument != "--save-as" &&
            argument != "--set-stage-parameter" &&
            argument != "--set-stage-cabinet-fir" &&
            argument != "--set-scene-parameter" &&
            argument != "--create-scene" &&
            argument != "--remove-stage" &&
            argument != "--move-stage" &&
            argument != "--insert-stage") {
            options.has_non_parameter_edit_operation_option = true;
        }
        if (argument == "--help" || argument == "-h") {
            options.help = true;
            return true;
        }
        if (argument == "--preset") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--preset requires a file path";
                return false;
            }
            if (options.preset_paths.size() >= kMaximumPresetFiles) {
                error = "at most 16 preset files may be loaded";
                return false;
            }
            options.preset_paths.emplace_back(argv[++index]);
        } else if (argument == "--scene") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--scene requires a scene ID";
                return false;
            }
            options.initial_scene = argv[++index];
        } else if (argument == "--save-as") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--save-as requires a file path";
                return false;
            }
            options.save_as_path = argv[++index];
        } else if (argument == "--remove-stage") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--")) {
                error = "--remove-stage requires a stage ID";
                return false;
            }
            const std::string stage_id = argv[++index];
            if (std::find(options.stage_removals.begin(),
                          options.stage_removals.end(), stage_id) !=
                options.stage_removals.end()) {
                error = "--remove-stage may name each stage only once";
                return false;
            }
            options.stage_removals.push_back(stage_id);
        } else if (argument == "--move-stage") {
            if (index + 2 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--")) {
                error = "--move-stage requires STAGE-ID and POSITION";
                return false;
            }
            const std::string stage_id = argv[++index];
            const std::string_view position_text(argv[++index]);
            std::size_t target_position = 0U;
            const auto parsed_position = std::from_chars(
                position_text.data(), position_text.data() + position_text.size(),
                target_position);
            if (parsed_position.ec != std::errc{} ||
                parsed_position.ptr != position_text.data() + position_text.size()) {
                error = "--move-stage POSITION must be a non-negative zero-based integer";
                return false;
            }
            const auto duplicate = std::find_if(
                options.stage_moves.begin(), options.stage_moves.end(),
                [&stage_id](const Options::StageMove& move) {
                    return move.stage_id == stage_id;
                });
            if (duplicate != options.stage_moves.end()) {
                error = "--move-stage may name each stage only once";
                return false;
            }
            options.stage_moves.push_back(
                Options::StageMove{stage_id, target_position});
        } else if (argument == "--insert-stage") {
            if (index + 4 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0' ||
                argv[index + 4][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--") ||
                std::string_view(argv[index + 2]).starts_with("--") ||
                std::string_view(argv[index + 3]).starts_with("--")) {
                error = "--insert-stage requires SOURCE-PRESET, STAGE-ID, NEW-STAGE-ID, and POSITION";
                return false;
            }
            Options::StageInsert insertion;
            insertion.source_path = argv[++index];
            insertion.source_stage_id = argv[++index];
            insertion.new_stage_id = argv[++index];
            const std::string_view position_text(argv[++index]);
            const auto parsed_position = std::from_chars(
                position_text.data(), position_text.data() + position_text.size(),
                insertion.target_position);
            if (parsed_position.ec != std::errc{} ||
                parsed_position.ptr != position_text.data() + position_text.size()) {
                error = "--insert-stage POSITION must be a non-negative zero-based integer";
                return false;
            }
            const auto duplicate = std::find_if(
                options.stage_inserts.begin(), options.stage_inserts.end(),
                [&insertion](const Options::StageInsert& existing) {
                    return existing.new_stage_id == insertion.new_stage_id;
                });
            if (duplicate != options.stage_inserts.end()) {
                error = "--insert-stage may use each new stage ID only once";
                return false;
            }
            options.stage_inserts.push_back(std::move(insertion));
        } else if (argument == "--create-scene") {
            if (index + 2 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--")) {
                error = "--create-scene requires a scene ID and name";
                return false;
            }
            Options::SceneCreate creation{argv[++index], argv[++index]};
            if (creation.scene_id.empty() || creation.name.empty() ||
                creation.name.starts_with("--")) {
                error = "--create-scene requires a non-empty scene ID and name";
                return false;
            }
            const auto duplicate = std::find_if(
                options.scene_creations.begin(), options.scene_creations.end(),
                [&creation](const Options::SceneCreate& existing) {
                    return existing.scene_id == creation.scene_id;
                });
            if (duplicate != options.scene_creations.end()) {
                error = "--create-scene may use each scene ID only once";
                return false;
            }
            options.scene_creations.push_back(std::move(creation));
        } else if (argument == "--set-stage-parameter" ||
                   argument == "--set-scene-parameter") {
            const bool scene_scoped = argument == "--set-scene-parameter";
            const int required_values = scene_scoped ? 4 : 3;
            if (index + required_values >= argc) {
                error = std::string(argument) +
                        (scene_scoped
                             ? " requires SCENE-ID, STAGE-ID, PARAMETER-ID, and VALUE"
                             : " requires STAGE-ID, PARAMETER-ID, and VALUE");
                return false;
            }
            Options::ParameterEdit edit;
            if (scene_scoped) edit.scene_id = argv[++index];
            edit.stage_id = argv[++index];
            edit.parameter_id = argv[++index];
            edit.value = argv[++index];
            if ((scene_scoped && edit.scene_id.empty()) || edit.stage_id.empty() ||
                edit.parameter_id.empty() || edit.value.empty() ||
                (scene_scoped && edit.scene_id.starts_with("--")) ||
                edit.stage_id.starts_with("--") ||
                edit.parameter_id.starts_with("--") ||
                edit.value.starts_with("--")) {
                error = std::string(argument) +
                        " requires non-empty scene, stage, parameter, and value arguments";
                return false;
            }
            const auto duplicate = std::find_if(
                options.parameter_edits.begin(), options.parameter_edits.end(),
                [&edit](const Options::ParameterEdit& existing) {
                    return existing.scene_id == edit.scene_id &&
                           existing.stage_id == edit.stage_id &&
                           existing.parameter_id == edit.parameter_id;
                });
            if (duplicate != options.parameter_edits.end()) {
                error = std::string(argument) +
                        " may target each scene/stage/parameter only once";
                return false;
            }
            options.parameter_edits.push_back(std::move(edit));
        } else if (argument == "--set-stage-cabinet-fir") {
            if (index + 3 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--") ||
                std::string_view(argv[index + 2]).starts_with("--")) {
                error = "--set-stage-cabinet-fir requires STAGE-ID, WAV, and on|off";
                return false;
            }
            const std::string stage_id = argv[++index];
            const std::filesystem::path wav_path(argv[++index]);
            const std::string_view enabled_text(argv[++index]);
            if (enabled_text != "on" && enabled_text != "off") {
                error = "--set-stage-cabinet-fir state must be on or off";
                return false;
            }
            const auto duplicate = std::find_if(
                options.cabinet_fir_edits.begin(), options.cabinet_fir_edits.end(),
                [&stage_id](const auto& edit) { return edit.stage_id == stage_id; });
            if (duplicate != options.cabinet_fir_edits.end()) {
                error = "--set-stage-cabinet-fir may target each stage only once";
                return false;
            }
            options.cabinet_fir_edits.push_back({
                stage_id, wav_path, enabled_text == "on"});
        } else if (argument == "--input-calibration-profile") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--input-calibration-profile requires a file path";
                return false;
            }
            options.input_calibration_profile_path = argv[++index];
        } else if (argument == "--input-gain-db" ||
                   argument == "--output-gain-db") {
            double value = 0.0;
            if (index + 1 >= argc ||
                !parse_finite_double(argv[index + 1], value) ||
                value < -24.0 || value > 12.0) {
                error = std::string(argument) +
                        " requires a finite value from -24 through 12 dB";
                return false;
            }
            if (argument == "--input-gain-db") {
                options.input_gain_db = static_cast<float>(value);
                options.input_gain_cli_override = true;
            } else {
                options.output_gain_db = static_cast<float>(value);
                options.output_gain_cli_override = true;
            }
            ++index;
        } else if (argument == "--input-gate") {
            if (index + 1 >= argc) {
                error = "--input-gate requires on or off";
                return false;
            }
            const std::string_view value(argv[++index]);
            if (value == "on") {
                options.input_gate_enabled = true;
            } else if (value == "off") {
                options.input_gate_enabled = false;
            } else {
                error = "--input-gate must be on or off";
                return false;
            }
            options.gate_enabled_cli_override = true;
        } else if (argument == "--input-gate-threshold-db") {
            double value = 0.0;
            if (index + 1 >= argc ||
                !parse_finite_double(argv[index + 1], value) ||
                value < -80.0 || value > -20.0) {
                error = "--input-gate-threshold-db requires a finite value from -80 through -20 dB";
                return false;
            }
            options.input_gate_threshold_db = static_cast<float>(value);
            options.gate_threshold_cli_override = true;
            ++index;
        } else if (argument == "--midi-input") {
            if (index + 1 >= argc) {
                error = "--midi-input requires a device index";
                return false;
            }
            std::size_t device_index = 0U;
            if (!parse_size(argv[index + 1], device_index) ||
                device_index > std::numeric_limits<std::uint32_t>::max()) {
                error = "--midi-input requires a nonnegative 32-bit device index";
                return false;
            }
            options.midi_input_index = device_index;
            ++index;
        } else if (argument == "--midi-bindings") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--midi-bindings requires a file path";
                return false;
            }
            options.midi_bindings_path = argv[++index];
        } else if (argument == "--list-midi-inputs") {
            options.list_midi_inputs = true;
        } else if (argument == "--cabinet-ir-library-user") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--cabinet-ir-library-user requires a directory path";
                return false;
            }
            options.cabinet_ir_user_library_path = argv[++index];
        } else if (argument == "--cabinet-ir-library-factory") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--cabinet-ir-library-factory requires a directory path";
                return false;
            }
            options.cabinet_ir_factory_library_path = argv[++index];
        } else if (argument == "--cabinet-ir-recommendations") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--cabinet-ir-recommendations requires a file path";
                return false;
            }
            options.cabinet_ir_recommendations_path = argv[++index];
        } else if (argument == "--cabinet-ir-lock") {
            if (index + 1 >= argc) {
                error = "--cabinet-ir-lock requires on or off";
                return false;
            }
            const std::string_view lock_value(argv[index + 1]);
            if (lock_value == "on") {
                options.cabinet_ir_recommendations_lock_override = true;
            } else if (lock_value == "off") {
                options.cabinet_ir_recommendations_lock_override = false;
            } else {
                error = "--cabinet-ir-lock must be on or off";
                return false;
            }
            ++index;
        } else if (argument == "--nam-library-user") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--nam-library-user requires a directory path";
                return false;
            }
            options.nam_user_library_path = argv[++index];
        } else if (argument == "--nam-stage") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--nam-stage requires an explicit stage ID";
                return false;
            }
            options.nam_runtime_stage_id = argv[++index];
        } else if (argument == "--nam-model-select" ||
                   argument == "--nam-model-assign") {
            if (index + 3 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0') {
                error = std::string(argument) +
                        " requires SLOT, RELATIVE_PATH, and STAGE_ID";
                return false;
            }
            Options::NamSelection selection;
            std::size_t slot_number = 0U;
            if (!parse_size(argv[index + 1], slot_number) || slot_number == 0U ||
                slot_number > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = std::string(argument) + " SLOT must be from 1 through 9";
                return false;
            }
            selection.slot_index = slot_number - 1U;
            selection.relative_path = argv[index + 2];
            selection.stage_id = argv[index + 3];
            index += 3;
            if (argument == "--nam-model-select") {
                options.initial_nam_selection = std::move(selection);
            } else {
                options.offline_nam_assignment = std::move(selection);
            }
        } else if (argument == "--nam-pack-assign") {
            if (options.offline_nam_pack_assignment) {
                error = "--nam-pack-assign may be supplied only once";
                return false;
            }
            if (index + 3 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--") ||
                std::string_view(argv[index + 2]).starts_with("--") ||
                std::string_view(argv[index + 3]).starts_with("--")) {
                error = "--nam-pack-assign requires PACK_ID, SHA256, and STAGE_ID";
                return false;
            }
            if (!is_sha256_hex(argv[index + 1]) ||
                !is_sha256_hex(argv[index + 2])) {
                error = "--nam-pack-assign requires 64-character lowercase hexadecimal PACK_ID and SHA256 values";
                return false;
            }
            options.offline_nam_pack_assignment = Options::NamPackAssignment{
                argv[index + 1], argv[index + 2], argv[index + 3]};
            index += 3;
        } else if (argument == "--import-nam-model") {
            if (index + 3 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0') {
                error = "--import-nam-model requires SLOT, SOURCE, and LABEL";
                return false;
            }
            Options::NamImport request;
            std::size_t slot_number = 0U;
            if (!parse_size(argv[index + 1], slot_number) || slot_number == 0U ||
                slot_number > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = "--import-nam-model SLOT must be from 1 through 9";
                return false;
            }
            request.slot_index = slot_number - 1U;
            request.source = argv[index + 2];
            request.label = argv[index + 3];
            options.nam_import = std::move(request);
            index += 3;
        } else if (argument == "--update-nam-model-metadata") {
            if (options.nam_metadata_update) {
                error = "--update-nam-model-metadata may be supplied only once";
                return false;
            }
            if (index + 3 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' || argv[index + 3][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--") ||
                std::string_view(argv[index + 2]).starts_with("--") ||
                std::string_view(argv[index + 3]).starts_with("--")) {
                error = "--update-nam-model-metadata requires SLOT, SHA256, and LABEL";
                return false;
            }
            std::size_t slot_number = 0U;
            if (!parse_size(argv[index + 1], slot_number) ||
                slot_number == 0U ||
                slot_number > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = "--update-nam-model-metadata SLOT must be from 1 through 9";
                return false;
            }
            if (!is_sha256_hex(argv[index + 2])) {
                error = "--update-nam-model-metadata requires a 64-character lowercase hexadecimal SHA256";
                return false;
            }
            Options::NamMetadataUpdate request;
            request.slot_index = slot_number - 1U;
            request.model_sha256 = argv[index + 2];
            request.label = argv[index + 3];
            options.nam_metadata_update = std::move(request);
            index += 3;
        } else if (argument == "--import-nam-pack") {
            if (options.import_nam_pack) {
                error = "--import-nam-pack may be supplied only once";
                return false;
            }
            options.import_nam_pack = true;
        } else if (argument == "--nam-pack-model") {
            if (index + 2 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0' ||
                std::string_view(argv[index + 1]).starts_with("--") ||
                std::string_view(argv[index + 2]).starts_with("--")) {
                error = "--nam-pack-model requires SOURCE and LABEL";
                return false;
            }
            tabletfx::nam::UserNamModelPackSource source;
            source.source = argv[++index];
            source.label = argv[++index];
            options.nam_pack_sources.push_back(std::move(source));
        } else if (argument == "--nam-origin" ||
                   argument == "--nam-license" ||
                   argument == "--nam-attribution") {
            if (index + 1 >= argc ||
                std::string_view(argv[index + 1]).starts_with("--")) {
                error = std::string(argument) + " requires text";
                return false;
            }
            auto* destination = argument == "--nam-origin"
                ? &options.nam_import_origin
                : argument == "--nam-license"
                    ? &options.nam_import_license
                    : &options.nam_import_attribution;
            if (destination->has_value()) {
                error = std::string(argument) + " may be supplied only once";
                return false;
            }
            *destination = argv[++index];
        } else if (argument == "--list-nam-models") {
            options.list_nam_models = true;
        } else if (argument == "--list-nam-packs") {
            options.list_nam_packs = true;
        } else if (argument == "--cabinet-ir-select") {
            if (index + 2 >= argc || argv[index + 1][0] == '\0' ||
                argv[index + 2][0] == '\0') {
                error = "--cabinet-ir-select requires a collection and relative path";
                return false;
            }
            const std::string_view collection(argv[++index]);
            const std::filesystem::path relative_path(argv[++index]);
            CabinetIrLibraryCollection selected_collection;
            if (collection == "user") {
                selected_collection = CabinetIrLibraryCollection::user;
            } else if (collection == "factory") {
                selected_collection = CabinetIrLibraryCollection::factory;
            } else {
                error = "--cabinet-ir-select collection must be user or factory";
                return false;
            }
            options.initial_cabinet_ir_selection =
                std::pair{selected_collection, relative_path};
        } else if (argument == "--list-cabinet-irs") {
            options.list_cabinet_irs = true;
        } else if (argument == "--calibration-reference-recording") {
            if (index + 1 >= argc || argv[index + 1][0] == '\0') {
                error = "--calibration-reference-recording requires a WAV path";
                return false;
            }
            options.calibration_reference_recording_path = argv[++index];
        } else if (argument == "--calibration-reference-dbu") {
            if (index + 1 >= argc ||
                !parse_finite_double(argv[index + 1],
                                     options.calibration_reference_level_dbu)) {
                error = "--calibration-reference-dbu requires a finite number";
                return false;
            }
            ++index;
            options.calibration_reference_level_set = true;
        } else if (argument == "--calibration-recording-channel") {
            if (index + 1 >= argc) {
                error = "--calibration-recording-channel requires an index";
                return false;
            }
            const std::string_view value(argv[index + 1]);
            const auto parsed = std::from_chars(
                value.data(), value.data() + value.size(),
                options.calibration_recording_channel);
            if (value.empty() || parsed.ec != std::errc{} ||
                parsed.ptr != value.data() + value.size()) {
                error = "--calibration-recording-channel requires a nonnegative integer";
                return false;
            }
            ++index;
        } else if (argument == "--calibration-tone-hz") {
            if (index + 1 >= argc ||
                !parse_finite_double(argv[index + 1],
                                     options.calibration_tone_frequency_hz) ||
                options.calibration_tone_frequency_hz <= 0.0) {
                error = "--calibration-tone-hz requires a positive finite number";
                return false;
            }
            ++index;
        } else if (argument == "--calibration-reference-source") {
            if (index + 1 >= argc) {
                error = "--calibration-reference-source requires manual or manufacturer";
                return false;
            }
            const std::string_view value(argv[++index]);
            if (value == "manual") {
                options.calibration_reference_source =
                    input_calibration::ReferenceSource::manual;
            } else if (value == "manufacturer") {
                options.calibration_reference_source =
                    input_calibration::ReferenceSource::manufacturer;
            } else {
                error = "--calibration-reference-source must be manual or manufacturer";
                return false;
            }
        } else {
            error = "unknown option '" + std::string(argument) + "'";
            return false;
        }
    }
    const bool has_nam_provenance = options.nam_import_origin.has_value() ||
        options.nam_import_license.has_value() ||
        options.nam_import_attribution.has_value();
    const bool has_nam_import = options.nam_import.has_value() ||
        options.import_nam_pack;
    const bool has_nam_metadata_update = options.nam_metadata_update.has_value();
    if (options.nam_import && options.import_nam_pack) {
        error = "--import-nam-model and --import-nam-pack are mutually exclusive";
        return false;
    }
    if (has_nam_import &&
        (!options.nam_import_origin || options.nam_import_origin->empty() ||
         !options.nam_import_license || options.nam_import_license->empty() ||
         !options.nam_import_attribution ||
         options.nam_import_attribution->empty())) {
        error = "NAM import requires --nam-origin, --nam-license, and --nam-attribution";
        return false;
    }
    if (has_nam_provenance && !has_nam_import && !has_nam_metadata_update) {
        error = "--nam-origin, --nam-license, and --nam-attribution require an NAM import or metadata update";
        return false;
    }
    if (has_nam_metadata_update &&
        (!options.nam_import_origin || !options.nam_import_license ||
         !options.nam_import_attribution)) {
        error = "--update-nam-model-metadata requires --nam-origin, --nam-license, and --nam-attribution (use an empty value to clear a declaration)";
        return false;
    }
    if (options.nam_import) {
        options.nam_import->provenance = {
            *options.nam_import_origin,
            *options.nam_import_license,
            *options.nam_import_attribution};
    }
    if (options.import_nam_pack && options.nam_pack_sources.empty()) {
        error = "--import-nam-pack requires at least one --nam-pack-model SOURCE LABEL";
        return false;
    }
    if (!options.import_nam_pack && !options.nam_pack_sources.empty()) {
        error = "--nam-pack-model requires --import-nam-pack";
        return false;
    }
    if (options.import_nam_pack) {
        const AssetProvenance provenance{
            *options.nam_import_origin,
            *options.nam_import_license,
            *options.nam_import_attribution};
        for (auto& source : options.nam_pack_sources) {
            source.provenance = provenance;
        }
    }
    if (options.nam_metadata_update) {
        options.nam_metadata_update->provenance = {
            *options.nam_import_origin,
            *options.nam_import_license,
            *options.nam_import_attribution};
    }
    const bool has_stage_moves = !options.stage_moves.empty();
    const bool has_stage_inserts = !options.stage_inserts.empty();
    const bool has_scene_creations = !options.scene_creations.empty();
    const bool has_cabinet_fir_edits = !options.cabinet_fir_edits.empty();
    const bool has_offline_graph_edits =
        !options.parameter_edits.empty() || has_cabinet_fir_edits ||
        has_scene_creations ||
        !options.stage_removals.empty() || has_stage_moves || has_stage_inserts;
    if (has_cabinet_fir_edits &&
        (!options.parameter_edits.empty() || has_scene_creations ||
         !options.stage_removals.empty() || has_stage_moves || has_stage_inserts ||
         options.initial_nam_selection || options.offline_nam_assignment ||
         options.offline_nam_pack_assignment || options.nam_import ||
         options.nam_metadata_update || options.import_nam_pack ||
         options.initial_cabinet_ir_selection)) {
        error = "custom cabinet FIR edits cannot be combined with other offline graph or library operations";
        return false;
    }
    if (has_scene_creations &&
        (!options.parameter_edits.empty() || !options.stage_removals.empty() ||
         has_stage_moves || has_stage_inserts)) {
        error = "scene creation cannot be combined with other offline graph edits";
        return false;
    }
    if ((!options.parameter_edits.empty() &&
         (!options.stage_removals.empty() || has_stage_moves ||
          has_stage_inserts)) ||
        (!options.stage_removals.empty() &&
         (has_stage_moves || has_stage_inserts)) ||
        (has_stage_moves && has_stage_inserts)) {
        error = "stage insertion, removal, movement, and parameter edits cannot be combined in one offline graph edit";
        return false;
    }
    if (has_offline_graph_edits) {
        if (options.preset_paths.size() != 1U) {
            error = "offline graph edits require exactly one --preset file";
            return false;
        }
        if (options.save_as_path.empty()) {
            error = "offline graph edits require --save-as FILE";
            return false;
        }
        if (options.has_non_parameter_edit_operation_option) {
            error = "offline graph edits cannot be combined with audio, calibration, listing, model selection, or other operations";
            return false;
        }
    }
    const bool cabinet_ir_lock_only =
        options.cabinet_ir_recommendations_lock_override.has_value() &&
        options.preset_paths.empty() && !options.list_cabinet_irs &&
        !options.list_nam_models && !options.list_nam_packs &&
        !options.list_midi_inputs && !options.nam_import &&
        !options.nam_metadata_update &&
        !options.import_nam_pack && !options.offline_nam_pack_assignment &&
        !options.initial_cabinet_ir_selection && !options.initial_nam_selection &&
        !options.offline_nam_assignment;
    if (!options.help && options.preset_paths.empty() &&
        !options.list_cabinet_irs && !options.list_nam_models &&
        !options.list_nam_packs && !options.list_midi_inputs &&
        !options.nam_import &&
        !options.nam_metadata_update &&
        !options.import_nam_pack && !options.offline_nam_pack_assignment &&
        !cabinet_ir_lock_only) {
        error = "at least one --preset file is required";
        return false;
    }
    if (options.cabinet_ir_recommendations_lock_override.has_value() &&
        (options.list_cabinet_irs || options.list_nam_models ||
         options.list_nam_packs || options.list_midi_inputs ||
         options.nam_import || options.nam_metadata_update ||
         options.import_nam_pack ||
         options.offline_nam_assignment ||
         options.offline_nam_pack_assignment ||
         options.initial_cabinet_ir_selection ||
         options.initial_nam_selection)) {
        error = "--cabinet-ir-lock cannot be combined with listing, import, assignment, or initial model-selection operations";
        return false;
    }
    if (options.list_midi_inputs &&
        (!options.preset_paths.empty() || options.midi_input_index.has_value() ||
         !options.midi_bindings_path.empty())) {
        error = "--list-midi-inputs cannot be combined with preset or MIDI binding options";
        return false;
    }
    if (!options.midi_bindings_path.empty() &&
        !options.midi_input_index.has_value()) {
        error = "--midi-bindings requires an explicit --midi-input INDEX";
        return false;
    }
    const bool has_cabinet_ir_library =
        !options.cabinet_ir_user_library_path.empty() ||
        !options.cabinet_ir_factory_library_path.empty();
    if ((options.list_cabinet_irs || options.initial_cabinet_ir_selection) &&
        !has_cabinet_ir_library) {
        error = "Cabinet IR listing or selection requires a user or factory library directory";
        return false;
    }
    if (options.list_cabinet_irs && options.initial_cabinet_ir_selection) {
        error = "--list-cabinet-irs cannot be combined with --cabinet-ir-select";
        return false;
    }
    if ((options.list_nam_models || options.list_nam_packs ||
         options.nam_import || options.import_nam_pack ||
         options.nam_metadata_update) &&
        options.nam_user_library_path.empty()) {
        error = "NAM listing, import, or metadata update requires --nam-library-user DIR";
        return false;
    }
    if (has_nam_metadata_update && options.has_non_metadata_operation_option) {
        error = "--update-nam-model-metadata is an offline standalone operation and cannot be combined with preset, audio, listing, import, assignment, or calibration options";
        return false;
    }
    if ((options.initial_nam_selection || options.offline_nam_assignment) &&
        options.nam_user_library_path.empty()) {
        error = "NAM model selection requires --nam-library-user DIR";
        return false;
    }
    if (options.offline_nam_pack_assignment &&
        options.nam_user_library_path.empty()) {
        error = "NAM pack assignment requires --nam-library-user DIR";
        return false;
    }
    if (!options.nam_runtime_stage_id.empty() &&
        options.nam_user_library_path.empty()) {
        error = "--nam-stage requires --nam-library-user DIR";
        return false;
    }
    if (!options.nam_runtime_stage_id.empty() &&
        options.preset_paths.empty()) {
        error = "--nam-stage requires a --preset file";
        return false;
    }
    if (options.list_nam_models &&
        (options.list_nam_packs || options.nam_import || options.import_nam_pack ||
         options.initial_nam_selection ||
         options.offline_nam_assignment || !options.preset_paths.empty() ||
         options.offline_nam_pack_assignment ||
         !options.initial_scene.empty() || !options.save_as_path.empty() ||
         !options.nam_runtime_stage_id.empty() ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set)) {
        error = "--list-nam-models cannot be combined with import, preset, or calibration options";
        return false;
    }
    if (options.list_nam_packs &&
        (options.list_nam_models || options.nam_import || options.import_nam_pack ||
         options.initial_nam_selection || options.offline_nam_assignment ||
         options.offline_nam_pack_assignment ||
         !options.preset_paths.empty() || !options.initial_scene.empty() ||
         !options.save_as_path.empty() || !options.nam_runtime_stage_id.empty() ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set || has_nam_provenance)) {
        error = "--list-nam-packs cannot be combined with import, preset, or calibration options";
        return false;
    }
    if (options.nam_import &&
        (options.list_nam_models || options.list_nam_packs || options.import_nam_pack ||
         options.initial_nam_selection ||
         options.offline_nam_assignment || !options.preset_paths.empty() ||
         options.offline_nam_pack_assignment ||
         !options.initial_scene.empty() || !options.save_as_path.empty() ||
         !options.nam_runtime_stage_id.empty() || options.list_cabinet_irs ||
         options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set)) {
        error = "--import-nam-model cannot be combined with preset or calibration options";
        return false;
    }
    if (options.import_nam_pack &&
        (options.list_nam_models || options.list_nam_packs || options.nam_import ||
         options.initial_nam_selection || options.offline_nam_assignment ||
         options.offline_nam_pack_assignment ||
         !options.preset_paths.empty() || !options.initial_scene.empty() ||
         !options.save_as_path.empty() || !options.nam_runtime_stage_id.empty() ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set)) {
        error = "--import-nam-pack cannot be combined with other NAM, preset, or calibration operations";
        return false;
    }
    if ((options.initial_nam_selection || options.offline_nam_assignment) &&
        options.offline_nam_pack_assignment) {
        error = "per-slot NAM selection and --nam-pack-assign are mutually exclusive";
        return false;
    }
    if (options.initial_nam_selection && options.offline_nam_assignment) {
        error = "--nam-model-select and --nam-model-assign are mutually exclusive";
        return false;
    }
    if (options.initial_nam_selection && !options.nam_runtime_stage_id.empty()) {
        if (options.initial_nam_selection->stage_id !=
            options.nam_runtime_stage_id) {
            error = "--nam-stage must match the stage ID in --nam-model-select";
            return false;
        }
    }
    if (options.initial_nam_selection && options.preset_paths.empty()) {
        error = "--nam-model-select requires a --preset file";
        return false;
    }
    if (options.offline_nam_assignment && options.preset_paths.size() != 1U) {
        error = "--nam-model-assign requires exactly one --preset file";
        return false;
    }
    if (options.offline_nam_assignment && options.save_as_path.empty()) {
        error = "--nam-model-assign requires --save-as FILE";
        return false;
    }
    if (options.offline_nam_pack_assignment &&
        options.preset_paths.size() != 1U) {
        error = "--nam-pack-assign requires exactly one --preset file";
        return false;
    }
    if (options.offline_nam_pack_assignment && options.save_as_path.empty()) {
        error = "--nam-pack-assign requires --save-as FILE";
        return false;
    }
    if (options.offline_nam_assignment &&
        !options.nam_runtime_stage_id.empty()) {
        error = "--nam-stage cannot be combined with offline --nam-model-assign";
        return false;
    }
    if (options.offline_nam_pack_assignment &&
        !options.nam_runtime_stage_id.empty()) {
        error = "--nam-stage cannot be combined with offline --nam-pack-assign";
        return false;
    }
    if (options.offline_nam_assignment &&
        (options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set)) {
        error = "--nam-model-assign cannot be combined with Cabinet IR or calibration options";
        return false;
    }
    if (options.offline_nam_pack_assignment &&
        (options.list_nam_models || options.list_nam_packs ||
         options.nam_import || options.import_nam_pack ||
         options.initial_nam_selection || options.offline_nam_assignment ||
         !options.initial_scene.empty() ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set)) {
        error = "--nam-pack-assign cannot be combined with other NAM, Cabinet IR, or calibration operations";
        return false;
    }
    if (options.list_cabinet_irs && !options.preset_paths.empty()) {
        error = "--list-cabinet-irs does not require or accept --preset";
        return false;
    }
    if (options.list_cabinet_irs &&
        (!options.initial_scene.empty() || !options.save_as_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty())) {
        error = "--list-cabinet-irs cannot be combined with preset or calibration options";
        return false;
    }
    if (options.initial_cabinet_ir_selection && options.preset_paths.empty()) {
        error = "--cabinet-ir-select requires a --preset file";
        return false;
    }
    if (options.initial_cabinet_ir_selection &&
        ((options.initial_cabinet_ir_selection->first ==
              CabinetIrLibraryCollection::user &&
          options.cabinet_ir_user_library_path.empty()) ||
         (options.initial_cabinet_ir_selection->first ==
              CabinetIrLibraryCollection::factory &&
          options.cabinet_ir_factory_library_path.empty()))) {
        error = "the selected Cabinet IR collection has no configured directory";
        return false;
    }
    const bool has_reference_recording =
        !options.calibration_reference_recording_path.empty();
    if (has_reference_recording != options.calibration_reference_level_set) {
        error = "calibration reference recording and --calibration-reference-dbu must be supplied together";
        return false;
    }
    return true;
}

bool scene_stages(const PresetDocument& document, std::string_view scene_id,
                  std::vector<Stage>& stages, std::string& error) {
    stages = document.stages;
    if (scene_id.empty()) return true;
    const auto scene = std::find_if(
        document.scenes.begin(), document.scenes.end(),
        [scene_id](const Scene& item) { return item.id == scene_id; });
    if (scene == document.scenes.end()) {
        error = "scene '" + std::string(scene_id) + "' is not in this preset";
        return false;
    }
    for (const auto& override_value : scene->overrides) {
        const auto stage = std::find_if(
            stages.begin(), stages.end(), [&override_value](const Stage& item) {
                return item.id == override_value.stage_id;
            });
        if (stage == stages.end()) {
            error = "scene refers to a stage that is not in the preset";
            return false;
        }
        if (override_value.enabled.has_value()) {
            stage->enabled = *override_value.enabled;
        }
        for (const auto& parameter_override : override_value.parameters) {
            const auto parameter = std::find_if(
                stage->parameters.begin(), stage->parameters.end(),
                [&parameter_override](const Parameter& item) {
                    return item.id == parameter_override.id;
                });
            if (parameter == stage->parameters.end()) {
                error = "scene parameter is absent from its preset stage";
                return false;
            }
            *parameter = parameter_override;
        }
    }
    return true;
}

std::optional<std::string> preset_stage_asset_sha256(
    const PresetDocument& document, const std::string_view scene_id,
    const std::string_view stage_id, const std::string_view effect_id,
    const std::string_view parameter_id,
    const AssetKind expected_kind) {
    std::vector<Stage> stages;
    std::string error;
    if (!scene_stages(document, scene_id, stages, error)) return std::nullopt;
    const auto stage = std::find_if(
        stages.begin(), stages.end(), [stage_id, effect_id](const Stage& item) {
            return item.id == stage_id && item.effect_id == effect_id;
        });
    if (stage == stages.end()) return std::nullopt;
    const auto parameter = std::find_if(
        stage->parameters.begin(), stage->parameters.end(),
        [parameter_id](const Parameter& item) { return item.id == parameter_id; });
    if (parameter == stage->parameters.end() ||
        parameter->type != ParameterType::asset) {
        return std::nullopt;
    }
    const auto* asset_id = std::get_if<std::string>(&parameter->value);
    if (asset_id == nullptr) return std::nullopt;
    const auto asset = std::find_if(
        document.assets.begin(), document.assets.end(),
        [asset_id](const AssetRef& item) { return item.id == *asset_id; });
    if (asset == document.assets.end() || asset->kind != expected_kind ||
        asset->sha256.size() != 64U ||
        !std::all_of(asset->sha256.begin(), asset->sha256.end(),
                     [](const char value) {
                         return (value >= '0' && value <= '9') ||
                                (value >= 'a' && value <= 'f');
                     })) {
        return std::nullopt;
    }
    return asset->sha256;
}

std::optional<std::string> preset_nam_model_sha256(
    const PresetDocument& document, const std::string_view scene_id,
    const std::string_view stage_id) {
    return preset_stage_asset_sha256(
        document, scene_id, stage_id, "nam-amp", "model",
        AssetKind::nam_model);
}

std::optional<std::string> preset_cabinet_ir_sha256(
    const PresetDocument& document, const std::string_view scene_id) {
    std::vector<Stage> stages;
    std::string error;
    if (!scene_stages(document, scene_id, stages, error)) return std::nullopt;
    const Stage* only_cabinet = nullptr;
    for (const auto& stage : stages) {
        if (stage.effect_id != "cabinet-ir") continue;
        if (only_cabinet != nullptr) return std::nullopt;
        only_cabinet = &stage;
    }
    if (only_cabinet == nullptr) return std::nullopt;
    return preset_stage_asset_sha256(
        document, scene_id, only_cabinet->id, "cabinet-ir", "ir",
        AssetKind::impulse_response);
}

bool stage_number(const Stage& stage, const std::string_view parameter_id,
                  const double default_value, const double minimum,
                  const double maximum, double& result, std::string& error) {
    result = tabletfx::audio::preset::canonical_runtime_number(default_value);
    const auto parameter = std::find_if(
        stage.parameters.begin(), stage.parameters.end(),
        [parameter_id](const Parameter& item) {
            return item.id == parameter_id;
        });
    if (parameter == stage.parameters.end()) return true;
    const auto* value = std::get_if<double>(&parameter->value);
    if (parameter->type != ParameterType::number || value == nullptr ||
        !std::isfinite(*value) || *value < minimum || *value > maximum) {
        error = "preset stage has an unsupported '" +
                std::string(parameter_id) + "' value";
        return false;
    }
    result = tabletfx::audio::preset::canonical_runtime_number(*value);
    return true;
}

bool stage_delay_ms(const Stage& stage, double& delay_ms,
                    std::string& error) {
    return stage_number(stage, "time_ms", 350.0, 1.0, 2000.0,
                        delay_ms, error);
}

bool stage_dattorro_tail_frames(const Stage& stage,
                                const std::uint32_t sample_rate_hz,
                                std::size_t& tail_frames,
                                std::string& error) {
    double time_seconds = 1.5;
    double predelay_ms = 12.0;
    if (!stage_number(stage, "time_seconds", 1.5, 0.2, 10.0,
                      time_seconds, error) ||
        !stage_number(stage, "predelay_ms", 12.0, 0.0, 100.0,
                      predelay_ms, error)) {
        return false;
    }
    std::string_view mode = "room";
    const auto mode_parameter = std::find_if(
        stage.parameters.begin(), stage.parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "mode"; });
    if (mode_parameter != stage.parameters.end()) {
        const auto* value = mode_parameter->type == ParameterType::choice
            ? std::get_if<std::string>(&mode_parameter->value) : nullptr;
        if (value == nullptr || (*value != "room" && *value != "plate" &&
                                 *value != "large")) {
            error = "enabled Dattorro reverb has an unsupported mode choice";
            return false;
        }
        mode = *value;
    }
    const double mode_time_scale = mode == "large" ? 1.2 : 1.0;
    const double frames = std::ceil(
        static_cast<double>(sample_rate_hz) *
        (time_seconds * mode_time_scale + predelay_ms / 1000.0));
    if (!std::isfinite(frames) || frames < 1.0 ||
        frames > static_cast<double>(
            std::numeric_limits<std::size_t>::max())) {
        error = "enabled Dattorro reverb tail exceeds the supported host bound";
        return false;
    }
    tail_frames = static_cast<std::size_t>(frames);
    return true;
}

bool outgoing_tail_policy(const PresetDocument& document,
                          std::string_view scene_id,
                          const std::uint32_t sample_rate_hz,
                          GraphTailPolicy& result, std::string& error) {
    std::vector<Stage> stages;
    if (!scene_stages(document, scene_id, stages, error)) return false;
    std::size_t delay_lead_frames = 0U;
    std::size_t reverb_tail_frames = 0U;
    for (const auto& stage : stages) {
        if (!stage.enabled) continue;
        if (stage.effect_id == "delay") {
            double delay_ms = 0.0;
            if (!stage_delay_ms(stage, delay_ms, error)) return false;
            const double frame_count = std::ceil(
                static_cast<double>(sample_rate_hz) * delay_ms / 1000.0);
            if (!std::isfinite(frame_count) || frame_count < 1.0 ||
                frame_count > static_cast<double>(
                    std::numeric_limits<std::size_t>::max() -
                    delay_lead_frames)) {
                error = "outgoing delay window exceeds the supported bound";
                return false;
            }
            delay_lead_frames += static_cast<std::size_t>(frame_count);
        } else if (stage.effect_id == "dattorro-reverb") {
            std::size_t stage_tail_frames = 0U;
            if (!stage_dattorro_tail_frames(
                    stage, sample_rate_hz, stage_tail_frames, error)) {
                return false;
            }
            if (stage_tail_frames > std::numeric_limits<std::size_t>::max() -
                                        reverb_tail_frames) {
                error = "outgoing Dattorro tail exceeds the supported host bound";
                return false;
            }
            reverb_tail_frames += stage_tail_frames;
        }
    }
    if (delay_lead_frames == 0U && reverb_tail_frames == 0U) {
        result = GraphTailPolicy::cut();
        return true;
    }

    const std::size_t quiet_frames =
        static_cast<std::size_t>(sample_rate_hz) * kTailQuietWindowMs / 1000U;
    constexpr std::size_t ramp_frames =
        RealtimeEffectGraphSwitcher::kTailRampFrames;
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    std::size_t maximum_frames = delay_lead_frames;
    if (delay_lead_frames > maximum - maximum_frames ||
        reverb_tail_frames > maximum - maximum_frames - delay_lead_frames ||
        quiet_frames > maximum - maximum_frames - delay_lead_frames -
                           reverb_tail_frames ||
        ramp_frames > maximum - maximum_frames - delay_lead_frames -
                          reverb_tail_frames - quiet_frames) {
        error = "outgoing effect tail window overflows the host bound";
        return false;
    }
    maximum_frames += delay_lead_frames + reverb_tail_frames +
                      quiet_frames + ramp_frames;
    result = GraphTailPolicy::drain(maximum_frames, quiet_frames);
    return true;
}

void print_active(const PresetDocument& document, std::string_view scene_id,
                  std::size_t selected_stage) {
    std::cout << "Active preset: " << document.name << " [" << document.id << ']';
    std::cout << ", scene: " << (scene_id.empty() ? "base" : scene_id);
    std::vector<Stage> stages;
    std::string error;
    if (!document.stages.empty() && scene_stages(document, scene_id, stages, error)) {
        const std::size_t stage_index =
            std::min(selected_stage, stages.size() - 1U);
        const auto& stage = stages[stage_index];
        std::cout << ", selected stage " << (stage_index + 1U) << '/'
                  << stages.size() << " (" << stage.effect_id << ", "
                  << (stage.enabled ? "on" : "off") << ')';
    }
    std::cout << '\n';
}

void print_global_peaks(WasapiPresetGraphProcessor& processor) {
    const float input_peak = processor.take_input_peak();
    const float output_peak = processor.take_output_peak();
    const auto dbfs = [](const float peak) {
        return peak > 0.0F
            ? 20.0 * std::log10(static_cast<double>(peak))
            : -std::numeric_limits<double>::infinity();
    };
    std::cout << "Input peak (post-trim, pre-gate): " << dbfs(input_peak)
              << " dBFS; final output peak: " << dbfs(output_peak)
              << " dBFS. Meter holds consumed.\n";
}

} // namespace

int main(int argc, char** argv) {
    const int share_status = tabletfx::audio::preset_share_cli::try_run(
        argc, argv);
    if (share_status >= 0) return share_status;
    Options options;
    std::string error;
    if (!parse_options(argc, argv, options, error)) {
        std::cerr << "Invalid options: " << error << '\n';
        print_usage(argv[0]);
        return 2;
    }
    if (options.help) {
        print_usage(argv[0]);
        return 0;
    }
    if (options.nam_metadata_update) {
        const auto& request = *options.nam_metadata_update;
        const auto updated = tabletfx::nam::update_user_nam_model_metadata(
            options.nam_user_library_path, request.slot_index,
            request.model_sha256, request.label, request.provenance);
        if (!updated.committed) {
            std::cerr << "Could not update NAM model metadata: "
                      << updated.error << '\n';
            return 1;
        }
        std::cout << "Updated NAM model metadata: ";
        print_nam_entry(updated.entry);
        return 0;
    }
    if (options.list_midi_inputs) return list_midi_inputs();

    if (options.cabinet_ir_recommendations_path.empty()) {
        options.cabinet_ir_recommendations_path =
            default_cabinet_ir_recommendations_path().value_or(
                std::filesystem::path{});
    }
    CabinetIrRecommendationStore cabinet_ir_recommendations;
    bool cabinet_ir_recommendations_invalid = false;
    std::string cabinet_ir_recommendations_error;
    if (!load_cabinet_ir_recommendations_if_present(
            options.cabinet_ir_recommendations_path,
            cabinet_ir_recommendations,
            cabinet_ir_recommendations_invalid,
            cabinet_ir_recommendations_error)) {
        std::cerr << "Warning: Cabinet IR recommendations were not loaded: "
                  << cabinet_ir_recommendations_error
                  << "; automatic recommendations are disabled and the file will not be overwritten.\n";
    }
    if (options.cabinet_ir_recommendations_lock_override.has_value()) {
        auto candidate = cabinet_ir_recommendations;
        candidate.set_locked(
            *options.cabinet_ir_recommendations_lock_override);
        const bool persisted = persist_cabinet_ir_recommendations(
            options.cabinet_ir_recommendations_path, candidate,
            cabinet_ir_recommendations_invalid,
            cabinet_ir_recommendations_error);
        cabinet_ir_recommendations = std::move(candidate);
        if (persisted) {
            std::cout << "Cabinet IR recommendation lock saved: "
                      << (cabinet_ir_recommendations.locked() ? "on" : "off")
                      << ".\n";
        } else {
            std::cerr << "Cabinet IR recommendation lock applies only to this session: "
                      << cabinet_ir_recommendations_error << ".\n";
            if (options.preset_paths.empty()) return 1;
        }
        if (options.preset_paths.empty()) return 0;
    }

    if (options.import_nam_pack) {
        const auto imported = tabletfx::nam::import_user_nam_model_pack(
            options.nam_user_library_path, options.nam_pack_sources);
        if (!imported.committed) {
            std::cerr << "Could not import NAM model pack: " << imported.error
                      << '\n';
            return 1;
        }
        std::cout << (imported.reused_existing ? "Reused" : "Imported")
                  << " NAM pack: ";
        print_nam_pack(imported.pack);
        return 0;
    }

    if (options.nam_import) {
        const auto& request = *options.nam_import;
        const auto imported = tabletfx::nam::import_user_nam_model(
            options.nam_user_library_path, request.slot_index,
            request.source, request.label, request.provenance);
        if (!imported.committed) {
            std::cerr << "Could not import NAM model: " << imported.error << '\n';
            return 1;
        }
        std::cout << (imported.reused_existing ? "Reused" : "Imported")
                  << " NAM model: ";
        print_nam_entry(imported.entry);
        return 0;
    }

    tabletfx::nam::UserNamModelLibraryScan nam_library;
    if (options.list_nam_models) {
        if (!scan_nam_library(options.nam_user_library_path, nam_library, error)) {
            std::cerr << "Could not scan NAM library: " << error << '\n';
            return 1;
        }
        if (nam_library.entries.empty()) {
            std::cout << "NAM model library is empty.\n";
            return 0;
        }
        for (const auto& entry : nam_library.entries) print_nam_entry(entry);
        return 0;
    }

    if (options.list_nam_packs) {
        tabletfx::nam::UserNamModelPackScan packs;
        if (!scan_nam_packs(options.nam_user_library_path, packs, error)) {
            std::cerr << "Could not scan NAM model packs: " << error << '\n';
            return 1;
        }
        if (packs.packs.empty()) {
            std::cout << "NAM model pack library is empty.\n";
        } else {
            for (const auto& pack : packs.packs) print_nam_pack(pack);
        }
        for (const auto& issue : packs.issues) {
            std::cerr << "NAM model pack skipped " << issue.path << ": "
                      << issue.message << '\n';
        }
        return 0;
    }

    std::vector<PresetDocument> presets;
    std::vector<std::filesystem::path> preset_asset_roots;
    presets.reserve(options.preset_paths.size());
    preset_asset_roots.reserve(options.preset_paths.size());
    for (const auto& path : options.preset_paths) {
        PresetDocument document;
        if (!load_file(path, document, error)) {
            std::cerr << "Could not load preset '" << path.string()
                      << "': " << error << '\n';
            return 1;
        }
        std::filesystem::path asset_root;
        if (!preset_host::asset_root_for_preset(path, asset_root, error)) {
            std::cerr << "Could not resolve preset asset root for '"
                      << path.string() << "': " << error << '\n';
            return 1;
        }
        presets.push_back(std::move(document));
        preset_asset_roots.push_back(std::move(asset_root));
    }
    if (!options.save_as_path.empty() &&
        !validate_save_as_destination(options.save_as_path,
                                      options.preset_paths, error)) {
        std::cerr << "Invalid --save-as destination: " << error << '\n';
        return 2;
    }
    if (!options.scene_creations.empty()) {
        if (!save_scene_creations_as_new_preset(
                options, presets.front(), options.preset_paths.front(), error)) {
            std::cerr << "Could not save preset scene creation: " << error << '\n';
            return 1;
        }
        return 0;
    }
    if (!options.stage_inserts.empty()) {
        if (!save_stage_insertions_as_new_preset(
                options, presets.front(), options.preset_paths.front(),
                preset_asset_roots.front(), error)) {
            std::cerr << "Could not save preset stage insertion: " << error << '\n';
            return 1;
        }
        return 0;
    }
    if (!options.stage_removals.empty()) {
        if (!save_stage_removals_as_new_preset(
                options, presets.front(), options.preset_paths.front(), error)) {
            std::cerr << "Could not save preset stage removals: " << error << '\n';
            return 1;
        }
        return 0;
    }
    if (!options.stage_moves.empty()) {
        if (!save_stage_moves_as_new_preset(
                options, presets.front(), options.preset_paths.front(), error)) {
            std::cerr << "Could not save preset stage reorder: " << error << '\n';
            return 1;
        }
        return 0;
    }
    if (!options.cabinet_fir_edits.empty()) {
        if (!save_cabinet_fir_edits_as_new_preset(
                options, presets.front(), options.preset_paths.front(),
                preset_asset_roots.front(), error)) {
            std::cerr << "Could not save custom cabinet FIR edits: "
                      << error << '\n';
            return 1;
        }
        return 0;
    }
    if (!options.parameter_edits.empty()) {
        if (!save_parameter_edits_as_new_preset(
                options, presets.front(), options.preset_paths.front(),
                preset_asset_roots.front(), error)) {
            std::cerr << "Could not save typed parameter edits: " << error << '\n';
            return 1;
        }
        return 0;
    }
    if (options.offline_nam_pack_assignment) {
        const auto& selection = *options.offline_nam_pack_assignment;
        auto& target_document = presets.front();
        std::filesystem::path output_asset_root;
        if (!preset_host::asset_root_for_preset(
                options.save_as_path, output_asset_root, error) ||
            output_asset_root != preset_asset_roots.front()) {
            if (error.empty()) {
                error = "NAM pack assignment Save As must stay in the source preset asset root";
            }
            std::cerr << "Could not assign NAM pack member: " << error << '\n';
            return 2;
        }
        if (!preset_host::validate_asset_save_as_destination(
                options.preset_paths.front(), options.save_as_path,
                target_document, error)) {
            std::cerr << "Could not assign NAM pack member: " << error << '\n';
            return 2;
        }

        tabletfx::nam::UserNamModelPackScan pack_library;
        if (!scan_nam_packs(options.nam_user_library_path, pack_library,
                            error)) {
            std::cerr << "Could not scan NAM model packs: " << error << '\n';
            return 1;
        }
        const auto attached =
            tabletfx::nam::attach_user_nam_model_pack_entry(
                pack_library, selection.pack_id, selection.model_sha256,
                selection.stage_id, target_document, preset_asset_roots.front());
        if (!attached.committed) {
            std::cerr << "Could not assign NAM pack member to stage '"
                      << selection.stage_id << "': " << attached.error << '\n';
            return 1;
        }
        if (!save_as_file(options.save_as_path, target_document,
                          options.preset_paths, error)) {
            std::cerr << "Could not save NAM pack assignment: " << error << '\n';
            return 1;
        }
        std::cout << "Assigned NAM pack member pack=" << selection.pack_id
                  << " sha256=" << attached.asset.sha256
                  << " path=" << attached.asset.relative_path
                  << " to stage=" << selection.stage_id
                  << " and saved " << options.save_as_path.string() << '\n';
        return 0;
    }
    if (!options.initial_scene.empty() &&
        std::none_of(presets.front().scenes.begin(), presets.front().scenes.end(),
                     [&options](const Scene& scene) {
                         return scene.id == options.initial_scene;
                     })) {
        std::cerr << "Initial scene '" << options.initial_scene
                  << "' is not present in the first preset\n";
        return 1;
    }

    std::size_t nam_cursor = 0U;
    std::string nam_runtime_stage_id = options.nam_runtime_stage_id;
    if (options.initial_nam_selection || options.offline_nam_assignment ||
        !nam_runtime_stage_id.empty()) {
        if (!scan_nam_library(options.nam_user_library_path, nam_library, error)) {
            std::cerr << "Could not scan NAM library: " << error << '\n';
            return 1;
        }
    }
    if (options.initial_nam_selection || options.offline_nam_assignment) {
        const auto& selection = options.initial_nam_selection
            ? *options.initial_nam_selection : *options.offline_nam_assignment;
        const auto* entry = find_nam_entry(
            nam_library, selection.slot_index, selection.relative_path);
        if (entry == nullptr) {
            std::cerr << "Could not select NAM library model: requested slot and relative path are not in the complete library scan\n";
            return 1;
        }
        if (!options.save_as_path.empty()) {
            std::filesystem::path output_asset_root;
            if (!preset_host::asset_root_for_preset(
                    options.save_as_path, output_asset_root, error) ||
                output_asset_root != preset_asset_roots.front()) {
                if (error.empty()) {
                    error = "NAM model selection Save As must stay in the source preset asset root";
                }
                std::cerr << "Could not select NAM model: " << error << '\n';
                return 2;
            }
        }
        auto& target_document = presets.front();
        const auto attached =
            tabletfx::nam::attach_user_nam_model_library_entry(
                nam_library, *entry, selection.stage_id, target_document,
                preset_asset_roots.front());
        if (!attached.committed) {
            std::cerr << "Could not select NAM model for stage '"
                      << selection.stage_id << "': " << attached.error << '\n';
            return 1;
        }
        nam_runtime_stage_id = selection.stage_id;
        const auto selected = std::find_if(
            nam_library.entries.begin(), nam_library.entries.end(),
            [entry](const auto& item) {
                return item.slot_index == entry->slot_index &&
                       item.sha256 == entry->sha256;
            });
        if (selected != nam_library.entries.end()) {
            nam_cursor = (static_cast<std::size_t>(
                selected - nam_library.entries.begin()) + 1U) %
                nam_library.entries.size();
        }
        if (options.offline_nam_assignment) {
            if (!preset_host::validate_asset_save_as_destination(
                    options.preset_paths.front(), options.save_as_path,
                    target_document, error) ||
                !save_as_file(options.save_as_path, target_document,
                              options.preset_paths, error)) {
                std::cerr << "Could not save NAM model assignment: "
                          << error << '\n';
                return 1;
            }
            std::cout << "Assigned NAM model sha256=" << entry->sha256
                      << " slot=" << (entry->slot_index + 1U)
                      << " path=" << entry->relative_path.generic_string()
                      << " to stage=" << selection.stage_id
                      << " and saved " << options.save_as_path.string() << '\n';
            return 0;
        }
        std::cout << "Initial NAM model selected: stage=" << selection.stage_id
                  << " slot=" << (entry->slot_index + 1U)
                  << " path=" << entry->relative_path.generic_string()
                  << " sha256=" << entry->sha256 << '\n';
    }

    CabinetIrLibraryScan cabinet_ir_library;
    std::size_t cabinet_ir_cursor = 0U;
    const bool cabinet_ir_library_configured =
        !options.cabinet_ir_user_library_path.empty() ||
        !options.cabinet_ir_factory_library_path.empty();
    if (cabinet_ir_library_configured) {
        cabinet_ir_library = scan_cabinet_ir_library(
            options.cabinet_ir_user_library_path,
            options.cabinet_ir_factory_library_path);
        if (!cabinet_ir_library.complete) {
            const std::string detail = cabinet_ir_library.issues.empty()
                ? "library scan was incomplete"
                : cabinet_ir_library.issues.front().message;
            std::cerr << "Could not scan Cabinet IR library: " << detail << '\n';
            return 1;
        }
        if (options.list_cabinet_irs) {
            if (cabinet_ir_library.entries.empty()) {
                std::cout << "Cabinet IR library is empty.\n";
                return 0;
            }
            for (const auto& entry : cabinet_ir_library.entries) {
                const auto collection = entry.collection ==
                        CabinetIrLibraryCollection::user
                    ? "user" : "factory";
                const auto provenance_status =
                    entry.provenance_status == CabinetIrProvenanceStatus::complete
                    ? "complete"
                    : entry.provenance_status == CabinetIrProvenanceStatus::partial
                        ? "partial" : "unknown";
                std::cout << collection << ':' << entry.relative_path.generic_string()
                          << "  " << entry.sha256 << "  " << entry.sample_rate
                          << " Hz, " << entry.channels << " ch, " << entry.frames
                          << " frames, provenance " << provenance_status
                          << ", license "
                          << (entry.provenance.license.empty()
                                  ? std::string_view("Unknown")
                                  : std::string_view(entry.provenance.license))
                          << '\n';
            }
            return 0;
        }
        if (options.initial_cabinet_ir_selection) {
            const auto& [collection, relative_path] =
                *options.initial_cabinet_ir_selection;
            const auto attached = attach_cabinet_ir_library_entry(
                cabinet_ir_library, collection, relative_path, presets.front(),
                preset_asset_roots.front());
            if (!attached.committed) {
                std::cerr << "Could not attach selected Cabinet IR: "
                          << attached.error << '\n';
                return 1;
            }
            const auto selected = std::find_if(
                cabinet_ir_library.entries.begin(), cabinet_ir_library.entries.end(),
                [&collection, &relative_path](const CabinetIrLibraryEntry& entry) {
                    return entry.collection == collection &&
                           entry.relative_path.lexically_normal() ==
                               relative_path.lexically_normal();
                });
            if (selected != cabinet_ir_library.entries.end()) {
                cabinet_ir_cursor =
                    (static_cast<std::size_t>(selected -
                                              cabinet_ir_library.entries.begin()) +
                     1U) % cabinet_ir_library.entries.size();
            }
            std::cout << "Initial Cabinet IR selected: "
                      << relative_path.generic_string() << "\n";
        } else if (!cabinet_ir_library.entries.empty() &&
                   !nam_runtime_stage_id.empty()) {
            const auto model_hash = preset_nam_model_sha256(
                presets.front(), options.initial_scene,
                nam_runtime_stage_id);
            const auto* recommended = model_hash
                ? resolve_automatic_cabinet_ir_recommendation(
                      cabinet_ir_recommendations, cabinet_ir_library,
                      *model_hash)
                : nullptr;
            if (recommended != nullptr) {
                auto candidate = presets.front();
                const auto attached = attach_cabinet_ir_library_entry(
                    cabinet_ir_library, *recommended, candidate,
                    preset_asset_roots.front());
                if (!attached.committed) {
                    std::cerr << "Initial Cabinet IR recommendation was skipped; the preset remains unchanged: "
                              << attached.error << '\n';
                } else {
                    presets.front() = std::move(candidate);
                    const auto selected = std::find_if(
                        cabinet_ir_library.entries.begin(),
                        cabinet_ir_library.entries.end(),
                        [recommended](const CabinetIrLibraryEntry& item) {
                            return item.sha256 == recommended->sha256;
                        });
                    if (selected != cabinet_ir_library.entries.end()) {
                        cabinet_ir_cursor =
                            (static_cast<std::size_t>(
                                 selected - cabinet_ir_library.entries.begin()) +
                             1U) % cabinet_ir_library.entries.size();
                    }
                    std::cout << "Applied exact-hash Cabinet IR recommendation for NAM sha256="
                              << *model_hash << ".\n";
                }
            }
        }
    }

    options.global_audio_settings_path =
        default_global_audio_settings_path().value_or(
            std::filesystem::path{});
    global_audio::Settings stored_global_audio_settings;
    const auto global_settings_load_status =
        global_audio::load_file_if_present(
            options.global_audio_settings_path,
            stored_global_audio_settings, error);
    options.global_audio_settings_store_invalid =
        global_settings_load_status == global_audio::FileLoadStatus::invalid;
    if (options.global_audio_settings_store_invalid) {
        std::cerr << "Warning: could not load global audio settings; using "
                     "neutral defaults and leaving the existing file untouched: "
                  << error << '\n';
        error.clear();
        options.global_audio_settings_save_warning_printed = true;
    }
    auto effective_global_audio_settings = stored_global_audio_settings;
    if (options.input_gain_cli_override) {
        effective_global_audio_settings.input_gain_db = options.input_gain_db;
    }
    if (options.output_gain_cli_override) {
        effective_global_audio_settings.output_gain_db = options.output_gain_db;
    }
    if (options.gate_enabled_cli_override) {
        effective_global_audio_settings.input_gate_enabled =
            options.input_gate_enabled;
    }
    if (options.gate_threshold_cli_override) {
        effective_global_audio_settings.input_gate_threshold_db =
            options.input_gate_threshold_db;
    }
    options.global_audio_settings = stored_global_audio_settings;
    options.input_gain_db =
        static_cast<float>(stored_global_audio_settings.input_gain_db);
    options.output_gain_db =
        static_cast<float>(stored_global_audio_settings.output_gain_db);
    options.input_gate_enabled =
        stored_global_audio_settings.input_gate_enabled;
    options.input_gate_threshold_db =
        static_cast<float>(stored_global_audio_settings.input_gate_threshold_db);
    persist_global_audio_settings(options, effective_global_audio_settings);

    input_calibration::ProfileStore calibration_profiles;
    const auto default_profile_path = presets.empty()
        ? std::optional<std::filesystem::path>{}
        : default_calibration_profile_path();
    options.input_calibration_profile_path =
        input_calibration::select_profile_file_path(
            options.input_calibration_profile_path, default_profile_path)
            .value_or(std::filesystem::path{});
    if (!options.calibration_reference_recording_path.empty() &&
        options.input_calibration_profile_path.empty()) {
        std::cerr << "Could not create input calibration profile: no usable "
                     "LOCALAPPDATA path; pass --input-calibration-profile FILE.\n";
        return 1;
    }
    const auto calibration_store_status = input_calibration::load_file_if_present(
        options.input_calibration_profile_path, calibration_profiles, error);
    const bool calibration_store_invalid =
        calibration_store_status == input_calibration::ProfileFileLoadStatus::invalid;
    if (calibration_store_invalid) {
        std::cerr << "Warning: could not load input calibration profiles; "
                     "using neutral calibration: " << error << '\n';
        error.clear();
    }
    if (!options.calibration_reference_recording_path.empty() &&
        calibration_store_invalid) {
        std::cerr << "Could not create input calibration profile: refusing to "
                     "replace an unreadable profile store.\n";
        return 1;
    }

    tabletfx::AudioBuffer calibration_recording;
    if (!options.calibration_reference_recording_path.empty()) {
        try {
            calibration_recording = tabletfx::read_wav(
                options.calibration_reference_recording_path);
        } catch (const std::exception& exception) {
            std::cerr << "Could not read calibration reference WAV: "
                      << exception.what() << '\n';
            return 1;
        }
    }

    tabletfx::audio::midi::MidiControllerCore midi_controller;
    tabletfx::audio::midi::windows_host::InputDevice midi_input;
    std::filesystem::path midi_bindings_path;
    if (options.midi_input_index.has_value()) {
        using tabletfx::audio::midi::BindingDocumentStatus;
        using tabletfx::audio::midi::BindingSet;
        using tabletfx::audio::midi::windows_host::InputDevice;

        if (*options.midi_input_index >= InputDevice::device_count()) {
            std::cerr << "Selected WinMM MIDI input index is not available. "
                         "Run --list-midi-inputs to inspect devices.\n";
            return 1;
        }
        if (!options.midi_bindings_path.empty()) {
            midi_bindings_path = options.midi_bindings_path;
        } else {
            const auto default_path = default_midi_bindings_path();
            if (!default_path) {
                std::cerr << "Could not resolve the default MIDI binding path; "
                             "pass --midi-bindings FILE.\n";
                return 1;
            }
            midi_bindings_path = *default_path;
        }

        BindingSet loaded_bindings;
        const auto load_status =
            tabletfx::audio::midi::load_midi_binding_document_file(
                midi_bindings_path, loaded_bindings);
        if (load_status != BindingDocumentStatus::ok &&
            load_status != BindingDocumentStatus::file_not_found) {
            std::cerr << "Could not load MIDI bindings from "
                      << midi_bindings_path.string() << ": document status "
                      << static_cast<unsigned int>(load_status) << ".\n";
            return 1;
        }
        if (!midi_controller.commit_binding_set_after_persistence(
                loaded_bindings, true)) {
            std::cerr << "Could not publish the loaded MIDI binding map.\n";
            return 1;
        }
        if (!midi_input.open(
                static_cast<std::uint32_t>(*options.midi_input_index),
                midi_controller, error)) {
            std::cerr << "Could not open WinMM MIDI input: " << error << '\n';
            return 1;
        }
        std::cout << "WinMM MIDI input " << *options.midi_input_index
                  << " opened; " << loaded_bindings.size()
                  << " binding(s) loaded from "
                  << midi_bindings_path.string() << ".\n";
    }

    WasapiPresetGraphProcessor processor;
    WasapiBackend backend;
    WasapiConfig config;
    config.max_block_frames = 128U;
    if (!backend.start(config, &WasapiPresetGraphProcessor::process_callback,
                       &processor)) {
        const std::string backend_error = backend.error_message();
        std::cerr << "Could not start WASAPI: "
                  << (backend_error.empty() ? "unknown backend error" : backend_error)
                  << '\n';
        return 1;
    }

    const WasapiRuntimeInfo runtime = backend.runtime_info();
    if (!options.calibration_reference_recording_path.empty()) {
        input_calibration::Measurement measurement;
        double full_scale_reference_db_u = 0.0;
        if (!preset_host::add_wasapi_input_calibration_from_recording(
                calibration_profiles, runtime, calibration_recording,
                options.calibration_recording_channel,
                options.calibration_tone_frequency_hz,
                options.calibration_reference_level_dbu,
                options.calibration_reference_source, measurement,
                full_scale_reference_db_u, error) ||
            !input_calibration::ensure_parent_directory(
                options.input_calibration_profile_path, error) ||
            !input_calibration::save_file(
                options.input_calibration_profile_path,
                calibration_profiles, error)) {
            backend.stop();
            std::cerr << "Could not create input calibration profile: "
                      << error << '\n';
            return 1;
        }
        std::cout << "Input calibration profile saved.\n";
    }
    const auto calibration_reference =
        preset_host::input_calibration_reference_for_capture(
            calibration_profiles, runtime);
    if (!processor.configure_initial(presets.front(), options.initial_scene,
                                     runtime, preset_asset_roots.front(), error,
                                     calibration_reference)) {
        backend.stop();
        std::cerr << "Could not prepare the initial preset: " << error << '\n';
        return 1;
    }
    if (!processor.set_input_gain_db(options.input_gain_db) ||
        !processor.set_output_gain_db(options.output_gain_db) ||
        !processor.set_input_gate_threshold_db(
            options.input_gate_threshold_db) ||
        !processor.set_input_gate_enabled(options.input_gate_enabled)) {
        backend.stop();
        std::cerr << "Could not apply bounded global audio settings.\n";
        return 1;
    }

    std::size_t active_preset_index = 0U;
    std::size_t selected_stage = 0U;
    PresetDocument active_document = presets.front();
    std::string active_scene = options.initial_scene;
    PendingTransition pending;
    bool transition_pending = false;
    bool midi_learn_armed = false;
    std::array<bool, tabletfx::audio::midi::kMaximumControllerSources>
        missing_controller_source_reported{};

    std::signal(SIGINT, request_stop);
    std::signal(SIGTERM, request_stop);
    std::cout << "WASAPI running: " << runtime.sample_rate_hz << " Hz, "
              << runtime.input_channels << " input channel(s), "
              << runtime.output_channels << " output channel(s), "
              << runtime.max_block_frames << " max frames. Route memory: "
              << processor.memory_bytes() << " B.\n";
    std::cout << "Input calibration: "
              << (calibration_reference.has_value()
                      ? "exact capture profile matched"
                      : "neutral (no exact capture profile match)")
              << ".\n";
    std::cout << "Global route: input " << options.input_gain_db
              << " dB, output " << options.output_gain_db << " dB, gate "
              << (options.input_gate_enabled ? "on" : "off")
              << " at " << options.input_gate_threshold_db << " dB.\n";
    print_active(active_document, active_scene, selected_stage);
    std::cout << "p preset | 0 base | 1..9 scene | s next scene | [ ] select | "
                 ", . move | "
                 "t toggle | e edit parameter | b MBC profile | w save as | ";
    if (cabinet_ir_library_configured) {
        std::cout << "i next cabinet IR | c remember NAM/Cabinet pair | ";
    }
    std::cout << "l toggle automatic Cabinet lock | ";
    if (!nam_runtime_stage_id.empty()) {
        std::cout << "n next NAM model for " << nam_runtime_stage_id << " | ";
    }
    if (midi_input.is_open()) {
        std::cout << "m preset Learn | k stage Learn | r reload bindings | "
                     "u expression Learn | "
                     "x cancel Learn | ";
    }
    std::cout << "g gate on/off | v consume peak meters | q quit\n";

    auto request_transition = [&](
        const PresetDocument& target, const std::size_t target_preset_index,
        const std::string_view target_scene,
        const bool update_loaded_preset = false,
        const bool apply_cabinet_ir_recommendation = false) {
        if (transition_pending) {
            std::cerr << "Previous graph transition or tail drain is still running.\n";
            return false;
        }
        if (target_preset_index >= preset_asset_roots.size()) {
            std::cerr << "Preset request rejected: target has no asset root.\n";
            return false;
        }
        try {
            PresetDocument prepared_target = target;
            const CabinetIrLibraryEntry* recommended = nullptr;
            std::optional<std::string> model_hash;
            bool recommendation_applied = false;
            if (apply_cabinet_ir_recommendation &&
                !nam_runtime_stage_id.empty() &&
                cabinet_ir_library.complete &&
                !cabinet_ir_library.from_persistent_cache &&
                !cabinet_ir_library.entries.empty()) {
                model_hash = preset_nam_model_sha256(
                    prepared_target, target_scene, nam_runtime_stage_id);
                if (model_hash) {
                    recommended = resolve_automatic_cabinet_ir_recommendation(
                        cabinet_ir_recommendations, cabinet_ir_library,
                        *model_hash);
                    if (recommended != nullptr) {
                        const auto attached = attach_cabinet_ir_library_entry(
                            cabinet_ir_library, *recommended, prepared_target,
                            preset_asset_roots[target_preset_index]);
                        if (!attached.committed) {
                            std::cerr << "Cabinet IR recommendation for NAM sha256="
                                      << *model_hash
                                      << " could not be attached; the requested transition was rejected and active audio continues: "
                                      << attached.error << '\n';
                            return false;
                        } else {
                            recommendation_applied = true;
                        }
                    }
                }
            }
            GraphTailPolicy tail_policy;
            if (!outgoing_tail_policy(active_document, active_scene,
                                      runtime.sample_rate_hz, tail_policy, error)) {
                std::cerr << "Could not prepare outgoing tail: " << error << '\n';
                return false;
            }
            PendingTransition candidate;
            candidate.document = prepared_target;
            candidate.preset_index = target_preset_index;
            candidate.scene_id.assign(target_scene);
            candidate.update_loaded_preset =
                update_loaded_preset || recommendation_applied;
            if (!processor.request(prepared_target, target_scene, tail_policy,
                                   preset_asset_roots[target_preset_index], error)) {
                std::cerr << "Preset request rejected; active audio continues: "
                          << error << '\n';
                return false;
            }
            pending = std::move(candidate);
            transition_pending = true;
            if (recommendation_applied && recommended != nullptr) {
                std::cout << "Queued exact-hash Cabinet IR recommendation for NAM sha256="
                          << *model_hash << " and Cabinet IR sha256="
                          << recommended->sha256
                          << " in the same graph transition.\n";
                const auto selected = std::find_if(
                    cabinet_ir_library.entries.begin(),
                    cabinet_ir_library.entries.end(),
                    [recommended](const CabinetIrLibraryEntry& item) {
                        return item.sha256 == recommended->sha256;
                    });
                if (selected != cabinet_ir_library.entries.end()) {
                    cabinet_ir_cursor =
                        (static_cast<std::size_t>(
                             selected - cabinet_ir_library.entries.begin()) + 1U) %
                        cabinet_ir_library.entries.size();
                }
            }
            return true;
        } catch (const std::exception& exception) {
            std::cerr << "Could not prepare preset switch: "
                      << exception.what() << '\n';
            return false;
        }
    };

    auto process_midi_event = [&] {
        if (!midi_input.is_open() || transition_pending) return;
        using tabletfx::audio::midi::CommandKind;
        using tabletfx::audio::midi::OutcomeKind;

        const auto outcome = midi_controller.process_next();
        switch (outcome.kind) {
        case OutcomeKind::none:
            return;
        case OutcomeKind::queue_overflow:
            std::cerr << "MIDI input queue overflowed; CC state was reset for safe recovery.\n";
            return;
        case OutcomeKind::learning_conflict:
            std::cout << "MIDI Learn source is already assigned; send a different PC or CC.\n";
            return;
        case OutcomeKind::learning_capacity:
            std::cout << "MIDI Learn could not add a binding because the map is full.\n";
            return;
        case OutcomeKind::awaiting_learn_commit:
            return;
        case OutcomeKind::learn_candidate: {
            const auto candidate = midi_controller.pending_binding_set();
            auto status = tabletfx::audio::midi::BindingDocumentStatus::file_write_error;
            try {
                status = tabletfx::audio::midi::save_midi_binding_document_file(
                    midi_bindings_path, candidate);
            } catch (const std::exception&) {
                status = tabletfx::audio::midi::BindingDocumentStatus::file_write_error;
            }
            const bool persisted =
                status == tabletfx::audio::midi::BindingDocumentStatus::ok;
            const bool resolved = midi_controller.resolve_learn(persisted);
            if (!resolved) {
                std::cerr << "Could not resolve the pending MIDI Learn candidate.\n";
            }
            if (persisted) {
                if (resolved) midi_learn_armed = false;
                std::cout << "MIDI Learn saved "
                          << (outcome.binding.kind ==
                                      tabletfx::audio::midi::MessageKind::program_change
                                  ? "Program Change" : "Control Change")
                          << " on channel "
                          << static_cast<unsigned int>(outcome.binding.channel)
                          << " to "
                          << (outcome.binding.target.kind ==
                                      tabletfx::audio::midi::TargetKind::preset_slot
                                  ? "preset slot "
                                  : outcome.binding.target.kind ==
                                            tabletfx::audio::midi::TargetKind::pedal
                                      ? "stage slot "
                                      : "expression source expression.")
                          << (outcome.binding.target.kind ==
                                      tabletfx::audio::midi::TargetKind::controller_source
                                  ? outcome.binding.target.id + 1U
                                  : outcome.binding.target.id + 1U) << ".\n";
            } else {
                std::cerr << "Could not persist MIDI Learn (document status "
                          << static_cast<unsigned int>(status)
                          << "); Learn remains armed.\n";
            }
            return;
        }
        case OutcomeKind::command:
            break;
        }

        if (outcome.command.kind == CommandKind::recall_preset) {
            const auto target = static_cast<std::size_t>(outcome.command.target_id);
            if (target >= presets.size()) {
                std::cout << "MIDI preset slot " << (target + 1U)
                          << " is not loaded.\n";
            } else if (target != active_preset_index) {
                (void)request_transition(presets[target], target, {}, false,
                                         true);
            }
            return;
        }
        if (outcome.command.kind == CommandKind::set_controller_value) {
            if (outcome.command.target_id >=
                tabletfx::audio::midi::kMaximumControllerSources) {
                return;
            }
            const auto source_id = "expression." +
                std::to_string(outcome.command.target_id + 1U);
            const bool updated = processor.set_controller_value(
                source_id,
                static_cast<float>(outcome.command.value) / 127.0F);
            if (updated) {
                missing_controller_source_reported[outcome.command.target_id] = false;
            } else if (!missing_controller_source_reported[
                           outcome.command.target_id]) {
                missing_controller_source_reported[outcome.command.target_id] = true;
                std::cout << "MIDI expression source " << source_id
                          << " is not assigned in the active or pending preset.\n";
            }
            return;
        }

        if (outcome.command.kind != CommandKind::toggle_pedal) return;

        const auto target = static_cast<std::size_t>(outcome.command.target_id);
        if (target >= active_document.stages.size()) {
            std::cout << "MIDI stage slot " << (target + 1U)
                      << " is not present in the active preset.\n";
            return;
        }
        std::vector<Stage> stages;
        if (!scene_stages(active_document, active_scene, stages, error) ||
            stages.size() != active_document.stages.size()) {
            std::cerr << "Could not resolve the MIDI target stage: " << error << '\n';
            return;
        }
        PresetDocument modified = presets[active_preset_index];
        const std::string& stage_id = active_document.stages[target].id;
        if (!set_stage_enabled(modified, active_scene, stage_id,
                               !stages[target].enabled, error)) {
            std::cerr << "Could not toggle MIDI target stage: " << error << '\n';
        } else if (request_transition(
                       modified, active_preset_index, active_scene, true)) {
            selected_stage = target;
        }
    };

    bool running = true;
    while (running && stop_requested == 0 && backend.running()) {
        if (transition_pending && processor.reclaim_retired()) {
            if (pending.update_loaded_preset) {
                presets[pending.preset_index] = std::move(*pending.document);
            }
            active_preset_index = pending.preset_index;
            active_document = presets[active_preset_index];
            active_scene = std::move(pending.scene_id);
            pending.document.reset();
            transition_pending = false;
            if (!active_document.stages.empty()) {
                selected_stage = std::min(
                    selected_stage, active_document.stages.size() - 1U);
            } else {
                selected_stage = 0U;
            }
            print_active(active_document, active_scene, selected_stage);
        }

        if (_kbhit() != 0) {
            const int key = _getch();
            if (key == 'q' || key == 'Q') {
                running = false;
            } else if (key == 'g' || key == 'G') {
                const bool enabled = !processor.input_gate_enabled();
                if (processor.set_input_gate_enabled(enabled)) {
                    auto settings = options.global_audio_settings;
                    settings.input_gate_enabled = processor.input_gate_enabled();
                    persist_global_audio_settings(options, settings);
                    std::cout << "Global input gate "
                              << (enabled ? "enabled" : "bypassed") << ".\n";
                } else {
                    std::cerr << "Could not change global input-gate state.\n";
                }
            } else if (key == 'v' || key == 'V') {
                print_global_peaks(processor);
            } else if (key == 'f' || key == 'F') {
                if (!cabinet_ir_library_configured) {
                    std::cout << "Configure a Cabinet IR library root before refreshing.\n";
                } else if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before refreshing the Cabinet IR library.\n";
                } else {
                    auto refreshed = scan_cabinet_ir_library(
                        options.cabinet_ir_user_library_path,
                        options.cabinet_ir_factory_library_path);
                    if (!refreshed.complete) {
                        const std::string detail = refreshed.issues.empty()
                            ? "scan was incomplete"
                            : refreshed.issues.front().message;
                        std::cerr << "Cabinet IR refresh failed; keeping the previous library and active graph: "
                                  << detail << '\n';
                    } else {
                        const auto active_hash = preset_cabinet_ir_sha256(
                            active_document, active_scene);
                        const auto previous_cursor = cabinet_ir_cursor;
                        if (tabletfx::audio::cabinet_ir_host_support::
                                commit_complete_snapshot(
                                    cabinet_ir_library, std::move(refreshed))) {
                            cabinet_ir_cursor =
                                tabletfx::audio::cabinet_ir_host_support::
                                    next_cursor_after_refresh(
                                        cabinet_ir_library,
                                        active_hash ? std::string_view(*active_hash)
                                                    : std::string_view{},
                                        previous_cursor);
                            std::cout << "Cabinet IR library refreshed: "
                                      << cabinet_ir_library.entries.size()
                                      << " verified entries; the active graph is unchanged.\n";
                        } else {
                            std::cerr << "Cabinet IR refresh failed; keeping the previous library and active graph.\n";
                        }
                    }
                }
            } else if (key == 'i' || key == 'I') {
                if (cabinet_ir_library.entries.empty()) {
                    std::cout << "The configured Cabinet IR library is empty.\n";
                } else if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before selecting another Cabinet IR.\n";
                } else {
                    const auto& entry = cabinet_ir_library.entries[cabinet_ir_cursor];
                    PresetDocument modified = presets[active_preset_index];
                    const auto attached = attach_cabinet_ir_library_entry(
                        cabinet_ir_library, entry, modified,
                        preset_asset_roots[active_preset_index]);
                    if (!attached.committed) {
                        std::cerr << "Cabinet IR selection rejected; active audio continues: "
                                  << attached.error << '\n';
                    } else if (request_transition(
                                   modified, active_preset_index, active_scene,
                                   true, false)) {
                        std::cout << "Prepared Cabinet IR "
                                  << entry.relative_path.generic_string()
                                  << " for a gapless graph handoff.\n";
                        cabinet_ir_cursor =
                            (cabinet_ir_cursor + 1U) %
                            cabinet_ir_library.entries.size();
                    }
                }
            } else if (key == 'n' || key == 'N') {
                if (nam_runtime_stage_id.empty()) {
                    std::cout << "Start with --nam-stage STAGE_ID or --nam-model-select to enable NAM selection.\n";
                } else if (nam_library.entries.empty()) {
                    std::cout << "The configured NAM model library is empty.\n";
                } else if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before selecting another NAM model.\n";
                } else {
                    const auto& entry = nam_library.entries[nam_cursor];
                    PresetDocument modified = presets[active_preset_index];
                    const auto attached =
                        tabletfx::nam::attach_user_nam_model_library_entry(
                            nam_library, entry, nam_runtime_stage_id, modified,
                            preset_asset_roots[active_preset_index]);
                    if (!attached.committed) {
                        std::cerr << "NAM model selection rejected; active audio continues: "
                                  << attached.error << '\n';
                    } else if (request_transition(
                                   modified, active_preset_index, active_scene,
                                   true, true)) {
                        std::cout << "Prepared NAM model sha256=" << entry.sha256
                                  << " for stage=" << nam_runtime_stage_id
                                  << " through one gapless graph handoff.\n";
                        nam_cursor = (nam_cursor + 1U) % nam_library.entries.size();
                    }
                }
            } else if (key == 'c' || key == 'C') {
                if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before remembering a Cabinet IR recommendation.\n";
                } else if (nam_runtime_stage_id.empty()) {
                    std::cout << "Start with --nam-stage STAGE_ID or --nam-model-select to identify the active NAM model.\n";
                } else if (cabinet_ir_library.entries.empty()) {
                    std::cout << "Configure a fresh Cabinet IR library scan before remembering a recommendation.\n";
                } else {
                    const auto model_hash = preset_nam_model_sha256(
                        active_document, active_scene, nam_runtime_stage_id);
                    const auto cabinet_hash = preset_cabinet_ir_sha256(
                        active_document, active_scene);
                    if (!model_hash || !cabinet_hash) {
                        std::cout << "The configured NAM stage and exactly one Cabinet IR asset must be present in the active scene before a recommendation can be remembered.\n";
                    } else {
                        auto candidate = cabinet_ir_recommendations;
                        if (!candidate.set_recommendation(
                                cabinet_ir_library, *model_hash,
                                *cabinet_hash,
                                cabinet_ir_recommendations_error)) {
                            std::cerr << "Could not remember Cabinet IR recommendation: "
                                      << cabinet_ir_recommendations_error << '\n';
                        } else {
                            const bool persisted =
                                persist_cabinet_ir_recommendations(
                                    options.cabinet_ir_recommendations_path,
                                    candidate,
                                    cabinet_ir_recommendations_invalid,
                                    cabinet_ir_recommendations_error);
                            cabinet_ir_recommendations = std::move(candidate);
                            std::cout << "Remembered NAM sha256=" << *model_hash
                                      << " to Cabinet IR sha256=" << *cabinet_hash;
                            if (persisted) {
                                std::cout << " and saved the recommendation.\n";
                            } else {
                                std::cout << " for this session only; it was not saved: "
                                          << cabinet_ir_recommendations_error << '\n';
                            }
                        }
                    }
                }
            } else if (key == 'l' || key == 'L') {
                auto candidate = cabinet_ir_recommendations;
                candidate.set_locked(!candidate.locked());
                const bool persisted = persist_cabinet_ir_recommendations(
                    options.cabinet_ir_recommendations_path, candidate,
                    cabinet_ir_recommendations_invalid,
                    cabinet_ir_recommendations_error);
                cabinet_ir_recommendations = std::move(candidate);
                std::cout << "Automatic Cabinet IR recommendations are "
                          << (cabinet_ir_recommendations.locked()
                                  ? "locked" : "unlocked");
                if (persisted) {
                    std::cout << " and the setting was saved.\n";
                } else {
                    std::cout << " for this session only; the setting was not saved: "
                              << cabinet_ir_recommendations_error << '\n';
                }
            } else if (key == 'm' || key == 'M') {
                if (!midi_input.is_open()) {
                    std::cout << "Start with --midi-input INDEX to enable MIDI Learn.\n";
                } else if (const auto target =
                               midi_target_slot_id(active_preset_index);
                           !target) {
                    std::cout << "Active preset slot cannot be represented by MIDI binding IDs.\n";
                } else if (!midi_controller.start_learning(
                               tabletfx::audio::midi::Target::preset_slot(*target))) {
                    std::cout << "MIDI Learn is already waiting for a message.\n";
                } else {
                    midi_learn_armed = true;
                    std::cout << "MIDI Learn armed for preset slot "
                              << (active_preset_index + 1U)
                              << "; send a Program Change or Control Change.\n";
                }
            } else if (key == 'k' || key == 'K') {
                if (!midi_input.is_open()) {
                    std::cout << "Start with --midi-input INDEX to enable MIDI Learn.\n";
                } else if (selected_stage >= active_document.stages.size()) {
                    std::cout << "Select a stage before starting MIDI Learn.\n";
                } else if (const auto target =
                               midi_target_slot_id(selected_stage);
                           !target) {
                    std::cout << "Selected stage slot cannot be represented by MIDI binding IDs.\n";
                } else if (!midi_controller.start_learning(
                               tabletfx::audio::midi::Target::pedal(*target))) {
                    std::cout << "MIDI Learn is already waiting for a message.\n";
                } else {
                    midi_learn_armed = true;
                    std::cout << "MIDI Learn armed for stage slot "
                              << (selected_stage + 1U)
                              << "; send a Program Change or Control Change.\n";
                }
            } else if (key == 'u' || key == 'U') {
                if (!midi_input.is_open()) {
                    std::cout << "Start with --midi-input INDEX to enable MIDI Learn.\n";
                } else {
                    std::cout << "Expression source slot (1-64): " << std::flush;
                    unsigned int source_slot = 0U;
                    if (!(std::cin >> source_slot)) {
                        std::cin.clear();
                        std::cin.ignore(
                            std::numeric_limits<std::streamsize>::max(), '\n');
                        std::cout << "Invalid expression source slot; Learn was not armed.\n";
                    } else {
                        std::cin.ignore(
                            std::numeric_limits<std::streamsize>::max(), '\n');
                        if (source_slot == 0U || source_slot >
                                tabletfx::audio::midi::kMaximumControllerSources) {
                            std::cout << "Expression source slot must be 1 through 64.\n";
                        } else if (!midi_controller.start_learning(
                                       tabletfx::audio::midi::Target::controller_source(
                                           source_slot - 1U))) {
                            std::cout << "MIDI Learn is already waiting for a message.\n";
                        } else {
                            midi_learn_armed = true;
                            std::cout << "MIDI Learn armed for expression source expression."
                                      << source_slot
                                      << "; send a Control Change.\n";
                        }
                    }
                }
            } else if (key == 'x' || key == 'X') {
                if (midi_input.is_open()) {
                    midi_controller.cancel_learning();
                    midi_learn_armed = false;
                    std::cout << "MIDI Learn cancelled.\n";
                }
            } else if (key == 'b' || key == 'B') {
                if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before selecting an MBC profile.\n";
                } else {
                    PresetDocument modified = presets[active_preset_index];
                    std::string selected_profile_id;
                    if (!preset_host::cycle_multiband_compressor_profile(
                            modified, active_scene, selected_profile_id, error)) {
                        std::cerr << "MBC profile selection rejected; active audio continues: "
                                  << error << '\n';
                    } else if (request_transition(
                                   modified, active_preset_index, active_scene,
                                   true)) {
                        std::cout << "Prepared project MBC profile "
                                  << selected_profile_id << " for "
                                  << (active_scene.empty() ? "base scene" : "scene ")
                                  << (active_scene.empty() ? "" : active_scene)
                                  << " through the existing 256-frame graph handoff.\n";
                    }
                }
            } else if (key == 'r' || key == 'R') {
                if (!midi_input.is_open()) {
                    std::cout << "Start with --midi-input INDEX to enable MIDI bindings.\n";
                } else {
                    const auto reloaded =
                        tabletfx::audio::midi::windows_host::reload_binding_document(
                            midi_bindings_path, midi_controller, midi_learn_armed);
                    using tabletfx::audio::midi::windows_host::BindingReloadStatus;
                    if (reloaded.status == BindingReloadStatus::reloaded) {
                        std::cout << "Reloaded " << reloaded.binding_count
                                  << " MIDI binding(s).\n";
                    } else if (reloaded.status == BindingReloadStatus::learning_active) {
                        std::cout << "Cannot reload MIDI bindings while Learn is armed; "
                                     "press x to cancel Learn first.\n";
                    } else if (reloaded.status == BindingReloadStatus::document_error) {
                        std::cerr << "MIDI binding reload failed with document status "
                                  << static_cast<unsigned int>(reloaded.document_status)
                                  << "; the active map was preserved.\n";
                    } else {
                        std::cerr << "MIDI binding reload was rejected; the active map "
                                     "was preserved.\n";
                    }
                }
            } else if (key == 'p' || key == 'P') {
                if (presets.size() < 2U) {
                    std::cout << "Load multiple --preset files to switch presets.\n";
                } else {
                    const std::size_t next =
                        (active_preset_index + 1U) % presets.size();
                    (void)request_transition(presets[next], next, {}, false,
                                             true);
                }
            } else if (key >= '0' && key <= '9') {
                const std::string_view scene_id = key == '0'
                    ? std::string_view{}
                    : (static_cast<std::size_t>(key - '1') <
                               presets[active_preset_index].scenes.size()
                           ? std::string_view(presets[active_preset_index]
                                                  .scenes[static_cast<std::size_t>(
                                                      key - '1')]
                                                  .id)
                           : std::string_view{});
                if (key != '0' && scene_id.empty()) {
                    std::cout << "That scene number is not in this preset.\n";
                } else if (scene_id != active_scene) {
                    (void)request_transition(
                        presets[active_preset_index], active_preset_index,
                        scene_id, false, true);
                }
            } else if ((key == 's' || key == 'S') &&
                       !presets[active_preset_index].scenes.empty()) {
                const auto& scenes = presets[active_preset_index].scenes;
                std::size_t current = scenes.size(); // base is the final entry
                for (std::size_t index = 0U; index < scenes.size(); ++index) {
                    if (scenes[index].id == active_scene) {
                        current = index;
                        break;
                    }
                }
                const std::size_t next = (current + 1U) % (scenes.size() + 1U);
                const std::string_view scene_id = next == scenes.size()
                    ? std::string_view{}
                    : std::string_view(scenes[next].id);
                (void)request_transition(
                    presets[active_preset_index], active_preset_index, scene_id,
                    false, true);
            } else if (key == '[' || key == ']') {
                if (active_document.stages.empty()) {
                    std::cout << "This preset has no stages.\n";
                } else if (key == '[') {
                    selected_stage = selected_stage == 0U
                        ? active_document.stages.size() - 1U
                        : selected_stage - 1U;
                    print_active(active_document, active_scene, selected_stage);
                } else {
                    selected_stage =
                        (selected_stage + 1U) % active_document.stages.size();
                    print_active(active_document, active_scene, selected_stage);
                }
            } else if ((key == ',' || key == '.') &&
                       !active_document.stages.empty()) {
                if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before moving a stage.\n";
                    continue;
                }
                if ((key == ',' && selected_stage == 0U) ||
                    (key == '.' && selected_stage + 1U >=
                                        active_document.stages.size())) {
                    std::cout << "The selected stage is already at that end of the chain.\n";
                    continue;
                }
                const std::size_t target_index = key == ','
                    ? selected_stage - 1U : selected_stage + 1U;
                PresetDocument modified = presets[active_preset_index];
                const std::string& stage_id =
                    active_document.stages[selected_stage].id;
                if (!move_stage(modified, stage_id, target_index, error)) {
                    std::cerr << "Could not move stage: " << error << '\n';
                } else if (request_transition(
                               modified, active_preset_index, active_scene, true)) {
                    selected_stage = target_index;
                }
            } else if ((key == 't' || key == 'T') &&
                       !active_document.stages.empty()) {
                std::vector<Stage> stages;
                if (!scene_stages(active_document, active_scene, stages, error)) {
                    std::cerr << "Could not resolve current scene: " << error << '\n';
                } else if (stages.size() != active_document.stages.size() ||
                           selected_stage >= stages.size()) {
                    std::cerr << "The active scene has an invalid stage layout.\n";
                } else {
                    PresetDocument modified = presets[active_preset_index];
                    const std::string& stage_id =
                        active_document.stages[selected_stage].id;
                    if (!set_stage_enabled(modified, active_scene, stage_id,
                                           !stages[selected_stage].enabled,
                                           error)) {
                        std::cerr << "Could not edit stage: " << error << '\n';
                    } else {
                        (void)request_transition(
                            modified, active_preset_index, active_scene, true);
                    }
                }
            } else if ((key == 'e' || key == 'E') &&
                       !active_document.stages.empty()) {
                if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before editing.\n";
                    continue;
                }
                std::vector<Stage> stages;
                if (!scene_stages(active_document, active_scene, stages, error) ||
                    stages.size() != active_document.stages.size() ||
                    selected_stage >= stages.size()) {
                    std::cerr << "Could not resolve the selected stage: " << error << '\n';
                    continue;
                }
                const auto& stage = stages[selected_stage];
                std::vector<const Parameter*> editable_parameters;
                for (const auto& parameter : stage.parameters) {
                    if (parameter.type == ParameterType::number &&
                        std::get_if<double>(&parameter.value) != nullptr &&
                        supported_parameter_range(stage, parameter.id).has_value()) {
                        editable_parameters.push_back(&parameter);
                    } else if (parameter.type == ParameterType::choice &&
                               std::get_if<std::string>(&parameter.value) != nullptr &&
                               !supported_choice_values(stage, parameter.id).empty()) {
                        editable_parameters.push_back(&parameter);
                    }
                }
                if (editable_parameters.empty()) {
                    std::cout << "Selected stage has no saved parameters supported by this graph runtime.\n";
                    continue;
                }
                std::cout << "Editable parameters for " << stage.effect_id << ":\n";
                for (std::size_t index = 0U;
                     index < editable_parameters.size(); ++index) {
                    const auto& parameter = *editable_parameters[index];
                    std::cout << "  " << index + 1U << "  "
                              << parameter.id << " = ";
                    if (parameter.type == ParameterType::number) {
                        const auto range = supported_parameter_range(
                            stage, parameter.id);
                        std::cout << std::get<double>(parameter.value) << " ["
                                  << range->first << ".." << range->second << ']';
                    } else {
                        const auto& selected = std::get<std::string>(parameter.value);
                        const auto choices = supported_choice_values(
                            stage, parameter.id);
                        std::cout << selected << " {";
                        for (std::size_t choice = 0U;
                             choice < choices.size(); ++choice) {
                            std::cout << (choice == 0U ? " " : ", ")
                                      << choices[choice];
                        }
                        std::cout << " }";
                    }
                    std::cout << '\n';
                }
                std::cout << "Enter parameter number (0 to cancel): "
                          << std::flush;
                std::size_t parameter_index = 0U;
                if (!(std::cin >> parameter_index)) {
                    std::cin.clear();
                    std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                    std::cout << "Invalid parameter edit; active audio is unchanged.\n";
                    continue;
                }
                if (parameter_index == 0U) {
                    std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                    continue;
                }
                if (parameter_index > editable_parameters.size()) {
                    std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                    std::cout << "Parameter selection or value is invalid.\n";
                    continue;
                }
                const Parameter& selected_parameter =
                    *editable_parameters[parameter_index - 1U];
                Parameter updated = selected_parameter;
                if (selected_parameter.type == ParameterType::number) {
                    double value = 0.0;
                    if (!(std::cin >> value)) {
                        std::cin.clear();
                        std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                        std::cout << "Invalid parameter edit; active audio is unchanged.\n";
                        continue;
                    }
                    if (!numeric_parameter_value_supported(
                            stage, selected_parameter.id, value)) {
                        std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                        std::cout << "Value is outside the supported range; active audio is unchanged.\n";
                        continue;
                    }
                    updated.value = value;
                } else {
                    std::string value;
                    if (!(std::cin >> value)) {
                        std::cin.clear();
                        std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                        std::cout << "Invalid parameter edit; active audio is unchanged.\n";
                        continue;
                    }
                    if (!choice_parameter_value_supported(
                            stage, selected_parameter.id, value)) {
                        std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                        std::cout << "Choice is not supported; active audio is unchanged.\n";
                        continue;
                    }
                    updated.value = std::move(value);
                }
                std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
                PresetDocument modified = presets[active_preset_index];
                if (!set_stage_parameter(modified, active_scene, stage.id,
                                         updated, error)) {
                    std::cerr << "Could not edit parameter: " << error << '\n';
                    continue;
                }
                (void)request_transition(
                    modified, active_preset_index, active_scene, true);
            } else if (key == 'w' || key == 'W') {
                if (options.save_as_path.empty()) {
                    std::cout << "Start with --save-as FILE to enable saving.\n";
                } else if (transition_pending) {
                    std::cout << "Wait for the active graph transition to finish before saving.\n";
                } else if (!preset_host::validate_asset_save_as_destination(
                               options.preset_paths[active_preset_index],
                               options.save_as_path,
                               presets[active_preset_index], error)) {
                    std::cerr << "Could not save preset: " << error << '\n';
                } else if (!save_as_file(options.save_as_path,
                                         presets[active_preset_index],
                                         options.preset_paths, error)) {
                    std::cerr << "Could not save preset: " << error << '\n';
                } else {
                    std::cout << "Saved active preset to "
                              << options.save_as_path.string() << '\n';
                }
            }
        }
        process_midi_event();
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }

    const MMRESULT midi_close_status = midi_input.close();
    if (midi_close_status != MMSYSERR_NOERROR) {
        std::cerr << "WinMM MIDI input shutdown reported status "
                  << static_cast<unsigned int>(midi_close_status) << ".\n";
    }
    backend.stop();
    const WasapiCounters counters = backend.counters();
    std::cout << "WASAPI stopped; capture underrun blocks: "
              << counters.capture_underrun_blocks
              << ", capture overrun frames: "
              << counters.capture_overrun_frames << '\n';
    return 0;
}
