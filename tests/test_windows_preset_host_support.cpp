#include "windows_preset_host_support.hpp"

#include <algorithm>
#include <array>
#include <filesystem>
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

} // namespace

int main() {
    if (!test_preset_root_uses_the_preset_file_parent() ||
        !test_asset_bearing_save_as_stays_in_the_same_root() ||
        !test_asset_free_save_as_can_change_directories() ||
        !test_nam_input_compensation_is_an_editable_preset_parameter() ||
        !test_envelope_wah_numeric_parameters_are_editable() ||
        !test_tone_tilt_gain_is_editable_in_windows_presets() ||
        !test_supported_choice_parameters_are_editable() ||
        !test_parameter_editor_rejects_out_of_range_values()) {
        return 1;
    }
    std::cout << "Windows preset host support tests passed (8/8)\n";
    return 0;
}
