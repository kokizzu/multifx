#include "tabletfx/audio/preset_document.hpp"
#include "preset_instrument_fixtures.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio::preset;
using namespace tabletfx::audio;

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

bool json_space(char value) noexcept {
    return value == ' ' || value == '\n' || value == '\r' || value == '\t';
}

void strip_spread_fields_for_legacy_fixture(std::string& json) {
    constexpr std::string_view marker = "\"spread\": {";
    std::size_t search = 0U;
    while (true) {
        const std::size_t member = json.find(marker, search);
        if (member == std::string::npos) return;
        const std::size_t open = json.find('{', member);
        if (open == std::string::npos) return;

        std::size_t depth = 0U;
        bool in_string = false;
        bool escaped = false;
        std::size_t close = std::string::npos;
        for (std::size_t index = open; index < json.size(); ++index) {
            const char value = json[index];
            if (in_string) {
                if (escaped) escaped = false;
                else if (value == '\\') escaped = true;
                else if (value == '"') in_string = false;
                continue;
            }
            if (value == '"') {
                in_string = true;
            } else if (value == '{') {
                ++depth;
            } else if (value == '}' && --depth == 0U) {
                close = index;
                break;
            }
        }
        if (close == std::string::npos) return;

        std::size_t after = close + 1U;
        while (after < json.size() && json_space(json[after])) ++after;
        std::size_t begin = member;
        while (begin > 0U && json_space(json[begin - 1U])) --begin;
        if (after < json.size() && json[after] == ',') {
            json.erase(begin, after + 1U - begin);
        } else {
            std::size_t comma = begin;
            while (comma > 0U && json_space(json[comma - 1U])) --comma;
            if (comma == 0U || json[comma - 1U] != ',') return;
            json.erase(comma - 1U, close - (comma - 1U) + 1U);
        }
        search = begin;
    }
}

void strip_parameter_for_legacy_fixture(std::string& json,
                                        std::string_view parameter_id,
                                        bool remove_all = true) {
    const std::string marker = "\"id\": \"" + std::string(parameter_id) + "\"";
    std::size_t search = 0U;
    while (true) {
        const std::size_t id = json.find(marker, search);
        if (id == std::string::npos) return;
        const std::size_t open = json.rfind('{', id);
        const std::size_t close = json.find('}', id);
        if (open == std::string::npos || close == std::string::npos) return;

        std::size_t after = close + 1U;
        while (after < json.size() && json_space(json[after])) ++after;
        std::size_t begin = open;
        while (begin > 0U && json_space(json[begin - 1U])) --begin;
        if (after < json.size() && json[after] == ',') {
            json.erase(begin, after + 1U - begin);
        } else if (after < json.size() && json[after] == ']') {
            std::size_t comma = begin;
            while (comma > 0U && json_space(json[comma - 1U])) --comma;
            if (comma > 0U && json[comma - 1U] == ',') {
                json.erase(comma - 1U, close - (comma - 1U) + 1U);
            } else {
                json.erase(open, close + 1U - open);
            }
        } else {
            std::size_t comma = begin;
            while (comma > 0U && json_space(json[comma - 1U])) --comma;
            if (comma == 0U || json[comma - 1U] != ',') return;
            json.erase(comma - 1U, close - (comma - 1U) + 1U);
        }
        search = begin;
        if (!remove_all) return;
    }
}

std::vector<Parameter> mbc_v2_parameters() {
    std::vector<Parameter> parameters;
    parameters.reserve(38U);
    parameters.push_back(Parameter{"low_mid_crossover_hz", ParameterType::number,
                                   320.0});
    parameters.push_back(Parameter{"mid_high_crossover_hz", ParameterType::number,
                                   4200.0});
    parameters.push_back(Parameter{"crossover_slope", ParameterType::choice,
                                   std::string{"12db-per-octave"}});
    parameters.push_back(Parameter{"auto_attack_release", ParameterType::boolean,
                                   true});
    constexpr std::array<std::string_view, 3U> bands{"low", "mid", "high"};
    constexpr std::array<std::array<double, 6U>, 3U> band_values{{
        {{-31.0, 4.0, 4.0, 8.0, 90.0, 1.5}},
        {{-25.0, 3.0, 5.0, 12.0, 120.0, -2.0}},
        {{-40.0, 8.0, 8.0, 1.0, 50.0, 3.0}},
    }};
    constexpr std::array<std::string_view, 3U> detectors{
        "peak", "rms", "peak"};
    constexpr std::array<bool, 3U> muted{false, true, false};
    for (std::size_t band = 0U; band < bands.size(); ++band) {
        const std::string prefix{bands[band]};
        parameters.push_back(Parameter{prefix + "_threshold_db",
                                       ParameterType::number,
                                       band_values[band][0]});
        parameters.push_back(Parameter{prefix + "_ratio", ParameterType::number,
                                       band_values[band][1]});
        parameters.push_back(Parameter{prefix + "_knee_db", ParameterType::number,
                                       band_values[band][2]});
        parameters.push_back(Parameter{prefix + "_attack_ms", ParameterType::number,
                                       band_values[band][3]});
        parameters.push_back(Parameter{prefix + "_release_ms", ParameterType::number,
                                       band_values[band][4]});
        parameters.push_back(Parameter{prefix + "_level_db", ParameterType::number,
                                       band_values[band][5]});
        parameters.push_back(Parameter{prefix + "_detector", ParameterType::choice,
                                       std::string{detectors[band]}});
        parameters.push_back(Parameter{prefix + "_muted", ParameterType::boolean,
                                       muted[band]});
    }
    parameters.push_back(Parameter{"output_level_db", ParameterType::number, -3.0});
    parameters.push_back(Parameter{"balance_percent", ParameterType::number, 25.0});
    parameters.push_back(Parameter{"bypass_mode", ParameterType::choice,
                                   std::string{"mute"}});
    parameters.push_back(Parameter{"cross_band_link", ParameterType::number, 0.65});
    parameters.push_back(Parameter{"low_band_audio_high_pass", ParameterType::boolean,
                                   true});
    parameters.push_back(Parameter{"peak_maximize", ParameterType::boolean, true});
    parameters.push_back(Parameter{"mix", ParameterType::number, 0.55});
    parameters.push_back(Parameter{"low_harmonic_mode", ParameterType::choice,
                                   std::string{"dist2"}});
    parameters.push_back(Parameter{"mid_harmonic_mode", ParameterType::choice,
                                   std::string{"clean"}});
    parameters.push_back(Parameter{"high_harmonic_mode", ParameterType::choice,
                                   std::string{"dist3"}});
    return parameters;
}

std::string legacy_mbc_v10(std::string json) {
    constexpr std::array<std::string_view, 33U> v11_only_parameters{
        "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
        "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
        "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
        "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
        "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
        "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
        "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
        "high_muted", "output_level_db", "balance_percent", "bypass_mode",
        "cross_band_link", "low_band_audio_high_pass"};
    for (const std::string_view parameter_id : v11_only_parameters) {
        strip_parameter_for_legacy_fixture(json, parameter_id);
    }
    constexpr std::string_view current_schema = "\"schema_version\": 13";
    const std::size_t schema = json.find(current_schema);
    if (schema != std::string::npos) {
        json.replace(schema, current_schema.size(), "\"schema_version\": 10");
    }
    constexpr std::string_view current_mbc_stage = "\"effect_version\": 2";
    const std::size_t effect_version = json.find(current_mbc_stage);
    if (effect_version != std::string::npos) {
        json.replace(effect_version, current_mbc_stage.size(),
                     "\"effect_version\": 1");
    }
    return json;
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

void test_dattorro_parameters_and_scene_round_trip() {
    auto document = minimal_document();
    document.stages.clear();
    Stage reverb;
    reverb.id = "stage.dattorro";
    reverb.effect_id = "dattorro-reverb";
    reverb.effect_version = 1U;
    reverb.enabled = true;
    reverb.parameters = {
        Parameter{"mode", ParameterType::choice, std::string{"large"}},
        Parameter{"time_seconds", ParameterType::number, 6.4},
        Parameter{"predelay_ms", ParameterType::number, 100.0},
        Parameter{"color_percent", ParameterType::number, 73.0},
        Parameter{"mix_percent", ParameterType::number, 42.0},
    };
    document.stages.push_back(reverb);

    Scene plate;
    plate.id = "scene.plate";
    plate.name = "Plate";
    plate.overrides.push_back(SceneOverride{
        "stage.dattorro", true,
        {Parameter{"mode", ParameterType::choice, std::string{"plate"}},
         Parameter{"time_seconds", ParameterType::number, 2.7},
         Parameter{"predelay_ms", ParameterType::number, 24.0},
         Parameter{"color_percent", ParameterType::number, 61.0},
         Parameter{"mix_percent", ParameterType::number, 42.0}}});
    document.scenes.push_back(std::move(plate));

    std::string json;
    std::string error;
    expect(serialize(document, json, error),
           "Dattorro typed parameters and scene serialize as native v13");
    expect(json.find("\"schema_version\": 13") != std::string::npos,
           "Dattorro preset exports with the current native schema version");
    PresetDocument decoded;
    expect(parse(json, decoded, error),
           "Dattorro native-v13 parameters and scene import");
    expect(decoded == document,
           "Room/Plate/Large choice and numeric values survive native-v5 round-trip");

    const auto before_rejection = decoded;
    std::string invalid = json;
    const std::string choice_type = "\"type\": \"choice\"";
    const auto type_position = invalid.find(choice_type);
    expect(type_position != std::string::npos,
           "serialized Dattorro preset contains its typed choice value");
    if (type_position != std::string::npos) {
        invalid.replace(type_position, choice_type.size(),
                        "\"type\": \"number\"");
    }
    expect(!parse(invalid, decoded, error),
           "native-v6 import rejects a Dattorro choice with the wrong declared type");
    expect(decoded == before_rejection,
           "rejected Dattorro native-v6 import leaves the previous document unchanged");
}

void test_mbc_full_schema_v11_migration_and_validation() {
    auto document = minimal_document();
    document.stages.clear();
    Stage mbc;
    mbc.id = "stage.mbc";
    mbc.effect_id = "multiband-compressor";
    mbc.effect_version = 2U;
    mbc.enabled = true;
    mbc.parameters = mbc_v2_parameters();
    document.stages.push_back(std::move(mbc));
    Scene peak_scene;
    peak_scene.id = "scene.peak";
    peak_scene.name = "Peak";
    peak_scene.overrides.push_back(SceneOverride{
        "stage.mbc", true,
        {Parameter{"peak_maximize", ParameterType::boolean, false},
         Parameter{"mix", ParameterType::number, 0.2},
         Parameter{"low_threshold_db", ParameterType::number, -50.0},
         Parameter{"mid_harmonic_mode", ParameterType::choice,
                   std::string("dist3")}}});
    document.scenes.push_back(std::move(peak_scene));

    std::string json;
    std::string error;
    const bool serialized = serialize(document, json, error);
    expect(serialized,
           "all 38 typed MBC settings and partial scene overrides serialize");
    expect(json.find("\"schema_version\": 13") != std::string::npos,
           "full MBC settings export with native schema v13");
    PresetDocument decoded;
    expect(parse(json, decoded, error),
           "native v13 MBC settings import");
    expect(decoded == document,
           "all MBC base settings and partial scene overrides round-trip exactly");

    auto scene_edit = document;
    const auto original_high_ratio = std::find_if(
        scene_edit.stages.front().parameters.begin(),
        scene_edit.stages.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "high_ratio"; });
    const double original_ratio = original_high_ratio ==
            scene_edit.stages.front().parameters.end()
        ? 0.0 : std::get<double>(original_high_ratio->value);
    expect(set_stage_parameter(
               scene_edit, "scene.peak", "stage.mbc",
               Parameter{"high_ratio", ParameterType::number, 12.0}, error),
           "valid MBC scene parameter update commits transactionally");
    const auto scene_ratio = std::find_if(
        scene_edit.scenes.front().overrides.front().parameters.begin(),
        scene_edit.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "high_ratio"; });
    const auto unchanged_base_ratio = std::find_if(
        scene_edit.stages.front().parameters.begin(),
        scene_edit.stages.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "high_ratio"; });
    expect(scene_ratio != scene_edit.scenes.front().overrides.front().parameters.end() &&
               std::get<double>(scene_ratio->value) == 12.0 &&
               unchanged_base_ratio != scene_edit.stages.front().parameters.end() &&
               std::get<double>(unchanged_base_ratio->value) == original_ratio,
           "MBC scene override changes only its scene value, not the base preset");
    const auto before_invalid_scene_edit = scene_edit;
    expect(!set_stage_parameter(
               scene_edit, "scene.peak", "stage.mbc",
               Parameter{"high_ratio", ParameterType::number, 21.0}, error),
           "out-of-range MBC scene override is rejected");
    expect(scene_edit == before_invalid_scene_edit,
           "rejected MBC scene override leaves the document unchanged");

    const auto before_rejection = decoded;
    std::string legacy_v10 = legacy_mbc_v10(json);
    PresetDocument migrated_v10;
    expect(parse_with_diagnostic(legacy_v10, migrated_v10, error,
                                 "native v10 MBC settings migrate to v11"),
           "native v10 MBC migration succeeds");
    bool v10_defaults_added = migrated_v10.schema_version == kCurrentSchemaVersion &&
        migrated_v10.stages.size() == 1U &&
        migrated_v10.stages.front().effect_version == 2U &&
        migrated_v10.stages.front().parameters.size() == 38U;
    const auto find_migrated = [&](std::string_view id) -> const Parameter* {
        if (migrated_v10.stages.empty()) return nullptr;
        const auto found = std::find_if(
            migrated_v10.stages.front().parameters.begin(),
            migrated_v10.stages.front().parameters.end(),
            [id](const Parameter& parameter) { return parameter.id == id; });
        return found == migrated_v10.stages.front().parameters.end()
            ? nullptr : &*found;
    };
    const Parameter* migrated_slope = find_migrated("crossover_slope");
    const Parameter* migrated_ratio = find_migrated("low_ratio");
    const Parameter* migrated_peak = find_migrated("peak_maximize");
    const Parameter* migrated_mix = find_migrated("mix");
    const Parameter* migrated_low_mode = find_migrated("low_harmonic_mode");
    v10_defaults_added = v10_defaults_added && migrated_slope != nullptr &&
        migrated_slope->type == ParameterType::choice &&
        std::get<std::string>(migrated_slope->value) == "24db-per-octave" &&
        migrated_ratio != nullptr && migrated_ratio->type == ParameterType::number &&
        std::get<double>(migrated_ratio->value) == 1.0 &&
        migrated_peak != nullptr && std::get<bool>(migrated_peak->value) &&
        migrated_mix != nullptr && std::get<double>(migrated_mix->value) == 0.55 &&
        migrated_low_mode != nullptr &&
        std::get<std::string>(migrated_low_mode->value) == "dist2";
    expect(v10_defaults_added,
           "native v10 migration preserves old controls and adds safe defaults");

    std::string invalid_type = json;
    const auto peak_position = invalid_type.find("\"id\": \"peak_maximize\"");
    const auto boolean_type = peak_position == std::string::npos
        ? std::string::npos
        : invalid_type.find("\"type\": \"boolean\"", peak_position);
    expect(boolean_type != std::string::npos,
           "MBC native document contains a typed Peak Maximize parameter");
    if (boolean_type != std::string::npos) {
        invalid_type.replace(boolean_type, std::string("\"type\": \"boolean\"").size(),
                             "\"type\": \"number\"");
    }
    expect(!parse(invalid_type, decoded, error),
           "native MBC Peak Maximize rejects a non-boolean type");
    expect(decoded == before_rejection,
           "invalid MBC setting leaves the previously loaded document unchanged");

    std::string invalid_mix_type = json;
    const std::string mix_marker = "\"id\": \"mix\"";
    const auto mbc_stage_position = invalid_mix_type.find(
        "\"effect_id\": \"multiband-compressor\"");
    const std::size_t mix_position = mbc_stage_position == std::string::npos
        ? std::string::npos
        : invalid_mix_type.find(mix_marker, mbc_stage_position);
    const std::string number_type = "\"type\": \"number\"";
    const std::size_t mix_type_position = mix_position == std::string::npos
        ? std::string::npos : invalid_mix_type.find(number_type, mix_position);
    expect(mix_type_position != std::string::npos,
           "MBC Mix serializes with its numeric type");
    if (mix_type_position != std::string::npos) {
        invalid_mix_type.replace(mix_type_position, number_type.size(),
                                 "\"type\": \"boolean\"");
    }
    expect(!parse(invalid_mix_type, decoded, error),
           "native MBC Mix rejects a non-numeric type");
    expect(decoded == before_rejection,
           "invalid MBC Mix type leaves the loaded preset unchanged");

    std::string invalid_harmonic_type = json;
    const auto harmonic_position = invalid_harmonic_type.find(
        "\"id\": \"low_harmonic_mode\"");
    const auto choice_type_position = harmonic_position == std::string::npos
        ? std::string::npos
        : invalid_harmonic_type.find("\"type\": \"choice\"",
                                     harmonic_position);
    expect(choice_type_position != std::string::npos,
           "MBC harmonic modes serialize with the strict choice type");
    if (choice_type_position != std::string::npos) {
        invalid_harmonic_type.replace(choice_type_position,
                                      std::string("\"type\": \"choice\"").size(),
                                      "\"type\": \"number\"");
    }
    expect(!parse(invalid_harmonic_type, decoded, error),
           "native MBC rejects a non-choice harmonic mode");
    expect(decoded == before_rejection,
           "invalid harmonic mode type leaves the loaded preset unchanged");

    std::string invalid_harmonic_value = json;
    const auto mid_harmonic_position = invalid_harmonic_value.find(
        "\"id\": \"mid_harmonic_mode\"");
    const auto clean_value_position = mid_harmonic_position == std::string::npos
        ? std::string::npos
        : invalid_harmonic_value.find("\"value\": \"clean\"",
                                      mid_harmonic_position);
    expect(clean_value_position != std::string::npos,
           "the MBC Clean mode is explicit in v11 preset data");
    if (clean_value_position != std::string::npos) {
        invalid_harmonic_value.replace(clean_value_position,
                                       std::string("\"value\": \"clean\"").size(),
                                       "\"value\": \"unknown\"");
    }
    expect(!parse(invalid_harmonic_value, decoded, error),
           "native MBC rejects unsupported harmonic mode values");
    expect(decoded == before_rejection,
           "invalid harmonic mode leaves the loaded preset unchanged");

    std::string invalid_slope = json;
    const auto slope_position = invalid_slope.find(
        "\"id\": \"crossover_slope\"");
    const auto slope_value_position = slope_position == std::string::npos
        ? std::string::npos
        : invalid_slope.find("\"value\": \"12db-per-octave\"",
                             slope_position);
    expect(slope_value_position != std::string::npos,
           "MBC crossover slope is saved as a typed choice");
    if (slope_value_position != std::string::npos) {
        invalid_slope.replace(
            slope_value_position,
            std::string("\"value\": \"12db-per-octave\"").size(),
            "\"value\": \"36db-per-octave\"");
    }
    expect(!parse(invalid_slope, decoded, error),
           "native MBC rejects unsupported crossover slopes");
    expect(decoded == before_rejection,
           "invalid crossover slope leaves the loaded preset unchanged");

    std::string invalid_band_range = json;
    const auto low_ratio_position = invalid_band_range.find(
        "\"id\": \"low_ratio\"");
    const auto low_ratio_value_position = low_ratio_position == std::string::npos
        ? std::string::npos
        : invalid_band_range.find("\"value\": 4.0", low_ratio_position);
    expect(low_ratio_value_position != std::string::npos,
           "MBC band Ratio is saved as a number");
    if (low_ratio_value_position != std::string::npos) {
        invalid_band_range.replace(low_ratio_value_position,
                                   std::string("\"value\": 4.0").size(),
                                   "\"value\": 21.0");
    }
    expect(!parse(invalid_band_range, decoded, error),
           "native MBC rejects a band Ratio above the project limit");
    expect(decoded == before_rejection,
           "invalid band Ratio leaves the loaded preset unchanged");

    std::string invalid_mix_range = json;
    const std::string mix_value = "\"value\": 0.55";
    const std::size_t mix_value_position = mix_position == std::string::npos
        ? std::string::npos : invalid_mix_range.find(mix_value, mix_position);
    expect(mix_value_position != std::string::npos,
           "MBC Mix serializes its bounded partial-wet value");
    if (mix_value_position != std::string::npos) {
        invalid_mix_range.replace(mix_value_position, mix_value.size(),
                                  "\"value\": 1.5");
    }
    expect(!parse(invalid_mix_range, decoded, error),
           "native MBC Mix rejects values above 100%");
    expect(decoded == before_rejection,
           "out-of-range MBC Mix leaves the loaded preset unchanged");

    std::string missing_mix = json;
    strip_parameter_for_legacy_fixture(missing_mix, "mix");
    expect(!parse(missing_mix, decoded, error),
           "native v12 MBC requires the Mix base parameter");
    expect(decoded == before_rejection,
           "missing MBC Mix leaves the loaded preset unchanged");

    std::string missing_harmonic_mode = json;
    strip_parameter_for_legacy_fixture(missing_harmonic_mode,
                                       "mid_harmonic_mode");
    expect(!parse(missing_harmonic_mode, decoded, error),
           "native v12 MBC requires all three per-band harmonic modes");
    expect(decoded == before_rejection,
           "missing harmonic mode leaves the loaded preset unchanged");

    std::string missing_new_parameter = json;
    strip_parameter_for_legacy_fixture(missing_new_parameter,
                                       "crossover_slope");
    expect(!parse(missing_new_parameter, decoded, error),
           "native v12 MBC requires the complete 38-field base state");
    expect(decoded == before_rejection,
           "missing v11 MBC field leaves the loaded preset unchanged");

    constexpr std::array<std::string_view, 3U> harmonic_ids{
        "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
    const auto strip_harmonics = [&harmonic_ids](std::string& fixture) {
        for (const std::string_view parameter_id : harmonic_ids) {
            strip_parameter_for_legacy_fixture(fixture, parameter_id);
        }
    };
    std::string legacy_v9 = legacy_v10;
    strip_harmonics(legacy_v9);
    constexpr std::string_view v10_marker = "\"schema_version\": 10";
    const auto legacy_v9_version = legacy_v9.find(v10_marker);
    expect(legacy_v9_version != std::string::npos,
           "native v10 fixture has a schema marker before v9 conversion");
    if (legacy_v9_version != std::string::npos) {
        legacy_v9.replace(legacy_v9_version, v10_marker.size(),
                          "\"schema_version\": 9");
    }
    PresetDocument migrated_v9;
    expect(parse_with_diagnostic(legacy_v9, migrated_v9, error,
                                 "native v9 MBC modes migrate to Clean"),
           "native v9 MBC migration succeeds");
    bool v9_modes_default_clean = false;
    if (!migrated_v9.stages.empty()) {
        v9_modes_default_clean = true;
        for (const std::string_view parameter_id : harmonic_ids) {
            const auto mode = std::find_if(
                migrated_v9.stages.front().parameters.begin(),
                migrated_v9.stages.front().parameters.end(),
                [parameter_id](const Parameter& parameter) {
                    return parameter.id == parameter_id;
                });
            v9_modes_default_clean = v9_modes_default_clean &&
                mode != migrated_v9.stages.front().parameters.end() &&
                mode->type == ParameterType::choice &&
                std::get<std::string>(mode->value) == "clean";
        }
    }
    expect(v9_modes_default_clean,
           "legacy v9 MBC modes migrate to the safe Clean setting");

    std::string legacy_v8 = legacy_v10;
    strip_parameter_for_legacy_fixture(legacy_v8, "mix");
    strip_harmonics(legacy_v8);
    const auto legacy_version = legacy_v8.find(v10_marker);
    expect(legacy_version != std::string::npos,
           "native v10 fixture has a schema marker before legacy conversion");
    if (legacy_version != std::string::npos) {
        legacy_v8.replace(legacy_version, v10_marker.size(),
                          "\"schema_version\": 8");
    }
    PresetDocument migrated_v8;
    expect(parse_with_diagnostic(
               legacy_v8, migrated_v8, error,
               "native v8 MBC preset migrates with Mix at 100%"),
           "native v8 MBC migration succeeds");
    bool mix_defaults_wet = false;
    if (!migrated_v8.stages.empty()) {
        const auto migrated_mix = std::find_if(
            migrated_v8.stages.front().parameters.begin(),
            migrated_v8.stages.front().parameters.end(),
            [](const Parameter& parameter) { return parameter.id == "mix"; });
        mix_defaults_wet = migrated_v8.schema_version == kCurrentSchemaVersion &&
            migrated_mix != migrated_v8.stages.front().parameters.end() &&
            migrated_mix->type == ParameterType::number &&
            std::get<double>(migrated_mix->value) == 1.0;
    }
    expect(mix_defaults_wet,
           "legacy v8 MBC stage migrates to the 100% wet default");

    std::string legacy_v7 = legacy_v10;
    strip_parameter_for_legacy_fixture(legacy_v7, "mix");
    strip_parameter_for_legacy_fixture(legacy_v7, "peak_maximize");
    strip_harmonics(legacy_v7);
    const auto legacy_v7_version = legacy_v7.find(v10_marker);
    expect(legacy_v7_version != std::string::npos,
           "native v10 fixture has a schema marker before v7 conversion");
    if (legacy_v7_version != std::string::npos) {
        legacy_v7.replace(legacy_v7_version, v10_marker.size(),
                          "\"schema_version\": 7");
    }
    PresetDocument migrated_v7;
    expect(parse_with_diagnostic(
               legacy_v7, migrated_v7, error,
               "native v7 MBC preset migrates with safe defaults"),
           "native v7 MBC migration succeeds");
    bool v7_defaults_preserved = false;
    if (!migrated_v7.stages.empty()) {
        const auto migrated_peak = std::find_if(
            migrated_v7.stages.front().parameters.begin(),
            migrated_v7.stages.front().parameters.end(),
            [](const Parameter& parameter) {
                return parameter.id == "peak_maximize";
            });
        const auto migrated_mix = std::find_if(
            migrated_v7.stages.front().parameters.begin(),
            migrated_v7.stages.front().parameters.end(),
            [](const Parameter& parameter) { return parameter.id == "mix"; });
        v7_defaults_preserved =
            migrated_v7.schema_version == kCurrentSchemaVersion &&
            migrated_peak != migrated_v7.stages.front().parameters.end() &&
            migrated_peak->type == ParameterType::boolean &&
            !std::get<bool>(migrated_peak->value) &&
            migrated_mix != migrated_v7.stages.front().parameters.end() &&
            migrated_mix->type == ParameterType::number &&
            std::get<double>(migrated_mix->value) == 1.0;
    }
    expect(v7_defaults_preserved,
           "legacy v7 MBC stage receives Peak Maximize Off and Mix 100% defaults");

    std::string rejected_v7_peak = legacy_v10;
    strip_parameter_for_legacy_fixture(rejected_v7_peak, "mix");
    strip_harmonics(rejected_v7_peak);
    const auto rejected_v7_version = rejected_v7_peak.find(v10_marker);
    if (rejected_v7_version != std::string::npos) {
        rejected_v7_peak.replace(rejected_v7_version, v10_marker.size(),
                                  "\"schema_version\": 7");
    }
    expect(!parse(rejected_v7_peak, decoded, error),
           "native v7 rejects Peak Maximize base fields introduced in v8");
    expect(decoded == before_rejection,
           "rejected v7 Peak Maximize leaves the loaded preset unchanged");

    std::string rejected_v7_peak_scene = legacy_v10;
    strip_parameter_for_legacy_fixture(rejected_v7_peak_scene, "mix");
    strip_harmonics(rejected_v7_peak_scene);
    strip_parameter_for_legacy_fixture(rejected_v7_peak_scene,
                                       "peak_maximize", false);
    const auto rejected_v7_scene_version = rejected_v7_peak_scene.find(v10_marker);
    if (rejected_v7_scene_version != std::string::npos) {
        rejected_v7_peak_scene.replace(rejected_v7_scene_version,
                                       v10_marker.size(),
                                       "\"schema_version\": 7");
    }
    expect(!parse(rejected_v7_peak_scene, decoded, error),
           "native v7 rejects Peak Maximize scene overrides introduced in v8");
    expect(decoded == before_rejection,
           "rejected v7 Peak Maximize scene leaves the loaded preset unchanged");

    std::string rejected_v8_mix = legacy_v10;
    strip_harmonics(rejected_v8_mix);
    const auto rejected_v8_version = rejected_v8_mix.find(v10_marker);
    if (rejected_v8_version != std::string::npos) {
        rejected_v8_mix.replace(rejected_v8_version, v10_marker.size(),
                                "\"schema_version\": 8");
    }
    expect(!parse(rejected_v8_mix, decoded, error),
           "native v8 rejects the MBC Mix base field introduced in v9");
    expect(decoded == before_rejection,
           "rejected v8 MBC Mix leaves the loaded preset unchanged");

}

void test_nam_input_compensation_parameter_and_scene_round_trip() {
    auto document = minimal_document();
    auto& nam = document.stages.front();
    nam.effect_id = "nam-amp";
    const std::string nam_stage_id = nam.id;
    nam.parameters = {
        Parameter{"model", ParameterType::asset, std::string{"asset.capture"}},
        Parameter{"input_compensation_db", ParameterType::number, 0.0},
        Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0}};
    document.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, "models/A2.nam",
        std::string(64U, 'a'),
        AssetProvenance{"test fixture", "external model terms", "A2 fixture"}});

    Scene adjusted;
    adjusted.id = "scene.adjusted";
    adjusted.name = "Adjusted";
    adjusted.overrides.push_back(SceneOverride{
        nam_stage_id, true,
        {Parameter{"input_compensation_db", ParameterType::number, -6.0},
         Parameter{"tone_tilt_gain_db", ParameterType::number, 3.5}}});
    document.scenes.push_back(std::move(adjusted));

    std::string error;
    std::string json;
    expect(validate(document, error),
           "NAM stage keeps neutral per-model compensation and a scene override");
    expect(serialize(document, json, error),
           "NAM stage and scene controls serialize as native v13");
    expect(json.find("\"schema_version\": 13") != std::string::npos,
           "NAM stage exports with the current native preset schema");
    PresetDocument decoded;
    expect(parse(json, decoded, error),
           "NAM stage and scene controls import from native v13");
    expect(decoded == document,
           "base and scene NAM controls survive an exact preset round-trip");

    expect(set_stage_parameter(
               decoded, {}, nam_stage_id,
               Parameter{"tone_tilt_gain_db", ParameterType::number, -5.0},
               error),
           "base per-NAM Tone Tilt can be edited independently");
    expect(set_stage_parameter(
               decoded, "scene.adjusted", nam_stage_id,
               Parameter{"tone_tilt_gain_db", ParameterType::number, -2.0},
               error),
           "scene per-NAM Tone Tilt can override the base value");
    expect(serialize(decoded, json, error) && parse(json, document, error),
           "edited per-NAM Tone Tilt values save and reload");
    const auto base_tilt = std::find_if(
        document.stages.front().parameters.begin(),
        document.stages.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "tone_tilt_gain_db";
        });
    const auto scene_tilt = std::find_if(
        document.scenes.front().overrides.front().parameters.begin(),
        document.scenes.front().overrides.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "tone_tilt_gain_db";
        });
    expect(base_tilt != document.stages.front().parameters.end() &&
               std::get<double>(base_tilt->value) == -5.0 &&
               scene_tilt != document.scenes.front().overrides.front().parameters.end() &&
               std::get<double>(scene_tilt->value) == -2.0,
           "base and scene per-NAM Tone Tilt values remain independent");

    std::string legacy_v6 = json;
    strip_parameter_for_legacy_fixture(legacy_v6, "tone_tilt_gain_db");
    const std::string v10_marker = "\"schema_version\": 13";
    const auto legacy_version = legacy_v6.find(v10_marker);
    expect(legacy_version != std::string::npos,
           "native v10 NAM fixture has a schema marker before legacy conversion");
    if (legacy_version != std::string::npos) {
        legacy_v6.replace(legacy_version, v10_marker.size(),
                          "\"schema_version\": 6");
    }
    PresetDocument migrated_v6;
    expect(parse(legacy_v6, migrated_v6, error),
           "native v6 NAM preset migrates with neutral per-NAM Tone Tilt");
    const auto migrated_tilt = std::find_if(
        migrated_v6.stages.front().parameters.begin(),
        migrated_v6.stages.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "tone_tilt_gain_db";
        });
    expect(migrated_v6.schema_version == kCurrentSchemaVersion &&
               migrated_tilt != migrated_v6.stages.front().parameters.end() &&
               std::get<double>(migrated_tilt->value) == 0.0,
           "legacy NAM stage gets a neutral, explicit v7 Tone Tilt default");
    std::string rejected_v6 = json;
    const auto rejected_version = rejected_v6.find(v10_marker);
    if (rejected_version != std::string::npos) {
        rejected_v6.replace(rejected_version, v10_marker.size(),
                             "\"schema_version\": 6");
    }
    expect(!parse(rejected_v6, migrated_v6, error),
           "native v6 rejects a per-NAM Tone Tilt field that requires v7");

    expect(set_stage_parameter(
               decoded, {}, nam_stage_id,
               Parameter{"input_compensation_db", ParameterType::number, 6.0},
               error),
           "base NAM input compensation can be edited independently");
    expect(set_stage_parameter(
               decoded, "scene.adjusted", nam_stage_id,
               Parameter{"input_compensation_db", ParameterType::number, 12.0},
               error),
           "scene NAM input compensation can override the base value");
    expect(serialize(decoded, json, error) && parse(json, document, error),
           "edited NAM compensation values save and reload");
    const auto base_parameter = std::find_if(
        document.stages.front().parameters.begin(),
        document.stages.front().parameters.end(),
        [](const Parameter& parameter) {
            return parameter.id == "input_compensation_db";
        });
    const auto& scene_parameter = document.scenes.front().overrides.front()
                                      .parameters.front();
    expect(base_parameter != document.stages.front().parameters.end() &&
               std::get<double>(base_parameter->value) == 6.0 &&
               std::get<double>(scene_parameter.value) == 12.0,
           "saved NAM model trim retains the base and scene values separately");
}

void test_nam_quality_preference_persists_with_exact_model_identity() {
    auto value = minimal_document();
    Stage& nam = value.stages.front();
    nam.effect_id = "nam-amp";
    nam.effect_version = 2U;
    nam.parameters = {
        Parameter{"model", ParameterType::asset, std::string{"asset.a2"}},
        Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0},
        Parameter{"model_quality", ParameterType::choice, std::string{"lite"}},
        Parameter{"model_quality_sha256", ParameterType::string,
                  std::string(64U, 'a')}};
    value.assets.push_back(AssetRef{
        "asset.a2", AssetKind::nam_model, "models/A2.nam",
        std::string(64U, 'a'),
        AssetProvenance{"local test fixture", "external model terms",
                         "A2 fixture"}});

    std::string error;
    std::string json;
    expect(validate(value, error),
           "NAM v2 accepts a Lite choice bound to its exact NAM asset SHA-256");
    expect(serialize(value, json, error) &&
               json.find("\"effect_version\": 2") != std::string::npos,
           "NAM quality preference serializes in a versioned native preset");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == value,
           "NAM quality and exact model identity survive preset save and reload");

    const auto suffix = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto directory = std::filesystem::temp_directory_path() /
        ("tabletfx-nam-quality-" + std::to_string(suffix));
    std::error_code filesystem_error;
    std::filesystem::create_directory(directory, filesystem_error);
    expect(!filesystem_error,
           "NAM quality persistence test creates an isolated temporary directory");
    if (!filesystem_error) {
        const auto path = directory / "lite.preset.json";
        PresetDocument disk_copy;
        expect(save_atomic(path, value, nullptr, error) &&
                   load_file(path, disk_copy, error) && disk_copy == value,
               "atomic cross-platform preset file persistence retains model quality identity");
        std::filesystem::remove_all(directory, filesystem_error);
        expect(!filesystem_error,
               "NAM quality persistence test removes its temporary directory");
    }

    auto changed_model = value;
    changed_model.assets.front().sha256 = std::string(64U, 'b');
    expect(!validate(changed_model, error) &&
               error.find("exact NAM AssetRef") != std::string::npos,
           "a replacement NAM asset cannot inherit a different model's quality setting");

    auto unversioned_quality = value;
    unversioned_quality.stages.front().effect_version = 1U;
    expect(!validate(unversioned_quality, error) &&
               error.find("effect version 2") != std::string::npos,
           "version 1 NAM stages cannot silently persist the new quality field");

    auto invalid_quality = value;
    invalid_quality.stages.front().parameters[2].value = std::string{"medium"};
    expect(!validate(invalid_quality, error),
           "NAM quality rejects undocumented intermediate values");
}

void test_output_dsp_round_trip_and_transactional_scene_edit() {
    auto document = minimal_document();
    Scene scene;
    scene.id = "scene.wide";
    scene.name = "Wide";
    scene.overrides.push_back(SceneOverride{
        "stage.gain", true, {Parameter{"level", ParameterType::number, 3.0}}});
    document.scenes.push_back(scene);

    OutputDspSettings base;
    base.modulation.enabled = true;
    base.modulation.type = OutputModulationType::Flanger;
    base.modulation.voices[output_modulation_index(
        OutputModulationType::Flanger)] = {2.5F, 62.0F, 47.0F};
    base.delay.enabled = true;
    base.delay.time_ms = 422.5F;
    base.delay.feedback_percent = 48.0F;
    base.delay.mix_percent = 22.0F;
    base.reverb.enabled = true;
    base.reverb.mode = OutputReverbMode::Large;
    base.reverb.time_seconds = 6.4F;
    base.reverb.predelay_ms = 72.0F;
    base.reverb.color_percent = 73.0F;
    base.reverb.mix_percent = 42.0F;
    base.spread.enabled = true;
    base.spread.offset_ms = -17.5F;
    base.spread.wobble_percent = 64.0F;
    base.spread.crossover_hz = 190.0F;
    base.spread.mix_percent = 78.0F;
    base.spread.wobble_enabled = false;
    base.spread.crossover_enabled = true;
    base.spread.diffuse_enabled = false;
    std::string error;
    expect(set_output_dsp(document, {}, base, error),
           "valid base output DSP settings are saved transactionally");

    OutputDspSettings scene_settings = base;
    scene_settings.modulation.type = OutputModulationType::Phaser;
    scene_settings.modulation.voices[output_modulation_index(
        OutputModulationType::Phaser)] = {3.0F, 70.0F, 80.0F};
    scene_settings.delay.enabled = false;
    scene_settings.reverb.mode = OutputReverbMode::Plate;
    scene_settings.reverb.time_seconds = 2.7F;
    scene_settings.reverb.predelay_ms = 24.0F;
    scene_settings.spread.offset_ms = 12.0F;
    scene_settings.spread.wobble_percent = 10.0F;
    scene_settings.spread.crossover_hz = 260.0F;
    scene_settings.spread.mix_percent = 55.0F;
    scene_settings.spread.wobble_enabled = true;
    scene_settings.spread.crossover_enabled = false;
    scene_settings.spread.diffuse_enabled = true;
    expect(set_output_dsp(document, "scene.wide", scene_settings, error),
           "complete output DSP settings can be overridden by a scene");

    const auto before_invalid_edit = document;
    auto invalid = scene_settings;
    invalid.delay.feedback_percent = 95.1F;
    expect(!set_output_dsp(document, "scene.wide", invalid, error),
           "out-of-range scene output delay is rejected");
    expect(document == before_invalid_edit,
           "rejected output DSP edit leaves its preset unchanged");

    std::string json;
    expect(serialize(document, json, error),
           "base and scene output DSP settings serialize");
    expect(json.find("\"schema_version\": 13") != std::string::npos,
           "separate output spread exports with native schema v13");
    PresetDocument decoded;
    expect(parse(json, decoded, error),
           "base and scene output DSP settings parse");
    expect(decoded == document && decoded.output_dsp == base &&
               decoded.scenes.front().output_dsp == scene_settings,
           "output modulation, delay, reverb, spread, and scene values round-trip");

    auto spring_document = document;
    auto spring_settings = base;
    spring_settings.reverb.mode = OutputReverbMode::Spring;
    spring_settings.reverb.time_seconds = 10.0F;
    spring_settings.reverb.predelay_ms = 100.0F;
    expect(set_output_dsp(spring_document, {}, spring_settings, error),
           "project-authored Spring output reverb settings validate");
    std::string spring_json;
    expect(serialize(spring_document, spring_json, error),
           "Spring output reverb settings serialize");
    PresetDocument spring_decoded;
    expect(parse(spring_json, spring_decoded, error) &&
               spring_decoded.output_dsp == spring_settings,
           "Spring output reverb settings survive native preset round-trip");

    const auto previous = decoded;
    const std::string invalid_number = "\"depth_percent\": 62";
    const auto position = json.find(invalid_number);
    expect(position != std::string::npos,
           "serialized output settings expose typed normalized depth fields");
    if (position != std::string::npos) {
        json.replace(position, invalid_number.size(), "\"depth_percent\": 101");
    }
    expect(!parse(json, decoded, error),
           "import rejects an invalid normalized output modulation depth");
    expect(decoded == previous,
           "rejected output DSP import does not mutate the previous document");

    auto invalid_reverb = scene_settings;
    invalid_reverb.reverb.time_seconds = 10.1F;
    expect(!set_output_dsp(document, "scene.wide", invalid_reverb, error),
           "out-of-range output reverb decay is rejected transactionally");
    expect(document == before_invalid_edit,
           "rejected output reverb edit leaves the preset unchanged");

    auto invalid_spread = scene_settings;
    invalid_spread.spread.crossover_hz = 520.1F;
    expect(!set_output_dsp(document, "scene.wide", invalid_spread, error),
           "out-of-range output spread crossover is rejected transactionally");
    expect(document == before_invalid_edit,
           "rejected output spread edit leaves the preset unchanged");

    auto v5 = minimal_document();
    v5.output_dsp.reverb.enabled = true;
    v5.output_dsp.reverb.mode = OutputReverbMode::Spring;
    v5.output_dsp.reverb.time_seconds = 4.0F;
    std::string v5_json;
    expect(serialize(v5, v5_json, error),
           "schema-v13 preset serializes before constructing a v5 fixture");
    strip_spread_fields_for_legacy_fixture(v5_json);
    const std::string current_version = "\"schema_version\": 13";
    const auto version_position = v5_json.find(current_version);
    expect(version_position != std::string::npos,
           "schema-v13 fixture has its version marker");
    if (version_position != std::string::npos) {
        v5_json.replace(version_position, current_version.size(),
                        "\"schema_version\": 5");
    }
    PresetDocument migrated_v5;
    expect(parse(v5_json, migrated_v5, error),
           "native v5 Spring output preset migrates to v11");
    expect(migrated_v5.schema_version == kCurrentSchemaVersion &&
               migrated_v5.output_dsp.reverb.mode == OutputReverbMode::Spring &&
               migrated_v5.output_dsp.reverb.time_seconds == 4.0F &&
               !migrated_v5.output_dsp.spread.enabled,
           "v5 migration preserves Spring and defaults output spread off");

    std::string spread_in_v5 = json;
    const auto schema_marker = spread_in_v5.find("\"schema_version\": 13");
    expect(schema_marker != std::string::npos,
           "spread fixture includes the schema-v13 marker");
    if (schema_marker != std::string::npos) {
        spread_in_v5.replace(schema_marker,
                             std::string_view("\"schema_version\": 13").size(),
                             "\"schema_version\": 5");
    }
    expect(!parse(spread_in_v5, decoded, error),
           "native v5 rejects the schema-v6 output spread field");
}

void test_v4_migration_preserves_output_reverb() {
    auto legacy = minimal_document();
    legacy.output_dsp.reverb.enabled = true;
    legacy.output_dsp.reverb.mode = OutputReverbMode::Plate;
    legacy.output_dsp.reverb.time_seconds = 2.7F;
    legacy.output_dsp.reverb.predelay_ms = 24.0F;
    legacy.output_dsp.reverb.color_percent = 61.0F;
    legacy.output_dsp.reverb.mix_percent = 42.0F;
    std::string json;
    std::string error;
    expect(serialize(legacy, json, error),
           "native-v13 fixture serializes before constructing a v4 migration case");
    strip_spread_fields_for_legacy_fixture(json);
    const std::string current_version = "\"schema_version\": 13";
    const auto version_position = json.find(current_version);
    expect(version_position != std::string::npos,
           "native-v13 fixture has its version marker");
    if (version_position != std::string::npos) {
        json.replace(version_position, current_version.size(),
                     "\"schema_version\": 4");
    }

    PresetDocument migrated;
    expect(parse(json, migrated, error), "native v4 preset migrates to v11");
    expect(migrated.schema_version == kCurrentSchemaVersion &&
               migrated.output_dsp.reverb.enabled &&
               migrated.output_dsp.reverb.mode == OutputReverbMode::Plate &&
               migrated.output_dsp.reverb.time_seconds == 2.7F &&
               migrated.output_dsp.reverb.predelay_ms == 24.0F &&
               migrated.output_dsp.reverb.color_percent == 61.0F &&
               migrated.output_dsp.reverb.mix_percent == 42.0F &&
               !migrated.output_dsp.spread.enabled,
           "v4 migration preserves its separate output reverb fields");

    const auto serialize_as_v4 = [&](PresetDocument source) {
        std::string source_json;
        expect(serialize(source, source_json, error),
               "schema-v6 Spring fixture serializes before v4 rejection test");
        strip_spread_fields_for_legacy_fixture(source_json);
        const auto marker = source_json.find(current_version);
        expect(marker != std::string::npos,
               "schema-v6 Spring fixture includes its version marker");
        if (marker != std::string::npos) {
            source_json.replace(marker, current_version.size(),
                                "\"schema_version\": 4");
        }
        return source_json;
    };

    auto spring_root = minimal_document();
    spring_root.output_dsp.reverb.mode = OutputReverbMode::Spring;
    const auto spring_root_v4 = serialize_as_v4(spring_root);
    expect(!parse(spring_root_v4, migrated, error),
           "native v4 rejects the schema-v5 Spring output mode");

    auto spring_scene = minimal_document();
    Scene scene;
    scene.id = "scene.spring-output";
    scene.name = "Spring output";
    scene.output_dsp = spring_scene.output_dsp;
    scene.output_dsp->reverb.mode = OutputReverbMode::Spring;
    spring_scene.scenes.push_back(scene);
    const auto spring_scene_v4 = serialize_as_v4(spring_scene);
    expect(!parse(spring_scene_v4, migrated, error),
           "native v4 rejects the schema-v5 Spring scene output mode");
}

void test_v3_migration_defaults_output_reverb_off() {
    constexpr std::string_view legacy = R"json({
      "format":"multifx.preset",
      "schema_version":3,
      "id":"preset.v3",
      "name":"Schema v3",
      "revision":1,
      "routing":{"mode":"serial","input_layout":"stereo","output_layout":"stereo"},
      "tempo":{"bpm":120,"sync":false},
      "quality":{"profile":"balanced","oversampling":1},
      "output_dsp":{
        "modulation":{"enabled":false,"type":"chorus","voices":{
          "chorus":{"rate_hz":1,"depth_percent":35,"level_percent":35},
          "tremolo":{"rate_hz":4,"depth_percent":55,"level_percent":100},
          "phaser":{"rate_hz":0.6,"depth_percent":55,"level_percent":65},
          "flanger":{"rate_hz":0.25,"depth_percent":35,"level_percent":35}}},
        "delay":{"enabled":false,"time_ms":320,"feedback_percent":25,"mix_percent":18}},
      "stages":[],"assets":[],"controllers":[],"scenes":[]
    })json";
    PresetDocument migrated;
    std::string error;
    expect(parse(legacy, migrated, error), "native v3 preset migrates to v11");
    expect(migrated.schema_version == kCurrentSchemaVersion &&
               !migrated.output_dsp.reverb.enabled &&
               migrated.output_dsp.reverb.mode == OutputReverbMode::Room &&
               migrated.output_dsp.reverb.time_seconds == 1.5F &&
               migrated.output_dsp.reverb.mix_percent == 15.0F &&
               !migrated.output_dsp.spread.enabled,
           "v3 migration preserves existing output settings and defaults new reverb off");
}

void test_v2_migration_defaults_output_dsp_off() {
    constexpr std::string_view legacy = R"json({
      "format":"multifx.preset",
      "schema_version":2,
      "id":"preset.v2",
      "name":"Schema v2",
      "revision":1,
      "routing":{"mode":"serial","input_layout":"stereo","output_layout":"stereo"},
      "tempo":{"bpm":120,"sync":false},
      "quality":{"profile":"balanced","oversampling":1},
      "stages":[],"assets":[],"controllers":[],"scenes":[]
    })json";
    PresetDocument migrated;
    std::string error;
    expect(parse(legacy, migrated, error), "native v2 preset migrates to v11");
    expect(migrated.schema_version == kCurrentSchemaVersion &&
               !migrated.output_dsp.modulation.enabled &&
               !migrated.output_dsp.delay.enabled &&
               !migrated.output_dsp.reverb.enabled &&
               !migrated.output_dsp.spread.enabled,
           "v2 migration defaults all post-chain output DSP off");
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
               migrated.scenes.empty() && !migrated.output_dsp.modulation.enabled &&
               !migrated.output_dsp.delay.enabled &&
               !migrated.output_dsp.reverb.enabled &&
               !migrated.output_dsp.spread.enabled,
           "v1 migration defaults newer collections and output DSP without inventing values");

    constexpr std::string_view legacy_v1_mbc = R"json({
      "format":"multifx.preset",
      "schema_version":1,
      "id":"preset.legacy-mbc",
      "name":"Legacy MBC",
      "revision":3,
      "routing":{"mode":"serial","input_layout":"mono","output_layout":"stereo"},
      "tempo":{"bpm":120,"sync":false},
      "quality":{"profile":"balanced","oversampling":1},
      "stages":[{"id":"stage.mbc","effect_id":"multiband-compressor",
        "effect_version":1,"enabled":true,"parameters":[]}]
    })json";
    PresetDocument migrated_mbc;
    expect(parse_with_diagnostic(legacy_v1_mbc, migrated_mbc, error,
                                 "v1 MBC preset migrates with safe defaults"),
           "legacy v1 MBC migration succeeds");
    if (!migrated_mbc.stages.empty()) {
        const auto migrated_peak = std::find_if(
            migrated_mbc.stages.front().parameters.begin(),
            migrated_mbc.stages.front().parameters.end(),
            [](const Parameter& parameter) {
                return parameter.id == "peak_maximize";
            });
        const auto migrated_mix = std::find_if(
            migrated_mbc.stages.front().parameters.begin(),
            migrated_mbc.stages.front().parameters.end(),
            [](const Parameter& parameter) { return parameter.id == "mix"; });
        expect(migrated_peak != migrated_mbc.stages.front().parameters.end() &&
                   migrated_peak->type == ParameterType::boolean &&
                   !std::get<bool>(migrated_peak->value) &&
                   migrated_mix != migrated_mbc.stages.front().parameters.end() &&
                   migrated_mix->type == ParameterType::number &&
                   std::get<double>(migrated_mix->value) == 1.0,
               "legacy v1 MBC receives Peak Maximize Off and Mix 100% defaults");
        constexpr std::array<std::string_view, 3U> harmonic_ids{
            "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
        bool modes_default_clean = true;
        for (const std::string_view id : harmonic_ids) {
            const auto mode = std::find_if(
                migrated_mbc.stages.front().parameters.begin(),
                migrated_mbc.stages.front().parameters.end(),
                [id](const Parameter& parameter) { return parameter.id == id; });
            modes_default_clean = modes_default_clean &&
                mode != migrated_mbc.stages.front().parameters.end() &&
                mode->type == ParameterType::choice &&
                std::get<std::string>(mode->value) == "clean";
        }
        expect(modes_default_clean,
               "legacy v1 MBC receives Clean defaults for all three bands");
    }

    std::string current;
    expect(serialize(migrated, current, error), "migrated preset serializes as v10");
    PresetDocument round_trip;
    parse_with_diagnostic(current, round_trip, error,
                          "migrated v8 preset reparses");
    expect(round_trip == migrated, "migration result is deterministic on round-trip");
}

Stage three_band_drive_stage() {
    Stage drive;
    drive.id = "stage.drive";
    drive.effect_id = "three-band-drive";
    drive.effect_version = 1U;
    drive.enabled = true;
    drive.parameters = {
        Parameter{"low_mid_crossover_hz", ParameterType::number, 220.0},
        Parameter{"mid_high_crossover_hz", ParameterType::number, 2800.0},
        Parameter{"mid_drive", ParameterType::number, 1.25},
        Parameter{"high_drive", ParameterType::number, 2.5},
        Parameter{"low_level_db", ParameterType::number, -6.0},
        Parameter{"mid_level_db", ParameterType::number, 3.0},
        Parameter{"high_level_db", ParameterType::number, -2.0},
        Parameter{"low_mute", ParameterType::boolean, false},
        Parameter{"mid_mute", ParameterType::boolean, true},
        Parameter{"high_mute", ParameterType::boolean, false},
        Parameter{"low_solo", ParameterType::boolean, false},
        Parameter{"mid_solo", ParameterType::boolean, false},
        Parameter{"high_solo", ParameterType::boolean, true},
        Parameter{"mid_character", ParameterType::choice, std::string("fuzz")},
        Parameter{"high_character", ParameterType::choice, std::string("fizz")},
        Parameter{"oversampling_4x", ParameterType::boolean, true},
        Parameter{"post_eq_80_hz_db", ParameterType::number, -6.0},
        Parameter{"post_eq_180_hz_db", ParameterType::number, -3.0},
        Parameter{"post_eq_400_hz_db", ParameterType::number, 0.0},
        Parameter{"post_eq_800_hz_db", ParameterType::number, 1.0},
        Parameter{"post_eq_1600_hz_db", ParameterType::number, 2.0},
        Parameter{"post_eq_3000_hz_db", ParameterType::number, 3.0},
        Parameter{"post_eq_5000_hz_db", ParameterType::number, 4.0},
    };
    return drive;
}

using tabletfx::audio::preset::fixtures::mono_guitar_synth_stage;

void test_mono_guitar_synth_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    document.stages = {mono_guitar_synth_stage()};
    document.scenes.push_back(Scene{
        "scene.square-arp", "Square arp",
        {SceneOverride{
            "stage.mono-synth", false,
            {Parameter{"waveform", ParameterType::choice,
                       std::string("square")},
             Parameter{"arpeggiator_enabled", ParameterType::boolean, false},
             Parameter{"arp_step_16_semitones", ParameterType::number, 24.0}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "Mono Guitar Synth v1 with all 30 controls and scene edits validates");
    expect(serialize(document, json, error),
           "Mono Guitar Synth base and scene parameters serialize");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == document,
           "all 30 Mono Guitar Synth controls and overrides round-trip");

    auto organ_v2 = document;
    organ_v2.stages.front().effect_version = 2U;
    organ_v2.stages.front().parameters.front().value = std::string("organ");
    organ_v2.scenes.front().overrides.front().parameters.front().value =
        std::string("organ");
    expect(validate(organ_v2, error),
           "Mono Guitar Synth v2 accepts the project-authored organ waveform");
    std::string organ_json;
    PresetDocument decoded_organ;
    expect(serialize(organ_v2, organ_json, error) &&
               parse(organ_json, decoded_organ, error) &&
               decoded_organ == organ_v2,
           "Mono Guitar Synth v2 organ waveform and scene round-trip");

    auto v1_organ = document;
    v1_organ.stages.front().parameters.front().value = std::string("organ");
    expect(!validate(v1_organ, error),
           "Mono Guitar Synth v1 rejects a v2-only organ waveform");

    auto v2_pwm = document;
    v2_pwm.stages.front().effect_version = 2U;
    expect(validate(v2_pwm, error),
           "Mono Guitar Synth v2 preserves existing waveform choices");

    auto four_operator_v3 = minimal_document();
    four_operator_v3.stages = {tabletfx::audio::preset::fixtures::
        mono_guitar_synth_v3_stage()};
    four_operator_v3.scenes.push_back(Scene{
        "scene.fm-routing", "FM routing",
        {SceneOverride{
            "stage.mono-synth", true,
            {Parameter{"fm_algorithm", ParameterType::choice,
                       std::string{"routing-12"}},
             Parameter{"fm_op4_feedback", ParameterType::number, 0.5}}}}});
    PresetDocument decoded_fm;
    std::string fm_json;
    expect(validate(four_operator_v3, error) &&
               serialize(four_operator_v3, fm_json, error) &&
               parse(fm_json, decoded_fm, error) &&
               decoded_fm == four_operator_v3,
           "Mono Guitar Synth v3 routing and operator controls round-trip");

    auto fm_before_schema_v13 = four_operator_v3;
    fm_before_schema_v13.schema_version = 12U;
    expect(!validate(fm_before_schema_v13, error),
           "Mono Guitar Synth v3 requires preset schema v13");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    missing_parameter.scenes.clear();
    expect(!validate(missing_parameter, error),
           "Mono Guitar Synth requires its complete saved state");

    auto invalid_waveform = document;
    invalid_waveform.stages.front().parameters.front().value =
        std::string("vendor-waveform");
    expect(!validate(invalid_waveform, error),
           "Mono Guitar Synth rejects unknown waveforms");

    auto fractional_step_count = document;
    fractional_step_count.stages.front().parameters[8].value = 5.5;
    expect(!validate(fractional_step_count, error),
           "Mono Guitar Synth rejects fractional arpeggiator step counts");

    auto invalid_scene_step_count = document;
    invalid_scene_step_count.scenes.front().overrides.front().parameters = {
        Parameter{"arpeggiator_steps", ParameterType::number, 1.5}};
    expect(!validate(invalid_scene_step_count, error),
           "Mono Guitar Synth scene overrides validate the merged stage state");
}

using tabletfx::audio::preset::fixtures::bass_attack_softener_stage;

void test_bass_attack_softener_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    document.stages = {bass_attack_softener_stage()};
    document.scenes.push_back(Scene{
        "scene.bass-attack", "Attack",
        {SceneOverride{
            "stage.bass-softener", true,
            {Parameter{"sensitivity", ParameterType::number, 3.75},
             Parameter{"softening", ParameterType::number, 0.8},
             Parameter{"tone_hz", ParameterType::number, 3200.0},
             Parameter{"mix", ParameterType::number, 1.0},
             Parameter{"level_db", ParameterType::number, -1.5},
             Parameter{"smoothing_ms", ParameterType::number, 20.0}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "Bass Attack Softener stores its complete disabled default state and scene override");
    expect(serialize(document, json, error),
           "Bass Attack Softener stage and scene serialize");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == document,
           "Bass Attack Softener all six parameters and enabled state round-trip");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    expect(!validate(missing_parameter, error),
           "Bass Attack Softener rejects incomplete saved state");

    auto wrong_type = document;
    wrong_type.stages.front().parameters.front() =
        Parameter{"sensitivity", ParameterType::choice, std::string("high")};
    expect(!validate(wrong_type, error),
           "Bass Attack Softener rejects a control with the wrong type");

    auto out_of_range = document;
    out_of_range.stages.front().parameters[0].value = 4.01;
    expect(!validate(out_of_range, error),
           "Bass Attack Softener rejects parameters beyond the project bounds");

    auto invalid_scene = document;
    invalid_scene.scenes.front().overrides.front().parameters[2].value = 18001.0;
    expect(!validate(invalid_scene, error),
           "Bass Attack Softener validates the merged scene parameters");

    auto unsupported_version = document;
    unsupported_version.stages.front().effect_version = 2U;
    expect(!validate(unsupported_version, error),
           "Bass Attack Softener rejects unsupported effect versions");
}

void test_poly_pitch_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    Stage pitch;
    pitch.id = "stage.poly-pitch";
    pitch.effect_id = "poly-pitch";
    pitch.enabled = true;
    pitch.parameters = {
        Parameter{"mode", ParameterType::number, 0.0},
        Parameter{"pitch_semitones", ParameterType::number, 7.5},
        Parameter{"expression_target_semitones", ParameterType::number, -12.0},
        Parameter{"expression_position_percent", ParameterType::number, 60.0},
        Parameter{"mix", ParameterType::number, 0.7},
        Parameter{"level_db", ParameterType::number, -1.5},
        Parameter{"global_mix_enabled", ParameterType::number, 1.0},
        Parameter{"global_mix_offset_pp", ParameterType::number, -20.0},
        Parameter{"pre_drop_pitch_semitones", ParameterType::number, 7.5},
        Parameter{"pre_drop_mix", ParameterType::number, 0.7},
    };
    document.stages = {pitch};
    document.scenes.push_back(Scene{
        "scene.poly-drop", "Drop Tune",
        {SceneOverride{
            "stage.poly-pitch", true,
            {Parameter{"mode", ParameterType::number, 2.0},
             Parameter{"pitch_semitones", ParameterType::number, -12.0},
             Parameter{"mix", ParameterType::number, 1.0},
             Parameter{"global_mix_enabled", ParameterType::number, 0.0}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "Poly Pitch accepts complete static controls and Drop Tune scene");
    expect(serialize(document, json, error) &&
               json.find("\"schema_version\": 13") != std::string::npos,
           "Poly Pitch serializes in native preset schema v13");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == document,
           "Poly Pitch base and Drop Tune controls round-trip");

    std::string legacy_v12 = json;
    const auto current_schema = legacy_v12.find("\"schema_version\": 13");
    expect(current_schema != std::string::npos,
           "Poly Pitch fixture includes the current schema marker");
    if (current_schema != std::string::npos) {
        legacy_v12.replace(current_schema,
                           std::string_view("\"schema_version\": 13").size(),
                           "\"schema_version\": 12");
    }
    expect(!parse(legacy_v12, decoded, error),
           "Poly Pitch requires schema v13");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    expect(!validate(missing_parameter, error),
           "Poly Pitch rejects an incomplete saved state");

    auto invalid_drop = document;
    invalid_drop.scenes.front().overrides.front().parameters[1].value = -11.5;
    expect(!validate(invalid_drop, error),
           "Drop Tune rejects fractional semitone intervals");
    invalid_drop = document;
    invalid_drop.scenes.front().overrides.front().parameters[2].value = 0.99;
    expect(!validate(invalid_drop, error),
           "Drop Tune requires fully shifted mix");
    invalid_drop = document;
    invalid_drop.scenes.front().overrides.front().parameters[3].value = 1.0;
    expect(validate(invalid_drop, error),
           "Drop Tune preserves the hidden Global Mix toggle for exit recall");
}

void test_celestial_reverb_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    Stage reverb;
    reverb.id = "stage.celestial";
    reverb.effect_id = "celestial-reverb";
    reverb.enabled = true;
    reverb.parameters = {
        Parameter{"mix", ParameterType::number, 0.55},
        Parameter{"decay_seconds", ParameterType::number, 4.35},
        Parameter{"pitch_1_semitones", ParameterType::number, -11.5},
        Parameter{"pitch_2_semitones", ParameterType::number, 7.5},
        Parameter{"pitch_decay_seconds", ParameterType::number, 3.65},
        Parameter{"high_cut_hz", ParameterType::number, 7300.0},
        Parameter{"blend", ParameterType::number, 0.6},
        Parameter{"spillover", ParameterType::number, 1.0},
    };
    document.stages = {reverb};
    document.scenes.push_back(Scene{
        "scene.celestial", "Pitch returns",
        {SceneOverride{"stage.celestial", false,
            {Parameter{"pitch_1_semitones", ParameterType::number, 0.0},
             Parameter{"pitch_2_semitones", ParameterType::number, 0.0},
             Parameter{"spillover", ParameterType::number, 0.0}}}}});

    std::string json;
    std::string error;
    PresetDocument decoded;
    expect(validate(document, error),
           "Celestial Reverb accepts all pitch, decay and spillover controls");
    expect(serialize(document, json, error) && parse(json, decoded, error) &&
               decoded == document,
           "Celestial Reverb settings and scene overrides round-trip");

    constexpr std::array<std::pair<std::size_t, double>, 8U> invalid_values{{
        {0U, 1.01}, {1U, 4.36}, {2U, 12.5}, {3U, -12.5},
        {4U, 12.05}, {5U, 7350.0}, {6U, -0.01}, {7U, 0.5},
    }};
    for (const auto& [index, value] : invalid_values) {
        auto invalid = document;
        invalid.stages.front().parameters[index].value = value;
        expect(!validate(invalid, error),
               "Celestial Reverb rejects an out-of-range or off-step control");
    }
    auto missing = document;
    missing.stages.front().parameters.pop_back();
    expect(!validate(missing, error),
           "Celestial Reverb rejects an incomplete saved state");
}

using tabletfx::audio::preset::fixtures::pick_burst_stage;

void test_pick_burst_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    document.stages = {pick_burst_stage()};
    document.scenes.push_back(Scene{
        "scene.pick-burst", "Pick Burst",
        {SceneOverride{
            "stage.pick-burst", true,
            {Parameter{"threshold_db", ParameterType::number, -40.0},
             Parameter{"decay_ms", ParameterType::number, 820.0},
             Parameter{"power", ParameterType::number, 0.9},
             Parameter{"tone_hz", ParameterType::number, 4100.0},
             Parameter{"mix", ParameterType::number, 0.75},
             Parameter{"level_db", ParameterType::number, 3.0}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "Pick Burst v1 keeps its complete disabled defaults in the current schema");
    expect(serialize(document, json, error),
           "Pick Burst base and scene controls serialize as native schema v13");
    expect(json.find("\"schema_version\": 13") != std::string::npos,
           "Pick Burst remains available in current native schema v13");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == document,
           "Pick Burst enabled state and all six controls round-trip");

    std::string legacy_v12 = json;
    const auto current_schema = legacy_v12.find("\"schema_version\": 13");
    expect(current_schema != std::string::npos,
           "Pick Burst fixture has the current native schema marker");
    if (current_schema != std::string::npos) {
        legacy_v12.replace(current_schema,
                           std::string_view("\"schema_version\": 13").size(),
                           "\"schema_version\": 12");
    }
    expect(parse(legacy_v12, decoded, error) && decoded == document,
           "native v12 Pick Burst presets remain compatible with v13");

    std::string legacy_v11 = json;
    const auto pick_burst_schema = legacy_v11.find("\"schema_version\": 13");
    expect(pick_burst_schema != std::string::npos,
           "Pick Burst fixture has the current native schema marker");
    if (pick_burst_schema != std::string::npos) {
        legacy_v11.replace(pick_burst_schema, std::string_view("\"schema_version\": 13").size(),
                           "\"schema_version\": 11");
    }
    expect(!parse(legacy_v11, decoded, error),
           "native schema v11 rejects a v12-only Pick Burst stage");

    auto compatible = minimal_document();
    std::string compatible_json;
    expect(serialize(compatible, compatible_json, error),
           "current schema preset serializes before the v11 migration check");
    const auto compatible_schema = compatible_json.find("\"schema_version\": 13");
    expect(compatible_schema != std::string::npos,
           "compatible fixture has the current schema marker");
    if (compatible_schema != std::string::npos) {
        compatible_json.replace(
            compatible_schema,
            std::string_view("\"schema_version\": 13").size(),
            "\"schema_version\": 11");
    }
    expect(parse(compatible_json, decoded, error) &&
               decoded.schema_version == kCurrentSchemaVersion &&
               decoded.id == compatible.id,
           "native schema v11 presets migrate to v13 without losing identity");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    expect(!validate(missing_parameter, error),
           "Pick Burst rejects an incomplete saved state");

    auto wrong_type = document;
    wrong_type.stages.front().parameters.front() =
        Parameter{"threshold_db", ParameterType::choice, std::string("hot")};
    expect(!validate(wrong_type, error),
           "Pick Burst rejects a control with the wrong type");

    auto out_of_range = document;
    out_of_range.stages.front().parameters[0].value = -5.0;
    expect(!validate(out_of_range, error),
           "Pick Burst rejects values outside its supported range");

    auto invalid_scene = document;
    invalid_scene.scenes.front().overrides.front().parameters[1].value = 1200.1;
    expect(!validate(invalid_scene, error),
           "Pick Burst validates merged scene parameters");

    auto unsupported_version = document;
    unsupported_version.stages.front().effect_version = 2U;
    expect(!validate(unsupported_version, error),
           "Pick Burst rejects unsupported effect versions");
}

void test_three_band_drive_stage_schema_round_trip_and_validation() {
    auto document = minimal_document();
    document.stages = {three_band_drive_stage()};
    document.scenes.push_back(Scene{
        "scene.drive", "Drive scene",
        {SceneOverride{
            "stage.drive", true,
            {Parameter{"mid_drive", ParameterType::number, 2.25},
             Parameter{"mid_character", ParameterType::choice,
                       std::string("tube")},
             Parameter{"post_eq_800_hz_db", ParameterType::number, -4.0}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "ThreeBandDrive v1 document with all ordinary controls validates");
    expect(serialize(document, json, error),
           "ThreeBandDrive v1 base and scene parameters serialize");
    PresetDocument decoded;
    expect(parse(json, decoded, error),
           "ThreeBandDrive v1 base and scene parameters parse");
    expect(decoded == document,
           "all 23 ThreeBandDrive controls survive native preset round-trip");

    auto invalid_drive = document;
    invalid_drive.stages.front().parameters[3].value = 4.01;
    expect(!validate(invalid_drive, error),
           "ThreeBandDrive rejects drive above the 4.0 project bound");

    auto invalid_levels = document;
    invalid_levels.stages.front().parameters[4].value = -24.1;
    expect(!validate(invalid_levels, error),
           "ThreeBandDrive rejects band level below -24 dB");

    auto invalid_eq = document;
    invalid_eq.stages.front().parameters[22].value = 12.1;
    expect(!validate(invalid_eq, error),
           "ThreeBandDrive rejects post-EQ gain above +12 dB");

    auto invalid_voice = document;
    invalid_voice.stages.front().parameters[13].value = std::string("invalid");
    expect(!validate(invalid_voice, error),
           "ThreeBandDrive rejects an unsupported Mid voice choice");

    auto invalid_type = document;
    invalid_type.stages.front().parameters[7] =
        Parameter{"low_mute", ParameterType::number, 0.0};
    expect(!validate(invalid_type, error),
           "ThreeBandDrive rejects a mute flag with a numeric type");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    expect(!validate(missing_parameter, error),
           "ThreeBandDrive requires all 23 ordinary parameters");

    auto invalid_crossover = document;
    invalid_crossover.stages.front().parameters[0].value = 800.0;
    invalid_crossover.stages.front().parameters[1].value = 850.0;
    expect(!validate(invalid_crossover, error),
           "ThreeBandDrive requires at least 100 Hz crossover separation");

    auto invalid_scene_crossover = document;
    invalid_scene_crossover.scenes.front().overrides.front().parameters = {
        Parameter{"low_mid_crossover_hz", ParameterType::number, 2700.0},
        Parameter{"mid_high_crossover_hz", ParameterType::number, 2750.0}};
    expect(!validate(invalid_scene_crossover, error),
           "ThreeBandDrive scene overrides preserve crossover separation");

    auto unsupported_version = document;
    unsupported_version.stages.front().effect_version = 2U;
    expect(!validate(unsupported_version, error),
           "ThreeBandDrive rejects unsupported effect versions");
}

void test_manual_thru_zero_flanger_stage_round_trip_and_validation() {
    auto document = minimal_document();
    Stage flanger;
    flanger.id = "stage.drive";
    flanger.effect_id = "manual-thru-zero-flanger";
    flanger.effect_version = 1U;
    flanger.enabled = true;
    flanger.parameters = {
        Parameter{"minimum_time_ms", ParameterType::number, 0.34},
        Parameter{"maximum_time_ms", ParameterType::number, 8.0},
        Parameter{"manual", ParameterType::number, 6.25},
        Parameter{"dry_delay_position", ParameterType::number, 0.5},
        Parameter{"feedback_percent", ParameterType::number, -25.0},
        Parameter{"phase_reverse", ParameterType::number, 2.0},
        Parameter{"mix", ParameterType::number, 0.65},
        Parameter{"smoothing_ms", ParameterType::number, 15.0},
        Parameter{"mode", ParameterType::number, 1.0},
        Parameter{"lfo_rate_hz", ParameterType::number, 1.25},
        Parameter{"lfo_depth", ParameterType::number, 7.5},
        Parameter{"lfo_waveform", ParameterType::number, 1.0},
        Parameter{"lfo_phase_degrees", ParameterType::number, 90.0},
        Parameter{"vco_response", ParameterType::number, 2.0},
        Parameter{"vco_exponent", ParameterType::number, 1.5},
        Parameter{"lfo_high_cut_hz", ParameterType::number, 25.0},
        Parameter{"lfo_bypass_reset", ParameterType::number, 1.0},
        Parameter{"auto_depth", ParameterType::number, 2.0},
        Parameter{"bass_focus_amount", ParameterType::number, 0.35},
        Parameter{"lfo_quantize_steps", ParameterType::number, 8.0},
        Parameter{"tempo_sync", ParameterType::number, 1.0},
        Parameter{"tempo_bpm", ParameterType::number, 90.0},
        Parameter{"tap_division", ParameterType::number, 7.0},
        Parameter{"lfo1_sync", ParameterType::number, 0.0},
    };
    document.stages = {flanger};
    document.scenes.push_back(Scene{
        "scene.flanger", "Flanger",
        {SceneOverride{"stage.drive", true,
                       {Parameter{"manual", ParameterType::number, 8.5}}}}});

    std::string json;
    std::string error;
    PresetDocument decoded;
    expect(validate(document, error),
           "Through-Zero Flanger accepts its complete supported control set");
    expect(serialize(document, json, error) && parse(json, decoded, error),
           "Through-Zero Flanger preset and scene serialize and parse");
    expect(decoded == document,
           "all 24 Through-Zero Flanger controls and scene edits round-trip");

    const auto rejects = [&](std::string_view id, double value,
                             std::string_view message) {
        auto invalid = document;
        auto& parameters = invalid.stages.front().parameters;
        const auto found = std::find_if(parameters.begin(), parameters.end(),
            [id](const Parameter& parameter) { return parameter.id == id; });
        if (found != parameters.end()) found->value = value;
        expect(!validate(invalid, error), message);
    };
    rejects("minimum_time_ms", 0.345,
            "Through-Zero Flanger rejects off-grid delay times");
    rejects("maximum_time_ms", 0.34,
            "Through-Zero Flanger requires a positive delay span");
    rejects("lfo_quantize_steps", 1.0,
            "Through-Zero Flanger quantize must be off or use 2-16 steps");
    auto invalid_sync = document;
    const auto lfo1_sync = std::find_if(
        invalid_sync.stages.front().parameters.begin(),
        invalid_sync.stages.front().parameters.end(),
        [](const Parameter& parameter) { return parameter.id == "lfo1_sync"; });
    if (lfo1_sync != invalid_sync.stages.front().parameters.end()) {
        lfo1_sync->value = 1.0;
    }
    expect(!validate(invalid_sync, error),
           "Through-Zero Flanger rejects simultaneous tempo and LFO1 sync");

    auto missing_parameter = document;
    missing_parameter.stages.front().parameters.pop_back();
    expect(!validate(missing_parameter, error),
           "Through-Zero Flanger requires all 24 parameters");
}

void test_octobot_stage_round_trip_and_validation() {
    auto document = minimal_document();
    Stage octobot;
    octobot.id = "stage.octobot";
    octobot.effect_id = "octobot";
    octobot.effect_version = 1U;
    octobot.enabled = true;
    octobot.parameters = {
        Parameter{"direct", ParameterType::number, 0.65},
        Parameter{"down", ParameterType::number, 0.20},
        Parameter{"sizzle", ParameterType::number, 0.25},
    };
    document.stages = {octobot};
    document.scenes.push_back(Scene{
        "scene.octobot", "Octobot Lead",
        {SceneOverride{"stage.octobot", true,
                       {Parameter{"down", ParameterType::number, 0.42}}}}});

    std::string json;
    std::string error;
    PresetDocument decoded;
    expect(validate(document, error),
           "Octobot accepts its complete three-level control set");
    expect(serialize(document, json, error) && parse(json, decoded, error),
           "Octobot preset and scene serialize and parse");
    expect(decoded == document,
           "Octobot branch levels and scene edit round-trip");

    auto invalid = document;
    invalid.stages.front().parameters.front().value = 1.01;
    expect(!validate(invalid, error), "Octobot rejects levels above 100 percent");
    invalid = document;
    invalid.stages.front().parameters[1].value = 0.205;
    expect(!validate(invalid, error), "Octobot rejects off-grid level values");
    invalid = document;
    invalid.stages.front().parameters.pop_back();
    expect(!validate(invalid, error), "Octobot requires all three branch levels");
    invalid = document;
    invalid.stages.front().effect_version = 2U;
    expect(!validate(invalid, error), "Octobot rejects unsupported effect versions");
}

void test_tape_echo_stage_round_trip_and_validation() {
    auto document = minimal_document();
    Stage tape;
    tape.id = "stage.tape";
    tape.effect_id = "tape-echo";
    tape.effect_version = 1U;
    tape.enabled = true;
    tape.parameters = {
        Parameter{"time_mode", ParameterType::number, 1.0},
        Parameter{"time_ms", ParameterType::number, 523.0},
        Parameter{"tempo_bpm", ParameterType::number, 137.0},
        Parameter{"tap_division", ParameterType::number, 7.0},
        Parameter{"feedback", ParameterType::number, 0.43},
        Parameter{"mix", ParameterType::number, 0.61},
        Parameter{"record_level", ParameterType::number, 0.47},
        Parameter{"tape_bias", ParameterType::number, 0.62},
        Parameter{"tape_noise", ParameterType::number, 0.13},
        Parameter{"wow_flutter", ParameterType::number, 0.38},
        Parameter{"spillover", ParameterType::number, 1.0},
        Parameter{"independent_stereo_times", ParameterType::number, 1.0},
        Parameter{"left_time_ms", ParameterType::number, 411.0},
        Parameter{"right_time_ms", ParameterType::number, 733.0},
        Parameter{"left_tap_division", ParameterType::number, 6.0},
        Parameter{"right_tap_division", ParameterType::number, 9.0},
    };
    document.stages = {tape};
    document.scenes.push_back(Scene{
        "scene.tape", "Tape Echo variation",
        {SceneOverride{"stage.tape", true,
                       {Parameter{"wow_flutter", ParameterType::number, 0.42}}}}});

    std::string json;
    std::string error;
    PresetDocument decoded;
    expect(validate(document, error), "Tape Echo accepts all sixteen controls");
    expect(serialize(document, json, error) && parse(json, decoded, error),
           "Tape Echo preset and scene serialize and parse");
    expect(decoded == document,
           "Tape Echo retains dormant timing values and scene overrides");

    auto invalid = document;
    invalid.stages.front().parameters[0].value = 1.5;
    expect(!validate(invalid, error), "Tape Echo rejects fractional time modes");
    invalid = document;
    invalid.stages.front().parameters[4].value = 0.435;
    expect(!validate(invalid, error), "Tape Echo rejects off-grid feedback");
    invalid = document;
    invalid.stages.front().parameters[15].value = 14.0;
    expect(!validate(invalid, error), "Tape Echo rejects divisions above its range");
    invalid = document;
    invalid.stages.front().parameters.pop_back();
    expect(!validate(invalid, error), "Tape Echo requires every dormant and active control");
    invalid = document;
    invalid.stages.front().effect_version = 2U;
    expect(!validate(invalid, error), "Tape Echo rejects unsupported effect versions");
}

void test_octave_fuzz_stage_round_trip_and_validation() {
    auto document = minimal_document();
    Stage octave_fuzz;
    octave_fuzz.id = "stage.octave-fuzz";
    octave_fuzz.effect_id = "octave-fuzz";
    octave_fuzz.effect_version = 1U;
    octave_fuzz.enabled = true;
    octave_fuzz.parameters = {
        Parameter{"boost", ParameterType::number, 0.67},
        Parameter{"volume", ParameterType::number, 1.35},
        Parameter{"octave_switch", ParameterType::number, 0.0},
    };
    document.stages = {octave_fuzz};
    document.scenes.push_back(Scene{
        "scene.octave-fuzz", "Fuzz only",
        {SceneOverride{"stage.octave-fuzz", true,
                       {Parameter{"octave_switch", ParameterType::number, 1.0}}}}});

    std::string json;
    std::string error;
    PresetDocument decoded;
    expect(validate(document, error), "Octave Fuzz accepts all three project controls");
    expect(serialize(document, json, error) && parse(json, decoded, error),
           "Octave Fuzz preset and scene serialize and parse");
    expect(decoded == document,
           "Octave Fuzz boost, output level, switch and scene override round-trip");

    auto invalid = document;
    invalid.stages.front().parameters[0].value = 0.675;
    expect(!validate(invalid, error), "Octave Fuzz rejects off-grid boost");
    invalid = document;
    invalid.stages.front().parameters[1].value = 2.01;
    expect(!validate(invalid, error), "Octave Fuzz rejects volume above its range");
    invalid = document;
    invalid.stages.front().parameters[2].value = 0.5;
    expect(!validate(invalid, error), "Octave Fuzz rejects a fractional switch");
    invalid = document;
    invalid.stages.front().parameters.pop_back();
    expect(!validate(invalid, error), "Octave Fuzz requires all controls");
    invalid = document;
    invalid.stages.front().effect_version = 2U;
    expect(!validate(invalid, error), "Octave Fuzz rejects unsupported effect versions");
}

void test_three_band_drive_v2_custom_ir_persistence_and_validation() {
    auto document = minimal_document();
    auto drive = three_band_drive_stage();
    drive.effect_version = 2U;
    drive.parameters.push_back(Parameter{
        "custom_cabinet_ir_enabled", ParameterType::boolean, true});
    drive.cabinet_fir_coefficients = {0.75F, -0.125F, 0.0625F, -0.015625F};
    drive.cabinet_fir_sample_rate_hz = 48000U;
    document.stages = {drive};
    document.scenes.push_back(Scene{
        "scene.drive-ir-off", "IR Off",
        {SceneOverride{
            "stage.drive", std::nullopt,
            {Parameter{"custom_cabinet_ir_enabled", ParameterType::boolean,
                       false}}}}});

    std::string json;
    std::string error;
    expect(validate(document, error),
           "ThreeBandDrive v2 accepts a bounded enabled cabinet FIR");
    expect(serialize(document, json, error),
           "ThreeBandDrive v2 cabinet FIR serializes in the native preset");
    PresetDocument decoded;
    expect(parse(json, decoded, error) && decoded == document,
           "ThreeBandDrive v2 cabinet FIR and scene enable state round-trip");

    auto disabled_without_coefficients = document;
    disabled_without_coefficients.stages.front().cabinet_fir_coefficients.clear();
    disabled_without_coefficients.stages.front().cabinet_fir_sample_rate_hz = 0U;
    disabled_without_coefficients.stages.front().parameters.back().value = false;
    disabled_without_coefficients.scenes.clear();
    expect(validate(disabled_without_coefficients, error),
           "ThreeBandDrive v2 preserves an off default without cabinet FIR data");

    auto enabled_without_coefficients = disabled_without_coefficients;
    enabled_without_coefficients.stages.front().parameters.back().value = true;
    expect(!validate(enabled_without_coefficients, error),
           "ThreeBandDrive cannot enable a cabinet FIR with no coefficients");

    auto oversized = document;
    oversized.stages.front().cabinet_fir_coefficients.resize(513U, 0.0F);
    expect(!validate(oversized, error),
           "ThreeBandDrive rejects cabinet FIRs above 512 taps");

    auto nonfinite = document;
    nonfinite.stages.front().cabinet_fir_coefficients[1] =
        std::numeric_limits<float>::quiet_NaN();
    expect(!validate(nonfinite, error),
           "ThreeBandDrive rejects non-finite persisted cabinet FIR taps");

    auto out_of_range = document;
    out_of_range.stages.front().cabinet_fir_coefficients[1] = 16.01F;
    expect(!validate(out_of_range, error),
           "ThreeBandDrive rejects persisted cabinet FIR taps above magnitude 16");

    auto missing_sample_rate = document;
    missing_sample_rate.stages.front().cabinet_fir_sample_rate_hz = 0U;
    expect(!validate(missing_sample_rate, error),
           "ThreeBandDrive requires the exact sample rate for stored FIR taps");

    auto v1_with_coefficients = document;
    v1_with_coefficients.stages.front().effect_version = 1U;
    expect(!validate(v1_with_coefficients, error),
           "ThreeBandDrive v1 cannot silently retain v2 cabinet FIR state");
}

void test_multi_delay_document() {
    auto document = minimal_document();
    auto& stage = document.stages.front();
    stage.effect_id = "multi-delay";
    stage.parameters.clear();
    const auto number = [&](std::string id, double value) {
        stage.parameters.push_back({std::move(id), ParameterType::number, value});
    };
    number("topology", 0);
    number("tempo", 120);
    number("series_feedback", 0);
    number("series_send", 3);
    number("series_return", 0);
    number("diffusor_master_time", 100);
    number("diffusor_master_feedback", 50);
    number("diffusor_frequency_left", 1000);
    number("diffusor_frequency_right", 1000);
    number("diffusor_q_left", 0);
    number("diffusor_q_right", 0);
    number("diffusor_master_frequency", 1);
    number("diffusor_master_q", 1);
    number("diffusor_stereo_spread", 0);
    number("diff_lfo_waveform", 0);
    number("diff_lfo_phase_degrees", 90);
    number("diff_lfo_rate_mode", 0);
    number("diff_lfo_rate_hz", 0.5);
    number("diff_lfo_division", 4);
    number("diff_lfo_depth_octaves", 0);
    number("diffusor_swell_enabled", 0);
    number("diffusor_swell_threshold", -70);
    number("diffusor_swell_attack", 400);
    number("diffusor_swell_release", 15);
    number("motor_speed", 1);
    number("mix", 25);
    number("level", 0);
    number("kill_dry_enabled", 0);
    number("global_mix_enabled", 0);
    number("global_mix_offset", 0);
    number("input_select", 2);
    number("input_gain", 0);
    number("echo_drive_enabled", 0);
    number("echo_drive_db", 6);
    number("ducker_threshold", -30);
    number("ducker_attenuation", 0);
    number("ducker_release", 250);
    number("low_cut", 20);
    number("low_cut_slope", 6);
    number("high_cut", 20000);
    number("high_cut_slope", 6);
    number("bandpass_master_frequency", 1);
    number("bandpass_master_q", 0);
    number("band_lfo_waveform", 0);
    number("band_lfo_phase_degrees", 90);
    number("band_lfo_rate_mode", 0);
    number("band_lfo_rate_hz", 0.5);
    number("band_lfo_division", 4);
    number("band_lfo_depth_octaves", 0);
    number("lfo1_waveform", 0);
    number("lfo1_phase_degrees", 90);
    number("lfo1_rate_mode", 0);
    number("lfo1_rate_hz", 0.5);
    number("lfo1_division", 4);
    number("lfo1_depth_ms", 0);
    number("chorus_master_rate", 1);
    number("chorus_master_depth", 1);
    number("ring_mod_master_frequency", 1);
    number("ring_mod_master_mix", 0);
    number("comb_type", 0);
    number("comb_master_time", 1);
    number("comb_master_depth", 0);
    number("line1_time_mode", 0);
    number("line1_time_ms", 250);
    number("line1_division", 4);
    number("line1_feedback", 0);
    number("line1_cross_feedback", 0);
    number("line1_level", 100);
    number("line1_pan", 10);
    number("line1_ring_mod_frequency_hz", 440);
    number("line1_ring_mod_mix", 0);
    number("line1_bandpass_frequency_hz", 1000);
    number("line1_bandpass_q", 1);
    number("line1_chorus_rate_hz", 0.5);
    number("line1_chorus_depth_ms", 0);
    number("line1_comb_time_ms", 2);
    number("line1_comb_feedback", 50);
    const auto first = stage.parameters;
    for (const auto& p : first) {
        if (p.id.starts_with("lfo1_")) number("lfo2_" + p.id.substr(5), std::get<double>(p.value));
        if (p.id.starts_with("line1_")) {
            for (int i = 2; i <= 4; ++i)
                number("line" + std::to_string(i) + p.id.substr(5), std::get<double>(p.value));
        }
    }
    std::string json, error;
    PresetDocument decoded;
    document.scenes = {Scene{"scene.tape", "Tape", {
        SceneOverride{stage.id, true, stage.parameters}}}};
    auto& params = document.scenes.front().overrides.front().parameters;
    params.front().value = 5.0;
    for (auto& p : params)
        if (p.id == "diffusor_master_feedback") p.value = 200.0;
    expect(stage.parameters.size() == 128 && serialize(document, json, error) &&
           parse(json, decoded, error) && document == decoded,
           "Multi-Delay preserves 128 base and scene controls");
    params.front().value = 0.0;
    expect(!validate(document, error), "Parallel rejects Tape master feedback");
    params = {{"line4_time_ms", ParameterType::number, 2000.0}};
    expect(validate(document, error), "Multi-Delay accepts partial line edits");
    params.front().value = 1999.5;
    expect(!validate(document, error), "Multi-Delay rejects fractional tap milliseconds");
    document.scenes.clear();
    stage.parameters.pop_back();
    expect(!validate(document, error), "Multi-Delay requires all dormant controls");
}

void test_stage_and_collection_bounds() {
    expect(parameter_limit("plex-delay") == kPlexDelayParameters &&
           parameter_limit("plex-delay", kMaxParametersPerOverride) ==
               kPlexDelayParameters,
           "Plex Matrix Delay admits 104 base and scene controls");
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
    expect(validate(document, error), "18 ordered stages are accepted");
    document.stages.push_back(Stage{"stage.too-many", "effect.test", 1U});
    expect(!validate(document, error), "19 stages are rejected");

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

void test_delay_stereo_wet_width_requires_stage_version_two() {
    auto document = minimal_document();
    auto& delay = document.stages.front();
    delay.effect_id = "delay";
    delay.effect_version = 2U;
    delay.parameters = {
        Parameter{"time_ms", ParameterType::number, 350.0},
        Parameter{"feedback", ParameterType::number, 0.25},
        Parameter{"mix", ParameterType::number, 0.25},
        Parameter{"stereo_wet_width", ParameterType::number, 0.0}};

    std::string error;
    expect(validate(document, error),
           "Delay v2 accepts an explicit stereo wet width in range");
    std::string json;
    PresetDocument decoded;
    expect(serialize(document, json, error) && parse(json, decoded, error) &&
               decoded == document,
           "Delay v2 stereo wet width round-trips in native presets");
    auto scene_width = document;
    scene_width.scenes = {Scene{"scene.width", "Width", {
        SceneOverride{delay.id, true, {{"stereo_wet_width", ParameterType::number, 2.0}}}}}};
    expect(validate(scene_width, error), "Delay accepts a partial width scene");
    scene_width.scenes.front().overrides.front().parameters.front().value = 2.01;
    expect(!validate(scene_width, error), "Delay rejects excessive scene width");

    auto legacy_with_new_parameter = document;
    legacy_with_new_parameter.stages.front().effect_version = 1U;
    expect(!validate(legacy_with_new_parameter, error),
           "Delay v1 rejects the v2 stereo wet width parameter");

    auto unsupported_version = document;
    unsupported_version.stages.front().effect_version = 3U;
    expect(!validate(unsupported_version, error),
           "Delay rejects an unsupported stage effect version");

    auto missing_width = document;
    missing_width.stages.front().parameters.pop_back();
    expect(!validate(missing_width, error),
           "Delay v2 requires its stereo wet width field");

    auto out_of_range = document;
    out_of_range.stages.front().parameters.back().value = 2.01;
    expect(!validate(out_of_range, error),
           "Delay v2 rejects a stereo wet width above 200 percent");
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

void test_stage_enabled_edit_preserves_scene_data() {
    auto document = minimal_document();
    document.stages.front().enabled = true;
    document.scenes.push_back(Scene{
        "scene.a", "Scene A",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 6.0}}}}});
    document.scenes.push_back(Scene{
        "scene.b", "Scene B",
        {SceneOverride{"stage.gain", false,
                       {Parameter{"level", ParameterType::number, -3.0}}}}});
    const auto original_other_scene = document.scenes[1];

    std::string error;
    expect(set_stage_enabled(document, "scene.a", "stage.gain", false, error),
           "scene stage enabled state can be changed");
    expect(document.scenes[0].overrides[0].parameters ==
               std::vector<Parameter>{
                   Parameter{"level", ParameterType::number, 6.0}},
           "changing bypass preserves other parameters in the same scene");
    expect(document.scenes[0].overrides[0].enabled == std::optional<bool>{false},
           "scene bypass override records the requested value");
    expect(document.scenes[1] == original_other_scene,
           "changing one scene leaves all other scenes unchanged");
    expect(document.stages.front().enabled,
           "editing a scene does not change the base-stage bypass value");

    expect(set_stage_enabled(document, {}, "stage.gain", false, error),
           "base-stage enabled state can be changed");
    expect(!document.stages.front().enabled,
           "base-stage edit updates the base state");
    expect(document.scenes[0].overrides[0].enabled == std::optional<bool>{false},
           "base-stage edit preserves explicit scene bypass overrides");
    expect(document.scenes[1] == original_other_scene,
           "base-stage edit preserves unrelated scene parameters");

    const auto before_failure = document;
    expect(!set_stage_enabled(document, "missing.scene", "stage.gain", false,
                              error),
           "missing scene edits are rejected");
    expect(document == before_failure,
           "rejected scene edit leaves the complete document unchanged");
    expect(!set_stage_enabled(document, "scene.a", "missing.stage", false,
                              error),
           "missing stage edits are rejected");
    expect(document == before_failure,
           "rejected stage edit leaves the complete document unchanged");

    std::string json;
    expect(serialize(document, json, error),
           "edited document serializes with its scenes");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "edited document reparses");
    expect(decoded == document, "edited scenes survive a document round-trip");
}

void test_stage_parameter_edit_preserves_base_and_scene_data() {
    auto document = minimal_document();
    document.stages.front().enabled = true;
    document.stages.front().parameters.push_back(
        Parameter{"tone", ParameterType::number, 0.5});
    document.scenes.push_back(Scene{
        "scene.a", "Scene A",
        {SceneOverride{"stage.gain", false,
                       {Parameter{"level", ParameterType::number, 6.0},
                        Parameter{"tone", ParameterType::number, 1.0}}}}});
    document.scenes.push_back(Scene{
        "scene.b", "Scene B",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, -3.0}}}}});
    document.scenes.push_back(Scene{
        "scene.c", "Scene C",
        {SceneOverride{"stage.gain", false, {}}}});
    const auto original_other_scene = document.scenes[1];

    std::string error;
    expect(set_stage_parameter(
               document, "scene.a", "stage.gain",
               Parameter{"level", ParameterType::number, 9.0}, error),
           "scene stage parameter can be changed");
    expect(document.scenes[0].overrides[0].enabled == std::optional<bool>{false},
           "parameter edit preserves the same-scene enabled override");
    expect(document.scenes[0].overrides[0].parameters ==
               std::vector<Parameter>{
                   Parameter{"level", ParameterType::number, 9.0},
                   Parameter{"tone", ParameterType::number, 1.0}},
           "parameter edit updates one value and preserves other scene parameters");
    expect(document.scenes[1] == original_other_scene,
           "parameter edit leaves other scenes unchanged");
    expect(document.stages.front().parameters.front().value ==
               ParameterValue{0.0},
           "scene parameter edit leaves the base parameter unchanged");

    expect(set_stage_parameter(
               document, {}, "stage.gain",
               Parameter{"level", ParameterType::number, -6.0}, error),
           "base stage parameter can be changed");
    expect(document.stages.front().parameters.front().value ==
               ParameterValue{-6.0},
           "base parameter edit updates the base value");
    expect(document.scenes[0].overrides[0].parameters.front().value ==
               ParameterValue{9.0},
           "base edit preserves explicit scene parameter overrides");
    expect(document.scenes[1] == original_other_scene,
           "base edit preserves unrelated scene data");

    expect(set_stage_parameter(
               document, "scene.c", "stage.gain",
               Parameter{"tone", ParameterType::number, 1.5}, error),
           "scene parameter edit creates an override when none exists");
    expect(document.scenes[2].overrides[0].enabled == std::optional<bool>{false} &&
               document.scenes[2].overrides[0].parameters ==
                   std::vector<Parameter>{
                       Parameter{"tone", ParameterType::number, 1.5}},
           "new parameter override preserves existing scene bypass state");
    expect(document.stages.front().parameters[1].value == ParameterValue{0.5},
           "new scene parameter override leaves the base value unchanged");

    const auto before_failure = document;
    expect(!set_stage_parameter(
               document, "scene.a", "stage.gain",
               Parameter{"level", ParameterType::integer, std::int64_t{3}},
               error),
           "parameter type mismatch is rejected");
    expect(document == before_failure,
           "rejected parameter type leaves the document unchanged");
    expect(!set_stage_parameter(
               document, "scene.a", "stage.gain",
               Parameter{"missing", ParameterType::number, 3.0}, error),
           "unknown parameter edits are rejected");
    expect(document == before_failure,
           "rejected unknown parameter leaves the document unchanged");
    expect(!set_stage_parameter(
               document, "missing.scene", "stage.gain",
               Parameter{"level", ParameterType::number, 3.0}, error),
           "unknown scene parameter edits are rejected");
    expect(document == before_failure,
           "rejected scene parameter edit leaves the document unchanged");
    expect(!set_stage_parameter(
               document, {}, "missing.stage",
               Parameter{"level", ParameterType::number, 3.0}, error),
           "unknown stage parameter edits are rejected");
    expect(document == before_failure,
           "rejected stage parameter edit leaves the document unchanged");

    std::string json;
    expect(serialize(document, json, error),
           "edited parameters serialize with their scenes");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "edited parameters reparse");
    expect(decoded == document,
           "base and scene parameter edits survive a document round-trip");
}

void test_move_stage_preserves_scene_references() {
    auto document = minimal_document();
    document.stages.push_back(Stage{
        "stage.delay", "delay", 1U, true,
        {Parameter{"time_ms", ParameterType::number, 350.0},
         Parameter{"feedback", ParameterType::number, 0.25},
         Parameter{"mix", ParameterType::number, 0.25}}});
    document.stages.push_back(Stage{
        "stage.boost2", "clean-boost", 1U, false,
        {Parameter{"gain_db", ParameterType::number, 3.0}}});
    document.scenes.push_back(Scene{
        "scene.lift", "Lift",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 6.0}}},
         SceneOverride{"stage.delay", false,
                       {Parameter{"feedback", ParameterType::number, 0.5}}}}});
    const auto original_scene = document.scenes.front();

    std::string error;
    expect(move_stage(document, "stage.gain", 2U, error),
           "stage can move to a later final position");
    expect(document.stages[0].id == "stage.delay" &&
               document.stages[1].id == "stage.boost2" &&
               document.stages[2].id == "stage.gain",
           "stage order reflects the requested final position");
    expect(document.scenes.front() == original_scene,
           "moving stages preserves stable scene override references");
    expect(move_stage(document, "stage.gain", 0U, error),
           "stage can move back to the first position");
    expect(document.stages.front().id == "stage.gain" &&
               document.scenes.front() == original_scene,
           "moving a stage back preserves order and scene references");

    const auto before_failure = document;
    expect(!move_stage(document, "missing.stage", 0U, error),
           "unknown stage reorder is rejected");
    expect(document == before_failure,
           "unknown stage reorder leaves the document unchanged");
    expect(!move_stage(document, "stage.gain", document.stages.size(), error),
           "out-of-range final stage position is rejected");
    expect(document == before_failure,
           "out-of-range reorder leaves the document unchanged");

    std::string json;
    expect(serialize(document, json, error),
           "reordered preset serializes");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "reordered preset reparses");
    expect(decoded == document,
           "reordered stage order round-trips with scene references");
}

void test_create_scene_is_transactional_and_round_trips() {
    auto document = minimal_document();
    document.assets.push_back(AssetRef{
        "asset.shared", AssetKind::other, "shared/asset.bin",
        "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        AssetProvenance{"test origin", "test license", "test attribution"}});
    document.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.gain", "level",
        -12.0, 12.0, ControllerCurve::linear, false});
    document.scenes.push_back(Scene{
        "scene.existing", "Existing",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 6.0}}}}});
    const auto original = document;

    std::string error;
    expect(create_scene(document, "scene.clean", "Clean", error),
           "new named scene can be created");
    expect(document.scenes.size() == 2U &&
               document.scenes.back() == Scene{"scene.clean", "Clean", {}, std::nullopt},
           "new scene starts empty and preserves existing scene data");
    expect(document.stages == original.stages &&
               document.assets == original.assets &&
               document.controllers == original.controllers &&
               document.scenes.front() == original.scenes.front(),
           "scene creation preserves stages, assets, controllers, and old scenes");

    std::string json;
    expect(serialize(document, json, error),
           "created scene serializes with its preset");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "created scene reparses");
    expect(decoded == document, "created scene survives a preset round-trip");

    const auto before_failure = document;
    expect(!create_scene(document, "scene.clean", "Another", error),
           "duplicate scene ID is rejected");
    expect(document == before_failure,
           "duplicate scene ID rejection is transactional");
    expect(!create_scene(document, "scene.other", "Clean", error),
           "duplicate scene name is rejected");
    expect(document == before_failure,
           "duplicate scene name rejection is transactional");
    expect(!create_scene(document, "", "Missing ID", error),
           "empty scene ID is rejected");
    expect(document == before_failure,
           "invalid scene ID rejection is transactional");
    expect(!create_scene(document, "scene.other", "", error),
           "empty scene name is rejected");
    expect(document == before_failure,
           "invalid scene name rejection is transactional");

    auto full_document = minimal_document();
    for (std::size_t index = 0U; index < kMaxScenes; ++index) {
        full_document.scenes.push_back(Scene{
            "scene.full." + std::to_string(index),
            "Scene " + std::to_string(index), {}, std::nullopt});
    }
    const auto before_capacity_failure = full_document;
    expect(!create_scene(full_document, "scene.overflow", "Overflow", error),
           "scene creation at maximum capacity is rejected");
    expect(full_document == before_capacity_failure,
           "scene capacity rejection is transactional");
}

void test_insert_stage_preserves_references_and_is_transactional() {
    auto document = minimal_document();
    document.controllers.push_back(ControllerAssignment{
        "controller.expression", "expression.1", "stage.gain", "level",
        -12.0, 12.0, ControllerCurve::linear, false});
    document.scenes.push_back(Scene{
        "scene.boosted", "Boosted",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 6.0}}}}});
    const auto original_scene = document.scenes.front();
    const auto original_controller = document.controllers.front();
    Stage delay{
        "stage.delay", "delay", 1U, true,
        {Parameter{"time_ms", ParameterType::number, 350.0},
         Parameter{"feedback", ParameterType::number, 0.25},
         Parameter{"mix", ParameterType::number, 0.25}}};

    std::string error;
    expect(insert_stage(document, delay, 1U, error),
           "stage can be inserted at the end of the ordered graph");
    expect(document.stages.size() == 2U &&
               document.stages[1].id == "stage.delay",
           "insertion uses the requested final position");
    expect(document.scenes.front() == original_scene &&
               document.controllers.front() == original_controller,
           "insertion preserves existing stable scene and controller references");
    expect(insert_stage(document, Stage{
               "stage.before", "clean-boost", 1U, false,
               {Parameter{"gain_db", ParameterType::number, 0.0}}},
               0U, error),
           "stage can be inserted before the current first stage");
    expect(document.stages[0].id == "stage.before" &&
               document.stages[1].id == "stage.gain" &&
               document.stages[2].id == "stage.delay",
           "insertion preserves the order of existing stages");
    expect(document.scenes.front() == original_scene &&
               document.controllers.front() == original_controller,
           "insertion at the front keeps references bound by stable stage ID");

    const auto before_failure = document;
    expect(!insert_stage(document, Stage{
               "stage.gain", "clean-boost", 1U, true,
               {Parameter{"gain_db", ParameterType::number, 2.0}}},
               1U, error),
           "duplicate stage ID is rejected");
    expect(document == before_failure,
           "duplicate-ID rejection leaves the preset unchanged");
    expect(!insert_stage(document, Stage{
               "stage.too-far", "clean-boost", 1U, true,
               {Parameter{"gain_db", ParameterType::number, 2.0}}},
               document.stages.size() + 1U, error),
           "insertion beyond the append position is rejected");
    expect(document == before_failure,
           "out-of-range insertion leaves the preset unchanged");

    auto full_document = minimal_document();
    full_document.stages.clear();
    for (std::size_t index = 0U; index < kMaxStages; ++index) {
        full_document.stages.push_back(Stage{
            "stage.full." + std::to_string(index), "effect.test", 1U,
            false, {}});
    }
    const auto before_capacity_failure = full_document;
    expect(!insert_stage(full_document, Stage{
               "stage.at-capacity", "effect.test", 1U, false, {}},
               full_document.stages.size(), error),
           "insertion at the 18-stage capacity is rejected");
    expect(full_document == before_capacity_failure,
           "capacity rejection leaves the preset unchanged");

    std::string json;
    expect(serialize(document, json, error),
           "inserted graph serializes with its scenes and controllers");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "inserted graph reparses");
    expect(decoded == document,
           "inserted stage order and stable references round-trip");
}

void test_remove_stage_cleans_only_references_to_removed_stage() {
    auto document = minimal_document();
    document.stages.push_back(Stage{
        "stage.delay", "delay", 1U, true,
        {Parameter{"time_ms", ParameterType::number, 350.0},
         Parameter{"feedback", ParameterType::number, 0.25},
         Parameter{"mix", ParameterType::number, 0.25}}});
    document.controllers.push_back(ControllerAssignment{
        "controller.gain", "expression.1", "stage.gain", "level",
        -12.0, 12.0, ControllerCurve::linear, false});
    document.controllers.push_back(ControllerAssignment{
        "controller.delay", "expression.2", "stage.delay", "feedback",
        0.0, 0.75, ControllerCurve::linear, true});
    document.assets.push_back(AssetRef{
        "asset.shared", AssetKind::other, "shared/asset.bin",
        "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        AssetProvenance{"test origin", "test license", "test attribution"}});
    document.scenes.push_back(Scene{
        "scene.lift", "Lift",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 6.0}}},
         SceneOverride{"stage.delay", false,
                       {Parameter{"feedback", ParameterType::number, 0.5}}}}});
    const auto retained_asset = document.assets.front();

    std::string error;
    expect(remove_stage(document, "stage.delay", error),
           "existing stage can be removed transactionally");
    expect(document.stages.size() == 1U &&
               document.stages.front().id == "stage.gain",
           "removal leaves the other ordered stage intact");
    expect(document.controllers.size() == 1U &&
               document.controllers.front().id == "controller.gain",
           "removal clears controllers targeting only the removed stage");
    expect(document.scenes.size() == 1U &&
               document.scenes.front().overrides.size() == 1U &&
               document.scenes.front().overrides.front().stage_id == "stage.gain",
           "removal clears only the matching scene override");
    expect(document.assets == std::vector<AssetRef>{retained_asset},
           "stage removal retains document assets that have no stage ownership");

    std::string json;
    expect(serialize(document, json, error),
           "stage removal serializes with remaining references");
    PresetDocument decoded;
    expect(parse(json, decoded, error), "removed-stage preset reparses");
    expect(decoded == document,
           "stage removal and its reference updates survive a round-trip");

    const auto before_failure = document;
    expect(!remove_stage(document, "missing.stage", error),
           "removal of an unknown stage is rejected");
    expect(document == before_failure,
           "unknown-stage rejection leaves the preset unchanged");

    expect(remove_stage(document, "stage.gain", error),
           "the last stage can be removed to create an empty graph");
    expect(document.stages.empty() && document.controllers.empty() &&
               document.scenes.front().overrides.empty(),
           "last-stage removal clears only references that would be dangling");
    expect(document.assets == std::vector<AssetRef>{retained_asset},
           "last-stage removal preserves unrelated document assets");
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

    auto edited = second;
    edited.scenes.push_back(Scene{
        "scene.saved", "Saved scene",
        {SceneOverride{"stage.gain", true,
                       {Parameter{"level", ParameterType::number, 4.5}}}}});
    const auto save_as_destination = directory / "saved-as.preset.json";
    const std::vector<std::filesystem::path> protected_sources{destination};
    expect(validate_save_as_destination(save_as_destination, protected_sources,
                                       error),
           "Save As permits a separate destination");
    expect(save_as_file(save_as_destination, edited, protected_sources, error),
           "Save As writes an edited document to a new file");
    expect(load_with_diagnostic(save_as_destination, loaded, error,
                                "Save As output loads") && loaded == edited,
           "Save As preserves all scenes and parameters in the saved document");
    expect(!save_as_file(destination, edited, protected_sources, error),
           "Save As rejects the loaded source file");
    expect(load_with_diagnostic(destination, loaded, error,
                                "protected source remains loadable") &&
               loaded == second,
           "rejected Save As leaves the loaded source unchanged");
    const auto source_alias = directory / "." / destination.filename();
    expect(!validate_save_as_destination(source_alias, protected_sources, error),
           "Save As rejects a normalized alias of a loaded file");

    std::filesystem::remove_all(directory, fs_error);
    expect(!fs_error, "test-owned temporary preset directory is removed");
}

} // namespace

int main() {
    test_deterministic_round_trip_and_empty_preset();
    test_dattorro_parameters_and_scene_round_trip();
    test_mbc_full_schema_v11_migration_and_validation();
    test_mono_guitar_synth_stage_schema_round_trip_and_validation();
    test_bass_attack_softener_stage_schema_round_trip_and_validation();
    test_poly_pitch_stage_schema_round_trip_and_validation();
    test_celestial_reverb_stage_schema_round_trip_and_validation();
    test_pick_burst_stage_schema_round_trip_and_validation();
    test_three_band_drive_stage_schema_round_trip_and_validation();
    test_manual_thru_zero_flanger_stage_round_trip_and_validation();
    test_octobot_stage_round_trip_and_validation();
    test_tape_echo_stage_round_trip_and_validation();
    test_octave_fuzz_stage_round_trip_and_validation();
    test_three_band_drive_v2_custom_ir_persistence_and_validation();
    test_nam_input_compensation_parameter_and_scene_round_trip();
    test_nam_quality_preference_persists_with_exact_model_identity();
    test_output_dsp_round_trip_and_transactional_scene_edit();
    test_v4_migration_preserves_output_reverb();
    test_v3_migration_defaults_output_reverb_off();
    test_v2_migration_defaults_output_dsp_off();
    test_legacy_v1_migration();
    test_multi_delay_document();
    test_stage_and_collection_bounds();
    test_delay_stereo_wet_width_requires_stage_version_two();
    test_asset_path_hash_and_provenance();
    test_scene_and_controller_references();
    test_stage_enabled_edit_preserves_scene_data();
    test_stage_parameter_edit_preserves_base_and_scene_data();
    test_move_stage_preserves_scene_references();
    test_create_scene_is_transactional_and_round_trips();
    test_insert_stage_preserves_references_and_is_transactional();
    test_remove_stage_cleans_only_references_to_removed_stage();
    test_invalid_values_and_json_limits();
    test_atomic_save_backup_and_load();
    if (failures != 0) {
        std::cerr << failures << " preset document test(s) failed\n";
        return 1;
    }
    std::cout << "Preset document validation, migration, persistence, and bounds passed\n";
    return 0;
}
