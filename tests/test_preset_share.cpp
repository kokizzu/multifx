#include "tabletfx/audio/preset_share.hpp"
#include "preset_instrument_fixtures.hpp"

#include <filesystem>
#include <iostream>
#include <string>
#include <string_view>
#include <system_error>
#include <vector>

namespace {

using namespace tabletfx::audio::preset;

int failures = 0;

void expect(const bool condition, const std::string_view message) {
    if (condition) return;
    ++failures;
    std::cerr << "FAIL: " << message << '\n';
}

PresetDocument shareable_document() {
    PresetDocument document;
    document.id = "private.preset-id";
    document.name = "Private rehearsal name";
    document.routing.input_layout = ChannelLayout::mono;
    document.routing.output_layout = ChannelLayout::stereo;
    Stage stage;
    stage.id = "stage.private-id";
    stage.effect_id = "clean-boost";
    stage.enabled = true;
    stage.parameters.push_back(
        Parameter{"level", ParameterType::number, 3.5});
    document.stages.push_back(stage);
    Scene scene;
    scene.id = "scene.private-id";
    scene.name = "Private chorus scene";
    scene.overrides.push_back(
        SceneOverride{stage.id, false,
                      {Parameter{"level", ParameterType::number, 2.0}}});
    document.scenes.push_back(scene);
    return document;
}

void test_round_trip_sanitizes_private_names_and_ids() {
    const auto source = shareable_document();
    std::string text;
    std::string error;
    const bool encoded = tabletfx::audio::preset_share::serialize(source, text,
                                                                 error);
    if (!encoded) std::cerr << "share serialization diagnostic: " << error << '\n';
    expect(encoded,
           "a supported preset serializes to a portable share");
    expect(text.find("private.preset-id") == std::string::npos &&
               text.find("Private rehearsal name") == std::string::npos &&
               text.find("stage.private-id") == std::string::npos &&
               text.find("Private chorus scene") == std::string::npos,
           "share output omits original preset, stage, and scene names and IDs");
    expect(text.find("multifx.preset-share") != std::string::npos,
           "share output uses the project-owned portable format");

    PresetDocument imported;
    const bool decoded = tabletfx::audio::preset_share::parse(text, imported,
                                                              error);
    if (!decoded) std::cerr << "share parse diagnostic: " << error << '\n';
    expect(decoded,
           "a generated portable share parses");
    expect(imported.id == "shared-preset" && imported.name == "Shared preset",
           "preset identity is sanitized after import");
    expect(imported.stages.size() == 1U &&
               imported.stages.front().id == "stage-1" &&
               imported.scenes.size() == 1U &&
               imported.scenes.front().id == "scene-1" &&
               imported.scenes.front().name == "Scene 1" &&
               imported.scenes.front().overrides.front().stage_id == "stage-1",
           "stage and scene identities and references are remapped consistently");
    expect(imported.stages.size() == 1U && source.stages.size() == 1U &&
               imported.stages.front().parameters == source.stages.front().parameters,
           "supported effect parameters survive the share round trip");

    auto older_in_memory = source;
    older_in_memory.schema_version = 10U;
    std::string normalized_text;
    expect(tabletfx::audio::preset_share::serialize(
               older_in_memory, normalized_text, error),
           "an in-memory older document is normalized before export");
    expect(normalized_text.find("\"preset_schema_version\": " + std::to_string(kCurrentSchemaVersion)) !=
               std::string::npos,
           "share dependencies match the current schema written by native serialization");
}

void check_drive_share(std::string id, std::vector<Parameter> parameters, Parameter edit) {
    auto source = shareable_document();
    auto& stage = source.stages.front();
    stage.effect_id = id;
    stage.parameters = parameters;
    source.scenes.front().overrides.front().parameters = {edit};
    std::string text, error;
    PresetDocument imported;
    expect(tabletfx::audio::preset_share::serialize(source, text, error) &&
           tabletfx::audio::preset_share::parse(text, imported, error) &&
           imported.stages.size() == 1U && imported.scenes.size() == 1U &&
           imported.stages.front().effect_id == stage.effect_id &&
           imported.stages.front().parameters == stage.parameters &&
           imported.scenes.front().overrides.size() == 1U &&
           imported.scenes.front().overrides.front().parameters ==
               source.scenes.front().overrides.front().parameters,
           "Drive settings and scene edits survive sharing");
}

void test_overdrive_share() {
    auto source = shareable_document();
    Stage treble;
    treble.id = "stage.treble";
    treble.effect_id = "treble-booster";
    treble.parameters = {{"cutoff_hz", ParameterType::number, 850.0},
                         {"boost_db", ParameterType::number, 9.0},
                         {"level_db", ParameterType::number, -4.0},
                         {"mix", ParameterType::number, 0.65},
                         {"smoothing_ms", ParameterType::number, 15.0}};
    source.stages.push_back(fixtures::pick_burst_stage());
    source.stages.push_back(treble);
    std::string text, error;
    expect(tabletfx::audio::preset_share::serialize(source, text, error),
           "Treble Booster can follow another extra stage");
    std::swap(source.stages.front(), source.stages.back());
    expect(!tabletfx::audio::preset_share::serialize(source, text, error),
           "Pipeline effects cannot follow Treble Booster");
    check_drive_share("mice-distortion", {
        {"distortion", ParameterType::number, 0.6},
        {"filter", ParameterType::number, 0.4},
        {"volume_db", ParameterType::number, -6.0},
        {"mix", ParameterType::number, 0.65},
        {"smoothing_ms", ParameterType::number, 15.0}},
        {"filter", ParameterType::number, 0.1});
    check_drive_share("three-stage-distortion", {
        {"drive", ParameterType::number, 0.62},
        {"drive_2", ParameterType::number, 0.71},
        {"bass_db", ParameterType::number, -2.0},
        {"mid_db", ParameterType::number, 4.5},
        {"treble_db", ParameterType::number, 1.2},
        {"bright_1", ParameterType::number, 1.0},
        {"bright_2", ParameterType::number, 0.0},
        {"level_db", ParameterType::number, -3.5}},
        {"mid_db", ParameterType::number, 6.0});
    check_drive_share("manual-thru-zero-flanger", {
        {"minimum_time_ms", ParameterType::number, 0.34},
        {"maximum_time_ms", ParameterType::number, 8.0},
        {"manual", ParameterType::number, 6.25},
        {"dry_delay_position", ParameterType::number, 0.5},
        {"feedback_percent", ParameterType::number, -25.0},
        {"phase_reverse", ParameterType::number, 2.0},
        {"mix", ParameterType::number, 0.65},
        {"smoothing_ms", ParameterType::number, 15.0},
        {"mode", ParameterType::number, 1.0},
        {"lfo_rate_hz", ParameterType::number, 1.25},
        {"lfo_depth", ParameterType::number, 7.5},
        {"lfo_waveform", ParameterType::number, 1.0},
        {"lfo_phase_degrees", ParameterType::number, 90.0},
        {"vco_response", ParameterType::number, 2.0},
        {"vco_exponent", ParameterType::number, 1.5},
        {"lfo_high_cut_hz", ParameterType::number, 25.0},
        {"lfo_bypass_reset", ParameterType::number, 1.0},
        {"auto_depth", ParameterType::number, 2.0},
        {"bass_focus_amount", ParameterType::number, 0.35},
        {"lfo_quantize_steps", ParameterType::number, 8.0},
        {"tempo_sync", ParameterType::number, 1.0},
        {"tempo_bpm", ParameterType::number, 90.0},
        {"tap_division", ParameterType::number, 7.0},
        {"lfo1_sync", ParameterType::number, 0.0}},
        {"manual", ParameterType::number, 8.5});
    check_drive_share("octobot", {
        {"direct", ParameterType::number, 0.65},
        {"down", ParameterType::number, 0.20},
        {"sizzle", ParameterType::number, 0.25}},
        {"down", ParameterType::number, 0.42});
    check_drive_share("tape-echo", {
        {"time_mode", ParameterType::number, 1.0},
        {"time_ms", ParameterType::number, 523.0},
        {"tempo_bpm", ParameterType::number, 137.0},
        {"tap_division", ParameterType::number, 7.0},
        {"feedback", ParameterType::number, 0.43},
        {"mix", ParameterType::number, 0.61},
        {"record_level", ParameterType::number, 0.47},
        {"tape_bias", ParameterType::number, 0.62},
        {"tape_noise", ParameterType::number, 0.13},
        {"wow_flutter", ParameterType::number, 0.38},
        {"spillover", ParameterType::number, 1.0},
        {"independent_stereo_times", ParameterType::number, 1.0},
        {"left_time_ms", ParameterType::number, 411.0},
        {"right_time_ms", ParameterType::number, 733.0},
        {"left_tap_division", ParameterType::number, 6.0},
        {"right_tap_division", ParameterType::number, 9.0}},
        {"right_time_ms", ParameterType::number, 899.0});
    check_drive_share("octave-fuzz", {
        {"boost", ParameterType::number, 0.67},
        {"volume", ParameterType::number, 1.35},
        {"octave_switch", ParameterType::number, 0.0}},
        {"boost", ParameterType::number, 0.82});
    check_drive_share("transparent-overdrive", {
        {"drive", ParameterType::number, 0.15},
        {"level_db", ParameterType::number, -3.0},
        {"mix", ParameterType::number, 0.35}},
        {"drive", ParameterType::number, 0.5});
    check_drive_share("mid-focused-overdrive", {
        {"drive", ParameterType::number, 0.18},
        {"mid_boost_db", ParameterType::number, 6.0},
        {"level_db", ParameterType::number, -4.0},
        {"mix", ParameterType::number, 0.4}},
        {"drive", ParameterType::number, 0.48});
    check_drive_share("high-gain-distortion", {
        {"drive", ParameterType::number, 0.75},
        {"pre_low_cut_hz", ParameterType::number, 100.0},
        {"pre_high_cut_hz", ParameterType::number, 9000.0},
        {"post_tone_hz", ParameterType::number, 5200.0},
        {"level_db", ParameterType::number, -9.0},
        {"mix", ParameterType::number, 1.0}},
        {"drive", ParameterType::number, 0.8});
    check_drive_share("round-fuzz", {
        {"fuzz", ParameterType::number, 0.55},
        {"level_db", ParameterType::number, -6.0},
        {"mix", ParameterType::number, 0.85}},
        {"fuzz", ParameterType::number, 0.7});
    check_drive_share("soft-drive", {
        {"drive", ParameterType::number, 3.0}},
        {"drive", ParameterType::number, 4.0});
}

void test_celestial_reverb_share() {
    check_drive_share("celestial-reverb", {
        {"mix", ParameterType::number, 0.55},
        {"decay_seconds", ParameterType::number, 4.35},
        {"pitch_1_semitones", ParameterType::number, -11.5},
        {"pitch_2_semitones", ParameterType::number, 7.5},
        {"pitch_decay_seconds", ParameterType::number, 3.65},
        {"high_cut_hz", ParameterType::number, 7300.0},
        {"blend", ParameterType::number, 0.6},
        {"spillover", ParameterType::number, 1.0}},
        {"pitch_1_semitones", ParameterType::number, 0.0});
}

void test_v2_browser_share_is_accepted() {
    constexpr std::string_view text = R"json({
      "format":"multifx.preset-share",
      "share_schema_version":1,
      "dependencies":{"preset_schema_version":2,"effects":[],"external_assets":[],"controllers":[]},
      "preset":{"format":"multifx.preset","schema_version":2,"id":"shared-preset","name":"Shared preset","revision":1,
        "routing":{"mode":"serial","input_layout":"mono","output_layout":"stereo"},
        "tempo":{"bpm":120,"sync":false},"quality":{"profile":"balanced","oversampling":1},
        "stages":[],"assets":[],"controllers":[],"scenes":[]}
    })json";
    PresetDocument imported;
    std::string error;
    expect(tabletfx::audio::preset_share::parse(text, imported, error),
           "an older browser share schema remains importable");
    expect(imported.schema_version == kCurrentSchemaVersion &&
               imported.stages.empty(),
           "native import migrates supported browser schemas to the current preset schema");
}

void test_invalid_share_is_rejected_without_mutating_output() {
    auto sentinel = shareable_document();
    sentinel.name = "keep current document";
    const auto before = sentinel;
    std::string valid;
    std::string error;
    expect(tabletfx::audio::preset_share::serialize(
               shareable_document(), valid, error),
           "test share fixture serializes");

    std::string mismatched = valid;
    const auto field = "\"preset_schema_version\": " + std::to_string(kCurrentSchemaVersion);
    const auto dependency = mismatched.find(field);
    expect(dependency != std::string::npos, "dependency mutation found its target");
    if (dependency != std::string::npos) {
        mismatched.replace(dependency,
                           field.size(),
                           "\"preset_schema_version\": 10");
    }
    expect(!tabletfx::audio::preset_share::parse(mismatched, sentinel, error),
           "dependency mismatch is rejected");
    expect(sentinel == before,
           "rejected share leaves the caller's document untouched");

    const std::string duplicate =
        R"json({"format":"multifx.preset-share","format":"multifx.preset-share"})json";
    expect(!tabletfx::audio::preset_share::parse(duplicate, sentinel, error),
           "duplicate JSON object keys are rejected");
    expect(!tabletfx::audio::preset_share::parse(
               std::string(1024U * 1024U + 1U, ' '), sentinel, error),
           "shares over 1 MiB are rejected before parsing");
}

void test_browser_instrument_share() {
    auto source = shareable_document();
    auto& tilt = source.stages.front();
    tilt.effect_id = "tone-tilt";
    tilt.parameters = {{"gain_db", ParameterType::number, -3.0}};
    source.scenes.front().overrides.front().parameters = {
        {"gain_db", ParameterType::number, 6.0}};
    source.stages.push_back(fixtures::mono_guitar_synth_stage());
    source.stages.push_back(fixtures::pick_burst_stage());
    source.stages.push_back(fixtures::bass_attack_softener_stage());
    source.scenes.front().overrides.push_back({
        source.stages[1].id, true, {{"arpeggiator_enabled", ParameterType::boolean, false}}});
    std::string text, error;
    for (auto version : {1U, 2U}) {
        source.stages[1].effect_version = version;
        if (version == 2U) source.stages[1].parameters.front().value = std::string("organ");
        PresetDocument imported;
        if (!tabletfx::audio::preset_share::serialize(source, text, error) ||
            !tabletfx::audio::preset_share::parse(text, imported, error)) {
            expect(false, error);
            continue;
        }
        auto expected = source;
        expected.id = "shared-preset";
        expected.name = "Shared preset";
        for (std::size_t i = 0; i < expected.stages.size(); ++i)
            expected.stages[i].id = "stage-" + std::to_string(i + 1);
        auto& scene = expected.scenes.front();
        scene.id = "scene-1";
        scene.name = "Scene 1";
        scene.overrides[0].stage_id = "stage-1";
        scene.overrides[1].stage_id = "stage-2";
        expect(imported == expected, "Browser order, synth, bypass and scene values round trip");
    }
    auto fm_v3 = source;
    fm_v3.stages[1] = fixtures::mono_guitar_synth_v3_stage();
    fm_v3.scenes.front().overrides[1].parameters = {
        {"fm_algorithm", ParameterType::choice, std::string{"routing-12"}},
        {"fm_op4_feedback", ParameterType::number, 0.5}};
    PresetDocument imported_fm;
    auto expected_fm = fm_v3;
    expected_fm.id = "shared-preset";
    expected_fm.name = "Shared preset";
    for (std::size_t i = 0; i < expected_fm.stages.size(); ++i)
        expected_fm.stages[i].id = "stage-" + std::to_string(i + 1);
    expected_fm.scenes.front().id = "scene-1";
    expected_fm.scenes.front().name = "Scene 1";
    expected_fm.scenes.front().overrides[0].stage_id = "stage-1";
    expected_fm.scenes.front().overrides[1].stage_id = "stage-2";
    expect(tabletfx::audio::preset_share::serialize(fm_v3, text, error) &&
               tabletfx::audio::preset_share::parse(text, imported_fm, error) &&
               imported_fm == expected_fm,
           "Browser share preserves Mono Guitar Synth v3 routing and operator controls");
    auto bad = source;
    std::swap(bad.stages[1], bad.stages[2]);
    expect(!tabletfx::audio::preset_share::serialize(bad, text, error), "Reject cross-pass order");
    bad = source;
    bad.stages.back() = fixtures::pick_burst_stage();
    bad.stages.back().id = "other-pick";
    expect(!tabletfx::audio::preset_share::serialize(bad, text, error), "Reject duplicate effects");
    bad = source;
    bad.stages.front().parameters.front().value = -6.1;
    expect(!tabletfx::audio::preset_share::serialize(bad, text, error), "Reject unsafe tilt base");
    bad = source;
    bad.scenes.front().overrides.front().parameters.front().value = 6.1;
    expect(!tabletfx::audio::preset_share::serialize(bad, text, error), "Reject unsafe tilt scene");
}

void test_unsupported_graph_features_are_rejected() {
    std::string text;
    std::string error;
    auto unsupported = shareable_document();
    unsupported.scenes.clear();
    unsupported.stages.front().effect_id = "unknown-effect";
    unsupported.stages.front().parameters = {
        Parameter{"gain_db", ParameterType::number, 0.0}};
    expect(!tabletfx::audio::preset_share::serialize(unsupported, text, error),
           "effects outside the browser share allowlist are rejected");

    auto integer_parameter = shareable_document();
    integer_parameter.stages.front().parameters = {
        Parameter{"level", ParameterType::integer, std::int64_t{4}}};
    expect(!tabletfx::audio::preset_share::serialize(
               integer_parameter, text, error),
           "integer parameter types outside the browser share contract are rejected");

    auto controlled = shareable_document();
    controlled.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.private-id", "level",
        0.0, 1.0, ControllerCurve::linear, false});
    expect(!tabletfx::audio::preset_share::serialize(controlled, text, error),
           "controller assignments are rejected rather than shared");

    auto asset_backed = shareable_document();
    asset_backed.stages.front().effect_id = "nam-amp";
    asset_backed.stages.front().parameters = {
        Parameter{"model", ParameterType::asset, std::string{"asset.model"}},
        Parameter{"input_compensation_db", ParameterType::number, 0.0},
        Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0}};
    asset_backed.assets.push_back(AssetRef{
        "asset.model", AssetKind::nam_model, "models/model.nam",
        std::string(64U, 'a'),
        AssetProvenance{"local test", "test license", "test attribution"}});
    expect(!tabletfx::audio::preset_share::serialize(asset_backed, text, error),
           "external model assets are rejected rather than embedded or referenced");
}

void test_cabinet_fir_share() {
    std::string text, error;
    auto custom_fir = shareable_document();
    custom_fir.scenes.front().overrides.front().enabled = true;
    custom_fir.scenes.front().overrides.front().parameters = {
        {"custom_cabinet_ir_enabled", ParameterType::boolean, true}};
    custom_fir.stages.front().effect_id = "three-band-drive";
    custom_fir.stages.front().effect_version = 2U;
    custom_fir.stages.front().parameters = {
        Parameter{"low_mid_crossover_hz", ParameterType::number, 180.0},
        Parameter{"mid_high_crossover_hz", ParameterType::number, 2500.0},
        Parameter{"mid_drive", ParameterType::number, 0.0},
        Parameter{"high_drive", ParameterType::number, 0.0},
        Parameter{"low_level_db", ParameterType::number, 0.0},
        Parameter{"mid_level_db", ParameterType::number, 0.0},
        Parameter{"high_level_db", ParameterType::number, 0.0},
        Parameter{"low_mute", ParameterType::boolean, false},
        Parameter{"mid_mute", ParameterType::boolean, false},
        Parameter{"high_mute", ParameterType::boolean, false},
        Parameter{"low_solo", ParameterType::boolean, false},
        Parameter{"mid_solo", ParameterType::boolean, false},
        Parameter{"high_solo", ParameterType::boolean, false},
        Parameter{"mid_character", ParameterType::choice, std::string("soft")},
        Parameter{"high_character", ParameterType::choice, std::string("soft")},
        Parameter{"oversampling_4x", ParameterType::boolean, false},
        Parameter{"post_eq_80_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_180_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_400_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_800_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_1600_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_3000_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_5000_hz_db", ParameterType::number, 0.0},
        Parameter{"custom_cabinet_ir_enabled", ParameterType::boolean, false}};
    custom_fir.stages.front().cabinet_fir_coefficients = {0.75F, 0.125F};
    custom_fir.stages.front().cabinet_fir_sample_rate_hz = 48000U;
    expect(validate(custom_fir, error), "The FIR fixture is a valid native preset");
    auto& stage = custom_fir.stages.front();
    stage.cabinet_fir_coefficients.resize(512U);
    stage.cabinet_fir_coefficients.back() = -0.0625F;
    PresetDocument imported;
    expect(tabletfx::audio::preset_share::serialize(custom_fir, text, error) &&
           tabletfx::audio::preset_share::parse(text, imported, error) &&
           imported.stages.size() == 1U && imported.stages.front().effect_version == 2U &&
           imported.stages.front().cabinet_fir_coefficients == stage.cabinet_fir_coefficients &&
           imported.stages.front().cabinet_fir_sample_rate_hz == 48000U &&
           imported.stages.front().parameters == stage.parameters &&
           imported.scenes.size() == 1U && imported.scenes.front().overrides.size() == 1U &&
           imported.scenes.front().overrides.front().parameters ==
               custom_fir.scenes.front().overrides.front().parameters,
           "FIR taps, rate and independent scene enable survive sharing");
    stage.cabinet_fir_coefficients.push_back(0.0F);
    expect(!tabletfx::audio::preset_share::serialize(custom_fir, text, error),
           "Reject 513 taps");
    stage.cabinet_fir_coefficients = {16.1F};
    expect(!tabletfx::audio::preset_share::serialize(custom_fir, text, error),
           "Reject out-of-range taps");
    stage.cabinet_fir_coefficients = {1.0F};
    stage.cabinet_fir_sample_rate_hz = 0U;
    expect(!tabletfx::audio::preset_share::serialize(custom_fir, text, error),
           "Reject missing rate");
    stage.cabinet_fir_coefficients.clear();
    expect(!tabletfx::audio::preset_share::serialize(custom_fir, text, error),
           "Reject scene enabling an empty FIR");
}

void test_file_import_export_and_source_protection() {
    const auto nonce = std::filesystem::file_time_type::clock::now()
                           .time_since_epoch()
                           .count();
    const auto directory = std::filesystem::temp_directory_path() /
        ("tabletfx-preset-share-test-" + std::to_string(nonce));
    std::error_code filesystem_error;
    expect(std::filesystem::create_directory(directory, filesystem_error) &&
               !filesystem_error,
           "temporary share test directory is created");
    if (filesystem_error) return;

    const auto source = directory / "source.preset.json";
    const auto share = directory / "preset-share.json";
    const auto imported = directory / "imported.preset.json";
    const auto document = shareable_document();
    std::string error;
    expect(save_atomic(source, document, nullptr, error),
           "source preset fixture is saved");
    expect(tabletfx::audio::preset_share::export_file(source, share, error),
           "native share export succeeds without audio-device startup");
    expect(tabletfx::audio::preset_share::import_file(share, imported, error),
           "native share import writes a separate preset");
    PresetDocument loaded;
    expect(load_file(imported, loaded, error) &&
               loaded.id == "shared-preset" && loaded.name == "Shared preset",
           "imported preset is loadable and anonymized");
    expect(!tabletfx::audio::preset_share::export_file(source, source, error),
           "share export cannot overwrite its source preset");
    expect(!tabletfx::audio::preset_share::import_file(share, share, error),
           "share import cannot overwrite its source share file");

    std::filesystem::remove_all(directory, filesystem_error);
    expect(!filesystem_error, "only the owned temporary test directory is removed");
}

} // namespace

int main() {
    test_round_trip_sanitizes_private_names_and_ids();
    test_overdrive_share();
    test_celestial_reverb_share();
    test_browser_instrument_share();
    test_v2_browser_share_is_accepted();
    test_invalid_share_is_rejected_without_mutating_output();
    test_unsupported_graph_features_are_rejected();
    test_cabinet_fir_share();
    test_file_import_export_and_source_protection();
    if (failures != 0) {
        std::cerr << failures << " preset-share checks failed\n";
        return 1;
    }
    std::cout << "All portable preset-share tests passed\n";
    return 0;
}
