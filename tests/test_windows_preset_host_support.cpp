#include "windows_preset_host_support.hpp"
#include "windows_midi_input_support.hpp"

#include "tabletfx/audio/midi_binding_document.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <span>
#include <string>
#include <system_error>

namespace {

bool expect(const bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        return false;
    }
    return true;
}

template <std::size_t Count>
bool choices_equal(const std::span<const std::string_view> actual,
                   const std::array<std::string_view, Count>& expected) {
    return actual.size() == expected.size() &&
           std::equal(actual.begin(), actual.end(), expected.begin());
}

bool test_preset_root_uses_the_preset_file_parent() {
    const auto source = std::filesystem::temp_directory_path() /
                        "multifx-host-root" / "rig.preset.json";
    std::filesystem::path root;
    std::string error;
    if (!expect(tabletfx::audio::preset_host::asset_root_for_preset(
                    source, root, error),
                "preset asset root can be resolved")) {
        return false;
    }
    std::error_code filesystem_error;
    const auto expected = std::filesystem::weakly_canonical(
        source.parent_path(), filesystem_error);
    bool ok = expect(!filesystem_error && root == expected,
                     "asset root is the canonical parent of the preset file");
    ok = expect(error.empty(), "successful root resolution clears its error") && ok;
    return ok;
}

bool test_asset_bearing_save_as_stays_in_the_same_root() {
    const auto base = std::filesystem::temp_directory_path() /
                      "multifx-host-save-as";
    const auto source = base / "source.preset.json";
    const auto same_root = base / "copy.preset.json";
    const auto other_root = base / "other" / "copy.preset.json";
    tabletfx::audio::preset::PresetDocument document;
    document.assets.push_back({
        "asset.model", tabletfx::audio::preset::AssetKind::nam_model,
        "models/A2.nam", std::string(64U, 'a'),
        {"test-only fixture", "local test data", "A2 model"}});
    std::string error;
    bool ok = expect(
        tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, same_root, document, error),
        "asset-bearing preset may be saved in its original asset root");
    ok = expect(error.empty(), "same-root Save As clears its error") && ok;
    ok = expect(
        !tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, other_root, document, error),
        "asset-bearing preset cannot be moved without copying its assets") && ok;
    ok = expect(!error.empty(), "cross-root Save As explains its rejection") && ok;
    return ok;
}

bool test_asset_free_save_as_can_change_directories() {
    const auto base = std::filesystem::temp_directory_path();
    const auto source = base / "multifx-clean-source.preset.json";
    const auto destination = base / "other" / "multifx-clean-copy.preset.json";
    const tabletfx::audio::preset::PresetDocument document;
    std::string error;
    const bool ok = expect(
        tabletfx::audio::preset_host::validate_asset_save_as_destination(
            source, destination, document, error),
        "asset-free preset may be saved under a different directory");
    return expect(error.empty(), "asset-free Save As clears its error") && ok;
}

bool test_nam_input_compensation_is_an_editable_preset_parameter() {
    using tabletfx::audio::preset::Parameter;
    using tabletfx::audio::preset::ParameterType;
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::supported_parameter_range;

    Stage nam;
    nam.id = "stage.nam";
    nam.effect_id = "nam-amp";
    nam.parameters.push_back(Parameter{
        "model", ParameterType::asset, std::string{"asset.capture"}});
    nam.parameters.push_back(Parameter{
        "input_compensation_db", ParameterType::number, 0.0});
    nam.parameters.push_back(Parameter{
        "tone_tilt_gain_db", ParameterType::number, 0.0});
    const auto range = supported_parameter_range(nam, "input_compensation_db");
    const auto tilt_range = supported_parameter_range(nam, "tone_tilt_gain_db");
    bool ok = expect(range.has_value(),
                     "NAM input compensation appears in the numeric editor") &&
              expect(range->first == -24.0 && range->second == 24.0,
                     "NAM input compensation retains the runtime bounds") &&
              expect(tilt_range.has_value() && tilt_range->first == -6.0 &&
                         tilt_range->second == 6.0,
                     "per-NAM Tone Tilt appears in the Windows preset editor with exact bounds");
    ok = expect(!supported_parameter_range(nam, "model").has_value(),
                "NAM asset references are not numeric editor parameters") && ok;
    nam.effect_id = "clean-boost";
    ok = expect(!supported_parameter_range(nam, "input_compensation_db").has_value(),
                "NAM input compensation is not exposed on unrelated stages") && ok;
    return ok;
}

bool test_envelope_wah_numeric_parameters_are_editable() {
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::supported_parameter_range;

    constexpr std::array<std::pair<std::string_view, std::pair<double, double>>, 8U>
        ranges{{
            {"sensitivity", {0.0, 1.0}},
            {"minimum_hz", {20.0, 5000.0}},
            {"maximum_hz", {20.0, 30000.0}},
            {"resonance_q", {0.7, 10.0}},
            {"level_db", {-24.0, 12.0}},
            {"attack_ms", {0.0, 2000.0}},
            {"release_ms", {0.0, 5000.0}},
            {"smoothing_ms", {0.0, 1000.0}},
        }};
    Stage wah;
    wah.effect_id = "envelope-wah";
    for (const auto& [parameter, expected] : ranges) {
        const auto actual = supported_parameter_range(wah, parameter);
        if (!expect(actual.has_value(), "Envelope Wah parameter is editable") ||
            !expect(actual->first == expected.first &&
                        actual->second == expected.second,
                    "Envelope Wah editor bounds match the graph runtime")) {
            return false;
        }
    }
    return expect(!supported_parameter_range(wah, "unknown").has_value(),
                  "unknown Envelope Wah parameters remain unavailable");
}

bool test_tone_tilt_gain_is_editable_in_windows_presets() {
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::numeric_parameter_value_supported;
    using tabletfx::audio::preset_host::supported_parameter_range;

    Stage tone_tilt;
    tone_tilt.effect_id = "tone-tilt";
    const auto gain = supported_parameter_range(tone_tilt, "gain_db");
    bool ok = expect(gain.has_value(),
                     "Tone Tilt gain appears in the Windows preset editor") &&
              expect(gain->first == -6.0 && gain->second == 6.0,
                     "Tone Tilt editor bounds match its native effect") &&
              expect(numeric_parameter_value_supported(
                         tone_tilt, "gain_db", -6.0) &&
                         numeric_parameter_value_supported(
                             tone_tilt, "gain_db", 6.0),
                     "Tone Tilt editor accepts both inclusive bounds") &&
              expect(!numeric_parameter_value_supported(
                         tone_tilt, "gain_db", 6.1),
                     "Tone Tilt editor rejects values above its bound");
    tone_tilt.effect_id = "delay";
    ok = expect(!supported_parameter_range(tone_tilt, "gain_db").has_value(),
                "Tone Tilt gain is not exposed on unrelated stages") && ok;
    return ok;
}

bool test_supported_choice_parameters_are_editable() {
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::supported_choice_values;

    constexpr std::array<std::string_view, 9U> wah_voices{
        "custom", "classic-funk", "soft-soul", "fast-quack", "wide-sweep",
        "dark-vowel", "reverse-funk", "single-coils", "humbuckers"};
    constexpr std::array<std::string_view, 3U> filter_modes{
        "lowpass", "bandpass", "highpass"};
    constexpr std::array<std::string_view, 2U> wah_directions{"up", "down"};
    constexpr std::array<std::string_view, 3U> reverb_modes{
        "room", "plate", "large"};
    constexpr std::array<std::string_view, 3U> eq_layouts{
        "five", "seven", "ten"};
    constexpr std::array<std::string_view, 2U> bandwidth_modes{
        "constant", "variable"};
    constexpr std::array<std::string_view, 2U> outer_band_modes{
        "peaking", "shelving"};

    Stage wah;
    wah.effect_id = "envelope-wah";
    bool ok = expect(choices_equal(
                         supported_choice_values(wah, "voicing"), wah_voices),
                     "all documented project Wah voices are selectable") &&
              expect(choices_equal(
                         supported_choice_values(wah, "filter_mode"), filter_modes),
                     "Envelope Wah filter modes match the graph runtime") &&
              expect(choices_equal(
                         supported_choice_values(wah, "direction"), wah_directions),
                     "Envelope Wah directions match the graph runtime");
    wah.effect_id = "dattorro-reverb";
    ok = expect(choices_equal(
                    supported_choice_values(wah, "mode"), reverb_modes),
                "Dattorro modes match the graph runtime") && ok;
    wah.effect_id = "guitar-graphic-eq";
    ok = expect(choices_equal(
                    supported_choice_values(wah, "layout"), eq_layouts),
                "Graphic EQ layouts match the graph runtime") && ok;
    ok = expect(choices_equal(
                    supported_choice_values(wah, "bandwidth_mode"), bandwidth_modes),
                "Graphic EQ bandwidth modes match the graph runtime") && ok;
    ok = expect(choices_equal(
                    supported_choice_values(wah, "outer_band_mode"), outer_band_modes),
                "Graphic EQ outer-band modes match the graph runtime") && ok;
    ok = expect(supported_choice_values(wah, "unknown").empty(),
                "unsupported choice parameters stay unavailable") && ok;
    wah.effect_id = "clean-boost";
    ok = expect(supported_choice_values(wah, "voicing").empty(),
                "Envelope Wah choices are not exposed on another stage") && ok;
    return ok;
}

bool test_parameter_editor_rejects_out_of_range_values() {
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::choice_parameter_value_supported;
    using tabletfx::audio::preset_host::numeric_parameter_value_supported;

    Stage wah;
    wah.effect_id = "envelope-wah";
    bool ok = expect(numeric_parameter_value_supported(wah, "sensitivity", 0.0),
                     "numeric editor accepts the inclusive lower bound") &&
              expect(numeric_parameter_value_supported(wah, "sensitivity", 1.0),
                     "numeric editor accepts the inclusive upper bound") &&
              expect(!numeric_parameter_value_supported(wah, "sensitivity", -0.001),
                     "numeric editor rejects a value below its bound") &&
              expect(!numeric_parameter_value_supported(wah, "sensitivity", 1.001),
                     "numeric editor rejects a value above its bound") &&
              expect(!numeric_parameter_value_supported(
                         wah, "sensitivity",
                         std::numeric_limits<double>::quiet_NaN()),
                     "numeric editor rejects non-finite input") &&
              expect(choice_parameter_value_supported(
                         wah, "voicing", "reverse-funk"),
                     "choice editor accepts a graph-runtime voice") &&
              expect(!choice_parameter_value_supported(
                         wah, "voicing", "unknown-voice"),
                     "choice editor rejects an unsupported voice");
    wah.effect_id = "clean-boost";
    ok = expect(!choice_parameter_value_supported(
                    wah, "voicing", "reverse-funk"),
                "choice values are scoped to their effect") && ok;
    return ok;
}

bool test_multiband_profiles_apply_one_complete_scene_and_cycle() {
    using tabletfx::audio::preset::Parameter;
    using tabletfx::audio::preset::ParameterType;
    using tabletfx::audio::preset::PresetDocument;
    using tabletfx::audio::preset::Scene;
    using tabletfx::audio::preset::SceneOverride;
    using tabletfx::audio::preset::Stage;
    using tabletfx::audio::preset_host::cycle_multiband_compressor_profile;
    using tabletfx::audio::preset_host::multiband_profile_parameter_snapshot;
    using tabletfx::multiband_compressor_profiles::profile_at;

    const auto first = profile_at(0U);
    if (!expect(first.has_value(), "the neutral MBC profile is present")) {
        return false;
    }
    const auto neutral_parameters =
        multiband_profile_parameter_snapshot(first->parameters);
    const auto profile_value = [](const auto& parameters,
                                  const std::string_view id) -> const Parameter* {
        const auto found = std::find_if(
            parameters.begin(), parameters.end(),
            [id](const Parameter& value) { return value.id == id; });
        return found == parameters.end() ? nullptr : &*found;
    };
    const Parameter* crossover_slope =
        profile_value(neutral_parameters, "crossover_slope");
    const Parameter* detector = profile_value(neutral_parameters, "low_detector");
    const Parameter* band_muted = profile_value(neutral_parameters, "low_muted");
    const Parameter* bypass = profile_value(neutral_parameters, "bypass_mode");
    bool ok = expect(neutral_parameters.size() == 38U &&
                         crossover_slope != nullptr &&
                         crossover_slope->type == ParameterType::choice &&
                         std::get<std::string>(crossover_slope->value) ==
                             "24db-per-octave" &&
                         detector != nullptr &&
                         detector->type == ParameterType::choice &&
                         std::get<std::string>(detector->value) == "rms" &&
                         band_muted != nullptr &&
                         band_muted->type == ParameterType::boolean &&
                         !std::get<bool>(band_muted->value) &&
                         bypass != nullptr && bypass->type == ParameterType::choice &&
                         std::get<std::string>(bypass->value) == "thru",
                     "profile snapshot maps all 38 graph fields to typed saved values");
    PresetDocument document;
    document.id = "preset.mbc-profile-test";
    document.name = "MBC profile test";
    Stage mbc;
    mbc.id = "stage.mbc";
    mbc.effect_id = "multiband-compressor";
    mbc.effect_version = 2U;
    mbc.enabled = true;
    mbc.parameters.assign(neutral_parameters.begin(), neutral_parameters.end());
    Stage boost;
    boost.id = "stage.boost";
    boost.effect_id = "clean-boost";
    boost.parameters.push_back(Parameter{
        "gain_db", ParameterType::number, 6.0});
    document.stages = {mbc, boost};

    Scene active_scene;
    active_scene.id = "scene.live";
    active_scene.name = "Live";
    active_scene.overrides.push_back(SceneOverride{
        "stage.mbc", false,
        {Parameter{"mix", ParameterType::number, 0.5}}});
    active_scene.overrides.push_back(SceneOverride{
        "stage.boost", true,
        {Parameter{"gain_db", ParameterType::number, 12.0}}});
    Scene other_scene;
    other_scene.id = "scene.other";
    other_scene.name = "Other";
    other_scene.overrides.push_back(SceneOverride{
        "stage.boost", false,
        {Parameter{"gain_db", ParameterType::number, 3.0}}});
    document.scenes = {active_scene, other_scene};
    std::string error;
    if (!expect(tabletfx::audio::preset::validate(document, error),
                "MBC profile test document starts valid")) {
        return false;
    }

    const PresetDocument original = document;
    std::string selected_profile;
    ok = expect(cycle_multiband_compressor_profile(
                    document, "scene.live", selected_profile, error),
                "profile cycling applies a complete MBC snapshot") && ok;
    ok = expect(selected_profile == "neutral-default",
                "a custom scene starts cycling from the neutral project profile") && ok;
    ok = expect(document.stages == original.stages,
                "scene profile selection leaves base and non-MBC stages untouched") && ok;
    ok = expect(document.scenes[1] == original.scenes[1],
                "profile selection leaves every other scene untouched") && ok;
    const auto mbc_override = std::find_if(
        document.scenes[0].overrides.begin(), document.scenes[0].overrides.end(),
        [](const SceneOverride& value) { return value.stage_id == "stage.mbc"; });
    ok = expect(mbc_override != document.scenes[0].overrides.end() &&
                    mbc_override->enabled == std::optional<bool>{false} &&
                    mbc_override->parameters.size() == 38U,
                "profile selection writes all 38 fields while preserving scene bypass") && ok;
    ok = expect(document.scenes[0].overrides[1] == original.scenes[0].overrides[1],
                "profile selection preserves another stage override in the active scene") && ok;
    if (mbc_override != document.scenes[0].overrides.end()) {
        const auto mix = std::find_if(
            mbc_override->parameters.begin(), mbc_override->parameters.end(),
            [](const Parameter& value) { return value.id == "mix"; });
        ok = expect(mix != mbc_override->parameters.end() &&
                        std::get<double>(mix->value) == 1.0,
                    "the neutral profile resets the active scene's MBC mix") && ok;
    }

    ok = expect(cycle_multiband_compressor_profile(
                    document, "scene.live", selected_profile, error) &&
                    selected_profile == "low-anchor" &&
                    tabletfx::audio::preset::validate(document, error),
                "the next profile follows stable project-bank order and remains valid") && ok;
    const auto updated_mbc_override = std::find_if(
        document.scenes[0].overrides.begin(), document.scenes[0].overrides.end(),
        [](const SceneOverride& value) { return value.stage_id == "stage.mbc"; });
    if (updated_mbc_override != document.scenes[0].overrides.end()) {
        const auto crossover = profile_value(
            updated_mbc_override->parameters, "low_mid_crossover_hz");
        const auto low_ratio = profile_value(
            updated_mbc_override->parameters, "low_ratio");
        ok = expect(crossover != nullptr && std::get<double>(crossover->value) == 130.0 &&
                        low_ratio != nullptr && std::get<double>(low_ratio->value) == 3.0,
                    "the next stable profile maps its Low Anchor values into the scene") && ok;
    }

    const auto smooth_support = profile_at(5U);
    const auto bright_attack = profile_at(6U);
    if (!expect(smooth_support.has_value() && bright_attack.has_value(),
                "the decimal round-trip regression profiles are present")) {
        return false;
    }
    PresetDocument decimal_round_trip;
    decimal_round_trip.id = "preset.mbc-decimal-round-trip";
    decimal_round_trip.name = "MBC decimal round-trip";
    Stage rounded_mbc;
    rounded_mbc.id = "stage.mbc";
    rounded_mbc.effect_id = "multiband-compressor";
    rounded_mbc.effect_version = 2U;
    rounded_mbc.enabled = true;
    const auto smooth_support_parameters = multiband_profile_parameter_snapshot(
        smooth_support->parameters);
    rounded_mbc.parameters.assign(smooth_support_parameters.begin(),
                                  smooth_support_parameters.end());
    const auto rounded_mix = std::find_if(
        rounded_mbc.parameters.begin(), rounded_mbc.parameters.end(),
        [](const Parameter& value) { return value.id == "mix"; });
    if (!expect(rounded_mix != rounded_mbc.parameters.end(),
                "the saved MBC snapshot includes its mix value")) {
        return false;
    }
    // Simulate the JSON decimal 0.85. The DSP bank stores its float-rounded
    // equivalent, so exact double equality would miss the current profile.
    rounded_mix->value = 0.85;
    decimal_round_trip.stages.push_back(rounded_mbc);
    ok = expect(cycle_multiband_compressor_profile(
                    decimal_round_trip, {}, selected_profile, error) &&
                    selected_profile == bright_attack->id,
                "decimal round-trip values identify Smooth Support and cycle to Bright Attack") && ok;

    PresetDocument no_mbc = original;
    no_mbc.stages.pop_back();
    no_mbc.stages[0].effect_id = "clean-boost";
    const PresetDocument no_mbc_before = no_mbc;
    ok = expect(!cycle_multiband_compressor_profile(
                    no_mbc, {}, selected_profile, error) &&
                    no_mbc == no_mbc_before && !error.empty(),
                "a preset without exactly one MBC stage fails without mutation") && ok;

    PresetDocument duplicate_mbc = original;
    duplicate_mbc.stages.push_back(mbc);
    const PresetDocument duplicate_before = duplicate_mbc;
    ok = expect(!cycle_multiband_compressor_profile(
                    duplicate_mbc, {}, selected_profile, error) &&
                    duplicate_mbc == duplicate_before && !error.empty(),
                "a preset with multiple MBC stages fails without mutation") && ok;
    return ok;
}

bool test_injected_midi_short_messages_reach_bound_commands() {
    using namespace tabletfx::audio::midi;
    using tabletfx::audio::midi::windows_host::enqueue_winmm_packed_short_message;

    MidiControllerCore controller;
    BindingSet bindings;
    bool ok = expect(bindings.assign(make_binding(
                         Target::preset_slot(2U), MessageKind::program_change,
                         1U, 7U)) == BindingStatus::assigned,
                     "injected MIDI test configures a preset Program Change") &&
              expect(bindings.assign(make_binding(
                         Target::pedal(0U), MessageKind::control_change,
                         3U, 22U)) == BindingStatus::assigned,
                     "injected MIDI test configures a stage Control Change") &&
              expect(controller.commit_binding_set_after_persistence(
                         bindings, true),
                     "test bindings publish through the persisted-map path");

    constexpr std::uintptr_t program_change = 0x000007c0U;
    ok = expect(enqueue_winmm_packed_short_message(program_change, controller),
                "packed WinMM Program Change enters the queue") && ok;
    auto outcome = controller.process_next();
    ok = expect(outcome.kind == OutcomeKind::command &&
                    outcome.command.kind == CommandKind::recall_preset &&
                    outcome.command.target_id == 2U,
                "Program Change resolves to the configured zero-based preset slot") && ok;

    constexpr std::uintptr_t control_change = 0x007f16b2U;
    ok = expect(enqueue_winmm_packed_short_message(control_change, controller),
                "packed WinMM Control Change enters the queue") && ok;
    outcome = controller.process_next();
    ok = expect(outcome.kind == OutcomeKind::command &&
                    outcome.command.kind == CommandKind::toggle_pedal &&
                    outcome.command.target_id == 0U,
                "Control Change resolves to the zero-based stage position slot") && ok;

    constexpr std::uintptr_t note_on = 0x00643c92U;
    constexpr std::uintptr_t malformed_control = 0x008016b2U;
    ok = expect(!enqueue_winmm_packed_short_message(note_on, controller),
                "unsupported MIDI messages are filtered before enqueue") && ok;
    ok = expect(!enqueue_winmm_packed_short_message(malformed_control, controller),
                "out-of-range MIDI data bytes are filtered before enqueue") && ok;
    outcome = controller.process_next();
    ok = expect(outcome.kind == OutcomeKind::none,
                "filtered input cannot issue a command") && ok;
    return ok;
}

bool test_injected_midi_learn_persists_before_commit() {
    using namespace tabletfx::audio::midi;
    using tabletfx::audio::midi::windows_host::enqueue_winmm_packed_short_message;

    const auto unique = std::chrono::steady_clock::now()
                            .time_since_epoch().count();
    const auto path = std::filesystem::temp_directory_path() /
        ("multifx-windows-midi-learn-" + std::to_string(unique) + ".bin");
    struct Cleanup final {
        std::filesystem::path path;
        ~Cleanup() {
            std::error_code error;
            std::filesystem::remove(path, error);
        }
    } cleanup{path};

    MidiControllerCore controller;
    const auto target = Target::preset_slot(4U);
    bool ok = expect(controller.start_learning(target),
                     "Learn arms a configured preset-slot target");
    constexpr std::uintptr_t learned_pc = 0x00000bc4U;
    ok = expect(enqueue_winmm_packed_short_message(learned_pc, controller),
                "injected learned Program Change enters the queue") && ok;
    const auto candidate = controller.process_next();
    ok = expect(candidate.kind == OutcomeKind::learn_candidate &&
                    candidate.binding.target == target,
                "Learn proposes a candidate without mutating active bindings") && ok;
    ok = expect(controller.bindings().size() == 0U,
                "active map stays unchanged before persistence") && ok;

    const BindingSet pending = controller.pending_binding_set();
    const auto saved = save_midi_binding_document_file(path, pending);
    ok = expect(saved == BindingDocumentStatus::ok,
                "candidate binding document is atomically persisted") && ok;
    ok = expect(controller.resolve_learn(saved == BindingDocumentStatus::ok),
                "Learn commits only after successful persistence") && ok;

    BindingSet reloaded;
    const auto loaded = load_midi_binding_document_file(path, reloaded);
    ok = expect(loaded == BindingDocumentStatus::ok && reloaded.size() == 1U,
                "persisted Learn binding can be loaded as a complete map") && ok;
    MidiControllerCore restored;
    ok = expect(restored.commit_binding_set_after_persistence(reloaded, true),
                "reloaded binding map publishes to the controller") && ok;
    ok = expect(enqueue_winmm_packed_short_message(learned_pc, restored),
                "the learned PC reaches the restored controller") && ok;
    const auto recalled = restored.process_next();
    ok = expect(recalled.kind == OutcomeKind::command &&
                    recalled.command.kind == CommandKind::recall_preset &&
                    recalled.command.target_id == 4U,
                "persisted learned PC recalls its original slot") && ok;
    return ok;
}

bool test_midi_binding_reload_is_fail_closed() {
    using namespace tabletfx::audio::midi;
    using tabletfx::audio::midi::windows_host::BindingReloadStatus;
    using tabletfx::audio::midi::windows_host::reload_binding_document;

    const auto unique = std::chrono::steady_clock::now()
                            .time_since_epoch().count();
    const auto path = std::filesystem::temp_directory_path() /
        ("multifx-windows-midi-reload-" + std::to_string(unique) + ".bin");
    struct Cleanup final {
        std::filesystem::path path;
        ~Cleanup() {
            std::error_code error;
            std::filesystem::remove(path, error);
        }
    } cleanup{path};

    MidiControllerCore controller;
    BindingSet active;
    bool ok = expect(active.assign(make_binding(
                         Target::preset_slot(1U), MessageKind::program_change,
                         1U, 9U)) == BindingStatus::assigned,
                     "reload test prepares an existing preset binding") &&
              expect(controller.commit_binding_set_after_persistence(active, true),
                     "reload test publishes the original map");

    BindingSet replacement;
    ok = expect(replacement.assign(make_binding(
                         Target::pedal(3U), MessageKind::control_change,
                         2U, 40U)) == BindingStatus::assigned,
                "reload test prepares a replacement stage binding") && ok;
    ok = expect(save_midi_binding_document_file(path, replacement) ==
                    BindingDocumentStatus::ok,
                "reload test persists a valid replacement document") && ok;
    auto result = reload_binding_document(path, controller, false);
    ok = expect(result.status == BindingReloadStatus::reloaded &&
                    result.binding_count == 1U,
                "reload publishes a complete valid document") && ok;
    ok = expect(controller.bindings().find_target(Target::preset_slot(1U)) == nullptr &&
                    controller.bindings().find_target(Target::pedal(3U)) != nullptr,
                "successful reload atomically replaces the active map") && ok;

    {
        std::ofstream malformed(path, std::ios::binary | std::ios::trunc);
        malformed.put('x');
        ok = expect(malformed.good(), "reload test writes a malformed document") && ok;
    }
    result = reload_binding_document(path, controller, false);
    ok = expect(result.status == BindingReloadStatus::document_error &&
                    result.document_status == BindingDocumentStatus::malformed,
                "malformed reload is rejected") && ok;
    ok = expect(controller.bindings().find_target(Target::pedal(3U)) != nullptr,
                "malformed reload preserves the active map") && ok;

    ok = expect(controller.start_learning(Target::preset_slot(4U)),
                "reload test starts Learn before trying a reload") && ok;
    result = reload_binding_document(path, controller, true);
    ok = expect(result.status == BindingReloadStatus::learning_active,
                "reload is refused while Learn is armed") && ok;
    ok = expect(controller.bindings().find_target(Target::pedal(3U)) != nullptr,
                "refused in-session reload preserves bindings during Learn") && ok;
    controller.cancel_learning();

    std::error_code remove_error;
    const bool removed = std::filesystem::remove(path, remove_error);
    ok = expect(removed && !remove_error,
                "reload test removes its temporary document before missing-file case") && ok;
    result = reload_binding_document(path, controller, false);
    ok = expect(result.status == BindingReloadStatus::document_error &&
                    result.document_status == BindingDocumentStatus::file_not_found,
                "missing reload file is reported without clearing bindings") && ok;
    ok = expect(controller.bindings().find_target(Target::pedal(3U)) != nullptr,
                "missing-file reload preserves the active map") && ok;
    return ok;
}

} // namespace

int main() {
    if (!test_preset_root_uses_the_preset_file_parent() ||
        !test_asset_bearing_save_as_stays_in_the_same_root() ||
        !test_asset_free_save_as_can_change_directories() ||
        !test_nam_input_compensation_is_an_editable_preset_parameter() ||
        !test_envelope_wah_numeric_parameters_are_editable() ||
        !test_tone_tilt_gain_is_editable_in_windows_presets() ||
        !test_supported_choice_parameters_are_editable() ||
        !test_parameter_editor_rejects_out_of_range_values() ||
        !test_multiband_profiles_apply_one_complete_scene_and_cycle() ||
        !test_injected_midi_short_messages_reach_bound_commands() ||
        !test_injected_midi_learn_persists_before_commit() ||
        !test_midi_binding_reload_is_fail_closed()) {
        return 1;
    }
    std::cout << "Windows preset host support tests passed (12/12)\n";
    return 0;
}
