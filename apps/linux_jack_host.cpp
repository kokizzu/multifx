#include "tabletfx/audio/linux_jack_bridge.hpp"
#include "tabletfx/audio/linux_jack_preset_graph_bridge.hpp"
#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "tabletfx/audio/global_audio_settings.hpp"
#include "tabletfx/audio/cabinet_ir_library.hpp"
#include "tabletfx/audio/cabinet_ir_recommendations.hpp"
#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"
#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "three_band_drive_cabinet_fir_preset_support.hpp"
#include "preset_share_cli.hpp"
#include "tabletfx/audio/preset_tail_budget.hpp"
#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/audio/midi_binding_document.hpp"
#include "tabletfx/audio/wasapi_session_recorder.hpp"
#include "tabletfx/nam/model_library.hpp"
#include "tabletfx/nam/model_library_preset_attachment.hpp"
#include "tabletfx/wav.hpp"

#include "linux_jack_preset_host_support.hpp"
#include "linux_jack_host_control.hpp"
#include "cabinet_ir_host_support.hpp"
#include "linux_jack_diagnostics.hpp"

#include <jack/jack.h>
#include <jack/midiport.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <charconv>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <limits>
#include <memory>
#include <optional>
#include <poll.h>
#include <string>
#include <string_view>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>
#include <unistd.h>

namespace {

static_assert(std::is_same_v<jack_default_audio_sample_t, float>);
static_assert(std::atomic<bool>::is_always_lock_free);
static_assert(std::atomic<unsigned>::is_always_lock_free);
static_assert(std::atomic<jack_nframes_t>::is_always_lock_free);

using tabletfx::audio::LinuxJackAudioBridge;
using tabletfx::audio::LinuxJackPresetGraphBridge;
using tabletfx::audio::GraphTailPolicy;
using tabletfx::audio::WasapiLiveEffectId;
using tabletfx::audio::preset::Parameter;
using tabletfx::audio::preset::ParameterType;
using tabletfx::audio::preset::PresetDocument;
using tabletfx::audio::preset::Stage;
using tabletfx::audio::preset::Scene;
using tabletfx::audio::parse_wasapi_live_effect_id;
using tabletfx::audio::wasapi_live_effect_id;

volatile std::sig_atomic_t stop_requested = 0;

void signal_stop(int) noexcept {
    stop_requested = 1;
}

struct Options {
    WasapiLiveEffectId effect = WasapiLiveEffectId::clean_boost;
    unsigned channels = 1U;
    bool channels_explicit = false;
    bool effect_explicit = false;
    std::string preset_path;
    std::string initial_scene;
    std::filesystem::path session_recordings_directory;
    std::filesystem::path cabinet_ir_user_library_path;
    std::filesystem::path cabinet_ir_factory_library_path;
    std::optional<std::pair<tabletfx::audio::CabinetIrLibraryCollection,
                            std::filesystem::path>> initial_cabinet_ir_selection;
    tabletfx::audio::CabinetIrLibraryScan cabinet_ir_library;
    std::optional<std::size_t> selected_cabinet_ir_index;
    std::filesystem::path cabinet_ir_recommendations_path;
    tabletfx::audio::CabinetIrRecommendationStore cabinet_ir_recommendations;
    bool cabinet_ir_recommendations_store_invalid = false;
    std::filesystem::path input_calibration_profile_path;
    std::filesystem::path global_audio_settings_path;
    tabletfx::audio::global_audio::Settings global_audio_settings;
    bool input_gain_cli_override = false;
    bool output_gain_cli_override = false;
    bool gate_enabled_cli_override = false;
    bool gate_threshold_cli_override = false;
    bool global_audio_settings_store_invalid = false;
    bool global_audio_settings_save_warning_printed = false;
    std::filesystem::path calibration_reference_recording_path;
    struct NamSelection {
        std::size_t slot_index = 0U;
        std::string sha256;
        std::string stage_id;
    };
    struct NamPackSelection {
        std::string pack_id;
        std::string sha256;
        std::string stage_id;
    };
    struct MbcProfileSelection {
        std::string stage_id;
        std::string profile_id;
    };
    struct ParameterEdit {
        std::string scene_id;
        std::string stage_id;
        std::string parameter_id;
        std::string value;
    };
    struct SceneCreate {
        std::string scene_id;
        std::string name;
    };
    struct StageMove {
        std::string stage_id;
        std::size_t target_position = 0U;
    };
    struct StageInsert {
        std::filesystem::path source_path;
        std::string source_stage_id;
        std::string new_stage_id;
        std::size_t target_position = 0U;
    };
    struct NamMetadataEdit {
        std::size_t slot_index = 0U;
        std::string sha256;
        std::string label;
        tabletfx::audio::preset::AssetProvenance provenance;
    };
    struct MidiPresetSlot {
        std::uint32_t slot = 0U;
        std::filesystem::path path;
        std::filesystem::path asset_root;
        PresetDocument document;
    };
    std::filesystem::path nam_user_library_path;
    std::optional<std::pair<std::size_t, std::filesystem::path>> nam_import;
    std::vector<std::pair<std::filesystem::path, std::string>> nam_pack_sources;
    std::vector<std::pair<std::uint32_t, std::filesystem::path>>
        midi_preset_slot_paths;
    std::vector<MidiPresetSlot> midi_preset_slots;
    std::string midi_input_port;
    std::filesystem::path midi_binding_file_path;
    tabletfx::audio::midi::BindingSet midi_bindings;
    std::optional<std::string> nam_import_origin;
    std::optional<std::string> nam_import_license;
    std::optional<std::string> nam_import_attribution;
    tabletfx::audio::preset::AssetProvenance nam_import_provenance;
    std::optional<NamSelection> initial_nam_selection;
    std::optional<NamPackSelection> initial_nam_pack_selection;
    std::optional<MbcProfileSelection> initial_mbc_profile_selection;
    std::vector<ParameterEdit> parameter_edits;
    std::vector<tabletfx::audio::preset_host::ThreeBandDriveCabinetFirEdit>
        cabinet_fir_edits;
    std::vector<SceneCreate> scene_creations;
    std::vector<std::string> stage_removals;
    std::vector<StageMove> stage_moves;
    std::vector<StageInsert> stage_inserts;
    std::optional<NamMetadataEdit> nam_metadata_edit;
    std::filesystem::path save_as_path;
    tabletfx::nam::UserNamModelLibraryScan nam_library;
    tabletfx::nam::UserNamModelPackScan nam_pack_library;
    double calibration_reference_level_dbu = 0.0;
    double calibration_tone_frequency_hz = 1000.0;
    tabletfx::audio::input_calibration::ReferenceSource calibration_reference_source =
        tabletfx::audio::input_calibration::ReferenceSource::manual;
    bool calibration_reference_level_set = false;
    bool calibration_tone_explicit = false;
    bool calibration_source_explicit = false;
    bool scene_explicit = false;
    bool client_explicit = false;
    bool list_scenes = false;
    PresetDocument preset_document;
    std::filesystem::path preset_asset_root;
    std::string client_name = "Multifx";
    std::vector<std::string> capture_ports;
    std::vector<std::string> playback_ports;
    bool manual_routing = false;
    bool list_ports = false;
    bool list_midi_ports = false;
    bool list_effects = false;
    bool list_cabinet_irs = false;
    bool list_nam_models = false;
    bool list_nam_packs = false;
};

void print_usage(const char* program) {
    std::cout
        << "Usage: " << program << " [options]\n"
        << "  --effect ID            Effect ID (default: clean-boost)\n"
        << "  --preset PATH          Run a saved preset graph instead of one effect\n"
        << "  --preset-share-export SOURCE.preset SHARE.json\n"
        << "  --preset-share-import SHARE.json DESTINATION.preset\n"
        << "                         Offline, 1 MiB, privacy-filtered file operations.\n"
        << "  --scene ID             Start in a saved scene (preset mode only)\n"
        << "  --cabinet-ir-library-user DIR\n"
        << "  --cabinet-ir-library-factory DIR\n"
        << "                         Scan local WAV libraries before JACK starts.\n"
        << "  --cabinet-ir-select user|factory RELATIVE_PATH\n"
        << "                         Attach one IR to the preset before playback.\n"
        << "  --cabinet-ir-recommendations-file FILE\n"
        << "                         Override the per-user NAM-to-IR preferences.\n"
        << "                         Default: XDG_CONFIG_HOME/multifx/cabinet-ir-recommendations.json\n"
        << "                         or HOME/.config/multifx/cabinet-ir-recommendations.json.\n"
        << "  --list-cabinet-irs     List configured library entries and exit.\n"
        << "  --nam-model-library-user DIR\n"
        << "                         Scan/import exact-hash NAM models and packs.\n"
        << "  --list-nam-models      List configured NAM slots and exit.\n"
        << "  --nam-import SLOT FILE Import a supported model into slot 1-9.\n"
        << "  --nam-edit-metadata SLOT SHA256 LABEL ORIGIN LICENSE ATTRIBUTION\n"
        << "                         Edit user sidecar fields for an exact model hash;\n"
        << "                         use empty provenance arguments to clear a field.\n"
        << "  --nam-pack-source FILE LABEL (repeatable)\n"
        << "                         Import all listed models as one atomic NAM pack.\n"
        << "  --list-nam-packs       List complete, verified NAM packs and entries.\n"
        << "  --nam-pack-assign PACK_ID SHA256 STAGE-ID\n"
        << "                         Attach an exact pack member and save a sibling preset.\n"
        << "  --nam-origin TEXT --nam-license TEXT --nam-attribution TEXT\n"
        << "                         Required with either NAM import; stored with each exact-hash model.\n"
        << "  --nam-select SLOT SHA256 STAGE-ID\n"
        << "                         Assign an exact model to a saved NAM stage.\n"
        << "  --save-as PATH         Required by offline NAM, MBC, graph, or FIR edits.\n"
        << "                         writes a new sibling and never replaces input.\n"
        << "  --mbc-profile STAGE-ID PROFILE-ID\n"
        << "                         Apply a saved MBC profile offline and save a sibling preset.\n"
        << "  --set-stage-parameter STAGE-ID PARAMETER-ID VALUE\n"
        << "                         Set a typed base-stage value offline; requires --save-as.\n"
        << "  --set-scene-parameter SCENE-ID STAGE-ID PARAMETER-ID VALUE\n"
        << "                         Set one typed scene override offline; requires --save-as.\n"
        << "  --set-stage-cabinet-fir STAGE-ID WAV on|off\n"
        << "                         Import mono PCM/float32 48 kHz WAV (1–512 taps);\n"
        << "                         no normalization/resampling; requires --save-as.\n"
        << "  --create-scene SCENE-ID NAME (repeatable)\n"
        << "                         Add empty named scenes offline; requires --save-as.\n"
        << "  --remove-stage STAGE-ID (repeatable)\n"
        << "                         Remove a stage and its scene/controller references; requires --save-as.\n"
        << "  --move-stage STAGE-ID POSITION (repeatable)\n"
        << "                         Move to a zero-based final position in command order; requires --save-as.\n"
        << "  --insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION (repeatable)\n"
        << "                         Copy an asset-free stage at a zero-based position,\n"
        << "                         bypassed by default; requires --save-as.\n"
        << "  --input-calibration-profile FILE\n"
        << "                         Override the per-user profile file. The\n"
        << "                         default is XDG_CONFIG_HOME/multifx/input-calibration.json\n"
        << "                         HOME/.config/multifx/input-calibration.json;\n"
        << "                         use with a preset and explicit --capture-port\n"
        << "                         entries. Missing/unreadable stores stay neutral.\n"
        << "                         The JACK port name is only a user-verified\n"
        << "                         session key, not a persistent hardware ID.\n"
        << "                         Stereo activates only if both channel profiles\n"
        << "                         match and have the same reference level.\n"
        << "  --input-gain-db -24..12 --output-gain-db -24..12\n"
        << "  --input-gate on|off --input-gate-threshold-db -80..-20\n"
        << "                         Override and save these user-global controls;\n"
        << "                         defaults live in global-audio.json.\n"
        << "  --calibration-reference-recording WAV\n"
        << "  --calibration-reference-dbu DBU\n"
        << "                         Create/update a local profile from a known\n"
        << "                         analog tone recorded through the selected\n"
        << "                         capture port(s) at the same gain setting.\n"
        << "  --calibration-tone-hz HZ\n"
        << "                         Reference frequency (default: 1000).\n"
        << "  --calibration-reference-source manual|manufacturer\n"
        << "  --list-scenes          List preset scenes and exit without JACK\n"
        << "  --channels 1|2         Matching channels (default: preset layout or 1)\n"
        << "  --capture-port NAME    JACK capture port; repeat for stereo\n"
        << "  --playback-port NAME   JACK playback port; repeat for stereo\n"
        << "  --manual-routing       Register ports without auto-connecting\n"
        << "  --session-recordings DIR  Auto-record paired JACK input/output WAVs\n"
        << "                         after routes connect; stop with Ctrl+C.\n"
        << "  --client NAME          JACK client name (default: Multifx)\n"
        << "  --list-ports           Print the current server's audio ports and exit\n"
        << "  --list-midi-ports      Print registered JACK MIDI ports and exit\n"
        << "  --midi-input-port NAME Connect this exact JACK MIDI output source\n"
        << "  --midi-binding-file FILE  Override the global MIDI binding document\n"
        << "  --midi-preset-slot SLOT FILE  Map a MIDI target slot 0-127 to a preset (repeatable)\n"
        << "  --list-effects         Print effect IDs and exit\n"
        << "  --help                 Show this help\n";
}

std::optional<std::filesystem::path> default_calibration_profile_path() {
    const char* const xdg_text = std::getenv("XDG_CONFIG_HOME");
    const char* const home_text = std::getenv("HOME");
    const std::filesystem::path xdg =
        xdg_text != nullptr ? std::filesystem::path(xdg_text)
                            : std::filesystem::path{};
    const std::filesystem::path home =
        home_text != nullptr ? std::filesystem::path(home_text)
                             : std::filesystem::path{};
    return tabletfx::audio::input_calibration::
        linux_default_profile_file_path(xdg, home);
}

std::optional<std::filesystem::path> default_global_audio_settings_path() {
    const char* const xdg_text = std::getenv("XDG_CONFIG_HOME");
    const char* const home_text = std::getenv("HOME");
    const std::filesystem::path xdg =
        xdg_text != nullptr ? std::filesystem::path(xdg_text)
                            : std::filesystem::path{};
    const std::filesystem::path home =
        home_text != nullptr ? std::filesystem::path(home_text)
                             : std::filesystem::path{};
    return tabletfx::audio::global_audio::linux_default_file_path(xdg, home);
}

void persist_global_audio_settings(
    Options& options,
    const tabletfx::audio::global_audio::Settings& settings) {
    if (settings == options.global_audio_settings) return;
    options.global_audio_settings = settings;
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
    if (!tabletfx::audio::global_audio::save_file(
            options.global_audio_settings_path, settings, error)) {
        if (!options.global_audio_settings_save_warning_printed) {
            std::cerr << "Could not persist global audio settings: " << error << '\n';
            options.global_audio_settings_save_warning_printed = true;
        }
    }
}

std::optional<std::filesystem::path> default_midi_binding_file_path() {
    const char* const xdg_text = std::getenv("XDG_CONFIG_HOME");
    const char* const home_text = std::getenv("HOME");
    if (xdg_text != nullptr && xdg_text[0] != '\0') {
        return std::filesystem::path(xdg_text) / "multifx" /
               "midi-bindings.bin";
    }
    if (home_text != nullptr && home_text[0] != '\0') {
        return std::filesystem::path(home_text) / ".config" / "multifx" /
               "midi-bindings.bin";
    }
    return std::nullopt;
}

void print_live_commands() {
    std::cout << "Live preset commands (Enter after each): base, scene <ID>, "
                 "mbc-profile <STAGE-ID> <PROFILE-ID>, "
                 "mbc-profiles, "
                 "input-gain <-24..12>, output-gain <-24..12>, "
                 "bypass <STAGE-ID> on|off, gate on|off, "
                 "gate threshold <-80..-20>, meter, cabinet refresh, cabinet next, "
                 "cabinet remember <NAM-STAGE-ID>, cabinet lock on|off, diagnostics, "
                 "midi learn preset <0-127>, midi clear preset <0-127>, "
                 "midi learn pedal <0-63>, midi clear pedal <0-63>, "
                 "midi learn expression <0-63>, midi clear expression <0-63>, "
                 "midi bindings, help\n"
              << "Pedal slots are zero-based positions in the active preset; "
                 "reordering stages changes the target, and absent positions "
                 "are ignored.\n";
}

bool parse_unsigned(std::string_view text, unsigned& value) noexcept {
    if (text.empty()) return false;
    unsigned parsed = 0U;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_finite_double(std::string_view text, double& value) noexcept {
    if (text.empty()) return false;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        value, std::chars_format::general);
    return result.ec == std::errc{} && result.ptr == text.data() + text.size() &&
           std::isfinite(value);
}

bool valid_sha256(std::string_view value) noexcept {
    return value.size() == 64U && std::all_of(
        value.begin(), value.end(), [](const char character) {
            return (character >= '0' && character <= '9') ||
                   (character >= 'a' && character <= 'f');
        });
}

std::optional<std::filesystem::path>
default_cabinet_ir_recommendations_path() {
    const auto global_audio_path = default_global_audio_settings_path();
    if (!global_audio_path) return std::nullopt;
    return global_audio_path->parent_path() /
           "cabinet-ir-recommendations.json";
}

void load_cabinet_ir_recommendations(Options& options) {
    if (options.cabinet_ir_recommendations_path.empty()) return;
    std::error_code filesystem_error;
    const bool exists = std::filesystem::exists(
        options.cabinet_ir_recommendations_path, filesystem_error);
    if (filesystem_error) {
        options.cabinet_ir_recommendations_store_invalid = true;
        std::cerr << "Warning: Cabinet IR recommendation preferences could not "
                     "be inspected; automatic selection stays disabled: "
                  << filesystem_error.message() << '\n';
        return;
    }
    if (!exists) return;
    std::string error;
    if (!tabletfx::audio::load_cabinet_ir_recommendations(
            options.cabinet_ir_recommendations_path,
            options.cabinet_ir_recommendations, error)) {
        options.cabinet_ir_recommendations_store_invalid = true;
        std::cerr << "Warning: Cabinet IR recommendation preferences are invalid; "
                     "automatic selection stays disabled and the file is preserved: "
                  << error << '\n';
    }
}

bool save_cabinet_ir_recommendations(
    const Options& options,
    const tabletfx::audio::CabinetIrRecommendationStore& candidate,
    std::string& error) {
    if (options.cabinet_ir_recommendations_store_invalid) {
        error = "the existing Cabinet IR preference file is invalid and was preserved";
        return false;
    }
    if (options.cabinet_ir_recommendations_path.empty()) {
        error = "no persistent Cabinet IR preference path is available";
        return false;
    }
    const auto parent = options.cabinet_ir_recommendations_path.parent_path();
    if (!parent.empty()) {
        std::error_code filesystem_error;
        std::filesystem::create_directories(parent, filesystem_error);
        if (filesystem_error ||
            !std::filesystem::is_directory(parent, filesystem_error) ||
            filesystem_error) {
            error = "Cabinet IR preference directory is unavailable";
            return false;
        }
    }
    return tabletfx::audio::save_cabinet_ir_recommendations(
        options.cabinet_ir_recommendations_path, candidate, error);
}

const tabletfx::audio::preset::Parameter* effective_stage_parameter(
    const PresetDocument& document, const std::string_view scene_id,
    const tabletfx::audio::preset::Stage& stage,
    const std::string_view parameter_id) {
    if (!scene_id.empty()) {
        const auto scene = std::find_if(
            document.scenes.begin(), document.scenes.end(),
            [scene_id](const tabletfx::audio::preset::Scene& item) {
                return item.id == scene_id;
            });
        if (scene != document.scenes.end()) {
            const auto override_value = std::find_if(
                scene->overrides.begin(), scene->overrides.end(),
                [&stage](const tabletfx::audio::preset::SceneOverride& item) {
                    return item.stage_id == stage.id;
                });
            if (override_value != scene->overrides.end()) {
                const auto parameter = std::find_if(
                    override_value->parameters.begin(),
                    override_value->parameters.end(),
                    [parameter_id](const tabletfx::audio::preset::Parameter& item) {
                        return item.id == parameter_id;
                    });
                if (parameter != override_value->parameters.end()) {
                    return &*parameter;
                }
            }
        }
    }
    const auto parameter = std::find_if(
        stage.parameters.begin(), stage.parameters.end(),
        [parameter_id](const tabletfx::audio::preset::Parameter& item) {
            return item.id == parameter_id;
        });
    return parameter == stage.parameters.end() ? nullptr : &*parameter;
}

const tabletfx::audio::preset::AssetRef* find_nam_model_asset(
    const PresetDocument& document, const std::string_view scene_id,
    const std::string_view stage_id) {
    const tabletfx::audio::preset::Stage* selected_stage = nullptr;
    for (const auto& stage : document.stages) {
        if (stage.effect_id != "nam-amp" ||
            (!stage_id.empty() && stage.id != stage_id)) {
            continue;
        }
        if (selected_stage != nullptr) return nullptr;
        selected_stage = &stage;
    }
    if (selected_stage == nullptr) return nullptr;
    const auto* parameter = effective_stage_parameter(
        document, scene_id, *selected_stage, "model");
    const auto* asset_id = parameter == nullptr ||
            parameter->type != ParameterType::asset
        ? nullptr : std::get_if<std::string>(&parameter->value);
    if (asset_id == nullptr || asset_id->empty()) return nullptr;
    const auto asset = std::find_if(
        document.assets.begin(), document.assets.end(),
        [asset_id](const tabletfx::audio::preset::AssetRef& item) {
            return item.id == *asset_id &&
                   item.kind == tabletfx::audio::preset::AssetKind::nam_model;
        });
    return asset == document.assets.end() || !valid_sha256(asset->sha256)
        ? nullptr : &*asset;
}

const tabletfx::audio::preset::AssetRef* find_current_cabinet_ir_asset(
    const PresetDocument& document, const std::string_view scene_id) {
    const tabletfx::audio::preset::Stage* selected_stage = nullptr;
    for (const auto& stage : document.stages) {
        if (stage.effect_id != "cabinet-ir") continue;
        if (selected_stage != nullptr) return nullptr;
        selected_stage = &stage;
    }
    if (selected_stage == nullptr) return nullptr;
    const auto* parameter = effective_stage_parameter(
        document, scene_id, *selected_stage, "ir");
    const auto* asset_id = parameter == nullptr ||
            parameter->type != ParameterType::asset
        ? nullptr : std::get_if<std::string>(&parameter->value);
    if (asset_id == nullptr || asset_id->empty()) return nullptr;
    const auto asset = std::find_if(
        document.assets.begin(), document.assets.end(),
        [asset_id](const tabletfx::audio::preset::AssetRef& item) {
            return item.id == *asset_id &&
                   item.kind == tabletfx::audio::preset::AssetKind::impulse_response;
        });
    return asset == document.assets.end() || !valid_sha256(asset->sha256)
        ? nullptr : &*asset;
}

bool has_unique_cabinet_ir_stage(const PresetDocument& document) {
    std::size_t count = 0U;
    for (const auto& stage : document.stages) {
        if (stage.effect_id == "cabinet-ir") ++count;
    }
    return count == 1U;
}

std::optional<std::size_t> current_cabinet_ir_library_index(
    const Options& options, const PresetDocument& document,
    const std::string_view scene_id) {
    const auto* asset = find_current_cabinet_ir_asset(document, scene_id);
    if (asset == nullptr) return std::nullopt;
    const auto entry = std::find_if(
        options.cabinet_ir_library.entries.begin(),
        options.cabinet_ir_library.entries.end(),
        [asset](const tabletfx::audio::CabinetIrLibraryEntry& item) {
            return item.sha256 == asset->sha256;
        });
    if (entry == options.cabinet_ir_library.entries.end()) return std::nullopt;
    return static_cast<std::size_t>(entry -
        options.cabinet_ir_library.entries.begin());
}

bool apply_automatic_cabinet_ir_recommendation(
    const Options& options, const PresetDocument& base_document,
    const std::string_view scene_id, const std::filesystem::path& asset_root,
    const std::string_view stage_id, PresetDocument& candidate,
    std::string& candidate_scene,
    std::optional<std::size_t>& selected_ir_index, bool& applied,
    std::string& error) {
    candidate = base_document;
    candidate_scene.assign(scene_id);
    selected_ir_index.reset();
    applied = false;
    if (options.cabinet_ir_recommendations.locked() ||
        options.cabinet_ir_library.entries.empty() ||
        !has_unique_cabinet_ir_stage(base_document)) {
        error.clear();
        return true;
    }
    const auto* model_asset = find_nam_model_asset(
        base_document, scene_id, stage_id);
    if (model_asset == nullptr) {
        error.clear();
        return true;
    }
    const auto* entry =
        tabletfx::audio::resolve_automatic_cabinet_ir_recommendation(
            options.cabinet_ir_recommendations,
            options.cabinet_ir_library, model_asset->sha256);
    if (entry == nullptr) {
        error.clear();
        return true;
    }
    PresetDocument replacement;
    std::string replacement_scene;
    if (!tabletfx::audio::linux_jack::prepare_cabinet_ir_selection(
            options.cabinet_ir_library, *entry, base_document, scene_id,
            asset_root, replacement, replacement_scene, error)) {
        return false;
    }
    candidate = std::move(replacement);
    candidate_scene = std::move(replacement_scene);
    selected_ir_index = static_cast<std::size_t>(entry -
        options.cabinet_ir_library.entries.data());
    applied = true;
    error.clear();
    return true;
}

bool remember_current_cabinet_ir_recommendation(
    Options& options, const PresetDocument& active_document,
    const std::string_view active_scene, const std::string_view nam_stage_id,
    std::string& error) {
    if (!options.cabinet_ir_library.complete ||
        options.cabinet_ir_library.from_persistent_cache) {
        error = "remembering a recommendation requires a complete fresh Cabinet IR scan";
        return false;
    }
    const auto* model_asset = find_nam_model_asset(
        active_document, active_scene, nam_stage_id);
    if (model_asset == nullptr) {
        error = "the explicit NAM stage does not resolve to one exact model asset";
        return false;
    }
    const auto* cabinet_asset = find_current_cabinet_ir_asset(
        active_document, active_scene);
    if (cabinet_asset == nullptr) {
        error = "the active preset does not have one exact Cabinet IR asset";
        return false;
    }
    const auto cabinet_entry = std::find_if(
        options.cabinet_ir_library.entries.begin(),
        options.cabinet_ir_library.entries.end(),
        [cabinet_asset](const tabletfx::audio::CabinetIrLibraryEntry& item) {
            return item.sha256 == cabinet_asset->sha256;
        });
    if (cabinet_entry == options.cabinet_ir_library.entries.end()) {
        error = "the active Cabinet IR is not present in the complete fresh library scan";
        return false;
    }

    auto candidate = options.cabinet_ir_recommendations;
    if (!candidate.set_recommendation(
            options.cabinet_ir_library, model_asset->sha256,
            cabinet_entry->sha256, error) ||
        !save_cabinet_ir_recommendations(options, candidate, error)) {
        return false;
    }
    options.cabinet_ir_recommendations = std::move(candidate);
    return true;
}

bool parse_options(int argc, char** argv, Options& options,
                   std::string& error) {
    for (int index = 1; index < argc; ++index) {
        const std::string_view argument(argv[index]);
        auto next_value = [&](const char* option) -> std::string_view {
            if (index + 1 >= argc) {
                error = std::string("missing value after ") + option;
                return {};
            }
            ++index;
            return argv[index];
        };

        if (argument == "--help") {
            print_usage(argv[0]);
            std::exit(0);
        }
        if (argument == "--list-ports") {
            options.list_ports = true;
            continue;
        }
        if (argument == "--list-midi-ports") {
            options.list_midi_ports = true;
            continue;
        }
        if (argument == "--midi-input-port") {
            const auto value = next_value("--midi-input-port");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--midi-input-port must not be empty";
                return false;
            }
            options.midi_input_port.assign(value);
            continue;
        }
        if (argument == "--midi-binding-file") {
            const auto value = next_value("--midi-binding-file");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--midi-binding-file must not be empty";
                return false;
            }
            options.midi_binding_file_path.assign(value);
            continue;
        }
        if (argument == "--midi-preset-slot") {
            const auto slot_text = next_value("--midi-preset-slot");
            if (!error.empty()) return false;
            const auto path_text = next_value("--midi-preset-slot");
            if (!error.empty()) return false;
            std::uint32_t slot = 0U;
            if (!tabletfx::audio::linux_jack_host::parse_midi_preset_slot(
                    slot_text, slot)) {
                error = "--midi-preset-slot slot must be from 0 through 127";
                return false;
            }
            if (path_text.empty()) {
                error = "--midi-preset-slot requires a preset file path";
                return false;
            }
            const auto duplicate = std::find_if(
                options.midi_preset_slot_paths.begin(),
                options.midi_preset_slot_paths.end(),
                [slot](const auto& item) { return item.first == slot; });
            if (duplicate != options.midi_preset_slot_paths.end()) {
                error = "--midi-preset-slot may map each slot only once";
                return false;
            }
            options.midi_preset_slot_paths.emplace_back(
                slot, std::filesystem::path(path_text));
            continue;
        }
        if (argument == "--list-effects") {
            options.list_effects = true;
            continue;
        }
        if (argument == "--list-scenes") {
            options.list_scenes = true;
            continue;
        }
        if (argument == "--list-cabinet-irs") {
            options.list_cabinet_irs = true;
            continue;
        }
        if (argument == "--list-nam-models") {
            options.list_nam_models = true;
            continue;
        }
        if (argument == "--list-nam-packs") {
            options.list_nam_packs = true;
            continue;
        }
        if (argument == "--manual-routing") {
            options.manual_routing = true;
            continue;
        }
        if (argument == "--session-recordings") {
            const auto value = next_value("--session-recordings");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--session-recordings directory must not be empty";
                return false;
            }
            options.session_recordings_directory.assign(value);
            continue;
        }
        if (argument == "--effect") {
            const auto value = next_value("--effect");
            if (!error.empty()) return false;
            if (!parse_wasapi_live_effect_id(value, options.effect)) {
                error = "unknown effect ID: " + std::string(value);
                return false;
            }
            options.effect_explicit = true;
            continue;
        }
        if (argument == "--preset") {
            const auto value = next_value("--preset");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--preset must not be empty";
                return false;
            }
            options.preset_path.assign(value);
            continue;
        }
        if (argument == "--cabinet-ir-library-user" ||
            argument == "--cabinet-ir-library-factory") {
            const auto value = next_value(argument == "--cabinet-ir-library-user"
                                              ? "--cabinet-ir-library-user"
                                              : "--cabinet-ir-library-factory");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = std::string(argument) + " must not be empty";
                return false;
            }
            if (argument == "--cabinet-ir-library-user") {
                options.cabinet_ir_user_library_path.assign(value);
            } else {
                options.cabinet_ir_factory_library_path.assign(value);
            }
            continue;
        }
        if (argument == "--cabinet-ir-select") {
            const auto collection = next_value("--cabinet-ir-select");
            if (!error.empty()) return false;
            const auto relative_path = next_value("--cabinet-ir-select");
            if (!error.empty()) return false;
            tabletfx::audio::CabinetIrLibraryCollection selected_collection;
            if (collection == "user") {
                selected_collection =
                    tabletfx::audio::CabinetIrLibraryCollection::user;
            } else if (collection == "factory") {
                selected_collection =
                    tabletfx::audio::CabinetIrLibraryCollection::factory;
            } else {
                error = "--cabinet-ir-select collection must be user or factory";
                return false;
            }
            if (relative_path.empty()) {
                error = "--cabinet-ir-select relative path must not be empty";
                return false;
            }
            options.initial_cabinet_ir_selection =
                std::pair{selected_collection,
                          std::filesystem::path(relative_path)};
            continue;
        }
        if (argument == "--cabinet-ir-recommendations-file") {
            const auto value = next_value("--cabinet-ir-recommendations-file");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--cabinet-ir-recommendations-file must not be empty";
                return false;
            }
            options.cabinet_ir_recommendations_path.assign(value);
            continue;
        }
        if (argument == "--nam-model-library-user") {
            const auto value = next_value("--nam-model-library-user");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--nam-model-library-user must not be empty";
                return false;
            }
            options.nam_user_library_path.assign(value);
            continue;
        }
        if (argument == "--nam-import") {
            const auto slot_text = next_value("--nam-import");
            if (!error.empty()) return false;
            const auto source_text = next_value("--nam-import");
            if (!error.empty()) return false;
            unsigned slot = 0U;
            if (!parse_unsigned(slot_text, slot) || slot == 0U ||
                slot > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = "--nam-import slot must be from 1 through 9";
                return false;
            }
            if (source_text.empty()) {
                error = "--nam-import source path must not be empty";
                return false;
            }
            options.nam_import = std::pair{
                static_cast<std::size_t>(slot - 1U),
                std::filesystem::path(source_text)};
            continue;
        }
        if (argument == "--nam-edit-metadata") {
            if (options.nam_metadata_edit) {
                error = "--nam-edit-metadata may be supplied only once";
                return false;
            }
            const auto slot_text = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            const auto hash = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            const auto label = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            const auto origin = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            const auto license = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            const auto attribution = next_value("--nam-edit-metadata");
            if (!error.empty()) return false;
            unsigned slot = 0U;
            if (!parse_unsigned(slot_text, slot) || slot == 0U ||
                slot > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = "--nam-edit-metadata slot must be from 1 through 9";
                return false;
            }
            if (!valid_sha256(hash)) {
                error = "--nam-edit-metadata requires a lowercase 64-character SHA-256";
                return false;
            }
            if (label.empty() || label.front() == '-') {
                error = "--nam-edit-metadata requires a non-empty LABEL "
                        "that does not start with '-'";
                return false;
            }
            if ((!origin.empty() && origin.front() == '-') ||
                (!license.empty() && license.front() == '-') ||
                (!attribution.empty() && attribution.front() == '-')) {
                error = "--nam-edit-metadata provenance values must be text "
                        "or empty strings, not options";
                return false;
            }
            options.nam_metadata_edit = Options::NamMetadataEdit{
                static_cast<std::size_t>(slot - 1U), std::string(hash),
                std::string(label), {std::string(origin), std::string(license),
                                     std::string(attribution)}};
            continue;
        }
        if (argument == "--nam-pack-source") {
            const auto source_text = next_value("--nam-pack-source");
            if (!error.empty()) return false;
            const auto label = next_value("--nam-pack-source");
            if (!error.empty()) return false;
            if (source_text.empty() || label.empty() ||
                source_text.front() == '-' || label.front() == '-') {
                error = "--nam-pack-source requires a FILE and LABEL that do not start with '-'";
                return false;
            }
            options.nam_pack_sources.emplace_back(
                std::filesystem::path(source_text), std::string(label));
            continue;
        }
        if (argument == "--nam-origin" || argument == "--nam-license" ||
            argument == "--nam-attribution") {
            const auto value = next_value(argument.data());
            if (!error.empty()) return false;
            auto* destination = argument == "--nam-origin"
                ? &options.nam_import_origin
                : argument == "--nam-license"
                    ? &options.nam_import_license
                    : &options.nam_import_attribution;
            if (destination->has_value()) {
                error = std::string(argument) + " may be supplied only once";
                return false;
            }
            if (value.empty()) {
                error = std::string(argument) + " requires non-empty text";
                return false;
            }
            *destination = std::string(value);
            continue;
        }
        if (argument == "--nam-select") {
            const auto slot_text = next_value("--nam-select");
            if (!error.empty()) return false;
            const auto hash = next_value("--nam-select");
            if (!error.empty()) return false;
            const auto stage_id = next_value("--nam-select");
            if (!error.empty()) return false;
            unsigned slot = 0U;
            if (!parse_unsigned(slot_text, slot) || slot == 0U ||
                slot > tabletfx::nam::kUserNamModelLibrarySlotCount) {
                error = "--nam-select slot must be from 1 through 9";
                return false;
            }
            if (!valid_sha256(hash)) {
                error = "--nam-select requires a lowercase 64-character SHA-256";
                return false;
            }
            if (stage_id.empty()) {
                error = "--nam-select requires an explicit NAM stage ID";
                return false;
            }
            options.initial_nam_selection = Options::NamSelection{
                static_cast<std::size_t>(slot - 1U), std::string(hash),
                std::string(stage_id)};
            continue;
        }
        if (argument == "--nam-pack-assign") {
            const auto pack_id = next_value("--nam-pack-assign");
            if (!error.empty()) return false;
            const auto hash = next_value("--nam-pack-assign");
            if (!error.empty()) return false;
            const auto stage_id = next_value("--nam-pack-assign");
            if (!error.empty()) return false;
            if (!valid_sha256(pack_id)) {
                error = "--nam-pack-assign requires a lowercase 64-character pack ID";
                return false;
            }
            if (!valid_sha256(hash)) {
                error = "--nam-pack-assign requires a lowercase 64-character model SHA-256";
                return false;
            }
            if (stage_id.empty() || stage_id.front() == '-') {
                error = "--nam-pack-assign requires an explicit NAM stage ID";
                return false;
            }
            options.initial_nam_pack_selection = Options::NamPackSelection{
                std::string(pack_id), std::string(hash), std::string(stage_id)};
            continue;
        }
        if (argument == "--mbc-profile") {
            const auto stage_id = next_value("--mbc-profile");
            if (!error.empty()) return false;
            const auto profile_id = next_value("--mbc-profile");
            if (!error.empty()) return false;
            if (stage_id.empty() || stage_id.front() == '-') {
                error = "--mbc-profile requires an explicit MBC stage ID";
                return false;
            }
            if (profile_id.empty() || profile_id.front() == '-') {
                error = "--mbc-profile requires an explicit profile ID";
                return false;
            }
            if (options.initial_mbc_profile_selection) {
                error = "--mbc-profile may be specified only once";
                return false;
            }
            options.initial_mbc_profile_selection =
                Options::MbcProfileSelection{
                    std::string(stage_id), std::string(profile_id)};
            continue;
        }
        if (argument == "--remove-stage") {
            const auto stage_id = next_value("--remove-stage");
            if (!error.empty()) return false;
            if (stage_id.empty() || stage_id.starts_with("-")) {
                error = "--remove-stage requires a non-empty stage ID";
                return false;
            }
            if (std::find(options.stage_removals.begin(),
                          options.stage_removals.end(), stage_id) !=
                options.stage_removals.end()) {
                error = "--remove-stage may name each stage only once";
                return false;
            }
            options.stage_removals.emplace_back(stage_id);
            continue;
        }
        if (argument == "--move-stage") {
            const auto stage_id = next_value("--move-stage");
            if (!error.empty()) return false;
            const auto position_text = next_value("--move-stage");
            if (!error.empty()) return false;
            if (stage_id.empty() || stage_id.starts_with("-")) {
                error = "--move-stage requires a non-empty stage ID";
                return false;
            }
            std::size_t target_position = 0U;
            const auto parsed_position = std::from_chars(
                position_text.data(), position_text.data() + position_text.size(),
                target_position);
            if (position_text.empty() ||
                parsed_position.ec != std::errc{} ||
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
                Options::StageMove{std::string(stage_id), target_position});
            continue;
        }
        if (argument == "--insert-stage") {
            const auto source_path = next_value("--insert-stage");
            if (!error.empty()) return false;
            const auto source_stage_id = next_value("--insert-stage");
            if (!error.empty()) return false;
            const auto new_stage_id = next_value("--insert-stage");
            if (!error.empty()) return false;
            const auto position_text = next_value("--insert-stage");
            if (!error.empty()) return false;
            if (source_path.empty() || source_path.starts_with("-") ||
                source_stage_id.empty() || source_stage_id.starts_with("-") ||
                new_stage_id.empty() || new_stage_id.starts_with("-")) {
                error = "--insert-stage requires a source preset, source stage ID, and new stage ID";
                return false;
            }
            std::size_t target_position = 0U;
            const auto parsed_position = std::from_chars(
                position_text.data(), position_text.data() + position_text.size(),
                target_position);
            if (position_text.empty() || parsed_position.ec != std::errc{} ||
                parsed_position.ptr != position_text.data() + position_text.size()) {
                error = "--insert-stage POSITION must be a non-negative zero-based integer";
                return false;
            }
            const auto duplicate = std::find_if(
                options.stage_inserts.begin(), options.stage_inserts.end(),
                [&new_stage_id](const Options::StageInsert& insertion) {
                    return insertion.new_stage_id == new_stage_id;
                });
            if (duplicate != options.stage_inserts.end()) {
                error = "--insert-stage may use each new stage ID only once";
                return false;
            }
            options.stage_inserts.push_back(Options::StageInsert{
                std::filesystem::path(source_path), std::string(source_stage_id),
                std::string(new_stage_id), target_position});
            continue;
        }
        if (argument == "--create-scene") {
            const auto scene_id = next_value("--create-scene");
            if (!error.empty()) return false;
            const auto name = next_value("--create-scene");
            if (!error.empty()) return false;
            if (scene_id.empty() || scene_id.starts_with("-") ||
                name.empty() || name.starts_with("-")) {
                error = "--create-scene requires a non-empty scene ID and name";
                return false;
            }
            const auto duplicate = std::find_if(
                options.scene_creations.begin(), options.scene_creations.end(),
                [&scene_id](const Options::SceneCreate& creation) {
                    return creation.scene_id == scene_id;
                });
            if (duplicate != options.scene_creations.end()) {
                error = "--create-scene may use each scene ID only once";
                return false;
            }
            options.scene_creations.push_back(Options::SceneCreate{
                std::string(scene_id), std::string(name)});
            continue;
        }
        if (argument == "--set-stage-cabinet-fir") {
            const auto stage_id = next_value("--set-stage-cabinet-fir");
            if (!error.empty()) return false;
            const auto wav_path = next_value("--set-stage-cabinet-fir");
            if (!error.empty()) return false;
            const auto enabled_text = next_value("--set-stage-cabinet-fir");
            if (!error.empty()) return false;
            if (stage_id.empty() || stage_id.starts_with("-") ||
                wav_path.empty() || wav_path.starts_with("-") ||
                (enabled_text != "on" && enabled_text != "off")) {
                error = "--set-stage-cabinet-fir requires STAGE-ID, WAV, and on|off";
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
                std::string(stage_id), std::filesystem::path(wav_path),
                enabled_text == "on"});
            continue;
        }
        if (argument == "--set-stage-parameter" ||
            argument == "--set-scene-parameter") {
            const bool scene_scoped = argument == "--set-scene-parameter";
            std::string scene_id;
            if (scene_scoped) {
                scene_id = next_value("--set-scene-parameter");
                if (!error.empty()) return false;
            }
            const auto stage_id = next_value(argument.data());
            if (!error.empty()) return false;
            const auto parameter_id = next_value(argument.data());
            if (!error.empty()) return false;
            const auto value = next_value(argument.data());
            if (!error.empty()) return false;
            if ((scene_scoped && scene_id.empty()) || stage_id.empty() ||
                parameter_id.empty() || value.empty() ||
                (scene_scoped && scene_id.front() == '-') ||
                stage_id.front() == '-' || parameter_id.front() == '-') {
                error = std::string(argument) +
                        " requires non-empty scene, stage, parameter, and value arguments";
                return false;
            }
            const auto duplicate = std::find_if(
                options.parameter_edits.begin(), options.parameter_edits.end(),
                [&](const Options::ParameterEdit& edit) {
                    return edit.scene_id == scene_id &&
                           edit.stage_id == stage_id &&
                           edit.parameter_id == parameter_id;
                });
            if (duplicate != options.parameter_edits.end()) {
                error = std::string(argument) +
                        " may target each scene/stage/parameter only once";
                return false;
            }
            options.parameter_edits.push_back(Options::ParameterEdit{
                std::move(scene_id), std::string(stage_id),
                std::string(parameter_id), std::string(value)});
            continue;
        }
        if (argument == "--save-as") {
            const auto value = next_value("--save-as");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--save-as must not be empty";
                return false;
            }
            options.save_as_path.assign(value);
            continue;
        }
        if (argument == "--input-calibration-profile") {
            const auto value = next_value("--input-calibration-profile");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--input-calibration-profile must not be empty";
                return false;
            }
            options.input_calibration_profile_path.assign(value);
            continue;
        }
        if (argument == "--input-gain-db" ||
            argument == "--output-gain-db") {
            const auto text = next_value(argument == "--input-gain-db"
                ? "--input-gain-db" : "--output-gain-db");
            if (!error.empty()) return false;
            double value = 0.0;
            if (!parse_finite_double(text, value) ||
                value < tabletfx::audio::global_audio::kMinGainDb ||
                value > tabletfx::audio::global_audio::kMaxGainDb) {
                error = std::string(argument) +
                        " requires a finite value from -24 through 12 dB";
                return false;
            }
            if (argument == "--input-gain-db") {
                options.global_audio_settings.input_gain_db = value;
                options.input_gain_cli_override = true;
            } else {
                options.global_audio_settings.output_gain_db = value;
                options.output_gain_cli_override = true;
            }
            continue;
        }
        if (argument == "--input-gate") {
            const auto value = next_value("--input-gate");
            if (!error.empty()) return false;
            if (value == "on") {
                options.global_audio_settings.input_gate_enabled = true;
            } else if (value == "off") {
                options.global_audio_settings.input_gate_enabled = false;
            } else {
                error = "--input-gate must be on or off";
                return false;
            }
            options.gate_enabled_cli_override = true;
            continue;
        }
        if (argument == "--input-gate-threshold-db") {
            const auto text = next_value("--input-gate-threshold-db");
            if (!error.empty()) return false;
            double value = 0.0;
            if (!parse_finite_double(text, value) ||
                value < tabletfx::audio::global_audio::kMinGateThresholdDb ||
                value > tabletfx::audio::global_audio::kMaxGateThresholdDb) {
                error = "--input-gate-threshold-db requires a finite value from -80 through -20 dB";
                return false;
            }
            options.global_audio_settings.input_gate_threshold_db = value;
            options.gate_threshold_cli_override = true;
            continue;
        }
        if (argument == "--calibration-reference-recording") {
            const auto value = next_value("--calibration-reference-recording");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--calibration-reference-recording must not be empty";
                return false;
            }
            options.calibration_reference_recording_path.assign(value);
            continue;
        }
        if (argument == "--calibration-reference-dbu") {
            const auto value = next_value("--calibration-reference-dbu");
            if (!error.empty()) return false;
            if (!parse_finite_double(value,
                                     options.calibration_reference_level_dbu)) {
                error = "--calibration-reference-dbu requires a finite number";
                return false;
            }
            options.calibration_reference_level_set = true;
            continue;
        }
        if (argument == "--calibration-tone-hz") {
            const auto value = next_value("--calibration-tone-hz");
            if (!error.empty()) return false;
            if (!parse_finite_double(value,
                                     options.calibration_tone_frequency_hz) ||
                options.calibration_tone_frequency_hz <= 0.0) {
                error = "--calibration-tone-hz requires a positive finite number";
                return false;
            }
            options.calibration_tone_explicit = true;
            continue;
        }
        if (argument == "--calibration-reference-source") {
            const auto value = next_value("--calibration-reference-source");
            if (!error.empty()) return false;
            if (value == "manual") {
                options.calibration_reference_source =
                    tabletfx::audio::input_calibration::ReferenceSource::manual;
            } else if (value == "manufacturer") {
                options.calibration_reference_source =
                    tabletfx::audio::input_calibration::ReferenceSource::manufacturer;
            } else {
                error = "--calibration-reference-source must be manual or manufacturer";
                return false;
            }
            options.calibration_source_explicit = true;
            continue;
        }
        if (argument == "--scene") {
            const auto value = next_value("--scene");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--scene must not be empty";
                return false;
            }
            options.initial_scene.assign(value);
            options.scene_explicit = true;
            continue;
        }
        if (argument == "--channels") {
            const auto value = next_value("--channels");
            if (!error.empty()) return false;
            if (!parse_unsigned(value, options.channels) ||
                (options.channels != 1U && options.channels != 2U)) {
                error = "--channels must be 1 or 2";
                return false;
            }
            options.channels_explicit = true;
            continue;
        }
        if (argument == "--client") {
            const auto value = next_value("--client");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--client must not be empty";
                return false;
            }
            options.client_name.assign(value);
            options.client_explicit = true;
            continue;
        }
        if (argument == "--capture-port") {
            const auto value = next_value("--capture-port");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--capture-port must not be empty";
                return false;
            }
            options.capture_ports.emplace_back(value);
            continue;
        }
        if (argument == "--playback-port") {
            const auto value = next_value("--playback-port");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--playback-port must not be empty";
                return false;
            }
            options.playback_ports.emplace_back(value);
            continue;
        }
        error = "unknown option: " + std::string(argument);
        return false;
    }

    const auto valid_port_count = [&](const auto& ports) {
        return ports.empty() || ports.size() == options.channels;
    };
    if (!valid_port_count(options.capture_ports) ||
        !valid_port_count(options.playback_ports)) {
        error = "provide either no explicit ports or one port per channel";
        return false;
    }
    if (options.manual_routing &&
        (!options.capture_ports.empty() || !options.playback_ports.empty())) {
        error = "--manual-routing cannot be combined with explicit port targets";
        return false;
    }
    const bool preset_mode = !options.preset_path.empty();
    const bool has_global_audio_cli_override =
        options.input_gain_cli_override || options.output_gain_cli_override ||
        options.gate_enabled_cli_override ||
        options.gate_threshold_cli_override;
    if (has_global_audio_cli_override &&
        (!preset_mode || options.list_ports || options.list_midi_ports ||
         options.list_effects || options.list_scenes ||
         options.list_cabinet_irs || options.list_nam_models ||
         options.list_nam_packs)) {
        error = "global audio CLI overrides require preset playback";
        return false;
    }
    if (options.list_midi_ports &&
        (options.list_ports || options.list_effects || options.list_scenes ||
         options.list_cabinet_irs || options.list_nam_models ||
         options.list_nam_packs || preset_mode || options.effect_explicit ||
         options.scene_explicit || !options.midi_input_port.empty() ||
         !options.midi_binding_file_path.empty() ||
         !options.midi_preset_slot_paths.empty())) {
        error = "--list-midi-ports cannot be combined with playback, MIDI binding, or other listing options";
        return false;
    }
    if (!options.midi_input_port.empty() && !preset_mode) {
        error = "--midi-input-port currently requires --preset";
        return false;
    }
    if (!options.midi_binding_file_path.empty() &&
        options.midi_input_port.empty()) {
        error = "--midi-binding-file requires --midi-input-port";
        return false;
    }
    if (!options.midi_preset_slot_paths.empty() &&
        (options.midi_input_port.empty() || !preset_mode)) {
        error = "--midi-preset-slot requires --preset and --midi-input-port";
        return false;
    }
    const bool has_nam_provenance = options.nam_import_origin.has_value() ||
        options.nam_import_license.has_value() ||
        options.nam_import_attribution.has_value();
    const bool has_nam_pack_import = !options.nam_pack_sources.empty();
    const bool has_any_nam_import = options.nam_import.has_value() ||
        has_nam_pack_import;
    const bool has_nam_metadata_edit = options.nam_metadata_edit.has_value();
    const bool has_nam_pack_selection =
        options.initial_nam_pack_selection.has_value();
    const bool has_any_nam_selection =
        options.initial_nam_selection.has_value() || has_nam_pack_selection;
    const bool has_mbc_profile_selection =
        options.initial_mbc_profile_selection.has_value();
    const bool has_parameter_edits = !options.parameter_edits.empty();
    const bool has_cabinet_fir_edits = !options.cabinet_fir_edits.empty();
    const bool has_scene_creations = !options.scene_creations.empty();
    const bool has_stage_removals = !options.stage_removals.empty();
    const bool has_stage_moves = !options.stage_moves.empty();
    const bool has_stage_inserts = !options.stage_inserts.empty();
    const bool has_offline_graph_edits =
        has_parameter_edits || has_cabinet_fir_edits || has_scene_creations ||
        has_stage_removals || has_stage_moves || has_stage_inserts;
    const bool has_offline_preset_selection =
        has_any_nam_selection || has_mbc_profile_selection ||
        has_offline_graph_edits;
    if (options.initial_nam_selection && has_nam_pack_selection) {
        error = "--nam-select and --nam-pack-assign cannot be combined";
        return false;
    }
    if (has_mbc_profile_selection &&
        (has_any_nam_selection || has_any_nam_import)) {
        error = "--mbc-profile cannot be combined with NAM import or selection";
        return false;
    }
    if (has_parameter_edits &&
        (has_any_nam_selection || has_mbc_profile_selection ||
         has_any_nam_import || has_nam_metadata_edit)) {
        error = "generic parameter edits cannot be combined with NAM or MBC profile operations";
        return false;
    }
    if (has_cabinet_fir_edits &&
        (has_parameter_edits || has_scene_creations || has_stage_removals ||
         has_stage_moves || has_stage_inserts || has_any_nam_selection ||
         has_mbc_profile_selection || has_any_nam_import || has_nam_metadata_edit)) {
        error = "custom cabinet FIR edits cannot be combined with other offline graph or library operations";
        return false;
    }
    if (has_scene_creations &&
        (has_parameter_edits || has_stage_removals || has_stage_moves ||
         has_stage_inserts || has_any_nam_selection || has_mbc_profile_selection ||
         has_any_nam_import || has_nam_metadata_edit)) {
        error = "scene creation cannot be combined with other preset or library operations";
        return false;
    }
    if (has_stage_removals &&
        (has_parameter_edits || has_any_nam_selection ||
         has_mbc_profile_selection || has_any_nam_import ||
         has_nam_metadata_edit)) {
        error = "stage removals cannot be combined with parameter, NAM, or MBC profile operations";
        return false;
    }
    if (has_stage_moves &&
        (has_parameter_edits || has_stage_removals || has_any_nam_selection ||
         has_mbc_profile_selection || has_any_nam_import ||
         has_nam_metadata_edit)) {
        error = "stage moves cannot be combined with parameter, removal, NAM, or MBC profile operations";
        return false;
    }
    if (has_stage_inserts &&
        (has_parameter_edits || has_stage_removals || has_stage_moves ||
         has_any_nam_selection || has_mbc_profile_selection || has_any_nam_import ||
         has_nam_metadata_edit)) {
        error = "stage insertion cannot be combined with parameter, move, removal, NAM, or MBC profile operations";
        return false;
    }
    if (options.nam_import && has_nam_pack_import) {
        error = "--nam-import and --nam-pack-source cannot be combined";
        return false;
    }
    if (has_nam_metadata_edit &&
        (has_any_nam_import || options.list_nam_models || options.list_nam_packs ||
         has_any_nam_selection)) {
        error = "--nam-edit-metadata cannot be combined with NAM import, listing, or selection";
        return false;
    }
    if (has_any_nam_import &&
        (!options.nam_import_origin || options.nam_import_origin->empty() ||
         !options.nam_import_license || options.nam_import_license->empty() ||
         !options.nam_import_attribution ||
         options.nam_import_attribution->empty())) {
        error = "NAM import requires --nam-origin, --nam-license, and --nam-attribution";
        return false;
    }
    if (has_nam_provenance && !has_any_nam_import) {
        error = "--nam-origin, --nam-license, and --nam-attribution require a NAM import";
        return false;
    }
    if (has_any_nam_import) {
        options.nam_import_provenance = {
            *options.nam_import_origin,
            *options.nam_import_license,
            *options.nam_import_attribution};
    }
    const bool has_cabinet_ir_library =
        !options.cabinet_ir_user_library_path.empty() ||
        !options.cabinet_ir_factory_library_path.empty();
    const bool has_nam_library_command = options.list_nam_models ||
        options.list_nam_packs ||
        options.nam_import.has_value() ||
        has_nam_pack_import ||
        has_nam_metadata_edit ||
        has_any_nam_selection;
    const bool has_nam_library = !options.nam_user_library_path.empty();
    if (has_nam_library_command && !has_nam_library) {
        error = "NAM listing, import, metadata edit, or selection requires "
                "--nam-model-library-user";
        return false;
    }
    if ((options.list_nam_models || options.list_nam_packs) &&
        ((options.list_nam_models && options.list_nam_packs) ||
         preset_mode || options.nam_import || has_nam_pack_import ||
         has_any_nam_selection ||
         options.list_cabinet_irs || options.list_scenes || options.list_effects ||
         options.list_ports || options.effect_explicit || options.scene_explicit ||
         !options.save_as_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty())) {
        error = "NAM model/pack listing cannot be combined with preset, import, selection, or other listing options";
        return false;
    }
    if (has_nam_metadata_edit &&
        (preset_mode || options.effect_explicit || options.scene_explicit ||
         options.list_ports || options.list_midi_ports || options.list_effects ||
         options.list_scenes || options.list_cabinet_irs || options.manual_routing ||
         options.channels_explicit || !options.capture_ports.empty() ||
         !options.playback_ports.empty() || !options.midi_input_port.empty() ||
         !options.midi_binding_file_path.empty() ||
         !options.midi_preset_slot_paths.empty() ||
         options.initial_cabinet_ir_selection ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.cabinet_ir_recommendations_path.empty() ||
         !options.save_as_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.calibration_reference_level_set ||
         options.calibration_tone_explicit || options.calibration_source_explicit ||
         options.client_explicit || has_global_audio_cli_override)) {
        error = "--nam-edit-metadata is an offline library command and cannot "
                "be combined with playback, routing, calibration, or other "
                "listing options";
        return false;
    }
    if (has_any_nam_import &&
        (preset_mode || has_any_nam_selection ||
         options.list_cabinet_irs || options.list_scenes || options.list_effects ||
         options.list_ports || options.effect_explicit || options.scene_explicit ||
         !options.save_as_path.empty() ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty())) {
        error = "NAM import cannot be combined with preset, selection, or other listing options";
        return false;
    }
    if (options.initial_nam_selection && !preset_mode) {
        error = "--nam-select requires --preset";
        return false;
    }
    if (has_nam_pack_selection && !preset_mode) {
        error = "--nam-pack-assign requires --preset";
        return false;
    }
    if (has_mbc_profile_selection && !preset_mode) {
        error = "--mbc-profile requires --preset";
        return false;
    }
    if (has_parameter_edits && !preset_mode) {
        error = "--set-stage-parameter and --set-scene-parameter require --preset";
        return false;
    }
    if (has_cabinet_fir_edits && !preset_mode) {
        error = "--set-stage-cabinet-fir requires --preset";
        return false;
    }
    if (has_stage_removals && !preset_mode) {
        error = "--remove-stage requires --preset";
        return false;
    }
    if (has_stage_moves && !preset_mode) {
        error = "--move-stage requires --preset";
        return false;
    }
    if (has_stage_inserts && !preset_mode) {
        error = "--insert-stage requires --preset";
        return false;
    }
    if (has_scene_creations && !preset_mode) {
        error = "--create-scene requires --preset";
        return false;
    }
    if (options.initial_nam_selection &&
        (has_any_nam_import || options.list_nam_models ||
         options.list_nam_packs ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         options.list_scenes || options.list_effects || options.list_ports ||
         options.effect_explicit || options.scene_explicit ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.manual_routing || !options.capture_ports.empty() ||
         !options.playback_ports.empty())) {
        error = "--nam-select cannot be combined with playback, calibration, or listing options";
        return false;
    }
    if (has_nam_pack_selection &&
        (has_any_nam_import || options.list_nam_models || options.list_nam_packs ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         options.list_scenes || options.list_effects || options.list_ports ||
         options.effect_explicit || options.scene_explicit ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.manual_routing || !options.capture_ports.empty() ||
         !options.playback_ports.empty())) {
        error = "--nam-pack-assign cannot be combined with playback, calibration, or listing options";
        return false;
    }
    if (has_mbc_profile_selection &&
        (options.list_nam_models || options.list_nam_packs ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         options.list_scenes || options.list_effects || options.list_ports ||
         options.list_midi_ports || options.effect_explicit ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.manual_routing || !options.capture_ports.empty() ||
         !options.playback_ports.empty() || !options.midi_input_port.empty() ||
         !options.midi_binding_file_path.empty() ||
         !options.midi_preset_slot_paths.empty() ||
         !options.nam_user_library_path.empty() || !options.nam_pack_sources.empty() ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.cabinet_ir_recommendations_path.empty() ||
         options.channels_explicit || options.calibration_reference_level_set ||
         options.calibration_tone_explicit || options.calibration_source_explicit ||
         options.client_explicit || has_global_audio_cli_override)) {
        error = "--mbc-profile is an offline preset command and cannot be combined "
                "with playback, routing, calibration, or library options";
        return false;
    }
    if (has_offline_graph_edits &&
        (options.list_nam_models || options.list_nam_packs ||
         options.list_cabinet_irs || options.initial_cabinet_ir_selection ||
         options.list_scenes || options.list_effects || options.list_ports ||
         options.list_midi_ports || options.effect_explicit ||
         options.scene_explicit || !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty() ||
         options.manual_routing || !options.capture_ports.empty() ||
         !options.playback_ports.empty() || !options.midi_input_port.empty() ||
         !options.midi_binding_file_path.empty() ||
         !options.midi_preset_slot_paths.empty() ||
         !options.nam_user_library_path.empty() || !options.nam_pack_sources.empty() ||
         !options.cabinet_ir_user_library_path.empty() ||
         !options.cabinet_ir_factory_library_path.empty() ||
         !options.cabinet_ir_recommendations_path.empty() ||
         options.channels_explicit || options.calibration_reference_level_set ||
         options.calibration_tone_explicit || options.calibration_source_explicit ||
         options.client_explicit || has_global_audio_cli_override)) {
        error = "offline graph edits are preset commands and cannot be combined "
                "with playback, routing, calibration, or library options";
        return false;
    }
    if (options.initial_nam_selection && options.save_as_path.empty()) {
        error = "--nam-select requires an explicit --save-as destination";
        return false;
    }
    if (has_nam_pack_selection && options.save_as_path.empty()) {
        error = "--nam-pack-assign requires an explicit --save-as destination";
        return false;
    }
    if (has_mbc_profile_selection && options.save_as_path.empty()) {
        error = "--mbc-profile requires an explicit --save-as destination";
        return false;
    }
    if (has_parameter_edits && options.save_as_path.empty()) {
        error = "generic parameter edits require an explicit --save-as destination";
        return false;
    }
    if (has_cabinet_fir_edits && options.save_as_path.empty()) {
        error = "--set-stage-cabinet-fir requires an explicit --save-as destination";
        return false;
    }
    if (has_stage_removals && options.save_as_path.empty()) {
        error = "--remove-stage requires an explicit --save-as destination";
        return false;
    }
    if (has_stage_moves && options.save_as_path.empty()) {
        error = "--move-stage requires an explicit --save-as destination";
        return false;
    }
    if (has_stage_inserts && options.save_as_path.empty()) {
        error = "--insert-stage requires an explicit --save-as destination";
        return false;
    }
    if (has_scene_creations && options.save_as_path.empty()) {
        error = "--create-scene requires an explicit --save-as destination";
        return false;
    }
    if (!has_offline_preset_selection && !options.save_as_path.empty()) {
        error = "--save-as requires an offline NAM, MBC profile, graph, order, parameter, or cabinet FIR command";
        return false;
    }
    if ((options.list_cabinet_irs || options.initial_cabinet_ir_selection) &&
        !has_cabinet_ir_library) {
        error = "Cabinet IR listing or selection requires a configured library directory";
        return false;
    }
    if (options.list_cabinet_irs &&
        (preset_mode || options.initial_cabinet_ir_selection ||
         options.list_scenes || options.list_effects || options.list_ports ||
         options.effect_explicit || options.scene_explicit ||
         !options.input_calibration_profile_path.empty() ||
         !options.calibration_reference_recording_path.empty())) {
        error = "--list-cabinet-irs cannot be combined with preset, effect, scene, port, or calibration options";
        return false;
    }
    if (options.initial_cabinet_ir_selection && !preset_mode) {
        error = "--cabinet-ir-select requires --preset";
        return false;
    }
    if (options.initial_cabinet_ir_selection &&
        ((options.initial_cabinet_ir_selection->first ==
              tabletfx::audio::CabinetIrLibraryCollection::user &&
          options.cabinet_ir_user_library_path.empty()) ||
         (options.initial_cabinet_ir_selection->first ==
              tabletfx::audio::CabinetIrLibraryCollection::factory &&
          options.cabinet_ir_factory_library_path.empty()))) {
        error = "the selected Cabinet IR collection has no configured directory";
        return false;
    }
    if (options.effect_explicit && preset_mode) {
        error = "--effect and --preset cannot be combined";
        return false;
    }
    if (options.scene_explicit && !preset_mode) {
        error = "--scene requires --preset";
        return false;
    }
    if (options.list_scenes && !preset_mode) {
        error = "--list-scenes requires --preset";
        return false;
    }
    if (options.list_scenes && options.list_effects) {
        error = "--list-scenes and --list-effects cannot be combined";
        return false;
    }
    if (!options.input_calibration_profile_path.empty()) {
        if (!preset_mode) {
            error = "--input-calibration-profile requires --preset";
            return false;
        }
        if (options.capture_ports.empty()) {
            error = "--input-calibration-profile requires explicit --capture-port entries";
            return false;
        }
    }
    const bool has_reference_recording =
        !options.calibration_reference_recording_path.empty();
    if (has_reference_recording != options.calibration_reference_level_set) {
        error = "calibration reference recording and --calibration-reference-dbu must be supplied together";
        return false;
    }
    return true;
}

bool load_midi_bindings(Options& options, std::string& error) {
    if (options.midi_input_port.empty()) return true;
    if (options.midi_binding_file_path.empty()) {
        const auto default_path = default_midi_binding_file_path();
        if (!default_path) {
            error = "no XDG_CONFIG_HOME or HOME path is available; pass --midi-binding-file FILE";
            return false;
        }
        options.midi_binding_file_path = *default_path;
    }

    tabletfx::audio::midi::BindingSet bindings;
    const auto status = tabletfx::audio::midi::load_midi_binding_document_file(
        options.midi_binding_file_path, bindings);
    if (status == tabletfx::audio::midi::BindingDocumentStatus::file_not_found) {
        options.midi_bindings = {};
        return true;
    }
    if (status != tabletfx::audio::midi::BindingDocumentStatus::ok) {
        error = "could not load MIDI bindings (document status " +
                std::to_string(static_cast<unsigned>(status)) +
                "); use --midi-binding-file FILE to select another document";
        return false;
    }
    options.midi_bindings = bindings;
    error.clear();
    return true;
}

bool load_midi_preset_slots(Options& options, std::string& error) {
    options.midi_preset_slots.clear();
    options.midi_preset_slots.reserve(options.midi_preset_slot_paths.size());
    for (const auto& [slot, path] : options.midi_preset_slot_paths) {
        PresetDocument document;
        if (!tabletfx::audio::preset::load_file(path, document, error)) {
            error = "could not load MIDI preset slot " + std::to_string(slot) +
                    " from '" + path.string() + "': " + error;
            return false;
        }
        if (document.routing.input_layout != document.routing.output_layout) {
            error = "MIDI preset slot " + std::to_string(slot) +
                    " requires different input and output layouts";
            return false;
        }
        const unsigned slot_channels =
            document.routing.input_layout ==
                    tabletfx::audio::preset::ChannelLayout::stereo
                ? 2U : 1U;
        if (slot_channels != options.channels) {
            error = "MIDI preset slot " + std::to_string(slot) +
                    " has a channel layout that differs from the active JACK session";
            return false;
        }
        std::error_code path_error;
        const auto absolute_path = std::filesystem::canonical(path, path_error);
        if (path_error || absolute_path.parent_path().empty()) {
            error = "could not canonicalize the asset root for MIDI preset slot " +
                    std::to_string(slot) + ": " +
                    (path_error ? path_error.message() : "missing parent directory");
            return false;
        }
        Options::MidiPresetSlot entry;
        entry.slot = slot;
        entry.path = absolute_path;
        entry.asset_root = absolute_path.parent_path();
        entry.document = std::move(document);
        options.midi_preset_slots.push_back(std::move(entry));
    }
    error.clear();
    return true;
}

void print_scenes(const PresetDocument& document) {
    std::cout << "Preset: " << document.name << " (" << document.id << ")\n"
              << "base\tBase preset\n";
    for (const auto& scene : document.scenes) {
        std::cout << scene.id << '\t' << scene.name << '\n';
    }
    if (document.scenes.empty()) std::cout << "(no saved scenes)\n";
}

void print_cabinet_irs(const tabletfx::audio::CabinetIrLibraryScan& scan) {
    std::cout << "Collection\tRelative path\tRate\tChannels\tFrames\n";
    for (const auto& entry : scan.entries) {
        std::cout << (entry.collection ==
                              tabletfx::audio::CabinetIrLibraryCollection::user
                          ? "user" : "factory")
                  << '\t' << entry.relative_path.generic_string()
                  << '\t' << entry.sample_rate << '\t' << entry.channels
                  << '\t' << entry.frames << '\n';
    }
    if (scan.entries.empty()) std::cout << "(no valid WAV files found)\n";
    for (const auto& issue : scan.issues) {
        std::cerr << "Cabinet IR skipped " << issue.path << ": "
                  << issue.message << '\n';
    }
}

const char* nam_calibration_status_name(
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

void print_nam_model_entry(const tabletfx::nam::UserNamModelLibraryEntry& entry) {
    const auto& metadata = entry.inspection.metadata;
    std::cout << "slot=" << (entry.slot_index + 1U)
              << " path=" << entry.relative_path.generic_string()
              << " sha256=" << entry.sha256
              << " bytes=" << entry.byte_length
              << " label=" << entry.label
              << " calibration="
              << nam_calibration_status_name(
                     tabletfx::nam::calibration_metadata_status(metadata))
              << " input_dbu=";
    if (metadata.input_level_dbu) std::cout << *metadata.input_level_dbu;
    else std::cout << "missing";
    std::cout << " output_dbu=";
    if (metadata.output_level_dbu) std::cout << *metadata.output_level_dbu;
    else std::cout << "missing";
    print_nam_provenance_field("origin", entry.provenance.origin);
    print_nam_provenance_field("license", entry.provenance.license);
    print_nam_provenance_field("attribution", entry.provenance.attribution);
    std::cout << '\n';
}

void print_nam_models(const tabletfx::nam::UserNamModelLibraryScan& scan) {
    if (scan.entries.empty()) std::cout << "(no valid NAM models found)\n";
    for (const auto& entry : scan.entries) print_nam_model_entry(entry);
    for (const auto& issue : scan.issues) {
        std::cerr << "NAM model skipped " << issue.path << ": "
                  << issue.message << '\n';
    }
}

void print_nam_pack_entry(const tabletfx::nam::UserNamModelPackEntry& entry) {
    std::cout << "  model path=" << entry.relative_path.generic_string()
              << " sha256=" << entry.sha256
              << " bytes=" << entry.byte_length
              << " label=" << entry.label;
    print_nam_provenance_field("origin", entry.provenance.origin);
    print_nam_provenance_field("license", entry.provenance.license);
    print_nam_provenance_field("attribution", entry.provenance.attribution);
    std::cout << '\n';
}

void print_nam_packs(const tabletfx::nam::UserNamModelPackScan& scan) {
    if (scan.packs.empty()) std::cout << "(no valid NAM packs found)\n";
    for (const auto& pack : scan.packs) {
        std::cout << "pack id=" << pack.id << " models=" << pack.entries.size()
                  << '\n';
        for (const auto& entry : pack.entries) print_nam_pack_entry(entry);
    }
    for (const auto& issue : scan.issues) {
        std::cerr << "NAM pack skipped " << issue.path << ": "
                  << issue.message << '\n';
    }
}

bool refresh_nam_library(Options& options, std::string& error) {
    auto refresh = tabletfx::nam::scan_user_nam_model_library(
        options.nam_user_library_path, options.nam_library);
    if (!refresh.committed || !refresh.snapshot.complete) {
        error = refresh.error.empty()
            ? "NAM model library scan did not produce a complete snapshot"
            : std::move(refresh.error);
        return false;
    }
    options.nam_library = std::move(refresh.snapshot);
    return true;
}

bool refresh_nam_pack_library(Options& options, std::string& error) {
    auto refresh = tabletfx::nam::scan_user_nam_model_packs(
        options.nam_user_library_path, options.nam_pack_library);
    if (!refresh.committed || !refresh.snapshot.complete) {
        error = refresh.error.empty()
            ? "NAM pack scan did not produce a complete snapshot"
            : std::move(refresh.error);
        return false;
    }
    options.nam_pack_library = std::move(refresh.snapshot);
    return true;
}

bool resolve_offline_save_as_destination(
    const Options& options, const std::filesystem::path& absolute_input_path,
    std::filesystem::path& absolute_destination, std::string& error) {
    std::error_code filesystem_error;
    absolute_destination = std::filesystem::absolute(
        options.save_as_path, filesystem_error).lexically_normal();
    if (filesystem_error || absolute_destination.filename().empty()) {
        error = "Save As destination could not be resolved to a file";
        return false;
    }
    const auto input_parent = std::filesystem::weakly_canonical(
        absolute_input_path.parent_path(), filesystem_error);
    if (filesystem_error) {
        error = "could not resolve the input preset directory: " +
                filesystem_error.message();
        return false;
    }
    filesystem_error.clear();
    const auto output_parent = std::filesystem::weakly_canonical(
        absolute_destination.parent_path(), filesystem_error);
    if (filesystem_error || input_parent != output_parent) {
        error = filesystem_error
            ? "could not resolve the Save As directory: " +
                  filesystem_error.message()
            : "Save As must write beside the input preset so existing relative assets still resolve";
        return false;
    }

    filesystem_error.clear();
    const auto destination_status = std::filesystem::symlink_status(
        absolute_destination, filesystem_error);
    if (filesystem_error == std::errc::no_such_file_or_directory) {
        filesystem_error.clear();
    } else if (filesystem_error) {
        error = "could not inspect the Save As destination: " +
                filesystem_error.message();
        return false;
    } else if (std::filesystem::exists(destination_status)) {
        error = "Save As destination already exists; choose a new preset filename";
        return false;
    }
    return tabletfx::audio::preset::validate_save_as_destination(
        absolute_destination, {absolute_input_path}, error);
}

bool save_nam_selection_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    const auto& selection = *options.initial_nam_selection;
    const auto selected = std::find_if(
        options.nam_library.entries.begin(), options.nam_library.entries.end(),
        [&selection](const tabletfx::nam::UserNamModelLibraryEntry& entry) {
            return entry.slot_index == selection.slot_index &&
                   entry.sha256 == selection.sha256;
        });
    if (selected == options.nam_library.entries.end()) {
        error = "selected NAM slot and exact SHA-256 are absent from the fresh library scan";
        return false;
    }

    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }
    auto candidate = options.preset_document;
    const auto attached = tabletfx::nam::attach_user_nam_model_library_entry(
        options.nam_library, *selected, selection.stage_id, candidate,
        options.preset_asset_root);
    if (!attached.committed) {
        error = "could not attach the exact-hash NAM model: " + attached.error;
        return false;
    }
    PresetDocument recommended_candidate;
    std::string recommended_scene;
    std::optional<std::size_t> recommended_ir_index;
    bool recommendation_applied = false;
    if (!apply_automatic_cabinet_ir_recommendation(
            options, candidate, {}, options.preset_asset_root,
            selection.stage_id, recommended_candidate, recommended_scene,
            recommended_ir_index, recommendation_applied, error)) {
        error = "NAM assignment was not saved because its Cabinet IR recommendation failed: " +
                error;
        return false;
    }
    if (recommendation_applied) candidate = std::move(recommended_candidate);
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved NAM assignment: stage=" << selection.stage_id
              << " slot=" << (selection.slot_index + 1U)
              << " sha256=" << attached.asset.sha256
              << " preset=" << absolute_destination << '\n';
    return true;
}

bool save_nam_pack_selection_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    const auto& selection = *options.initial_nam_pack_selection;
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    const auto attached = tabletfx::nam::attach_user_nam_model_pack_entry(
        options.nam_pack_library, selection.pack_id, selection.sha256,
        selection.stage_id, candidate, options.preset_asset_root);
    if (!attached.committed) {
        error = "could not attach the exact NAM pack member: " + attached.error;
        return false;
    }
    PresetDocument recommended_candidate;
    std::string recommended_scene;
    std::optional<std::size_t> recommended_ir_index;
    bool recommendation_applied = false;
    if (!apply_automatic_cabinet_ir_recommendation(
            options, candidate, {}, options.preset_asset_root,
            selection.stage_id, recommended_candidate, recommended_scene,
            recommended_ir_index, recommendation_applied, error)) {
        error = "NAM pack assignment was not saved because its Cabinet IR recommendation failed: " +
                error;
        return false;
    }
    if (recommendation_applied) candidate = std::move(recommended_candidate);
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved NAM pack assignment: pack_id=" << selection.pack_id
              << " stage=" << selection.stage_id
              << " sha256=" << attached.asset.sha256
              << " preset=" << absolute_destination << '\n';
    return true;
}

bool save_mbc_profile_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    const auto& selection = *options.initial_mbc_profile_selection;
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    if (!tabletfx::audio::linux_jack::apply_multiband_compressor_profile(
            candidate, options.initial_scene, selection.stage_id,
            selection.profile_id, error)) {
        return false;
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved MBC profile: stage=" << selection.stage_id
              << " profile=" << selection.profile_id
              << " preset=" << absolute_destination << '\n';
    return true;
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
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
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
        if (!tabletfx::audio::preset::set_stage_parameter(
                candidate, edit.scene_id, edit.stage_id, replacement, error)) {
            return false;
        }
        if (std::find(affected_scenes.begin(), affected_scenes.end(),
                      edit.scene_id) == affected_scenes.end()) {
            affected_scenes.push_back(edit.scene_id);
        }
    }

    const auto channels = static_cast<std::uint16_t>(
        candidate.routing.input_layout ==
                tabletfx::audio::preset::ChannelLayout::stereo
            ? 2U : 1U);
    for (const auto& scene_id : affected_scenes) {
        tabletfx::audio::PresetGraphRuntime validator;
        if (!validator.configure(48000.0F, channels, 512U, error) ||
            !validator.load_initial(candidate, scene_id,
                                    options.preset_asset_root, error)) {
            error = "parameter edit would make the " +
                    (scene_id.empty() ? std::string("base preset graph")
                                      : "scene '" + scene_id + "'") +
                    " invalid: " + error;
            return false;
        }
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.parameter_edits.size()
              << " typed preset parameter edit(s) to "
              << absolute_destination << '\n';
    return true;
}

bool save_cabinet_fir_edits_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    if (!tabletfx::audio::preset_host::apply_three_band_drive_cabinet_fir_edits(
            candidate, options.cabinet_fir_edits,
            options.preset_asset_root, error)) {
        return false;
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.cabinet_fir_edits.size()
              << " ThreeBandDrive cabinet FIR edit(s) to "
              << absolute_destination << '\n';
    return true;
}

bool save_scene_creations_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    for (const auto& creation : options.scene_creations) {
        if (!tabletfx::audio::preset::create_scene(
                candidate, creation.scene_id, creation.name, error)) {
            error = "could not create scene '" + creation.scene_id + "': " + error;
            return false;
        }
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.scene_creations.size()
              << " scene creation(s) to " << absolute_destination << '\n';
    return true;
}

bool save_stage_removals_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    for (const auto& stage_id : options.stage_removals) {
        if (!tabletfx::audio::preset::remove_stage(
                candidate, stage_id, error)) {
            error = "could not remove stage '" + stage_id + "': " + error;
            return false;
        }
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.stage_removals.size()
              << " stage removal(s) to " << absolute_destination << '\n';
    return true;
}

bool save_stage_insertions_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    for (const auto& insertion : options.stage_inserts) {
        PresetDocument source_document;
        if (!tabletfx::audio::preset::load_file(
                insertion.source_path, source_document, error)) {
            error = "could not load stage source preset '" +
                    insertion.source_path.string() + "': " + error;
            return false;
        }
        const auto source_stage = std::find_if(
            source_document.stages.begin(), source_document.stages.end(),
            [&insertion](const Stage& stage) {
                return stage.id == insertion.source_stage_id;
            });
        if (source_stage == source_document.stages.end()) {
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
                std::any_of(source_document.assets.begin(),
                            source_document.assets.end(),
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
    }

    const auto channels = static_cast<std::uint16_t>(
        candidate.routing.input_layout ==
                tabletfx::audio::preset::ChannelLayout::stereo
            ? 2U : 1U);
    auto runtime_candidate = candidate;
    // The live JACK session routes expression values to graph assignments.
    // The temporary validator checks audio setup separately from live MIDI
    // dispatch; it uses a controller-free copy and preserves the saved document.
    runtime_candidate.controllers.clear();
    const auto validate_scene = [&](const std::string_view scene_id) {
        tabletfx::audio::PresetGraphRuntime validator;
        if (!validator.configure(48000.0F, channels, 512U, error) ||
            !validator.load_initial(runtime_candidate, scene_id,
                                    options.preset_asset_root, error)) {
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

    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.stage_inserts.size()
              << " configured stage insertion(s) to " << absolute_destination
              << '\n';
    return true;
}

bool save_stage_moves_as_new_preset(
    Options& options, const std::filesystem::path& absolute_input_path,
    std::string& error) {
    std::filesystem::path absolute_destination;
    if (!resolve_offline_save_as_destination(
            options, absolute_input_path, absolute_destination, error)) {
        return false;
    }

    auto candidate = options.preset_document;
    for (const auto& move : options.stage_moves) {
        if (!tabletfx::audio::preset::move_stage(
                candidate, move.stage_id, move.target_position, error)) {
            error = "could not move stage '" + move.stage_id + "': " + error;
            return false;
        }
    }
    if (!tabletfx::audio::preset::save_as_file(
            absolute_destination, candidate, {absolute_input_path}, error)) {
        return false;
    }

    options.preset_document = std::move(candidate);
    options.preset_path = absolute_destination.string();
    std::cout << "Saved " << options.stage_moves.size()
              << " stage reorder(s) to " << absolute_destination << '\n';
    return true;
}

void print_effects() {
    for (unsigned raw = 0U;
         raw <= static_cast<unsigned>(WasapiLiveEffectId::nam_amp); ++raw) {
        const auto effect = static_cast<WasapiLiveEffectId>(raw);
        const auto id = wasapi_live_effect_id(effect);
        if (!id.empty()) std::cout << id << '\n';
    }
}

void print_server_ports(jack_client_t* client) {
    const char** ports = jack_get_ports(client, nullptr,
                                        JACK_DEFAULT_AUDIO_TYPE, 0UL);
    if (ports == nullptr) {
        std::cout << "No JACK audio ports are currently registered.\n";
        return;
    }
    for (std::size_t index = 0U; ports[index] != nullptr; ++index) {
        const auto* port = jack_port_by_name(client, ports[index]);
        if (port == nullptr) continue;
        const auto flags = jack_port_flags(port);
        const bool input = (flags & JackPortIsInput) != 0U;
        const bool output = (flags & JackPortIsOutput) != 0U;
        const bool physical = (flags & JackPortIsPhysical) != 0U;
        std::cout << ports[index] << "  direction="
                  << (input ? "input" : output ? "output" : "unknown")
                  << "  physical=" << (physical ? "yes" : "no")
                  << "  connected=" << jack_port_connected(port) << '\n';
    }
    jack_free(ports);
}

void print_server_midi_ports(jack_client_t* client) {
    const char** ports = jack_get_ports(client, nullptr,
                                        JACK_DEFAULT_MIDI_TYPE, 0UL);
    if (ports == nullptr) {
        std::cout << "No JACK MIDI ports are currently registered.\n";
        return;
    }
    for (std::size_t index = 0U; ports[index] != nullptr; ++index) {
        const auto* port = jack_port_by_name(client, ports[index]);
        if (port == nullptr) continue;
        const auto flags = jack_port_flags(port);
        const bool input = (flags & JackPortIsInput) != 0U;
        const bool output = (flags & JackPortIsOutput) != 0U;
        const bool physical = (flags & JackPortIsPhysical) != 0U;
        std::cout << ports[index] << "  direction="
                  << (input ? "input" : output ? "output" : "unknown")
                  << "  physical=" << (physical ? "yes" : "no")
                  << "  connected=" << jack_port_connected(port) << '\n';
    }
    jack_free(ports);
}

std::vector<std::string> collect_physical_ports(jack_client_t* client,
                                                const unsigned long flags,
                                                const unsigned channels) {
    std::vector<std::string> selected;
    const char** ports = jack_get_ports(client, nullptr,
                                        JACK_DEFAULT_AUDIO_TYPE, flags);
    if (ports == nullptr) return selected;
    for (std::size_t index = 0U;
         ports[index] != nullptr && selected.size() < channels; ++index) {
        selected.emplace_back(ports[index]);
    }
    jack_free(ports);
    return selected;
}

struct Session {
    jack_client_t* client = nullptr;
    std::array<jack_port_t*, 2U> input_ports{};
    std::array<jack_port_t*, 2U> output_ports{};
    jack_port_t* midi_input_port = nullptr;
    std::string midi_input_target;
    std::string last_midi_wait;
    std::array<std::string, 2U> capture_targets{};
    std::array<std::string, 2U> playback_targets{};
    std::array<std::string, 2U> last_capture_wait{};
    std::array<std::string, 2U> last_playback_wait{};
    std::unique_ptr<LinuxJackAudioBridge> bridge;
    std::unique_ptr<LinuxJackPresetGraphBridge> preset_bridge;
    tabletfx::audio::midi::MidiControllerCore midi_controller;
    std::array<bool, tabletfx::audio::midi::kMaximumControllerSources>
        missing_expression_reported{};
    std::chrono::steady_clock::time_point last_auto_route_scan{};
    unsigned channels = 1U;
    bool auto_capture = false;
    bool auto_playback = false;
    std::atomic<bool> server_shutdown{false};
    std::atomic<bool> reconfigure{false};
    std::atomic<bool> route_changed{false};
    std::atomic<bool> all_routes_connected{false};
    std::atomic<bool> midi_callback_truncated{false};
    bool route_status_initialized = false;
    bool session_recording_start_attempted = false;
    bool session_recording_completion_reported = false;
    std::unique_ptr<tabletfx::audio::PairedSessionRecorder> recorder;
    bool midi_pedals_disabled_after_callback_overrun = false;
    std::atomic<unsigned> xruns{0U};
    std::atomic<jack_nframes_t> changed_buffer_size{0U};
    std::atomic<jack_nframes_t> changed_sample_rate{0U};
};

void report_session_recording(Session& session) {
    if (session.recorder == nullptr ||
        session.session_recording_completion_reported) {
        return;
    }
    const auto state = session.recorder->state();
    if (state == tabletfx::audio::WasapiSessionRecorderState::complete) {
        const auto stats = session.recorder->stats();
        const auto paths = session.recorder->output_paths();
        std::cout << "Paired JACK recording complete: frames=" << stats.frames
                  << " dropped=" << stats.dropped_frames
                  << "\n  dry: " << paths[0].string()
                  << "\n  processed: " << paths[1].string()
                  << "\n  manifest: " << session.recorder->manifest_path().string()
                  << "\n  project: " << session.recorder->project_path().string()
                  << '\n';
        session.session_recording_completion_reported = true;
    } else if (state == tabletfx::audio::WasapiSessionRecorderState::failed) {
        std::cerr << "Paired JACK recording failed: "
                  << session.recorder->error_message() << '\n';
        session.session_recording_completion_reported = true;
    }
}

void enqueue_midi_events(Session& session,
                         const jack_nframes_t frames) noexcept {
    if (session.midi_input_port == nullptr) return;
    void* const buffer = jack_port_get_buffer(session.midi_input_port, frames);
    if (buffer == nullptr) return;
    const auto event_count = jack_midi_get_event_count(buffer);
    const auto bounded_event_count =
        tabletfx::audio::linux_jack_host::bounded_midi_event_count(event_count);
    if (tabletfx::audio::linux_jack_host::midi_event_count_truncated(
            event_count)) {
        session.midi_callback_truncated.store(true, std::memory_order_release);
    }
    for (std::uint32_t index = 0U; index < bounded_event_count; ++index) {
        jack_midi_event_t event{};
        if (jack_midi_event_get(&event, buffer, index) != 0 || event.size > 3U) {
            continue;
        }
        const auto* const bytes =
            reinterpret_cast<const std::uint8_t*>(event.buffer);
        const std::span<const std::uint8_t> message(bytes, event.size);
        (void)tabletfx::audio::linux_jack_host::enqueue_short_midi_message(
            message, session.midi_controller);
    }
}

int process_callback(const jack_nframes_t frames, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    enqueue_midi_events(session, frames);
    std::array<const float*, 2U> input_planes{};
    std::array<float*, 2U> output_planes{};
    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        input_planes[channel] = static_cast<const float*>(
            jack_port_get_buffer(session.input_ports[channel], frames));
        output_planes[channel] = static_cast<float*>(
            jack_port_get_buffer(session.output_ports[channel], frames));
    }

    const auto record_pair = [&session, &input_planes, &output_planes,
                              frames]() noexcept {
        if (session.recorder == nullptr) return;
        std::array<const float*, 2U> processed_planes{};
        for (unsigned channel = 0U; channel < session.channels; ++channel) {
            if (input_planes[channel] == nullptr ||
                output_planes[channel] == nullptr) {
                return;
            }
            processed_planes[channel] = output_planes[channel];
        }
        session.recorder->append_planar_block(
            input_planes.data(), static_cast<std::uint16_t>(session.channels),
            processed_planes.data(), static_cast<std::uint16_t>(session.channels),
            static_cast<std::uint32_t>(frames));
    };

    if (session.reconfigure.load(std::memory_order_acquire) ||
        session.route_changed.load(std::memory_order_relaxed) ||
        !session.all_routes_connected.load(std::memory_order_relaxed) ||
        (session.bridge == nullptr && session.preset_bridge == nullptr)) {
        for (unsigned channel = 0U; channel < session.channels; ++channel) {
            if (output_planes[channel] != nullptr) {
                std::fill_n(output_planes[channel], frames, 0.0F);
            }
        }
        record_pair();
        return 0;
    }

    if (session.preset_bridge != nullptr) {
        session.preset_bridge->process(input_planes, output_planes,
                                       static_cast<std::uint32_t>(frames));
    } else {
        session.bridge->process(input_planes, output_planes,
                                static_cast<std::uint32_t>(frames));
    }
    const bool callback_failed = session.preset_bridge != nullptr
        ? session.preset_bridge->callback_failed()
        : session.bridge->callback_failed();
    if (callback_failed) {
        session.reconfigure.store(true, std::memory_order_release);
    } else {
        record_pair();
    }
    return 0;
}

int buffer_size_callback(const jack_nframes_t frames, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.changed_buffer_size.store(frames, std::memory_order_relaxed);
    session.reconfigure.store(true, std::memory_order_release);
    return 0;
}

int sample_rate_callback(const jack_nframes_t rate, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.changed_sample_rate.store(rate, std::memory_order_relaxed);
    session.reconfigure.store(true, std::memory_order_release);
    return 0;
}

int xrun_callback(void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.xruns.fetch_add(1U, std::memory_order_relaxed);
    return 0;
}

void port_connect_callback(jack_port_id_t, jack_port_id_t, int,
                           void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.route_changed.store(true, std::memory_order_relaxed);
}

void shutdown_callback(void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.server_shutdown.store(true, std::memory_order_release);
    session.reconfigure.store(true, std::memory_order_release);
}

bool external_port_valid(jack_client_t* client, const std::string& name,
                         const bool expected_output, std::string& reason) {
    if (name.empty()) return false;
    auto* port = jack_port_by_name(client, name.c_str());
    if (port == nullptr) {
        reason = "port not present: " + name;
        return false;
    }
    const auto flags = jack_port_flags(port);
    const auto* type = jack_port_type(port);
    if (type == nullptr || std::string_view(type) != JACK_DEFAULT_AUDIO_TYPE) {
        reason = "port is not JACK float audio: " + name;
        return false;
    }
    const bool has_expected_direction = expected_output
        ? (flags & JackPortIsOutput) != 0U
        : (flags & JackPortIsInput) != 0U;
    if (!has_expected_direction) {
        reason = "port has the wrong direction: " + name;
        return false;
    }
    return true;
}

bool external_midi_source_valid(jack_client_t* client, const std::string& name,
                                std::string& reason) {
    if (name.empty()) return false;
    auto* port = jack_port_by_name(client, name.c_str());
    if (port == nullptr) {
        reason = "MIDI source not present: " + name;
        return false;
    }
    const auto flags = jack_port_flags(port);
    const auto* type = jack_port_type(port);
    if (type == nullptr || std::string_view(type) != JACK_DEFAULT_MIDI_TYPE) {
        reason = "selected port is not JACK MIDI: " + name;
        return false;
    }
    if ((flags & JackPortIsOutput) == 0U) {
        reason = "selected JACK MIDI port is not an output source: " + name;
        return false;
    }
    return true;
}

void try_connect_targets(Session& session) {
    const auto now = std::chrono::steady_clock::now();
    if ((session.auto_capture || session.auto_playback) &&
        now - session.last_auto_route_scan >= std::chrono::seconds(1)) {
        if (session.auto_capture) {
            const auto discovered = collect_physical_ports(
                session.client, JackPortIsOutput | JackPortIsPhysical,
                session.channels);
            for (unsigned channel = 0U; channel < session.channels; ++channel) {
                const bool current_missing =
                    session.capture_targets[channel].empty() ||
                    jack_port_by_name(session.client,
                                      session.capture_targets[channel].c_str()) == nullptr;
                if (current_missing) {
                    session.capture_targets[channel] = channel < discovered.size()
                        ? discovered[channel] : std::string{};
                }
            }
        }
        if (session.auto_playback) {
            const auto discovered = collect_physical_ports(
                session.client, JackPortIsInput | JackPortIsPhysical,
                session.channels);
            for (unsigned channel = 0U; channel < session.channels; ++channel) {
                const bool current_missing =
                    session.playback_targets[channel].empty() ||
                    jack_port_by_name(session.client,
                                      session.playback_targets[channel].c_str()) == nullptr;
                if (current_missing) {
                    session.playback_targets[channel] = channel < discovered.size()
                        ? discovered[channel] : std::string{};
                }
            }
        }
        session.last_auto_route_scan = now;
    }

    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        const auto connect_one = [&](const std::string& target,
                                     jack_port_t* own_port,
                                     const bool expected_output,
                                     std::string& last_wait) {
            if (target.empty() || own_port == nullptr ||
                jack_port_connected(own_port) > 0) {
                last_wait.clear();
                return;
            }
            std::string reason;
            if (!external_port_valid(session.client, target, expected_output,
                                     reason)) {
                if (reason != last_wait) {
                    std::cerr << "JACK route waiting: " << reason << '\n';
                    last_wait = std::move(reason);
                }
                return;
            }
            const auto* own_name = jack_port_name(own_port);
            const int result = expected_output
                ? jack_connect(session.client, target.c_str(), own_name)
                : jack_connect(session.client, own_name, target.c_str());
            if (result == 0) {
                std::cout << "Connected " << (expected_output ? "capture " : "playback ")
                          << target << " to " << own_name << '\n';
                last_wait.clear();
            } else {
                const auto reason_text = "connection rejected: " + target;
                if (reason_text != last_wait) {
                    std::cerr << "JACK route waiting: " << reason_text << '\n';
                    last_wait = reason_text;
                }
            }
        };
        connect_one(session.capture_targets[channel],
                    session.input_ports[channel], true,
                    session.last_capture_wait[channel]);
        connect_one(session.playback_targets[channel],
                    session.output_ports[channel], false,
                    session.last_playback_wait[channel]);
    }

    if (session.midi_input_port != nullptr &&
        !session.midi_input_target.empty()) {
        if (jack_port_connected_to(session.midi_input_port,
                                   session.midi_input_target.c_str()) > 0) {
            session.last_midi_wait.clear();
        } else {
            std::string reason;
            if (!external_midi_source_valid(session.client,
                                            session.midi_input_target,
                                            reason)) {
                if (reason != session.last_midi_wait) {
                    std::cerr << "JACK MIDI route waiting: " << reason << '\n';
                    session.last_midi_wait = std::move(reason);
                }
            } else {
                const auto* const own_name =
                    jack_port_name(session.midi_input_port);
                const int result = jack_connect(
                    session.client, session.midi_input_target.c_str(), own_name);
                if (result == 0 ||
                    jack_port_connected_to(session.midi_input_port,
                                           session.midi_input_target.c_str()) > 0) {
                    std::cout << "Connected MIDI input "
                              << session.midi_input_target << " to "
                              << own_name << '\n';
                    session.last_midi_wait.clear();
                } else {
                    const auto wait = "connection rejected: " +
                                      session.midi_input_target;
                    if (wait != session.last_midi_wait) {
                        std::cerr << "JACK MIDI route waiting: " << wait << '\n';
                        session.last_midi_wait = wait;
                    }
                }
            }
        }
    }

    bool connected = true;
    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        connected = connected && session.input_ports[channel] != nullptr &&
                    session.output_ports[channel] != nullptr &&
                    jack_port_connected(session.input_ports[channel]) > 0 &&
                    jack_port_connected(session.output_ports[channel]) > 0;
    }
    const bool was_connected = session.all_routes_connected.exchange(
        connected, std::memory_order_relaxed);
    if (!session.route_status_initialized || connected != was_connected) {
        if (connected) {
            std::cout << "JACK routes connected; processing enabled.\n";
        } else if (session.route_status_initialized) {
            std::cout << "JACK route lost; output muted until routes recover.\n";
        } else {
            std::cout << "JACK routing pending; connect each Multifx input and output port.\n";
        }
        session.route_status_initialized = true;
    }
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

bool stage_number(const Stage& stage, std::string_view parameter_id,
                  double default_value, double minimum, double maximum,
                  double& result, std::string& error) {
    result = tabletfx::audio::preset::canonical_runtime_number(default_value);
    const auto parameter = std::find_if(
        stage.parameters.begin(), stage.parameters.end(),
        [parameter_id](const Parameter& item) {
            return item.id == parameter_id;
        });
    if (parameter == stage.parameters.end()) return true;
    const auto* value = parameter->type == ParameterType::number
        ? std::get_if<double>(&parameter->value) : nullptr;
    if (value == nullptr || !std::isfinite(*value) || *value < minimum ||
        *value > maximum) {
        error = "preset stage has an unsupported '" +
                std::string(parameter_id) + "' value";
        return false;
    }
    result = tabletfx::audio::preset::canonical_runtime_number(*value);
    return true;
}

bool add_tail_frames(const double frames, std::size_t& total,
                     std::string_view label, std::string& error) {
    const auto maximum = std::numeric_limits<std::size_t>::max();
    if (!std::isfinite(frames) || frames < 0.0 ||
        frames > static_cast<double>(maximum - total)) {
        error = std::string(label) + " exceeds the supported host tail bound";
        return false;
    }
    total += static_cast<std::size_t>(frames);
    return true;
}

bool preset_switch_tail_policy(
    const PresetDocument& document, std::string_view scene_id,
    const std::uint32_t sample_rate_hz, GraphTailPolicy& result,
    std::string& error) {
    std::vector<Stage> stages;
    if (!scene_stages(document, scene_id, stages, error)) return false;
    std::size_t delay_lead_frames = 0U;
    std::size_t reverb_tail_frames = 0U;
    for (const auto& stage : stages) {
        if (!stage.enabled) continue;
        if (stage.effect_id == "delay") {
            double delay_ms = 350.0;
            if (!stage_number(stage, "time_ms", 350.0, 1.0, 2000.0,
                              delay_ms, error)) {
                return false;
            }
            const double frames = std::ceil(
                static_cast<double>(sample_rate_hz) * delay_ms / 1000.0);
            if (!add_tail_frames(frames, delay_lead_frames,
                                 "outgoing Delay repeat window", error)) {
                return false;
            }
        } else if (stage.effect_id == "dattorro-reverb") {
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
                [](const Parameter& parameter) {
                    return parameter.id == "mode";
                });
            if (mode_parameter != stage.parameters.end()) {
                const auto* value = mode_parameter->type == ParameterType::choice
                    ? std::get_if<std::string>(&mode_parameter->value) : nullptr;
                if (value == nullptr || (*value != "room" &&
                                         *value != "plate" &&
                                         *value != "large")) {
                    error = "enabled Dattorro reverb has an unsupported mode choice";
                    return false;
                }
                mode = *value;
            }
            const double mode_scale = mode == "large" ? 1.2 : 1.0;
            const double frames = std::ceil(
                static_cast<double>(sample_rate_hz) *
                (time_seconds * mode_scale + predelay_ms / 1000.0));
            if (!add_tail_frames(frames, reverb_tail_frames,
                                 "outgoing Dattorro decay window", error)) {
                return false;
            }
        }
    }

    const std::size_t quiet_frames =
        static_cast<std::size_t>(sample_rate_hz) / 10U;
    std::size_t maximum_frames = 0U;
    if (!add_tail_frames(static_cast<double>(delay_lead_frames),
                         maximum_frames, "outgoing Delay repeat window", error) ||
        !add_tail_frames(static_cast<double>(delay_lead_frames),
                         maximum_frames, "outgoing Delay repeat window", error) ||
        !add_tail_frames(static_cast<double>(reverb_tail_frames),
                         maximum_frames, "outgoing Dattorro decay window", error) ||
        !add_tail_frames(static_cast<double>(quiet_frames), maximum_frames,
                         "outgoing quiet window", error) ||
        !add_tail_frames(static_cast<double>(
                             tabletfx::audio::RealtimeEffectGraphSwitcher::
                                 kTailRampFrames),
                         maximum_frames, "outgoing tail ramp", error)) {
        return false;
    }
    result = GraphTailPolicy::drain(maximum_frames, quiet_frames);
    error.clear();
    return true;
}

void print_midi_bindings(const tabletfx::audio::midi::BindingSet& bindings,
                         const std::filesystem::path& path) {
    std::cout << "MIDI bindings: " << path << '\n';
    if (bindings.size() == 0U) {
        std::cout << "(none)\n";
        return;
    }
    for (std::size_t index = 0U; index < bindings.size(); ++index) {
        const auto& binding = bindings[index];
        std::cout << "channel=" << static_cast<unsigned>(binding.channel)
                  << ' ' << (binding.kind ==
                                    tabletfx::audio::midi::MessageKind::program_change
                                ? "PC=" : "CC=")
                  << static_cast<unsigned>(binding.number) << " -> ";
        if (binding.target.kind ==
            tabletfx::audio::midi::TargetKind::preset_slot) {
            std::cout << "preset-slot=" << binding.target.id;
        } else if (binding.target.kind ==
                   tabletfx::audio::midi::TargetKind::pedal) {
            std::cout << "pedal-slot=" << binding.target.id
                      << " (zero-based stage position; reorder changes target)";
        } else {
            std::cout << "expression-source=" << (binding.target.id + 1U)
                      << " (preset source expression."
                      << (binding.target.id + 1U) << ')';
        }
        std::cout << '\n';
    }
}

bool persist_midi_binding_set(
    const std::filesystem::path& path,
    const tabletfx::audio::midi::BindingSet& bindings,
    std::string& error) {
    const auto status =
        tabletfx::audio::midi::save_midi_binding_document_file(path, bindings);
    if (status != tabletfx::audio::midi::BindingDocumentStatus::ok) {
        error = "could not persist MIDI binding document (status " +
                std::to_string(static_cast<unsigned>(status)) + ")";
        return false;
    }
    error.clear();
    return true;
}

bool handle_live_command(
    const std::string_view input, Options& options, Session& session,
    LinuxJackPresetGraphBridge& bridge, PresetDocument& active_document,
    std::string& active_scene, bool& switch_pending,
    const std::uint32_t sample_rate_hz, const jack_nframes_t quantum) {
    tabletfx::audio::linux_jack_host::LiveCommand command;
    std::string error;
    if (!tabletfx::audio::linux_jack_host::parse_live_command(
            input, command, error)) {
        std::cerr << "Live command rejected: " << error << '\n';
        return false;
    }
    using tabletfx::audio::linux_jack_host::LiveCommandKind;
    if (command.kind == LiveCommandKind::help) {
        print_live_commands();
        return true;
    }
    if (command.kind == LiveCommandKind::diagnostics) {
        tabletfx::audio::LinuxJackDiagnosticSnapshot snapshot;
        snapshot.sample_rate_hz = sample_rate_hz;
        snapshot.buffer_frames = quantum;
        snapshot.channel_count = static_cast<std::uint16_t>(session.channels);
        snapshot.configured_stage_count = active_document.stages.size();
        snapshot.reported_graph_memory_bytes = bridge.memory_bytes();
        snapshot.audio_workspace_bytes = bridge.workspace_bytes();
        snapshot.callback_capacity_frames = bridge.capacity_frames();
        snapshot.xrun_count = session.xruns.load(std::memory_order_relaxed);
        snapshot.oversized_callback_count = bridge.oversized_callback_count();
        snapshot.callback_failed = bridge.callback_failed();
        snapshot.routing_connected =
            session.all_routes_connected.load(std::memory_order_relaxed);
        snapshot.graph_switch_pending = switch_pending;
        // JACK exports this API weakly so clients can run against older
        // libjack builds. GCC warns about this intentional weak-symbol check.
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Waddress"
#endif
        const bool has_server_cpu_load = jack_cpu_load != nullptr;
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif
        if (has_server_cpu_load) {
            const double server_cpu_load =
                static_cast<double>(jack_cpu_load(session.client));
            if (std::isfinite(server_cpu_load)) {
                snapshot.jack_server_cpu_load_percent = server_cpu_load;
            }
        }
        std::cout << tabletfx::audio::format_linux_jack_diagnostics_json(snapshot);
        return true;
    }
    if (command.kind == LiveCommandKind::list_multiband_profiles) {
        std::cout << "Project MBC profile IDs (not ToneGrid preset names/values):\n";
        for (const auto& profile :
             tabletfx::multiband_compressor_profiles::profiles()) {
            std::cout << "  " << profile.id << " — " << profile.name << '\n';
        }
        return true;
    }
    if (command.kind == LiveCommandKind::set_input_gain_db) {
        if (!bridge.set_input_gain_db(command.gain_db)) {
            std::cerr << "Global input gain command rejected: graph is not ready.\n";
            return false;
        }
        auto settings = options.global_audio_settings;
        settings.input_gain_db = bridge.input_gain_db();
        persist_global_audio_settings(options, settings);
        std::cout << "Global input gain set to " << bridge.input_gain_db()
                  << " dB (10 ms ramp).\n";
        return true;
    }
    if (command.kind == LiveCommandKind::set_output_gain_db) {
        if (!bridge.set_output_gain_db(command.gain_db)) {
            std::cerr << "Global output gain command rejected: graph is not ready.\n";
            return false;
        }
        auto settings = options.global_audio_settings;
        settings.output_gain_db = bridge.output_gain_db();
        persist_global_audio_settings(options, settings);
        std::cout << "Global output gain set to " << bridge.output_gain_db()
                  << " dB (10 ms ramp).\n";
        return true;
    }
    if (command.kind == LiveCommandKind::set_input_gate_enabled) {
        if (!bridge.set_input_gate_enabled(command.gate_enabled)) {
            std::cerr << "Global input gate command rejected: graph is not ready.\n";
            return false;
        }
        auto settings = options.global_audio_settings;
        settings.input_gate_enabled = bridge.input_gate_enabled();
        persist_global_audio_settings(options, settings);
        std::cout << "Global input gate "
                  << (bridge.input_gate_enabled() ? "enabled" : "disabled")
                  << " at " << bridge.input_gate_threshold_db() << " dB.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::set_input_gate_threshold) {
        if (!bridge.set_input_gate_threshold_db(command.gate_threshold_db)) {
            std::cerr << "Global input gate threshold command rejected: graph is not ready.\n";
            return false;
        }
        auto settings = options.global_audio_settings;
        settings.input_gate_threshold_db = bridge.input_gate_threshold_db();
        persist_global_audio_settings(options, settings);
        std::cout << "Global input gate threshold set to "
                  << bridge.input_gate_threshold_db() << " dB.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::read_peaks) {
        const float input_peak = bridge.take_input_peak();
        const float output_peak = bridge.take_output_peak();
        std::cout << "Input peak (post-trim, pre-gate): " << input_peak
                  << " linear; output peak (post-graph): " << output_peak
                  << " linear. Both holds reset.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_list_bindings) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI bindings are unavailable without --midi-input-port.\n";
            return false;
        }
        print_midi_bindings(session.midi_controller.bindings(),
                            options.midi_binding_file_path);
        return true;
    }
    if (command.kind == LiveCommandKind::midi_learn_preset) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI Learn requires --midi-input-port.\n";
            return false;
        }
        const auto slot = std::find_if(
            options.midi_preset_slots.begin(), options.midi_preset_slots.end(),
            [&command](const Options::MidiPresetSlot& item) {
                return item.slot == command.preset_slot;
            });
        if (slot == options.midi_preset_slots.end()) {
            std::cerr << "MIDI preset slot " << command.preset_slot
                      << " has no configured --midi-preset-slot FILE mapping.\n";
            return false;
        }
        if (!session.midi_controller.start_learning(
                tabletfx::audio::midi::Target::preset_slot(
                    command.preset_slot))) {
            std::cerr << "MIDI Learn is already waiting for a message commit.\n";
            return false;
        }
        std::cout << "MIDI Learn armed for preset slot " << command.preset_slot
                  << "; send a Program Change on the selected JACK source.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_learn_pedal) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI Learn requires --midi-input-port.\n";
            return false;
        }
        if (session.midi_pedals_disabled_after_callback_overrun) {
            std::cerr << "MIDI pedal Learn is disabled after a JACK callback event overrun; restart the host before using CC pedal toggles.\n";
            return false;
        }
        if (!tabletfx::audio::linux_jack_host::midi_pedal_position_in_range(
                command.pedal_slot, active_document.stages.size())) {
            std::cerr << "MIDI pedal slot " << command.pedal_slot
                      << " is absent from the active preset.\n";
            return false;
        }
        if (!session.midi_controller.start_learning(
                tabletfx::audio::midi::Target::pedal(command.pedal_slot))) {
            std::cerr << "MIDI Learn is already waiting for a message commit.\n";
            return false;
        }
        std::cout << "MIDI Learn armed for zero-based stage position "
                  << command.pedal_slot
                  << "; send a CC. Stage reorder changes this target.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_learn_controller) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI Learn requires --midi-input-port.\n";
            return false;
        }
        if (!session.midi_controller.start_learning(
                tabletfx::audio::midi::Target::controller_source(
                    command.controller_source_slot))) {
            std::cerr << "MIDI Learn is already waiting for a message commit.\n";
            return false;
        }
        std::cout << "MIDI Learn armed for expression source expression."
                  << (command.controller_source_slot + 1U)
                  << "; send a Control Change on the selected JACK source.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_clear_preset) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI binding changes require --midi-input-port.\n";
            return false;
        }
        if (!tabletfx::audio::linux_jack_host::midi_binding_clear_allowed(
                session.midi_controller)) {
            std::cerr << "MIDI binding clear rejected while MIDI Learn is armed; complete or replace the Learn first.\n";
            return false;
        }
        auto candidate_bindings = session.midi_controller.bindings();
        (void)candidate_bindings.clear(
            tabletfx::audio::midi::Target::preset_slot(command.preset_slot));
        if (!persist_midi_binding_set(options.midi_binding_file_path,
                                      candidate_bindings, error) ||
            !session.midi_controller.commit_binding_set_after_persistence(
                candidate_bindings, true)) {
            std::cerr << "MIDI binding clear rejected: " << error << '\n';
            return false;
        }
        options.midi_bindings = candidate_bindings;
        std::cout << "Cleared MIDI bindings for preset slot "
                  << command.preset_slot << ".\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_clear_pedal) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI binding changes require --midi-input-port.\n";
            return false;
        }
        if (!tabletfx::audio::linux_jack_host::midi_binding_clear_allowed(
                session.midi_controller)) {
            std::cerr << "MIDI pedal binding clear rejected while MIDI Learn is armed; complete or replace the Learn first.\n";
            return false;
        }
        auto candidate_bindings = session.midi_controller.bindings();
        (void)candidate_bindings.clear(
            tabletfx::audio::midi::Target::pedal(command.pedal_slot));
        if (!persist_midi_binding_set(options.midi_binding_file_path,
                                      candidate_bindings, error) ||
            !session.midi_controller.commit_binding_set_after_persistence(
                candidate_bindings, true)) {
            std::cerr << "MIDI pedal binding clear rejected: " << error << '\n';
            return false;
        }
        options.midi_bindings = candidate_bindings;
        std::cout << "Cleared MIDI binding for pedal position "
                  << command.pedal_slot << ".\n";
        return true;
    }
    if (command.kind == LiveCommandKind::midi_clear_controller) {
        if (session.midi_input_port == nullptr) {
            std::cerr << "MIDI binding changes require --midi-input-port.\n";
            return false;
        }
        if (!tabletfx::audio::linux_jack_host::midi_binding_clear_allowed(
                session.midi_controller)) {
            std::cerr << "MIDI expression binding clear rejected while MIDI Learn is armed; complete or replace the Learn first.\n";
            return false;
        }
        auto candidate_bindings = session.midi_controller.bindings();
        (void)candidate_bindings.clear(
            tabletfx::audio::midi::Target::controller_source(
                command.controller_source_slot));
        if (!persist_midi_binding_set(options.midi_binding_file_path,
                                      candidate_bindings, error) ||
            !session.midi_controller.commit_binding_set_after_persistence(
                candidate_bindings, true)) {
            std::cerr << "MIDI expression binding clear rejected: " << error << '\n';
            return false;
        }
        options.midi_bindings = candidate_bindings;
        std::cout << "Cleared MIDI binding for expression source expression."
                  << (command.controller_source_slot + 1U) << ".\n";
        return true;
    }
    if (command.kind == LiveCommandKind::remember_cabinet_ir_recommendation) {
        if (switch_pending) {
            std::cerr << "Wait for the current graph transition before remembering a Cabinet IR recommendation.\n";
            return false;
        }
        if (!remember_current_cabinet_ir_recommendation(
                options, active_document, active_scene, command.stage_id, error)) {
            std::cerr << "Cabinet IR recommendation was not saved: "
                      << error << '\n';
            return false;
        }
        const auto* model_asset = find_nam_model_asset(
            active_document, active_scene, command.stage_id);
        const auto* cabinet_asset = find_current_cabinet_ir_asset(
            active_document, active_scene);
        if (model_asset != nullptr && cabinet_asset != nullptr) {
            std::cout << "Remembered Cabinet IR sha256=" << cabinet_asset->sha256
                      << " for NAM sha256=" << model_asset->sha256
                      << " stage=" << command.stage_id << ".\n";
        }
        return true;
    }
    if (command.kind == LiveCommandKind::set_cabinet_ir_recommendation_lock) {
        auto candidate = options.cabinet_ir_recommendations;
        candidate.set_locked(command.cabinet_ir_recommendation_locked);
        if (!save_cabinet_ir_recommendations(options, candidate, error)) {
            std::cerr << "Cabinet IR recommendation lock was not changed: "
                      << error << '\n';
            return false;
        }
        options.cabinet_ir_recommendations = std::move(candidate);
        std::cout << "Automatic Cabinet IR recommendations are "
                  << (options.cabinet_ir_recommendations.locked()
                          ? "locked" : "unlocked")
                  << " and persisted. Manual Cabinet IR selection remains available.\n";
        return true;
    }
    if (command.kind == LiveCommandKind::refresh_cabinet_ir_library) {
        if (switch_pending) {
            std::cerr << "Wait for the current graph transition before refreshing the Cabinet IR library.\n";
            return false;
        }
        if (options.cabinet_ir_user_library_path.empty() &&
            options.cabinet_ir_factory_library_path.empty()) {
            std::cerr << "Cabinet IR refresh rejected: configure a user or factory library root before starting the host.\n";
            return false;
        }
        auto refreshed = tabletfx::audio::scan_cabinet_ir_library(
            options.cabinet_ir_user_library_path,
            options.cabinet_ir_factory_library_path);
        if (!refreshed.complete) {
            const std::string detail = refreshed.issues.empty()
                ? "scan was incomplete" : refreshed.issues.front().message;
            std::cerr << "Cabinet IR refresh failed; keeping the previous library and active graph: "
                      << detail << '\n';
            return false;
        }
        const auto active_hash = find_current_cabinet_ir_asset(
            active_document, active_scene);
        const auto selected_index =
            tabletfx::audio::cabinet_ir_host_support::index_for_sha256(
                refreshed, active_hash == nullptr ? std::string_view{}
                                                  : std::string_view(active_hash->sha256));
        if (!tabletfx::audio::cabinet_ir_host_support::commit_complete_snapshot(
                options.cabinet_ir_library, std::move(refreshed))) {
            std::cerr << "Cabinet IR refresh failed; keeping the previous library and active graph.\n";
            return false;
        }
        options.selected_cabinet_ir_index = selected_index;
        std::cout << "Cabinet IR library refreshed: "
                  << options.cabinet_ir_library.entries.size()
                  << " verified entries; the active graph is unchanged.\n";
        return true;
    }
    if (switch_pending) {
        std::cerr << "Live graph is still switching; retry after it completes.\n";
        return false;
    }

    PresetDocument candidate;
    std::string candidate_scene;
    std::optional<std::size_t> next_cabinet_ir_index;
    std::optional<std::size_t> recommended_cabinet_ir_index;
    bool recommendation_applied = false;
    switch (command.kind) {
        case LiveCommandKind::select_base:
            candidate = options.preset_document;
            break;
        case LiveCommandKind::select_scene: {
            const auto scene = std::find_if(
                options.preset_document.scenes.begin(),
                options.preset_document.scenes.end(),
                [&command](const auto& item) { return item.id == command.scene_id; });
            if (scene == options.preset_document.scenes.end()) {
                std::cerr << "Live scene rejected: no scene named '"
                          << command.scene_id << "' in the loaded preset.\n";
                return false;
            }
            candidate = options.preset_document;
            candidate_scene = command.scene_id;
            break;
        }
        case LiveCommandKind::set_multiband_profile:
            candidate = active_document;
            candidate_scene = active_scene;
            if (!tabletfx::audio::linux_jack::
                    apply_multiband_compressor_profile(
                        candidate, active_scene, command.stage_id,
                        command.profile_id, error)) {
                std::cerr << "MBC profile rejected; active graph remains unchanged: "
                          << error << '\n';
                return false;
            }
            break;
        case LiveCommandKind::set_bypass:
            candidate = active_document;
            candidate_scene = active_scene;
            if (!tabletfx::audio::preset::set_stage_enabled(
                    candidate, candidate_scene, command.stage_id,
                    !command.bypassed, error)) {
                std::cerr << "Live bypass rejected: " << error << '\n';
                return false;
            }
            break;
        case LiveCommandKind::next_cabinet_ir: {
            const auto& entries = options.cabinet_ir_library.entries;
            if (entries.empty()) {
                std::cerr << "Cabinet IR cycle rejected: configure a non-empty library before starting the host.\n";
                return false;
            }
            if (entries.size() < 2U && options.selected_cabinet_ir_index) {
                std::cerr << "Cabinet IR cycle rejected: the library contains only one entry.\n";
                return false;
            }
            const auto next_index = options.selected_cabinet_ir_index
                ? (*options.selected_cabinet_ir_index + 1U) % entries.size()
                : 0U;
            if (!tabletfx::audio::linux_jack::prepare_cabinet_ir_selection(
                    options.cabinet_ir_library, entries[next_index],
                    options.preset_document, active_scene,
                    options.preset_asset_root, candidate, candidate_scene,
                    error)) {
                std::cerr << "Cabinet IR selection rejected; current graph remains active: "
                          << error << '\n';
                return false;
            }
            next_cabinet_ir_index = next_index;
            break;
        }
        case LiveCommandKind::remember_cabinet_ir_recommendation:
        case LiveCommandKind::set_cabinet_ir_recommendation_lock:
        case LiveCommandKind::refresh_cabinet_ir_library:
        case LiveCommandKind::help:
        case LiveCommandKind::diagnostics:
        case LiveCommandKind::list_multiband_profiles:
        case LiveCommandKind::set_input_gain_db:
        case LiveCommandKind::set_output_gain_db:
        case LiveCommandKind::set_input_gate_enabled:
        case LiveCommandKind::set_input_gate_threshold:
        case LiveCommandKind::read_peaks:
        case LiveCommandKind::midi_learn_preset:
        case LiveCommandKind::midi_clear_preset:
        case LiveCommandKind::midi_learn_pedal:
        case LiveCommandKind::midi_clear_pedal:
        case LiveCommandKind::midi_learn_controller:
        case LiveCommandKind::midi_clear_controller:
        case LiveCommandKind::midi_list_bindings:
            return true;
    }

    if (command.kind == LiveCommandKind::select_base ||
        command.kind == LiveCommandKind::select_scene) {
        PresetDocument recommended_candidate;
        std::string recommended_scene;
        if (!apply_automatic_cabinet_ir_recommendation(
                options, candidate, candidate_scene, options.preset_asset_root,
                {}, recommended_candidate, recommended_scene,
                recommended_cabinet_ir_index, recommendation_applied, error)) {
            std::cerr << "Scene/base change rejected; stored Cabinet IR could not "
                         "be attached safely: " << error << '\n';
            return false;
        }
        if (recommendation_applied) {
            candidate = std::move(recommended_candidate);
            candidate_scene = std::move(recommended_scene);
        }
    }

    GraphTailPolicy tail_policy;
    if (!preset_switch_tail_policy(active_document, active_scene,
                                   sample_rate_hz, tail_policy, error)) {
        std::cerr << "Could not prepare outgoing tail: " << error << '\n';
        return false;
    }
    if (!bridge.request(candidate, candidate_scene, tail_policy,
                        options.preset_asset_root, error)) {
        std::cerr << "Live graph switch rejected; current graph remains active: "
                  << error << '\n';
        return false;
    }
    active_document = std::move(candidate);
    active_scene = std::move(candidate_scene);
    if (next_cabinet_ir_index) {
        options.preset_document = active_document;
        options.selected_cabinet_ir_index = next_cabinet_ir_index;
    } else if (recommendation_applied) {
        options.preset_document = active_document;
        options.selected_cabinet_ir_index = recommended_cabinet_ir_index;
    } else if (command.kind == LiveCommandKind::select_base ||
               command.kind == LiveCommandKind::select_scene) {
        options.preset_document = active_document;
        options.selected_cabinet_ir_index = current_cabinet_ir_library_index(
            options, active_document, active_scene);
    } else if (command.kind == LiveCommandKind::set_multiband_profile) {
        // Keep the session's base and scene overrides coherent so later scene
        // changes in this process retain the selected profile parameters.
        options.preset_document = active_document;
    }
    switch_pending = true;
    if (command.kind == LiveCommandKind::next_cabinet_ir) {
        const auto& entry = options.cabinet_ir_library.entries[
            *options.selected_cabinet_ir_index];
        std::cout << "Queued Cabinet IR switch to "
                  << (entry.collection ==
                              tabletfx::audio::CabinetIrLibraryCollection::user
                          ? "user" : "factory")
                  << '/' << entry.relative_path.generic_string() << ".\n";
    } else if (recommendation_applied) {
        const auto& entry = options.cabinet_ir_library.entries[
            *recommended_cabinet_ir_index];
        std::cout << "Queued exact-hash Cabinet IR recommendation for the NAM "
                     "stage through the same no-gap graph handoff: "
                  << entry.relative_path.generic_string() << ".\n";
    } else if (command.kind == LiveCommandKind::set_multiband_profile) {
        std::cout << "Queued project MBC profile " << command.profile_id
                  << " for stage " << command.stage_id;
        if (!active_scene.empty()) std::cout << " in scene " << active_scene;
        std::cout << " using the prepared graph transition.\n";
    } else if (command.kind == LiveCommandKind::set_bypass) {
        std::cout << "Queued bypass " << (command.bypassed ? "on" : "off")
                  << " for stage " << command.stage_id << ".\n";
    } else if (active_scene.empty()) {
        std::cout << "Queued base preset graph switch.\n";
    } else {
        std::cout << "Queued scene switch to " << active_scene << ".\n";
    }
    return true;
}

bool queue_midi_preset_slot(
    Options& options, LinuxJackPresetGraphBridge& bridge,
    PresetDocument& active_document, std::string& active_scene,
    bool& switch_pending, const std::uint32_t sample_rate_hz,
    const std::uint32_t slot) {
    const auto selected = std::find_if(
        options.midi_preset_slots.begin(), options.midi_preset_slots.end(),
        [slot](const Options::MidiPresetSlot& entry) {
            return entry.slot == slot;
        });
    if (selected == options.midi_preset_slots.end()) {
        std::cerr << "MIDI Program Change targets preset slot " << slot
                  << ", but no --midi-preset-slot mapping was configured.\n";
        return false;
    }
    if (selected->path == options.preset_path && active_scene.empty()) {
        std::cout << "MIDI preset slot " << slot << " is already active.\n";
        return true;
    }

    GraphTailPolicy tail_policy;
    std::string error;
    if (!preset_switch_tail_policy(active_document, active_scene,
                                   sample_rate_hz, tail_policy, error)) {
        std::cerr << "MIDI preset recall rejected; could not prepare outgoing tail: "
                  << error << '\n';
        return false;
    }
    PresetDocument candidate;
    std::string candidate_scene;
    std::optional<std::size_t> recommended_ir_index;
    bool recommendation_applied = false;
    if (!apply_automatic_cabinet_ir_recommendation(
            options, selected->document, {}, selected->asset_root, {},
            candidate, candidate_scene, recommended_ir_index,
            recommendation_applied, error)) {
        std::cerr << "MIDI preset recall rejected; stored Cabinet IR could not "
                     "be attached safely: " << error << '\n';
        return false;
    }
    if (!bridge.request(candidate, {}, tail_policy, selected->asset_root, error)) {
        std::cerr << "MIDI preset recall rejected; current graph remains active: "
                  << error << '\n';
        return false;
    }
    options.preset_path = selected->path.string();
    options.preset_asset_root = selected->asset_root;
    options.preset_document = candidate;
    options.selected_cabinet_ir_index = recommendation_applied
        ? recommended_ir_index
        : current_cabinet_ir_library_index(options, candidate, {});
    active_document = std::move(candidate);
    active_scene.clear();
    switch_pending = true;
    std::cout << "Queued MIDI preset slot " << slot << " ("
              << options.preset_path << ")"
              << (recommendation_applied
                      ? " with its exact-hash Cabinet IR recommendation.\n"
                      : ".\n");
    return true;
}

bool stage_enabled_in_scene(const PresetDocument& document,
                            const std::string_view scene_id,
                            const std::size_t stage_position,
                            bool& enabled, std::string& error) {
    if (!tabletfx::audio::linux_jack_host::midi_pedal_position_in_range(
            stage_position, document.stages.size())) {
        error = "zero-based stage position is absent from the active preset";
        return false;
    }
    const auto& stage = document.stages[stage_position];
    enabled = stage.enabled;
    if (!scene_id.empty()) {
        const auto scene = std::find_if(
            document.scenes.begin(), document.scenes.end(),
            [scene_id](const auto& item) { return item.id == scene_id; });
        if (scene == document.scenes.end()) {
            error = "active scene is missing from the loaded preset";
            return false;
        }
        const auto override_value = std::find_if(
            scene->overrides.begin(), scene->overrides.end(),
            [&stage](const auto& item) { return item.stage_id == stage.id; });
        if (override_value != scene->overrides.end() &&
            override_value->enabled.has_value()) {
            enabled = *override_value->enabled;
        }
    }
    error.clear();
    return true;
}

bool queue_midi_pedal_toggle(
    Options& options, LinuxJackPresetGraphBridge& bridge,
    PresetDocument& active_document, const std::string& active_scene,
    bool& switch_pending, const std::uint32_t sample_rate_hz,
    const std::uint32_t pedal_slot) {
    bool currently_enabled = false;
    std::string error;
    if (!stage_enabled_in_scene(active_document, active_scene, pedal_slot,
                                currently_enabled, error)) {
        std::cerr << "MIDI pedal position " << pedal_slot
                  << " ignored: " << error << ".\n";
        return false;
    }
    const std::string stage_id = active_document.stages[pedal_slot].id;
    PresetDocument candidate = active_document;
    if (!tabletfx::audio::preset::set_stage_enabled(
            candidate, active_scene, stage_id, !currently_enabled, error)) {
        std::cerr << "MIDI pedal toggle rejected: " << error << '\n';
        return false;
    }
    GraphTailPolicy tail_policy;
    if (!preset_switch_tail_policy(active_document, active_scene,
                                   sample_rate_hz, tail_policy, error)) {
        std::cerr << "MIDI pedal toggle rejected; could not prepare outgoing tail: "
                  << error << '\n';
        return false;
    }
    if (!bridge.request(candidate, active_scene, tail_policy,
                        options.preset_asset_root, error)) {
        std::cerr << "MIDI pedal toggle rejected; current graph remains active: "
                  << error << '\n';
        return false;
    }
    active_document = std::move(candidate);
    switch_pending = true;
    std::cout << "Queued MIDI CC toggle for zero-based stage position "
              << pedal_slot << " (" << stage_id << ", now "
              << (!currently_enabled ? "on" : "off") << "). Reordering stages "
                 "changes this binding target.\n";
    return true;
}

bool consume_midi_callback_truncation(Session& session) {
    if (!session.midi_callback_truncated.exchange(
            false, std::memory_order_acq_rel)) {
        return false;
    }
    if (!session.midi_pedals_disabled_after_callback_overrun) {
        session.midi_pedals_disabled_after_callback_overrun = true;
        session.midi_controller.cancel_learning();
        std::cerr << "JACK MIDI callback event count exceeded the 256-event safety cap; MIDI Learn was cancelled and CC pedal toggles are disabled until host restart. Program Change preset recall remains available.\n";
    }
    return true;
}

void drain_midi_control(
    Options& options, Session& session, LinuxJackPresetGraphBridge& bridge,
    PresetDocument& active_document, std::string& active_scene,
    bool& switch_pending, const std::uint32_t sample_rate_hz) {
    if (session.midi_input_port == nullptr || switch_pending) return;
    using tabletfx::audio::midi::CommandKind;
    using tabletfx::audio::midi::MessageKind;
    using tabletfx::audio::midi::OutcomeKind;
    using tabletfx::audio::midi::TargetKind;

    bool callback_truncation_observed =
        consume_midi_callback_truncation(session);

    constexpr std::size_t kMaximumControlEventsPerPoll =
        tabletfx::audio::midi::kMidiQueueUsableCapacity;
    for (std::size_t event = 0U; event < kMaximumControlEventsPerPoll; ++event) {
        const auto outcome = session.midi_controller.process_next();
        callback_truncation_observed =
            consume_midi_callback_truncation(session) ||
            callback_truncation_observed;
        if (outcome.kind == OutcomeKind::queue_overflow) {
            std::cerr << "MIDI input queue overflow; release and press a CC again before it can trigger.\n";
            continue;
        }
        if (outcome.kind == OutcomeKind::learn_candidate) {
            if (callback_truncation_observed) {
                std::cerr << "MIDI Learn candidate discarded because the callback event batch was truncated.\n";
                continue;
            }
            const bool preset_binding =
                outcome.binding.target.kind == TargetKind::preset_slot &&
                outcome.binding.kind == MessageKind::program_change;
            const bool pedal_binding =
                outcome.binding.target.kind == TargetKind::pedal &&
                outcome.binding.kind == MessageKind::control_change;
            const bool expression_binding =
                outcome.binding.target.kind == TargetKind::controller_source &&
                outcome.binding.kind == MessageKind::control_change;
            if (!preset_binding && !pedal_binding && !expression_binding) {
                (void)session.midi_controller.resolve_learn(false);
                std::cerr << "MIDI Learn ignored a message whose kind does not match the requested target.\n";
                continue;
            }
            const auto candidate = session.midi_controller.pending_binding_set();
            std::string error;
            const bool persisted = persist_midi_binding_set(
                options.midi_binding_file_path, candidate, error);
            const bool resolved =
                session.midi_controller.resolve_learn(persisted);
            if (!persisted || !resolved) {
                std::cerr << "MIDI Learn could not commit the binding: "
                          << (error.empty() ? "candidate resolution failed" : error)
                          << '\n';
                continue;
            }
            options.midi_bindings = candidate;
            std::cout << "Saved MIDI "
                      << (outcome.binding.kind == MessageKind::program_change
                              ? "Program Change" : "CC")
                      << ": channel "
                      << static_cast<unsigned>(outcome.binding.channel)
                      << (outcome.binding.kind == MessageKind::program_change
                              ? " program " : " controller ")
                      << static_cast<unsigned>(outcome.binding.number)
                      << " -> "
                      << (outcome.binding.target.kind == TargetKind::preset_slot
                              ? "preset slot "
                              : outcome.binding.target.kind == TargetKind::pedal
                                  ? "pedal position "
                                  : "expression source expression.")
                      << (outcome.binding.target.kind == TargetKind::controller_source
                              ? outcome.binding.target.id + 1U
                              : outcome.binding.target.id) << ".\n";
            continue;
        }
        if (outcome.kind == OutcomeKind::learning_conflict) {
            std::cerr << "MIDI Learn rejected: that source is already assigned to another target.\n";
            (void)session.midi_controller.resolve_learn(false);
            continue;
        }
        if (outcome.kind == OutcomeKind::learning_capacity) {
            std::cerr << "MIDI Learn rejected: binding capacity is full.\n";
            (void)session.midi_controller.resolve_learn(false);
            continue;
        }
        if (outcome.kind == OutcomeKind::awaiting_learn_commit) continue;
        if (outcome.kind != OutcomeKind::command) continue;

        if (outcome.command.kind == CommandKind::recall_preset) {
            if (queue_midi_preset_slot(
                    options, bridge, active_document, active_scene,
                    switch_pending, sample_rate_hz,
                    outcome.command.target_id) && switch_pending) {
                return;
            }
        } else if (outcome.command.kind == CommandKind::toggle_pedal) {
            if (session.midi_pedals_disabled_after_callback_overrun) continue;
            if (queue_midi_pedal_toggle(
                    options, bridge, active_document, active_scene,
                    switch_pending, sample_rate_hz,
                    outcome.command.target_id) && switch_pending) {
                return;
            }
        } else if (outcome.command.kind == CommandKind::set_controller_value) {
            if (outcome.command.target_id >=
                tabletfx::audio::midi::kMaximumControllerSources) {
                continue;
            }
            const auto source_id = "expression." +
                std::to_string(outcome.command.target_id + 1U);
            const bool updated = bridge.set_controller_value(
                source_id,
                static_cast<float>(outcome.command.value) / 127.0F);
            if (updated) {
                session.missing_expression_reported[outcome.command.target_id] = false;
            } else if (!session.missing_expression_reported[
                           outcome.command.target_id]) {
                session.missing_expression_reported[outcome.command.target_id] = true;
                std::cerr << "MIDI expression source " << source_id
                          << " is not assigned in the active or pending preset.\n";
            }
        }
    }
}

struct ControlInput {
    bool active = true;
    bool overflow = false;
    std::string line;
};

void dispatch_control_line(
    ControlInput& input, Options& options, Session& session,
    LinuxJackPresetGraphBridge& bridge, PresetDocument& active_document,
    std::string& active_scene, bool& switch_pending,
    const std::uint32_t sample_rate_hz, const jack_nframes_t quantum) {
    if (input.overflow) {
        std::cerr << "Live command rejected: line exceeds 1024 bytes.\n";
    } else {
        if (!input.line.empty() && input.line.back() == '\r') {
            input.line.pop_back();
        }
        if (!input.line.empty()) {
            (void)handle_live_command(input.line, options, session, bridge,
                                      active_document, active_scene,
                                      switch_pending, sample_rate_hz, quantum);
        }
    }
    input.line.clear();
    input.overflow = false;
}

void poll_control_input(
    ControlInput& input, Options& options, Session& session,
    LinuxJackPresetGraphBridge& bridge, PresetDocument& active_document,
    std::string& active_scene, bool& switch_pending,
    const std::uint32_t sample_rate_hz, const jack_nframes_t quantum) {
    if (!input.active) return;
    pollfd descriptor{STDIN_FILENO, POLLIN, 0};
    const int ready = ::poll(&descriptor, 1U, 0);
    if (ready <= 0 ||
        (descriptor.revents & (POLLIN | POLLHUP | POLLERR)) == 0) {
        return;
    }

    std::array<char, 256U> bytes{};
    const auto count = ::read(STDIN_FILENO, bytes.data(), bytes.size());
    if (count == 0) {
        if (!input.line.empty() || input.overflow) {
            dispatch_control_line(input, options, session, bridge,
                                  active_document, active_scene, switch_pending,
                                  sample_rate_hz, quantum);
        }
        input.active = false;
        return;
    }
    if (count < 0) return;
    for (std::size_t index = 0U; index < static_cast<std::size_t>(count);
         ++index) {
        const char value = bytes[index];
        if (value == '\n') {
            dispatch_control_line(input, options, session, bridge,
                                  active_document, active_scene, switch_pending,
                                  sample_rate_hz, quantum);
        } else if (input.line.size() < 1024U) {
            input.line.push_back(value);
        } else {
            input.overflow = true;
        }
    }
}

enum class SessionResult {
    reconnect,
    reconfigure,
    failed,
    stopped,
};

SessionResult run_session(Options& options, bool& open_failure_reported,
                          std::size_t& preferred_capacity_frames,
                          const std::optional<double>
                              input_calibration_reference_db_u) {
    jack_status_t status = static_cast<jack_status_t>(0);
    jack_client_t* client = jack_client_open(
        options.client_name.c_str(), JackNoStartServer, &status);
    if (client == nullptr) {
        if (!open_failure_reported) {
            std::cerr << "JACK server unavailable (status 0x" << std::hex
                      << static_cast<unsigned>(status) << std::dec
                      << "); retrying without starting a server.\n";
            open_failure_reported = true;
        }
        return SessionResult::reconnect;
    }
    open_failure_reported = false;

    if (options.list_ports) {
        print_server_ports(client);
        jack_client_close(client);
        return SessionResult::stopped;
    }
    if (options.list_midi_ports) {
        print_server_midi_ports(client);
        jack_client_close(client);
        return SessionResult::stopped;
    }

    Session session;
    session.client = client;
    session.channels = options.channels;
    if (!options.midi_input_port.empty()) {
        session.midi_input_target = options.midi_input_port;
        if (!session.midi_controller.commit_binding_set_after_persistence(
                options.midi_bindings, true)) {
            std::cerr << "Could not initialize the MIDI binding map.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }
    const auto sample_rate = jack_get_sample_rate(client);
    const auto quantum = jack_get_buffer_size(client);
    const auto capacity = std::max<std::size_t>(
        std::max<std::size_t>(quantum, 128U), preferred_capacity_frames);
    if (capacity > LinuxJackAudioBridge::kMaximumCallbackFrames) {
        std::cerr << "JACK callback capacity exceeds the bounded host limit of "
                  << LinuxJackAudioBridge::kMaximumCallbackFrames << " frames.\n";
        jack_client_close(client);
        return SessionResult::failed;
    }
    if (options.preset_path.empty()) {
        session.bridge = std::make_unique<LinuxJackAudioBridge>();
        if (!session.bridge->prepare(
                options.effect, sample_rate,
                static_cast<std::uint16_t>(options.channels), capacity)) {
            std::cerr << "Could not prepare effect "
                      << wasapi_live_effect_id(options.effect)
                      << " for JACK at " << sample_rate << " Hz / quantum "
                      << quantum << ". The effect may need additional configuration, "
                         "or its supported rate/channel range may not match.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    } else {
        session.preset_bridge = std::make_unique<LinuxJackPresetGraphBridge>();
        std::string error;
        if (!session.preset_bridge->prepare(
                options.preset_document, options.initial_scene, sample_rate,
                static_cast<std::uint16_t>(options.channels), capacity,
                options.preset_asset_root, error,
                input_calibration_reference_db_u)) {
            std::cerr << "Could not prepare preset '" << options.preset_document.id
                      << "' for JACK at " << sample_rate << " Hz / quantum "
                      << quantum << ": " << error << "\n"
                      << "Playback has not started.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
        const auto& settings = options.global_audio_settings;
        if (!session.preset_bridge->set_input_gain_db(
                static_cast<float>(settings.input_gain_db)) ||
            !session.preset_bridge->set_output_gain_db(
                static_cast<float>(settings.output_gain_db)) ||
            !session.preset_bridge->set_input_gate_threshold_db(
                static_cast<float>(settings.input_gate_threshold_db)) ||
            !session.preset_bridge->set_input_gate_enabled(
                settings.input_gate_enabled)) {
            std::cerr << "Could not apply bounded user-global audio settings.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }

    if (!options.session_recordings_directory.empty()) {
        session.recorder = std::make_unique<
            tabletfx::audio::PairedSessionRecorder>();
        if (!session.recorder->configure_route(
                sample_rate, static_cast<std::uint16_t>(options.channels),
                static_cast<std::uint16_t>(options.channels))) {
            std::cerr << "Could not configure paired JACK recording at "
                      << sample_rate << " Hz / " << options.channels
                      << " channel(s); supported sample rates are 8–192 kHz.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }

    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        const auto suffix = std::to_string(channel + 1U);
        session.input_ports[channel] = jack_port_register(
            client, ("input_" + suffix).c_str(), JACK_DEFAULT_AUDIO_TYPE,
            JackPortIsInput, 0UL);
        session.output_ports[channel] = jack_port_register(
            client, ("output_" + suffix).c_str(), JACK_DEFAULT_AUDIO_TYPE,
            JackPortIsOutput, 0UL);
        if (session.input_ports[channel] == nullptr ||
            session.output_ports[channel] == nullptr) {
            std::cerr << "Could not register JACK audio ports.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }
    if (!session.midi_input_target.empty()) {
        session.midi_input_port = jack_port_register(
            client, "midi_in", JACK_DEFAULT_MIDI_TYPE, JackPortIsInput, 0UL);
        if (session.midi_input_port == nullptr) {
            std::cerr << "Could not register the JACK MIDI input port.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }

    auto capture_targets = options.capture_ports;
    auto playback_targets = options.playback_ports;
    session.auto_capture = !options.manual_routing && capture_targets.empty();
    session.auto_playback = !options.manual_routing && playback_targets.empty();
    if (session.auto_capture) {
        capture_targets = collect_physical_ports(
            client, JackPortIsOutput | JackPortIsPhysical, options.channels);
    }
    if (session.auto_playback) {
        playback_targets = collect_physical_ports(
            client, JackPortIsInput | JackPortIsPhysical, options.channels);
    }
    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        if (channel < capture_targets.size()) {
            session.capture_targets[channel] = capture_targets[channel];
        }
        if (channel < playback_targets.size()) {
            session.playback_targets[channel] = playback_targets[channel];
        }
    }

    const bool callbacks_ready =
        jack_set_process_callback(client, process_callback, &session) == 0 &&
        jack_set_buffer_size_callback(client, buffer_size_callback, &session) == 0 &&
        jack_set_sample_rate_callback(client, sample_rate_callback, &session) == 0 &&
        jack_set_xrun_callback(client, xrun_callback, &session) == 0 &&
        jack_set_port_connect_callback(client, port_connect_callback, &session) == 0;
    if (!callbacks_ready) {
        std::cerr << "Could not register required JACK callbacks.\n";
        jack_client_close(client);
        return SessionResult::failed;
    }
    jack_on_shutdown(client, shutdown_callback, &session);

    if (jack_activate(client) != 0) {
        std::cerr << "Could not activate the JACK client.\n";
        jack_client_close(client);
        return SessionResult::reconnect;
    }

    std::cout << "JACK host active: client=" << jack_get_client_name(client)
              << " rate=" << sample_rate << " Hz quantum=" << quantum
              << " frames channels=" << options.channels
              << " (processor chunks <= 128 frames)\n";
    if (session.preset_bridge != nullptr) {
        std::cout << "preset=" << options.preset_document.id << " scene="
                  << (options.initial_scene.empty() ? "base" : options.initial_scene)
                  << " graph memory=" << session.preset_bridge->memory_bytes()
                  << " B; float32 workspace="
                  << session.preset_bridge->workspace_bytes() << " B\n";
        print_live_commands();
        if (!options.input_calibration_profile_path.empty()) {
            std::cout << "Input calibration: "
                      << (input_calibration_reference_db_u.has_value()
                              ? "exact explicit JACK capture-port profiles matched"
                              : "neutral (no exact profile match)")
                      << ".\n";
        }
    } else {
        std::cout << "effect=" << wasapi_live_effect_id(options.effect)
                  << " Float32 workspace=" << session.bridge->workspace_bytes()
                  << " B; processor object="
                  << session.bridge->processor_object_bytes() << " B; ";
        std::size_t selected_effect_state_bytes = 0U;
        if (session.bridge->selected_effect_state_bytes(
                selected_effect_state_bytes)) {
            std::cout << "selected effect dynamic state="
                      << selected_effect_state_bytes << " B\n";
        } else {
            std::cout << "selected effect dynamic state is not exposed by the processor API\n";
        }
    }
    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        std::cout << "Ports: " << jack_port_name(session.input_ports[channel])
                  << " -> " << jack_port_name(session.output_ports[channel])
                  << '\n';
    }

    unsigned last_xruns = 0U;
    auto last_xrun_report = std::chrono::steady_clock::now();
    ControlInput control_input;
    PresetDocument active_document = options.preset_document;
    std::string active_scene = options.initial_scene;
    bool switch_pending = false;
    while (stop_requested == 0 &&
           !session.server_shutdown.load(std::memory_order_acquire) &&
           !session.reconfigure.load(std::memory_order_acquire)) {
        try_connect_targets(session);
        session.route_changed.store(false, std::memory_order_relaxed);

        if (session.recorder != nullptr &&
            !session.session_recording_start_attempted &&
            session.all_routes_connected.load(std::memory_order_relaxed)) {
            session.session_recording_start_attempted = true;
            std::string recording_error;
            if (session.recorder->start_recording(
                    options.session_recordings_directory, recording_error)) {
                std::cout << "Paired JACK recording started at " << sample_rate
                          << " Hz; maximum duration is "
                          << tabletfx::audio::PairedSessionRecorder::
                                 kDefaultMaximumSeconds
                          << " seconds.\n";
            } else {
                std::cerr << "Could not start paired JACK recording: "
                          << recording_error << '\n';
            }
        }

        report_session_recording(session);

        if (session.preset_bridge != nullptr) {
            if (switch_pending && session.preset_bridge->reclaim_retired()) {
                switch_pending = false;
                const auto active = session.preset_bridge->active_scene_id();
                std::cout << "Live graph switch complete: scene="
                          << (active.empty() ? "base" : active) << '\n';
            }
            poll_control_input(control_input, options, session,
                               *session.preset_bridge, active_document,
                               active_scene, switch_pending, sample_rate,
                               quantum);
            drain_midi_control(options, session, *session.preset_bridge,
                               active_document, active_scene, switch_pending,
                               sample_rate);
        }

        const auto now = std::chrono::steady_clock::now();
        if (now - last_xrun_report >= std::chrono::seconds(1)) {
            const auto xruns = session.xruns.load(std::memory_order_relaxed);
            if (xruns != last_xruns) {
                std::cout << "JACK xruns since startup: " << xruns << '\n';
                last_xruns = xruns;
            }
            last_xrun_report = now;
        }
        const auto requested = session.preset_bridge != nullptr
            ? session.preset_bridge->requested_capacity_frames()
            : session.bridge->requested_capacity_frames();
        const auto current_capacity = session.preset_bridge != nullptr
            ? session.preset_bridge->capacity_frames()
            : session.bridge->capacity_frames();
        if (requested > current_capacity) {
            std::cerr << "JACK callback block grew to " << requested
                      << " frames; pausing audio and rebuilding the workspace.\n";
            session.changed_buffer_size.store(requested,
                                              std::memory_order_relaxed);
            session.reconfigure.store(true, std::memory_order_release);
            break;
        }
        const bool callback_failed = session.preset_bridge != nullptr
            ? session.preset_bridge->callback_failed()
            : session.bridge->callback_failed();
        if (callback_failed) {
            std::cerr << "JACK DSP callback reported an invalid processor block.\n";
            session.reconfigure.store(true, std::memory_order_release);
            break;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(
            session.midi_input_port != nullptr ? 10 : 250));
    }

    const bool server_shutdown =
        session.server_shutdown.load(std::memory_order_acquire);
    const bool reconfigure =
        session.reconfigure.load(std::memory_order_acquire);
    const auto changed_rate =
        session.changed_sample_rate.load(std::memory_order_relaxed);
    const auto changed_quantum =
        session.changed_buffer_size.load(std::memory_order_relaxed);
    const auto requested_capacity = session.preset_bridge != nullptr
        ? session.preset_bridge->requested_capacity_frames()
        : session.bridge->requested_capacity_frames();
    const bool callback_failed = session.preset_bridge != nullptr
        ? session.preset_bridge->callback_failed()
        : session.bridge->callback_failed();

    if (server_shutdown) {
        std::cerr << "JACK server stopped; waiting to reconnect.\n";
    } else if (changed_rate != 0U) {
        std::cout << "JACK sample rate changed to " << changed_rate
                  << " Hz; rebuilding the DSP off the callback.\n";
    } else if (changed_quantum != 0U) {
        std::cout << "JACK quantum changed to " << changed_quantum
                  << " frames; rebuilding the audio workspace off the callback.\n";
    }
    jack_deactivate(client);
    jack_client_close(client);

    if (session.recorder != nullptr) {
        session.recorder->audio_stopped();
        const auto recorder_state = session.recorder->state();
        if (recorder_state != tabletfx::audio::WasapiSessionRecorderState::ready &&
            recorder_state !=
                tabletfx::audio::WasapiSessionRecorderState::unconfigured) {
            if (!session.recorder->wait_for_completion(
                    std::chrono::seconds(10))) {
                std::cerr << "Paired JACK recording finalization did not finish "
                             "within 10 seconds.\n";
            }
        }
        report_session_recording(session);
        if (session.recorder->state() ==
                tabletfx::audio::WasapiSessionRecorderState::ready &&
            !session.session_recording_start_attempted) {
            std::cerr << "No paired JACK recording was created because the "
                         "input and output routes did not connect.\n";
        }
    }

    if (stop_requested != 0) return SessionResult::stopped;
    if (changed_quantum > LinuxJackAudioBridge::kMaximumCallbackFrames) {
        std::cerr << "JACK quantum exceeds the bounded host limit of "
                  << LinuxJackAudioBridge::kMaximumCallbackFrames << " frames.\n";
        return SessionResult::failed;
    }
    if (callback_failed) return SessionResult::failed;
    if (changed_quantum != 0U) {
        preferred_capacity_frames = changed_quantum;
    } else if (requested_capacity != 0U) {
        preferred_capacity_frames = requested_capacity;
    } else if (server_shutdown || changed_rate != 0U) {
        preferred_capacity_frames = 0U;
    }
    if (server_shutdown || reconfigure) return SessionResult::reconfigure;
    return SessionResult::reconnect;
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
    if (options.nam_metadata_edit) {
        const auto& edit = *options.nam_metadata_edit;
        const auto updated = tabletfx::nam::update_user_nam_model_metadata_async(
            options.nam_user_library_path, edit.slot_index, edit.sha256,
            edit.label, edit.provenance).get();
        if (!updated.committed) {
            std::cerr << "Could not update NAM model metadata: "
                      << updated.error << '\n';
            return 2;
        }
        std::cout << "Updated NAM model metadata: ";
        print_nam_model_entry(updated.entry);
        return 0;
    }
    if (!load_midi_bindings(options, error)) {
        std::cerr << "Could not initialize MIDI bindings: " << error << '\n';
        return 2;
    }
    if (!options.nam_pack_sources.empty()) {
        std::vector<tabletfx::nam::UserNamModelPackSource> sources;
        sources.reserve(options.nam_pack_sources.size());
        for (const auto& [source, label] : options.nam_pack_sources) {
            sources.push_back({source, label, options.nam_import_provenance});
        }
        const auto imported = tabletfx::nam::import_user_nam_model_pack(
            options.nam_user_library_path, sources);
        if (!imported.committed) {
            std::cerr << "Could not import NAM pack: " << imported.error << '\n';
            return 2;
        }
        std::cout << (imported.reused_existing ? "Reused" : "Imported")
                  << " NAM pack: id=" << imported.pack.id
                  << " models=" << imported.pack.entries.size() << '\n';
        for (const auto& entry : imported.pack.entries) {
            print_nam_pack_entry(entry);
        }
        return 0;
    }
    if (options.list_nam_packs) {
        const auto refreshed = tabletfx::nam::scan_user_nam_model_packs(
            options.nam_user_library_path);
        if (!refreshed.committed || !refreshed.snapshot.complete) {
            std::cerr << "Could not scan NAM pack library: "
                      << (refreshed.error.empty()
                              ? "scan did not produce a complete snapshot"
                              : refreshed.error)
                      << '\n';
            return 2;
        }
        print_nam_packs(refreshed.snapshot);
        return 0;
    }
    if (options.nam_import) {
        const auto& [slot_index, source] = *options.nam_import;
        const auto imported = tabletfx::nam::import_user_nam_model(
            options.nam_user_library_path, slot_index, source,
            "NAM slot " + std::to_string(slot_index + 1U),
            options.nam_import_provenance);
        if (!imported.committed) {
            std::cerr << "Could not import NAM model into slot "
                      << (slot_index + 1U) << ": " << imported.error << '\n';
            return 2;
        }
        if (!refresh_nam_library(options, error)) {
            std::cerr << "NAM model import succeeded, but verification scan failed: "
                      << error << '\n';
            return 2;
        }
        const auto verified = std::find_if(
            options.nam_library.entries.begin(), options.nam_library.entries.end(),
            [&imported](const auto& entry) {
                return entry.slot_index == imported.entry.slot_index &&
                       entry.sha256 == imported.entry.sha256 &&
                       entry.byte_length == imported.entry.byte_length;
            });
        if (verified == options.nam_library.entries.end()) {
            std::cerr << "NAM import did not appear in the fresh exact-hash scan.\n";
            return 2;
        }
        std::cout << "Imported NAM model: ";
        print_nam_model_entry(*verified);
        return 0;
    }
    if (options.list_nam_models) {
        if (!refresh_nam_library(options, error)) {
            std::cerr << "Could not scan NAM model library: " << error << '\n';
            return 2;
        }
        print_nam_models(options.nam_library);
        return 0;
    }
    if (options.initial_nam_pack_selection &&
        !refresh_nam_pack_library(options, error)) {
        std::cerr << "Could not scan NAM pack library: " << error << '\n';
        return 2;
    }
    if (options.initial_nam_selection &&
        !refresh_nam_library(options, error)) {
        std::cerr << "Could not scan NAM model library: " << error << '\n';
        return 2;
    }
    if (!options.cabinet_ir_user_library_path.empty() ||
        !options.cabinet_ir_factory_library_path.empty()) {
        options.cabinet_ir_library = tabletfx::audio::scan_cabinet_ir_library(
            options.cabinet_ir_user_library_path,
            options.cabinet_ir_factory_library_path);
        if (!options.cabinet_ir_library.complete) {
            std::cerr << "Could not complete the Cabinet IR library scan.\n";
            for (const auto& issue : options.cabinet_ir_library.issues) {
                std::cerr << issue.path << ": " << issue.message << '\n';
            }
            return 2;
        }
    }
    if (options.list_cabinet_irs) {
        print_cabinet_irs(options.cabinet_ir_library);
        return 0;
    }
    if (options.cabinet_ir_recommendations_path.empty()) {
        options.cabinet_ir_recommendations_path =
            default_cabinet_ir_recommendations_path().value_or(
                std::filesystem::path{});
    }
    load_cabinet_ir_recommendations(options);
    if (!options.preset_path.empty()) {
        if (!tabletfx::audio::preset::load_file(
                options.preset_path, options.preset_document, error)) {
            std::cerr << "Could not load preset '" << options.preset_path
                      << "': " << error << '\n';
            return 2;
        }
        std::error_code path_error;
        const auto absolute_preset_path = std::filesystem::absolute(
            options.preset_path, path_error);
        if (path_error || absolute_preset_path.parent_path().empty()) {
            std::cerr << "Could not resolve preset directory for '"
                      << options.preset_path << "': "
                      << (path_error ? path_error.message()
                                     : "preset path has no parent directory")
                      << '\n';
            return 2;
        }
        options.preset_asset_root = absolute_preset_path.parent_path();
        options.preset_path = absolute_preset_path.string();
        if (options.initial_nam_selection &&
            !save_nam_selection_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save the NAM assignment: " << error << '\n';
            return 2;
        }
        if (options.initial_nam_pack_selection &&
            !save_nam_pack_selection_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save the NAM pack assignment: "
                      << error << '\n';
            return 2;
        }
        if (options.initial_mbc_profile_selection &&
            !save_mbc_profile_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save the MBC profile: " << error << '\n';
            return 2;
        }
        if (!options.cabinet_fir_edits.empty() &&
            !save_cabinet_fir_edits_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save custom cabinet FIR edits: "
                      << error << '\n';
            return 2;
        }
        if (!options.parameter_edits.empty() &&
            !save_parameter_edits_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save preset parameter edits: "
                      << error << '\n';
            return 2;
        }
        if (!options.scene_creations.empty() &&
            !save_scene_creations_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save preset scene creation: "
                      << error << '\n';
            return 2;
        }
        if (!options.stage_removals.empty() &&
            !save_stage_removals_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save preset stage removals: "
                      << error << '\n';
            return 2;
        }
        if (!options.stage_moves.empty() &&
            !save_stage_moves_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save preset stage reorder: " << error << '\n';
            return 2;
        }
        if (!options.stage_inserts.empty() &&
            !save_stage_insertions_as_new_preset(
                options, absolute_preset_path, error)) {
            std::cerr << "Could not save preset stage insertion: " << error << '\n';
            return 2;
        }
        if (options.initial_nam_selection ||
            options.initial_nam_pack_selection ||
            options.initial_mbc_profile_selection ||
            !options.cabinet_fir_edits.empty() ||
            !options.parameter_edits.empty() ||
            !options.scene_creations.empty() ||
            !options.stage_removals.empty() ||
            !options.stage_moves.empty() ||
            !options.stage_inserts.empty()) return 0;
        if (options.initial_cabinet_ir_selection) {
            const auto& [collection, relative_path] =
                *options.initial_cabinet_ir_selection;
            const auto selected = std::find_if(
                options.cabinet_ir_library.entries.begin(),
                options.cabinet_ir_library.entries.end(),
                [&](const auto& entry) {
                    return entry.collection == collection &&
                           entry.relative_path == relative_path;
                });
            if (selected == options.cabinet_ir_library.entries.end()) {
                std::cerr << "Could not select Cabinet IR '"
                          << relative_path.generic_string()
                          << "': no matching entry in the fresh library scan.\n";
                return 2;
            }
            auto candidate = options.preset_document;
            const auto attached =
                tabletfx::audio::attach_cabinet_ir_library_entry(
                    options.cabinet_ir_library, *selected, candidate,
                    options.preset_asset_root);
            if (!attached.committed) {
                std::cerr << "Could not attach Cabinet IR: "
                          << attached.error << '\n';
                return 2;
            }
            options.preset_document = std::move(candidate);
            options.selected_cabinet_ir_index = static_cast<std::size_t>(
                std::distance(options.cabinet_ir_library.entries.begin(),
                              selected));
        }
        const auto input_layout = options.preset_document.routing.input_layout;
        const auto output_layout = options.preset_document.routing.output_layout;
        if (input_layout != output_layout) {
            std::cerr << "Preset '" << options.preset_document.id
                      << "' requires different input and output layouts; "
                         "the Linux JACK host currently requires matching layouts.\n";
            return 2;
        }
        const unsigned preset_channels =
            input_layout == tabletfx::audio::preset::ChannelLayout::stereo
                ? 2U : 1U;
        if (!options.channels_explicit) {
            options.channels = preset_channels;
        } else if (options.channels != preset_channels) {
            std::cerr << "--channels does not match the preset routing layout.\n";
            return 2;
        }
        if (!load_midi_preset_slots(options, error)) {
            std::cerr << "Could not load MIDI preset slots: " << error << '\n';
            return 2;
        }
        if (!options.input_calibration_profile_path.empty() &&
            options.capture_ports.size() != options.channels) {
            std::cerr << "--input-calibration-profile requires one explicit --capture-port per preset input channel.\n";
            return 2;
        }
        if (options.scene_explicit) {
            const auto scene = std::find_if(
                options.preset_document.scenes.begin(),
                options.preset_document.scenes.end(),
                [&options](const auto& item) {
                    return item.id == options.initial_scene;
                });
            if (scene == options.preset_document.scenes.end()) {
                std::cerr << "Preset '" << options.preset_document.id
                          << "' has no scene named '" << options.initial_scene
                          << "'.\n";
                return 2;
            }
        }
        if (options.list_scenes) {
            print_scenes(options.preset_document);
            return 0;
        }
        if (!options.initial_cabinet_ir_selection) {
            PresetDocument candidate;
            std::string candidate_scene;
            std::optional<std::size_t> recommended_ir_index;
            bool recommendation_applied = false;
            if (!apply_automatic_cabinet_ir_recommendation(
                    options, options.preset_document, options.initial_scene,
                    options.preset_asset_root, {}, candidate, candidate_scene,
                    recommended_ir_index, recommendation_applied, error)) {
                std::cerr << "Could not prepare the stored Cabinet IR recommendation; "
                             "the saved preset remains unchanged: "
                          << error << '\n';
            } else if (recommendation_applied) {
                options.preset_document = std::move(candidate);
                options.selected_cabinet_ir_index = recommended_ir_index;
                std::cout << "Prepared exact-hash Cabinet IR recommendation for "
                             "the initial NAM model.\n";
            } else {
                options.selected_cabinet_ir_index =
                    current_cabinet_ir_library_index(
                        options, options.preset_document,
                        options.initial_scene);
            }
        }
    }
    if (options.list_effects) {
        print_effects();
        return 0;
    }

    options.global_audio_settings_path =
        default_global_audio_settings_path().value_or(std::filesystem::path{});
    tabletfx::audio::global_audio::Settings stored_global_audio_settings;
    const auto global_settings_load_status =
        tabletfx::audio::global_audio::load_file_if_present(
            options.global_audio_settings_path, stored_global_audio_settings, error);
    options.global_audio_settings_store_invalid =
        global_settings_load_status ==
            tabletfx::audio::global_audio::FileLoadStatus::invalid;
    if (options.global_audio_settings_store_invalid) {
        std::cerr << "Warning: could not load global audio settings; using "
                     "neutral defaults and leaving the existing file untouched: "
                  << error << '\n';
        error.clear();
        options.global_audio_settings_save_warning_printed = true;
    }
    auto effective_global_audio_settings = stored_global_audio_settings;
    if (options.input_gain_cli_override) {
        effective_global_audio_settings.input_gain_db =
            options.global_audio_settings.input_gain_db;
    }
    if (options.output_gain_cli_override) {
        effective_global_audio_settings.output_gain_db =
            options.global_audio_settings.output_gain_db;
    }
    if (options.gate_enabled_cli_override) {
        effective_global_audio_settings.input_gate_enabled =
            options.global_audio_settings.input_gate_enabled;
    }
    if (options.gate_threshold_cli_override) {
        effective_global_audio_settings.input_gate_threshold_db =
            options.global_audio_settings.input_gate_threshold_db;
    }
    options.global_audio_settings = stored_global_audio_settings;
    persist_global_audio_settings(options, effective_global_audio_settings);

    std::optional<double> input_calibration_reference_db_u;
    const auto default_profile_path =
        !options.preset_path.empty() &&
                options.capture_ports.size() == options.channels
            ? default_calibration_profile_path()
            : std::optional<std::filesystem::path>{};
    options.input_calibration_profile_path =
        tabletfx::audio::input_calibration::select_profile_file_path(
            options.input_calibration_profile_path, default_profile_path)
            .value_or(std::filesystem::path{});
    const bool has_calibration_recording =
        !options.calibration_reference_recording_path.empty();
    if (has_calibration_recording &&
        options.input_calibration_profile_path.empty()) {
        std::cerr << "Could not create input calibration profile: no usable "
                     "XDG_CONFIG_HOME or HOME path, or no explicit capture ports; "
                     "pass --input-calibration-profile FILE.\n";
        return 2;
    }
    if (!options.input_calibration_profile_path.empty()) {
        tabletfx::audio::input_calibration::ProfileStore calibration_profiles;
        const auto calibration_store_status =
            tabletfx::audio::input_calibration::load_file_if_present(
                options.input_calibration_profile_path,
                calibration_profiles, error);
        const bool calibration_store_invalid =
            calibration_store_status ==
                tabletfx::audio::input_calibration::ProfileFileLoadStatus::invalid;
        if (calibration_store_invalid) {
            std::cerr << "Warning: could not load input calibration profiles; "
                         "using neutral calibration: " << error << '\n';
            error.clear();
            if (!options.calibration_reference_recording_path.empty()) {
                std::cerr << "Could not create input calibration profile: "
                             "refusing to replace an unreadable profile store.\n";
                return 2;
            }
        }

        if (!options.calibration_reference_recording_path.empty()) {
            tabletfx::AudioBuffer recording;
            try {
                recording = tabletfx::read_wav(
                    options.calibration_reference_recording_path);
            } catch (const std::exception& exception) {
                std::cerr << "Could not read calibration reference WAV: "
                          << exception.what() << '\n';
                return 2;
            }
            std::vector<tabletfx::audio::input_calibration::Measurement>
                measurements;
            if (!tabletfx::audio::linux_jack::add_input_calibration_from_recording(
                    calibration_profiles, recording,
                    options.calibration_tone_frequency_hz,
                    options.calibration_reference_level_dbu,
                    options.calibration_reference_source, options.capture_ports,
                    measurements, error) ||
                !tabletfx::audio::input_calibration::ensure_parent_directory(
                    options.input_calibration_profile_path, error) ||
                !tabletfx::audio::input_calibration::save_file(
                    options.input_calibration_profile_path,
                    calibration_profiles, error)) {
                std::cerr << "Could not create input calibration profile: "
                          << error << '\n';
                return 2;
            }
            std::cout << "Input calibration profiles saved.\n";
        }
        input_calibration_reference_db_u =
            tabletfx::audio::linux_jack::input_calibration_reference_for_capture(
                calibration_profiles, options.capture_ports,
                options.capture_ports.empty(),
                static_cast<std::uint16_t>(options.channels));
    }

    std::signal(SIGINT, signal_stop);
    std::signal(SIGTERM, signal_stop);
    bool open_failure_reported = false;
    std::size_t preferred_capacity_frames = 0U;
    while (stop_requested == 0) {
        const auto result = run_session(options, open_failure_reported,
                                        preferred_capacity_frames,
                                        input_calibration_reference_db_u);
        if (result == SessionResult::stopped) return 0;
        if (result == SessionResult::failed) return 1;
        std::this_thread::sleep_for(std::chrono::milliseconds(250));
    }
    return 0;
}
