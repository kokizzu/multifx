#include "tabletfx/audio/preset_document.hpp"

#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>

namespace {

using namespace tabletfx::audio::preset;

int failures = 0;

void expect(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

bool parse_with_diagnostic(std::string_view json, PresetDocument& document,
                           std::string& error, std::string_view message) {
    const bool parsed = parse(json, document, error);
    if (!parsed) {
        std::cerr << "DETAIL: " << message << ": " << error << '\n';
    }
    expect(parsed, message);
    return parsed;
}

bool load_with_diagnostic(const std::filesystem::path& path,
                          PresetDocument& document, std::string& error,
                          std::string_view message) {
    const bool loaded = load_file(path, document, error);
    if (!loaded) {
        std::cerr << "DETAIL: " << message << ": " << error << '\n';
    }
    expect(loaded, message);
    return loaded;
}

PresetDocument minimal_document() {
    PresetDocument document;
    document.id = "preset.clean-tone";
    document.name = "Clean tone";
    document.revision = 1U;
    document.routing.input_layout = ChannelLayout::mono;
    document.routing.output_layout = ChannelLayout::stereo;
    document.tempo = {120.0, false};
    document.quality = {QualityProfile::balanced, 1U};

    Stage stage;
    stage.id = "stage.gain";
    stage.effect_id = "clean-boost";
    stage.effect_version = 1U;
    stage.enabled = false;
    stage.parameters.push_back(
        Parameter{"level", ParameterType::number, 0.0});
    document.stages.push_back(std::move(stage));
    return document;
}

void test_deterministic_round_trip_and_empty_preset() {
    auto document = minimal_document();
    std::string first;
    std::string second;
    std::string error;
    expect(serialize(document, first, error), "valid preset serializes");
    expect(serialize(document, second, error), "same preset serializes twice");
    expect(first == second, "serialization is byte-for-byte deterministic");

    PresetDocument decoded;
    parse_with_diagnostic(first, decoded, error, "serialized preset parses");
    expect(decoded == document, "versioned preset round-trips exactly");
    expect(decoded.scenes.empty(), "a dry preset may have no scenes");
}

void test_legacy_v1_migration() {
    constexpr std::string_view legacy = R"json({
      "format":"multifx.preset",
      "schema_version":1,
      "id":"preset.legacy",
      "name":"Legacy",
      "revision":2,
      "routing":{"mode":"serial","input_layout":"mono","output_layout":"stereo"},
      "tempo":{"bpm":120,"sync":false},
      "quality":{"profile":"balanced","oversampling":1},
      "stages":[]
    })json";

    PresetDocument migrated;
    std::string error;
    parse_with_diagnostic(legacy, migrated, error, "v1 preset migrates");
    expect(migrated.schema_version == kCurrentSchemaVersion,
           "migration writes the current schema version");
    expect(migrated.assets.empty() && migrated.controllers.empty() &&
               migrated.scenes.empty(),
           "v1 migration defaults v2 collections without inventing values");

    std::string current;
    expect(serialize(migrated, current, error), "migrated preset serializes as v2");
    PresetDocument round_trip;
    parse_with_diagnostic(current, round_trip, error,
                          "migrated v2 preset reparses");
    expect(round_trip == migrated, "migration result is deterministic on round-trip");
}

void test_stage_and_collection_bounds() {
    auto document = minimal_document();
    document.stages.clear();
    for (std::size_t index = 0; index < kMaxStages; ++index) {
        Stage stage;
        stage.id = "stage.s" + std::to_string(index);
        stage.effect_id = "effect.test";
        stage.effect_version = 1U;
        document.stages.push_back(std::move(stage));
    }
    std::string error;
    expect(validate(document, error), "13 ordered stages are accepted");
    document.stages.push_back(Stage{"stage.too-many", "effect.test", 1U});
    expect(!validate(document, error), "14 stages are rejected");

    document = minimal_document();
    document.stages.front().parameters.clear();
    for (std::size_t index = 0; index < kMaxParametersPerStage; ++index) {
        document.stages.front().parameters.push_back(Parameter{
            "p" + std::to_string(index), ParameterType::integer,
            static_cast<std::int64_t>(index)});
    }
    expect(validate(document, error), "parameter count at its bound is accepted");
    document.stages.front().parameters.push_back(
        Parameter{"too-many", ParameterType::boolean, true});
    expect(!validate(document, error), "excess parameters are rejected");
}

void test_asset_path_hash_and_provenance() {
    auto document = minimal_document();
    const std::string digest(64U, 'a');
    document.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, "Models/capture.nam", digest,
        AssetProvenance{"user import", "user supplied", "local owner"}});
    document.stages.front().parameters.push_back(
        Parameter{"model", ParameterType::asset, std::string{"asset.capture"}});
    std::string error;
    expect(validate(document, error), "safe relative asset reference validates");

    const std::array<std::string, 9> unsafe_paths{
        "/etc/passwd", "../capture.nam", "Models/../capture.nam",
        "Models\\capture.nam", "C:/Models/capture.nam", "//server/share/x",
        "Models//capture.nam", "Models/CON.nam", "Models/trailing./capture.nam"};
    for (const auto& path : unsafe_paths) {
        auto invalid = document;
        invalid.assets.front().relative_path = path;
        expect(!validate(invalid, error), "unsafe asset path is rejected");
    }

    auto invalid_hash = document;
    invalid_hash.assets.front().sha256 = "not-a-sha256";
    expect(!validate(invalid_hash, error), "malformed asset digest is rejected");

    auto invalid_provenance = document;
    invalid_provenance.assets.front().provenance.license.clear();
    expect(!validate(invalid_provenance, error), "missing asset license provenance is rejected");
}

void test_scene_and_controller_references() {
    auto document = minimal_document();
    document.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.gain", "level",
        -12.0, 12.0, ControllerCurve::linear, false});
    Scene scene;
    scene.id = "scene.boosted";
    scene.name = "Boosted";
    scene.overrides.push_back(SceneOverride{
        "stage.gain", true,
        {Parameter{"level", ParameterType::number, 6.0}}});
    document.scenes.push_back(std::move(scene));

    std::string error;
    expect(validate(document, error), "scene and controller references validate");

    auto missing_stage = document;
    missing_stage.scenes.front().overrides.front().stage_id = "missing";
    expect(!validate(missing_stage, error), "unknown scene stage is rejected");

    auto mismatched_type = document;
    mismatched_type.scenes.front().overrides.front().parameters.front().type =
        ParameterType::integer;
    mismatched_type.scenes.front().overrides.front().parameters.front().value =
        std::int64_t{6};
    expect(!validate(mismatched_type, error),
           "scene override type must match the base parameter type");

    auto bad_controller = document;
    bad_controller.controllers.front().minimum = 20.0;
    bad_controller.controllers.front().maximum = 10.0;
    expect(!validate(bad_controller, error), "inverted controller range is rejected");
}

void test_invalid_values_and_json_limits() {
    auto document = minimal_document();
    document.stages.front().parameters.front().value =
        std::numeric_limits<double>::infinity();
    std::string error;
    expect(!validate(document, error), "nonfinite parameter value is rejected");

    document = minimal_document();
    document.stages.front().parameters.front().type = ParameterType::boolean;
    expect(!validate(document, error), "typed parameter storage mismatch is rejected");

    PresetDocument decoded;
    expect(!parse(R"json({"outer":{"key":1,"key":2}})json", decoded, error),
           "duplicate nested JSON object keys are rejected");
    expect(error.find("duplicate JSON object key") != std::string::npos,
           "duplicate-key rejection comes from the duplicate-key guard");
    expect(!parse("NaN", decoded, error), "non-JSON nonfinite literal is rejected");
    expect(!parse(std::string(kMaxDocumentBytes + 1U, ' '), decoded, error),
           "oversized preset is rejected before parsing");

    std::string deeply_nested(kMaxJsonDepth + 1U, '[');
    deeply_nested.append(kMaxJsonDepth + 1U, ']');
    expect(!parse(deeply_nested, decoded, error), "excessive JSON nesting is rejected");

    auto invalid_id = minimal_document();
    invalid_id.id = "../preset";
    expect(!validate(invalid_id, error), "unstable or path-like IDs are rejected");
}

void test_atomic_save_backup_and_load() {
    const auto nonce = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto directory = std::filesystem::temp_directory_path() /
        ("tabletfx-preset-document-test-" + std::to_string(nonce));
    std::error_code fs_error;
    const bool created = std::filesystem::create_directory(directory, fs_error);
    expect(created && !fs_error, "temporary preset test directory is created");
    if (!created || fs_error) return;

    PresetDocument loaded;
    std::string error;
    expect(!load_file(directory, loaded, error),
           "a directory is rejected as a preset source");
    expect(error.find("regular file") != std::string::npos,
           "directory rejection explains the required source type");
    const auto first = minimal_document();
    expect(!save_atomic(directory, first, nullptr, error),
           "a directory cannot be replaced as a preset destination");
    expect(std::filesystem::is_directory(directory),
           "rejecting a directory destination leaves it intact");

    const auto destination = directory / "clean.preset.json";
    std::filesystem::path backup;
    expect(save_atomic(destination, first, &backup, error),
           "first preset save succeeds atomically");
    expect(backup.empty(), "first save has no prior document to back up");

    load_with_diagnostic(destination, loaded, error,
                         "saved preset loads from disk");
    expect(loaded == first, "file load preserves the typed document");

    auto second = first;
    second.name = "Updated tone";
    expect(save_atomic(destination, second, &backup, error),
           "replacement save succeeds");
    expect(!backup.empty() && std::filesystem::exists(backup),
           "replacement leaves a readable backup");
    PresetDocument old_copy;
    expect(load_with_diagnostic(backup, old_copy, error,
                                "backup preset loads") && old_copy == first,
           "backup contains the previous complete document");
    expect(load_with_diagnostic(destination, loaded, error,
                                "replacement preset loads") && loaded == second,
           "destination contains the new complete document");

    auto invalid = second;
    invalid.stages.push_back(Stage{"bad/id", "effect.test", 1U});
    expect(!save_atomic(destination, invalid, nullptr, error),
           "invalid document cannot replace a saved preset");
    expect(load_with_diagnostic(destination, loaded, error,
                                "destination remains loadable") && loaded == second,
           "failed save leaves the previous destination intact");

    std::filesystem::remove_all(directory, fs_error);
    expect(!fs_error, "test-owned temporary preset directory is removed");
}

} // namespace

int main() {
    test_deterministic_round_trip_and_empty_preset();
    test_legacy_v1_migration();
    test_stage_and_collection_bounds();
    test_asset_path_hash_and_provenance();
    test_scene_and_controller_references();
    test_invalid_values_and_json_limits();
    test_atomic_save_backup_and_load();
    if (failures != 0) {
        std::cerr << failures << " preset document test(s) failed\n";
        return 1;
    }
    std::cout << "Preset document validation, migration, persistence, and bounds passed\n";
    return 0;
}
