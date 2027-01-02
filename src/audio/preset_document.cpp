#include "tabletfx/audio/preset_document.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"

#include "json.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <initializer_list>
#include <limits>
#include <span>
#include <string>
#include <stdexcept>
#include <system_error>
#include <unordered_map>
#include <unordered_set>
#include <utility>

#if defined(_WIN32)
#include <windows.h>
#else
#include <unistd.h>
#endif

namespace tabletfx::audio::preset {
namespace {

using Json = nlohmann::json;

constexpr std::string_view kFormatId = "multifx.preset";
constexpr std::size_t kMaxIdBytes = 64U;
constexpr std::size_t kMaxNameBytes = 128U;
constexpr std::size_t kMaxParameterStringBytes = 1024U;
constexpr std::size_t kMaxAssetPathBytes = 240U;
constexpr std::size_t kMaxProvenanceFieldBytes = 512U;
constexpr double kMaximumAbsoluteParameter = 1'000'000'000.0;
constexpr std::size_t kMaximumThreeBandDriveCabinetFirTaps = 512U;
constexpr std::array<std::string_view, 7U> kThreeBandDrivePostEqParameters{
    "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
    "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
    "post_eq_5000_hz_db"};
constexpr std::array<std::string_view, 38U> kMultibandCompressorParameters{
    "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
    "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
    "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
    "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
    "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
    "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
    "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
    "high_muted", "output_level_db", "balance_percent", "bypass_mode",
    "cross_band_link", "low_band_audio_high_pass", "peak_maximize", "mix",
    "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
constexpr std::array<std::string_view, 33U> kMultibandV11OnlyParameters{
    "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
    "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
    "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
    "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
    "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
    "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
    "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
    "high_muted", "output_level_db", "balance_percent", "bypass_mode",
    "cross_band_link", "low_band_audio_high_pass"};
constexpr std::array<std::string_view, 2U> kMultibandSlopeChoices{
    "12db-per-octave", "24db-per-octave"};
constexpr std::array<std::string_view, 2U> kMultibandDetectorChoices{
    "rms", "peak"};
constexpr std::array<std::string_view, 2U> kMultibandBypassChoices{
    "thru", "mute"};
constexpr std::array<std::string_view, 3U> kMultibandHarmonicChoices{
    "clean", "dist2", "dist3"};

std::atomic<std::uint64_t> g_temporary_file_sequence{0U};

bool fail(std::string& error, std::string message) {
    error = std::move(message);
    return false;
}

bool valid_utf8_text(std::string_view text, std::size_t maximum_bytes,
                     bool allow_empty) noexcept {
    if (text.size() > maximum_bytes || (!allow_empty && text.empty())) {
        return false;
    }

    std::size_t index = 0U;
    while (index < text.size()) {
        const auto lead = static_cast<unsigned char>(text[index]);
        if (lead <= 0x7fU) {
            if (lead < 0x20U || lead == 0x7fU) {
                return false;
            }
            ++index;
            continue;
        }

        std::size_t continuation_count = 0U;
        std::uint32_t code_point = 0U;
        if (lead >= 0xc2U && lead <= 0xdfU) {
            continuation_count = 1U;
            code_point = lead & 0x1fU;
        } else if (lead >= 0xe0U && lead <= 0xefU) {
            continuation_count = 2U;
            code_point = lead & 0x0fU;
        } else if (lead >= 0xf0U && lead <= 0xf4U) {
            continuation_count = 3U;
            code_point = lead & 0x07U;
        } else {
            return false;
        }

        if (continuation_count > text.size() - index - 1U) {
            return false;
        }
        for (std::size_t offset = 1U; offset <= continuation_count; ++offset) {
            const auto byte = static_cast<unsigned char>(text[index + offset]);
            if ((byte & 0xc0U) != 0x80U) {
                return false;
            }
            code_point = (code_point << 6U) | (byte & 0x3fU);
        }
        if ((continuation_count == 2U && code_point < 0x800U) ||
            (continuation_count == 3U && code_point < 0x10000U) ||
            (code_point >= 0xd800U && code_point <= 0xdfffU) ||
            code_point > 0x10ffffU) {
            return false;
        }
        index += continuation_count + 1U;
    }
    return true;
}

bool valid_identifier(std::string_view value) noexcept {
    if (value.empty() || value.size() > kMaxIdBytes) {
        return false;
    }
    const auto alpha_numeric = [](unsigned char c) noexcept {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
               (c >= '0' && c <= '9');
    };
    if (!alpha_numeric(static_cast<unsigned char>(value.front()))) {
        return false;
    }
    for (const unsigned char c : value) {
        if (!alpha_numeric(c) && c != '.' && c != '_' && c != ':' && c != '-') {
            return false;
        }
    }
    return true;
}

bool scan_json_depth(std::string_view text, std::string& error) {
    std::size_t depth = 0U;
    bool in_string = false;
    bool escaped = false;
    for (const char raw_byte : text) {
        const auto byte = static_cast<unsigned char>(raw_byte);
        if (in_string) {
            if (escaped) {
                escaped = false;
            } else if (byte == '\\') {
                escaped = true;
            } else if (byte == '"') {
                in_string = false;
            }
            continue;
        }
        if (byte == '"') {
            in_string = true;
        } else if (byte == '{' || byte == '[') {
            ++depth;
            if (depth > kMaxJsonDepth) {
                return fail(error, "JSON nesting exceeds the preset depth limit");
            }
        } else if (byte == '}' || byte == ']') {
            if (depth == 0U) {
                return fail(error, "JSON closes a container that was not opened");
            }
            --depth;
        }
    }
    return true;
}

bool unique_json_object_keys(std::string_view text, Json& output,
                             std::string& error) {
    if (text.size() > kMaxDocumentBytes) {
        return fail(error, "preset JSON exceeds the 1 MiB document limit");
    }
    if (!scan_json_depth(text, error)) {
        return false;
    }

    std::vector<std::unordered_set<std::string>> keys_by_depth;
    const auto callback = [&keys_by_depth](int depth, Json::parse_event_t event,
                                           Json& parsed) {
        if (depth < 0) {
            throw std::invalid_argument("negative JSON parser depth");
        }
        const auto depth_index = static_cast<std::size_t>(depth);
        if (event == Json::parse_event_t::object_start) {
            if (keys_by_depth.size() <= depth_index) {
                keys_by_depth.resize(depth_index + 1U);
            }
            keys_by_depth[depth_index].clear();
        } else if (event == Json::parse_event_t::key) {
            if (depth_index == 0U || !parsed.is_string()) {
                throw std::invalid_argument("invalid JSON object key");
            }
            const auto object_depth = depth_index - 1U;
            if (keys_by_depth.size() <= object_depth) {
                throw std::invalid_argument("JSON object key has no active object");
            }
            const auto key = parsed.get<std::string>();
            if (!keys_by_depth[object_depth].insert(key).second) {
                throw std::invalid_argument("duplicate JSON object key");
            }
        } else if (event == Json::parse_event_t::object_end &&
                   keys_by_depth.size() > depth_index) {
            keys_by_depth[depth_index].clear();
        }
        return true;
    };

    try {
        output = Json::parse(text.begin(), text.end(), callback);
        // Also validate any UTF-8 payloads now, before accepting an imported file.
        (void)output.dump(-1, ' ', false, Json::error_handler_t::strict);
    } catch (const std::exception& exception) {
        return fail(error, std::string("preset JSON is invalid: ") + exception.what());
    }
    return true;
}

bool only_keys(const Json& object,
               std::initializer_list<std::string_view> keys) noexcept {
    if (!object.is_object() || object.size() != keys.size()) {
        return false;
    }
    for (const auto& item : object.items()) {
        const auto found = std::find(keys.begin(), keys.end(), item.key());
        if (found == keys.end()) {
            return false;
        }
    }
    return true;
}

bool read_string(const Json& object, std::string_view key, std::string& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_string()) {
        return false;
    }
    value = iterator->get<std::string>();
    return true;
}

bool read_unsigned(const Json& object, std::string_view key,
                   std::uint64_t& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_number_integer()) {
        return false;
    }
    if (iterator->is_number_unsigned()) {
        value = iterator->get<std::uint64_t>();
        return true;
    }
    const auto signed_value = iterator->get<std::int64_t>();
    if (signed_value < 0) {
        return false;
    }
    value = static_cast<std::uint64_t>(signed_value);
    return true;
}

bool read_bool(const Json& object, std::string_view key, bool& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_boolean()) {
        return false;
    }
    value = iterator->get<bool>();
    return true;
}

bool read_finite_number(const Json& object, std::string_view key,
                        double& value) {
    const auto iterator = object.find(std::string(key));
    if (iterator == object.end() || !iterator->is_number()) {
        return false;
    }
    value = iterator->get<double>();
    return std::isfinite(value);
}

bool parse_layout(std::string_view value, ChannelLayout& layout) noexcept {
    if (value == "mono") {
        layout = ChannelLayout::mono;
        return true;
    }
    if (value == "stereo") {
        layout = ChannelLayout::stereo;
        return true;
    }
    return false;
}

std::string_view layout_name(ChannelLayout layout) noexcept {
    return layout == ChannelLayout::mono ? "mono" : "stereo";
}

bool parse_profile(std::string_view value, QualityProfile& profile) noexcept {
    if (value == "low_latency") {
        profile = QualityProfile::low_latency;
        return true;
    }
    if (value == "balanced") {
        profile = QualityProfile::balanced;
        return true;
    }
    if (value == "high_quality") {
        profile = QualityProfile::high_quality;
        return true;
    }
    return false;
}

std::string_view profile_name(QualityProfile profile) noexcept {
    switch (profile) {
    case QualityProfile::low_latency: return "low_latency";
    case QualityProfile::balanced: return "balanced";
    case QualityProfile::high_quality: return "high_quality";
    }
    return "balanced";
}

bool parse_parameter(const Json& object, Parameter& parameter) {
    if (!only_keys(object, {"id", "type", "value"}) ||
        !read_string(object, "id", parameter.id)) {
        return false;
    }
    std::string type;
    if (!read_string(object, "type", type)) {
        return false;
    }
    const auto value = object.find("value");
    if (value == object.end()) {
        return false;
    }

    if (type == "number") {
        if (!value->is_number()) return false;
        const double number = value->get<double>();
        if (!std::isfinite(number)) return false;
        parameter.type = ParameterType::number;
        parameter.value = number;
    } else if (type == "integer") {
        if (!value->is_number_integer()) return false;
        if (value->is_number_unsigned()) {
            const auto unsigned_value = value->get<std::uint64_t>();
            if (unsigned_value > static_cast<std::uint64_t>(
                                     std::numeric_limits<std::int64_t>::max())) {
                return false;
            }
            parameter.value = static_cast<std::int64_t>(unsigned_value);
        } else {
            parameter.value = value->get<std::int64_t>();
        }
        parameter.type = ParameterType::integer;
    } else if (type == "boolean") {
        if (!value->is_boolean()) return false;
        parameter.type = ParameterType::boolean;
        parameter.value = value->get<bool>();
    } else if (type == "choice" || type == "string" || type == "asset") {
        if (!value->is_string()) return false;
        parameter.type = type == "choice" ? ParameterType::choice :
                         type == "asset" ? ParameterType::asset :
                                            ParameterType::string;
        parameter.value = value->get<std::string>();
    } else {
        return false;
    }
    return true;
}

bool parse_parameters(const Json& array, std::vector<Parameter>& parameters,
                      std::size_t limit) {
    if (!array.is_array() || array.size() > limit) {
        return false;
    }
    parameters.clear();
    parameters.reserve(array.size());
    for (const auto& value : array) {
        Parameter parameter;
        if (!parse_parameter(value, parameter)) {
            return false;
        }
        parameters.push_back(std::move(parameter));
    }
    return true;
}

bool parse_stage(const Json& object, Stage& stage) {
    std::string effect_id;
    std::uint64_t effect_version = 0U;
    std::uint64_t cabinet_fir_sample_rate_hz = 0U;
    if (!read_string(object, "effect_id", effect_id) ||
        !read_unsigned(object, "effect_version", effect_version)) {
        return false;
    }
    const bool has_three_band_drive_v2_coefficients =
        effect_id == "three-band-drive" && effect_version == 2U;
    if (!(has_three_band_drive_v2_coefficients
              ? only_keys(object, {"id", "effect_id", "effect_version",
                                   "enabled", "parameters",
                                   "cabinet_fir_coefficients",
                                   "cabinet_fir_sample_rate_hz"})
              : only_keys(object, {"id", "effect_id", "effect_version",
                                   "enabled", "parameters"})) ||
        !read_string(object, "id", stage.id) ||
        !read_string(object, "effect_id", stage.effect_id) ||
        effect_version > std::numeric_limits<std::uint32_t>::max() ||
        (has_three_band_drive_v2_coefficients &&
         (!read_unsigned(object, "cabinet_fir_sample_rate_hz",
                         cabinet_fir_sample_rate_hz) ||
          cabinet_fir_sample_rate_hz >
              std::numeric_limits<std::uint32_t>::max())) ||
        !read_bool(object, "enabled", stage.enabled)) {
        return false;
    }
    stage.effect_version = static_cast<std::uint32_t>(effect_version);
    stage.cabinet_fir_sample_rate_hz =
        static_cast<std::uint32_t>(cabinet_fir_sample_rate_hz);
    if (!parse_parameters(object.at("parameters"), stage.parameters,
                          parameter_limit(stage.effect_id))) {
        return false;
    }
    if (!has_three_band_drive_v2_coefficients) return true;

    const auto& coefficients = object.at("cabinet_fir_coefficients");
    if (!coefficients.is_array() ||
        coefficients.size() > kMaximumThreeBandDriveCabinetFirTaps) {
        return false;
    }
    stage.cabinet_fir_coefficients.clear();
    stage.cabinet_fir_coefficients.reserve(coefficients.size());
    for (const auto& coefficient : coefficients) {
        if (!coefficient.is_number()) return false;
        const double value = coefficient.get<double>();
        if (!std::isfinite(value) || value < -16.0 || value > 16.0) {
            return false;
        }
        stage.cabinet_fir_coefficients.push_back(static_cast<float>(value));
    }
    return true;
}

bool parse_routing(const Json& object, Routing& routing) {
    std::string mode;
    std::string input_layout;
    std::string output_layout;
    return only_keys(object, {"mode", "input_layout", "output_layout"}) &&
           read_string(object, "mode", mode) && mode == "serial" &&
           read_string(object, "input_layout", input_layout) &&
           read_string(object, "output_layout", output_layout) &&
           parse_layout(input_layout, routing.input_layout) &&
           parse_layout(output_layout, routing.output_layout);
}

bool parse_tempo(const Json& object, Tempo& tempo) {
    return only_keys(object, {"bpm", "sync"}) &&
           read_finite_number(object, "bpm", tempo.bpm) &&
           read_bool(object, "sync", tempo.sync);
}

bool parse_quality(const Json& object, Quality& quality) {
    std::string profile;
    std::uint64_t oversampling = 0U;
    if (!only_keys(object, {"profile", "oversampling"}) ||
        !read_string(object, "profile", profile) ||
        !parse_profile(profile, quality.profile) ||
        !read_unsigned(object, "oversampling", oversampling) ||
        oversampling > std::numeric_limits<std::uint8_t>::max()) {
        return false;
    }
    quality.oversampling = static_cast<std::uint8_t>(oversampling);
    return true;
}

std::string_view output_modulation_type_name(
    const OutputModulationType type) noexcept {
    switch (type) {
    case OutputModulationType::Chorus: return "chorus";
    case OutputModulationType::Tremolo: return "tremolo";
    case OutputModulationType::Phaser: return "phaser";
    case OutputModulationType::Flanger: return "flanger";
    }
    return "chorus";
}

std::string_view output_reverb_mode_name(const OutputReverbMode mode) noexcept {
    switch (mode) {
    case OutputReverbMode::Room: return "room";
    case OutputReverbMode::Plate: return "plate";
    case OutputReverbMode::Large: return "large";
    case OutputReverbMode::Spring: return "spring";
    }
    return "room";
}

bool parse_output_reverb_mode(std::string_view value,
                              OutputReverbMode& mode) noexcept {
    if (value == "room") {
        mode = OutputReverbMode::Room;
    } else if (value == "plate") {
        mode = OutputReverbMode::Plate;
    } else if (value == "large") {
        mode = OutputReverbMode::Large;
    } else if (value == "spring") {
        mode = OutputReverbMode::Spring;
    } else {
        return false;
    }
    return true;
}

bool parse_output_modulation_type(std::string_view value,
                                  OutputModulationType& type) noexcept {
    if (value == "chorus") {
        type = OutputModulationType::Chorus;
    } else if (value == "tremolo") {
        type = OutputModulationType::Tremolo;
    } else if (value == "phaser") {
        type = OutputModulationType::Phaser;
    } else if (value == "flanger") {
        type = OutputModulationType::Flanger;
    } else {
        return false;
    }
    return true;
}

bool parse_output_modulation_voice(
    const Json& object, OutputModulationVoiceSettings& voice) {
    double rate_hz = 0.0;
    double depth_percent = 0.0;
    double level_percent = 0.0;
    if (!only_keys(object, {"rate_hz", "depth_percent", "level_percent"}) ||
        !read_finite_number(object, "rate_hz", rate_hz) ||
        !read_finite_number(object, "depth_percent", depth_percent) ||
        !read_finite_number(object, "level_percent", level_percent)) {
        return false;
    }
    voice = {static_cast<float>(rate_hz), static_cast<float>(depth_percent),
             static_cast<float>(level_percent)};
    return true;
}

bool parse_output_dsp(const Json& object, OutputDspSettings& settings,
                      const bool include_reverb,
                      const bool allow_spring,
                      const bool include_spread) {
    const bool known_shape = include_spread
        ? only_keys(object, {"modulation", "delay", "reverb", "spread"})
        : include_reverb
            ? only_keys(object, {"modulation", "delay", "reverb"})
            : only_keys(object, {"modulation", "delay"});
    if (!known_shape) {
        return false;
    }
    const auto modulation = object.find("modulation");
    const auto delay = object.find("delay");
    if (modulation == object.end() || delay == object.end() ||
        (include_reverb && object.find("reverb") == object.end()) ||
        (include_spread && object.find("spread") == object.end()) ||
        !only_keys(*modulation, {"enabled", "type", "voices"}) ||
        !only_keys(*delay, {"enabled", "time_ms", "feedback_percent",
                            "mix_percent"})) {
        return false;
    }

    std::string type;
    const auto voices = modulation->find("voices");
    if (!read_bool(*modulation, "enabled", settings.modulation.enabled) ||
        !read_string(*modulation, "type", type) ||
        !parse_output_modulation_type(type, settings.modulation.type) ||
        voices == modulation->end() ||
        !only_keys(*voices, {"chorus", "tremolo", "phaser", "flanger"})) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> names{
        "chorus", "tremolo", "phaser", "flanger"};
    for (std::size_t index = 0U; index < names.size(); ++index) {
        const auto voice = voices->find(std::string(names[index]));
        if (voice == voices->end() ||
            !parse_output_modulation_voice(
                *voice, settings.modulation.voices[index])) {
            return false;
        }
    }

    double time_ms = 0.0;
    double feedback_percent = 0.0;
    double mix_percent = 0.0;
    if (!read_bool(*delay, "enabled", settings.delay.enabled) ||
        !read_finite_number(*delay, "time_ms", time_ms) ||
        !read_finite_number(*delay, "feedback_percent", feedback_percent) ||
        !read_finite_number(*delay, "mix_percent", mix_percent)) {
        return false;
    }
    settings.delay.time_ms = static_cast<float>(time_ms);
    settings.delay.feedback_percent = static_cast<float>(feedback_percent);
    settings.delay.mix_percent = static_cast<float>(mix_percent);
    if (include_reverb) {
        const auto reverb = object.find("reverb");
        std::string mode;
        double time_seconds = 0.0;
        double predelay_ms = 0.0;
        double color_percent = 0.0;
        double reverb_mix_percent = 0.0;
        if (reverb == object.end() ||
            !only_keys(*reverb, {"enabled", "mode", "time_seconds",
                                 "predelay_ms", "color_percent", "mix_percent"}) ||
            !read_bool(*reverb, "enabled", settings.reverb.enabled) ||
            !read_string(*reverb, "mode", mode) ||
            !parse_output_reverb_mode(mode, settings.reverb.mode) ||
            (!allow_spring &&
             settings.reverb.mode == OutputReverbMode::Spring) ||
            !read_finite_number(*reverb, "time_seconds", time_seconds) ||
            !read_finite_number(*reverb, "predelay_ms", predelay_ms) ||
            !read_finite_number(*reverb, "color_percent", color_percent) ||
            !read_finite_number(*reverb, "mix_percent", reverb_mix_percent)) {
            return false;
        }
        settings.reverb.time_seconds = static_cast<float>(time_seconds);
        settings.reverb.predelay_ms = static_cast<float>(predelay_ms);
        settings.reverb.color_percent = static_cast<float>(color_percent);
        settings.reverb.mix_percent = static_cast<float>(reverb_mix_percent);
    }
    if (include_spread) {
        const auto spread = object.find("spread");
        double offset_ms = 0.0;
        double wobble_percent = 0.0;
        double crossover_hz = 0.0;
        double spread_mix_percent = 0.0;
        if (spread == object.end() ||
            !only_keys(*spread, {"enabled", "offset_ms", "wobble_percent",
                                 "crossover_hz", "mix_percent",
                                 "wobble_enabled", "crossover_enabled",
                                 "diffuse_enabled"}) ||
            !read_bool(*spread, "enabled", settings.spread.enabled) ||
            !read_finite_number(*spread, "offset_ms", offset_ms) ||
            !read_finite_number(*spread, "wobble_percent", wobble_percent) ||
            !read_finite_number(*spread, "crossover_hz", crossover_hz) ||
            !read_finite_number(*spread, "mix_percent", spread_mix_percent) ||
            !read_bool(*spread, "wobble_enabled",
                       settings.spread.wobble_enabled) ||
            !read_bool(*spread, "crossover_enabled",
                       settings.spread.crossover_enabled) ||
            !read_bool(*spread, "diffuse_enabled",
                       settings.spread.diffuse_enabled)) {
            return false;
        }
        settings.spread.offset_ms = static_cast<float>(offset_ms);
        settings.spread.wobble_percent = static_cast<float>(wobble_percent);
        settings.spread.crossover_hz = static_cast<float>(crossover_hz);
        settings.spread.mix_percent = static_cast<float>(spread_mix_percent);
    }
    std::string validation_error;
    return validate_output_dsp_settings(settings, validation_error);
}

bool parse_asset_kind(std::string_view value, AssetKind& kind) noexcept {
    if (value == "nam_model") {
        kind = AssetKind::nam_model;
    } else if (value == "impulse_response") {
        kind = AssetKind::impulse_response;
    } else if (value == "loop_audio") {
        kind = AssetKind::loop_audio;
    } else if (value == "other") {
        kind = AssetKind::other;
    } else {
        return false;
    }
    return true;
}

std::string_view asset_kind_name(AssetKind kind) noexcept {
    switch (kind) {
    case AssetKind::nam_model: return "nam_model";
    case AssetKind::impulse_response: return "impulse_response";
    case AssetKind::loop_audio: return "loop_audio";
    case AssetKind::other: return "other";
    }
    return "other";
}

bool parse_asset(const Json& object, AssetRef& asset) {
    std::string kind;
    if (!only_keys(object, {"id", "kind", "path", "sha256", "provenance"}) ||
        !read_string(object, "id", asset.id) ||
        !read_string(object, "kind", kind) || !parse_asset_kind(kind, asset.kind) ||
        !read_string(object, "path", asset.relative_path) ||
        !read_string(object, "sha256", asset.sha256)) {
        return false;
    }
    const auto provenance = object.find("provenance");
    return provenance != object.end() &&
           only_keys(*provenance, {"origin", "license", "attribution"}) &&
           read_string(*provenance, "origin", asset.provenance.origin) &&
           read_string(*provenance, "license", asset.provenance.license) &&
           read_string(*provenance, "attribution", asset.provenance.attribution);
}

bool parse_controller_curve(std::string_view value,
                            ControllerCurve& curve) noexcept {
    if (value != "linear") return false;
    curve = ControllerCurve::linear;
    return true;
}

bool parse_controller(const Json& object, ControllerAssignment& controller) {
    std::string curve;
    return only_keys(object, {"id", "source_id", "target_stage_id",
                             "target_parameter_id", "minimum", "maximum",
                             "curve", "inverted"}) &&
           read_string(object, "id", controller.id) &&
           read_string(object, "source_id", controller.source_id) &&
           read_string(object, "target_stage_id", controller.target_stage_id) &&
           read_string(object, "target_parameter_id", controller.target_parameter_id) &&
           read_finite_number(object, "minimum", controller.minimum) &&
           read_finite_number(object, "maximum", controller.maximum) &&
           read_string(object, "curve", curve) &&
           parse_controller_curve(curve, controller.curve) &&
           read_bool(object, "inverted", controller.inverted);
}

bool parse_scene_override(const Json& object, SceneOverride& override_value) {
    if (!object.is_object()) return false;
    if ((object.size() != 2U && object.size() != 3U) ||
        !object.contains("stage_id") || !object.contains("parameters")) {
        return false;
    }
    for (const auto& item : object.items()) {
        if (item.key() != "stage_id" && item.key() != "enabled" &&
            item.key() != "parameters") {
            return false;
        }
    }
    if (!object.contains("stage_id") || !read_string(object, "stage_id", override_value.stage_id)) {
        return false;
    }
    if (object.contains("enabled")) {
        if (!object.at("enabled").is_boolean()) return false;
        override_value.enabled = object.at("enabled").get<bool>();
    }
    if (!parse_parameters(object.at("parameters"), override_value.parameters,
                          // Resolve the effect-specific bound during validation.
                          kMultiDelayParameters)) {
        return false;
    }
    return override_value.enabled.has_value() || !override_value.parameters.empty();
}

bool parse_scene(const Json& object, Scene& scene,
                 const bool include_reverb,
                 const bool allow_spring,
                 const bool include_spread) {
    if (!object.is_object() || (object.size() != 3U && object.size() != 4U) ||
        !object.contains("overrides") ||
        !read_string(object, "id", scene.id) ||
        !read_string(object, "name", scene.name)) {
        return false;
    }
    scene.output_dsp.reset();
    for (const auto& item : object.items()) {
        if (item.key() != "id" && item.key() != "name" &&
            item.key() != "overrides" && item.key() != "output_dsp") {
            return false;
        }
    }
    if (object.contains("output_dsp")) {
        OutputDspSettings settings;
        if (!parse_output_dsp(object.at("output_dsp"), settings,
                              include_reverb, allow_spring, include_spread)) return false;
        scene.output_dsp = settings;
    }
    const auto overrides = object.find("overrides");
    if (overrides == object.end() || !overrides->is_array() ||
        overrides->size() > kMaxOverridesPerScene) {
        return false;
    }
    scene.overrides.clear();
    scene.overrides.reserve(overrides->size());
    for (const auto& value : *overrides) {
        SceneOverride override_value;
        if (!parse_scene_override(value, override_value)) return false;
        scene.overrides.push_back(std::move(override_value));
    }
    return true;
}

bool parse_array(const Json& root, std::string_view key, std::size_t limit,
                 std::vector<Stage>& values) {
    const auto array = root.find(std::string(key));
    if (array == root.end() || !array->is_array() || array->size() > limit) {
        return false;
    }
    values.clear();
    values.reserve(array->size());
    for (const auto& item : *array) {
        Stage stage;
        if (!parse_stage(item, stage)) return false;
        values.push_back(std::move(stage));
    }
    return true;
}

template <typename T, typename Parser>
bool parse_collection(const Json& root, std::string_view key, std::size_t limit,
                      std::vector<T>& values, Parser parser) {
    const auto array = root.find(std::string(key));
    if (array == root.end() || !array->is_array() || array->size() > limit) {
        return false;
    }
    values.clear();
    values.reserve(array->size());
    for (const auto& item : *array) {
        T value;
        if (!parser(item, value)) return false;
        values.push_back(std::move(value));
    }
    return true;
}

bool parameter_storage_matches(const Parameter& parameter) noexcept {
    switch (parameter.type) {
    case ParameterType::number: {
        const auto* value = std::get_if<double>(&parameter.value);
        return value != nullptr && std::isfinite(*value) &&
               std::abs(*value) <= kMaximumAbsoluteParameter;
    }
    case ParameterType::integer:
        return std::holds_alternative<std::int64_t>(parameter.value);
    case ParameterType::boolean:
        return std::holds_alternative<bool>(parameter.value);
    case ParameterType::choice:
        return std::holds_alternative<std::string>(parameter.value) &&
               valid_identifier(std::get<std::string>(parameter.value));
    case ParameterType::string:
        return std::holds_alternative<std::string>(parameter.value) &&
               valid_utf8_text(std::get<std::string>(parameter.value),
                               kMaxParameterStringBytes, true);
    case ParameterType::asset:
        return std::holds_alternative<std::string>(parameter.value) &&
               valid_identifier(std::get<std::string>(parameter.value));
    }
    return false;
}

bool asset_id_exists(const std::unordered_set<std::string>& asset_ids,
                     const Parameter& parameter) {
    return parameter.type != ParameterType::asset ||
           asset_ids.contains(std::get<std::string>(parameter.value));
}

std::string canonical_asset_path(std::string_view path) {
    std::string result;
    result.reserve(path.size());
    for (const unsigned char c : path) {
        if (c >= 'A' && c <= 'Z') {
            result.push_back(static_cast<char>(c + ('a' - 'A')));
        } else {
            result.push_back(static_cast<char>(c));
        }
    }
    return result;
}

bool valid_windows_path_segment(std::string_view segment) {
    if (segment.empty() || segment == "." || segment == ".." ||
        segment.back() == '.' || segment.back() == ' ') {
        return false;
    }
    const auto dot = segment.find('.');
    const auto base = segment.substr(0U, dot);
    std::string upper;
    upper.reserve(base.size());
    for (const unsigned char c : base) {
        upper.push_back(c >= 'a' && c <= 'z'
                            ? static_cast<char>(c - ('a' - 'A'))
                            : static_cast<char>(c));
    }
    if (upper == "CON" || upper == "PRN" || upper == "AUX" || upper == "NUL") {
        return false;
    }
    if (upper.size() == 4U &&
        (upper.compare(0U, 3U, "COM") == 0 || upper.compare(0U, 3U, "LPT") == 0) &&
        upper[3] >= '1' && upper[3] <= '9') {
        return false;
    }
    return true;
}

bool valid_asset_path(std::string_view path) {
    if (path.empty() || path.size() > kMaxAssetPathBytes ||
        path.front() == '/' || path.back() == '/' || path.find('\\') != std::string_view::npos ||
        path.find(':') != std::string_view::npos ||
        !valid_utf8_text(path, kMaxAssetPathBytes, false)) {
        return false;
    }
    std::size_t start = 0U;
    while (start < path.size()) {
        const auto slash = path.find('/', start);
        const auto end = slash == std::string_view::npos ? path.size() : slash;
        const auto segment = path.substr(start, end - start);
        for (const unsigned char c : segment) {
            const bool alpha_numeric = (c >= 'a' && c <= 'z') ||
                                       (c >= 'A' && c <= 'Z') ||
                                       (c >= '0' && c <= '9');
            if (!alpha_numeric && c != '_' && c != '-' && c != '.') {
                return false;
            }
        }
        if (!valid_windows_path_segment(segment)) return false;
        if (slash == std::string_view::npos) break;
        start = slash + 1U;
        if (start == path.size()) return false;
    }
    return true;
}

bool valid_sha256(std::string_view digest) noexcept {
    if (digest.size() != 64U) return false;
    for (const char c : digest) {
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
    }
    return true;
}

const Parameter* find_parameter(const Stage& stage, std::string_view id) noexcept {
    const auto iterator = std::find_if(
        stage.parameters.begin(), stage.parameters.end(), [id](const Parameter& item) {
            return item.id == id;
        });
    return iterator == stage.parameters.end() ? nullptr : &*iterator;
}

bool validate_delay_stage(const Stage& stage, std::string& error) {
    if (stage.effect_version != 1U && stage.effect_version != 2U) {
        return fail(error, "unsupported Delay stage effect version");
    }
    const std::size_t expected_parameters =
        stage.effect_version == 2U ? 4U : 3U;
    if (stage.parameters.size() != expected_parameters) {
        return fail(error, "Delay v" + std::to_string(stage.effect_version) +
                           " has an invalid parameter count");
    }
    const auto number = [&](std::string_view id, double minimum,
                            double maximum) {
        const Parameter* parameter = find_parameter(stage, id);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::number
            ? nullptr : std::get_if<double>(&parameter->value);
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimum || *value > maximum) {
            return fail(error, "Delay parameter '" + std::string(id) +
                               "' is outside its supported finite range");
        }
        return true;
    };
    if (!number("time_ms", 1.0, 2000.0) ||
        !number("feedback", 0.0, 0.95) ||
        !number("mix", 0.0, 1.0)) {
        return false;
    }
    if (stage.effect_version == 2U &&
        !number("stereo_wet_width", 0.0, 2.0)) {
        return false;
    }
    return true;
}

bool validate_three_band_drive_stage(const Stage& stage,
                                     std::string& error) {
    if (stage.effect_version != 1U && stage.effect_version != 2U) {
        return fail(error, "unsupported ThreeBandDrive stage effect version");
    }
    const bool version_two = stage.effect_version == 2U;
    if (stage.parameters.size() != (version_two ? 24U : 23U)) {
        return fail(error,
                    version_two
                        ? "ThreeBandDrive v2 requires 24 ordinary parameters"
                        : "ThreeBandDrive v1 requires exactly 23 ordinary parameters");
    }
    if (!version_two && !stage.cabinet_fir_coefficients.empty()) {
        return fail(error,
                    "ThreeBandDrive v1 cannot store cabinet FIR coefficients");
    }
    if (!version_two && stage.cabinet_fir_sample_rate_hz != 0U) {
        return fail(error,
                    "ThreeBandDrive v1 cannot store a cabinet FIR sample rate");
    }
    if (stage.cabinet_fir_coefficients.size() >
        kMaximumThreeBandDriveCabinetFirTaps) {
        return fail(error,
                    "ThreeBandDrive cabinet FIR exceeds the 512-tap limit");
    }
    for (const float coefficient : stage.cabinet_fir_coefficients) {
        if (!std::isfinite(coefficient) || coefficient < -16.0F ||
            coefficient > 16.0F) {
            return fail(error,
                        "ThreeBandDrive cabinet FIR coefficients must be finite and within magnitude 16");
        }
    }
    if (stage.cabinet_fir_coefficients.empty()) {
        if (stage.cabinet_fir_sample_rate_hz != 0U) {
            return fail(error,
                        "ThreeBandDrive cabinet FIR sample rate requires stored coefficients");
        }
    } else if (stage.cabinet_fir_sample_rate_hz < 8000U ||
               stage.cabinet_fir_sample_rate_hz > 192000U) {
        return fail(error,
                    "ThreeBandDrive cabinet FIR sample rate must be 8–192 kHz");
    }

    const auto number = [&](std::string_view id, double minimum,
                            double maximum, double& result) {
        const Parameter* parameter = find_parameter(stage, id);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::number
            ? nullptr : std::get_if<double>(&parameter->value);
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimum || *value > maximum) {
            return fail(error, "ThreeBandDrive parameter '" + std::string(id) +
                               "' is outside its supported finite range");
        }
        result = *value;
        return true;
    };
    const auto boolean = [&](std::string_view id) {
        const Parameter* parameter = find_parameter(stage, id);
        if (parameter == nullptr || parameter->type != ParameterType::boolean ||
            std::get_if<bool>(&parameter->value) == nullptr) {
            return fail(error, "ThreeBandDrive parameter '" + std::string(id) +
                               "' must be boolean");
        }
        return true;
    };
    const auto choice = [&](std::string_view id,
                            std::span<const std::string_view> allowed) {
        const Parameter* parameter = find_parameter(stage, id);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::choice
            ? nullptr : std::get_if<std::string>(&parameter->value);
        if (value == nullptr ||
            std::find(allowed.begin(), allowed.end(), *value) == allowed.end()) {
            return fail(error, "ThreeBandDrive parameter '" + std::string(id) +
                               "' has an unsupported choice");
        }
        return true;
    };

    double low_mid_hz = 0.0;
    double mid_high_hz = 0.0;
    double scalar_value = 0.0;
    if (!number("low_mid_crossover_hz", 40.0, 1000.0, low_mid_hz) ||
        !number("mid_high_crossover_hz", 140.0, 19000.0, mid_high_hz) ||
        !number("mid_drive", 0.0, 4.0, scalar_value) ||
        !number("high_drive", 0.0, 4.0, scalar_value) ||
        !number("low_level_db", -24.0, 12.0, scalar_value) ||
        !number("mid_level_db", -24.0, 12.0, scalar_value) ||
        !number("high_level_db", -24.0, 12.0, scalar_value)) {
        return false;
    }
    if (mid_high_hz < low_mid_hz + 100.0) {
        return fail(error,
                    "ThreeBandDrive crossovers must be separated by at least 100 Hz");
    }

    constexpr std::array<std::string_view, 6U> boolean_parameters{
        "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
        "high_solo"};
    for (const std::string_view id : boolean_parameters) {
        if (!boolean(id)) return false;
    }
    if (!boolean("oversampling_4x")) return false;
    if (version_two && !boolean("custom_cabinet_ir_enabled")) return false;
    if (version_two) {
        const Parameter* enabled_parameter =
            find_parameter(stage, "custom_cabinet_ir_enabled");
        const auto* enabled = enabled_parameter == nullptr
            ? nullptr : std::get_if<bool>(&enabled_parameter->value);
        if (enabled != nullptr && *enabled &&
            stage.cabinet_fir_coefficients.empty()) {
            return fail(error,
                        "ThreeBandDrive cabinet FIR cannot be enabled without stored coefficients");
        }
    }

    constexpr std::array<std::string_view, 4U> mid_choices{
        "soft", "tube", "grind", "fuzz"};
    constexpr std::array<std::string_view, 3U> high_choices{
        "soft", "tube", "fizz"};
    if (!choice("mid_character", mid_choices) ||
        !choice("high_character", high_choices)) {
        return false;
    }
    for (const std::string_view id : kThreeBandDrivePostEqParameters) {
        double value = 0.0;
        if (!number(id, -12.0, 12.0, value)) return false;
    }
    return true;
}

bool validate_mono_guitar_synth_stage(const Stage& stage,
                                      std::string& error) {
    if (stage.effect_version != 1U && stage.effect_version != 2U &&
        stage.effect_version != 3U) {
        return fail(error, "unsupported Mono Guitar Synth stage effect version");
    }
    const bool version_three = stage.effect_version == 3U;
    if (stage.parameters.size() != (version_three ? 44U : 30U)) {
        return fail(error,
                    version_three
                        ? "Mono Guitar Synth v3 requires exactly 44 parameters"
                        : "Mono Guitar Synth v1/v2 requires exactly 30 parameters");
    }
    constexpr std::array<std::string_view, 5U> v1_waveforms{
        "sine", "triangle", "sawtooth", "square", "pwm"};
    constexpr std::array<std::string_view, 9U> v2_waveforms{
        "sine", "triangle", "sawtooth", "square", "pwm", "organ", "fm-keys", "fm-bass", "fm-bell"};
    constexpr std::array<std::string_view, 10U> v3_waveforms{
        "sine", "triangle", "sawtooth", "square", "pwm", "organ",
        "fm-keys", "fm-bass", "fm-bell", "fm-four-operator"};
    const auto waveforms = version_three
        ? std::span<const std::string_view>(v3_waveforms)
        : stage.effect_version == 2U
            ? std::span<const std::string_view>(v2_waveforms)
            : std::span<const std::string_view>(v1_waveforms);
    constexpr std::array<std::string_view, 14U> divisions{
        "free", "whole", "half", "dotted-half", "quarter",
        "dotted-quarter", "quarter-triplet", "eighth", "dotted-eighth",
        "eighth-triplet", "sixteenth", "dotted-sixteenth",
        "sixteenth-triplet", "thirty-second"};
    constexpr std::array<std::string_view, 16U> step_ids{
        "arp_step_1_semitones", "arp_step_2_semitones",
        "arp_step_3_semitones", "arp_step_4_semitones",
        "arp_step_5_semitones", "arp_step_6_semitones",
        "arp_step_7_semitones", "arp_step_8_semitones",
        "arp_step_9_semitones", "arp_step_10_semitones",
        "arp_step_11_semitones", "arp_step_12_semitones",
        "arp_step_13_semitones", "arp_step_14_semitones",
        "arp_step_15_semitones", "arp_step_16_semitones"};
    constexpr std::array<std::string_view, 12U> fm_algorithms{
        "routing-1", "routing-2", "routing-3", "routing-4", "routing-5",
        "routing-6", "routing-7", "routing-8", "routing-9", "routing-10",
        "routing-11", "routing-12"};
    const auto number = [&](std::string_view id, double minimum,
                            double maximum, bool integer = false) {
        const Parameter* parameter = find_parameter(stage, id);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::number
            ? nullptr : std::get_if<double>(&parameter->value);
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimum || *value > maximum ||
            (integer && std::trunc(*value) != *value)) {
            return fail(error, "Mono Guitar Synth parameter '" +
                               std::string(id) +
                               "' is outside its supported finite range");
        }
        return true;
    };
    const auto choice = [&](std::string_view id,
                            std::span<const std::string_view> allowed) {
        const Parameter* parameter = find_parameter(stage, id);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::choice
            ? nullptr : std::get_if<std::string>(&parameter->value);
        if (value == nullptr ||
            std::find(allowed.begin(), allowed.end(), *value) == allowed.end()) {
            return fail(error, "Mono Guitar Synth parameter '" +
                               std::string(id) + "' has an unsupported choice");
        }
        return true;
    };
    const Parameter* arpeggiator_enabled =
        find_parameter(stage, "arpeggiator_enabled");
    if (arpeggiator_enabled == nullptr ||
        arpeggiator_enabled->type != ParameterType::boolean ||
        std::get_if<bool>(&arpeggiator_enabled->value) == nullptr) {
        return fail(error,
                    "Mono Guitar Synth parameter 'arpeggiator_enabled' must be boolean");
    }
    if (!choice("waveform", waveforms) ||
        !number("mix", 0.0, 1.0) || !number("level", 0.0, 2.0) ||
        !number("gate_threshold_db", -90.0, 0.0) ||
        !number("attack_ms", 0.0, 2000.0) ||
        !number("release_ms", 0.0, 5000.0) ||
        !number("portamento_ms", 0.0, 250.0) ||
        !number("arpeggiator_steps", 1.0, 16.0, true) ||
        !choice("arpeggiator_division", divisions) ||
        !number("arpeggiator_tempo_bpm", 30.0, 300.0) ||
        !number("arpeggiator_gate_percent", 5.0, 100.0) ||
        !number("arpeggiator_release_ms", 1.0, 100.0) ||
        !number("arpeggiator_free_step_ms", 10.0, 2000.0)) {
        return false;
    }
    for (const std::string_view id : step_ids) {
        if (!number(id, -24.0, 24.0, true)) return false;
    }
    if (version_three) {
        if (!choice("fm_algorithm", fm_algorithms) ||
            !number("fm_index", 0.0, 4.0)) {
            return false;
        }
        for (std::size_t op = 1U; op <= 4U; ++op) {
            const std::string prefix = "fm_op" + std::to_string(op) + "_";
            if (!number(prefix + "ratio", 0.25, 8.0) ||
                !number(prefix + "level", 0.0, 1.0) ||
                !number(prefix + "feedback", 0.0, 0.75)) {
                return false;
            }
        }
    }
    return true;
}

bool validate_bass_attack_softener_stage(const Stage& stage,
                                         std::string& error) {
    if (stage.effect_version != 1U) {
        return fail(error,
                    "unsupported Bass Attack Softener stage effect version");
    }
    constexpr std::array<std::string_view, 6U> parameter_ids{
        "sensitivity", "softening", "tone_hz", "mix", "level_db",
        "smoothing_ms"};
    constexpr std::array<double, 6U> minimums{
        0.25, 0.0, 800.0, 0.0, -24.0, 0.0};
    constexpr std::array<double, 6U> maximums{
        4.0, 1.0, 18000.0, 1.0, 12.0, 100.0};
    if (stage.parameters.size() != parameter_ids.size()) {
        return fail(error,
                    "Bass Attack Softener requires exactly six parameters");
    }
    for (std::size_t index = 0U; index < parameter_ids.size(); ++index) {
        const Parameter* parameter = find_parameter(stage, parameter_ids[index]);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::number
            ? nullptr : std::get_if<double>(&parameter->value);
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimums[index] || *value > maximums[index]) {
            return fail(error, "Bass Attack Softener parameter '" +
                               std::string(parameter_ids[index]) +
                               "' is outside its supported finite range");
        }
    }
    return true;
}

bool is_numeric_stage(std::string_view id) {
    return id == "transparent-overdrive" || id == "mid-focused-overdrive" ||
           id == "high-gain-distortion" || id == "round-fuzz" || id == "soft-drive" ||
           id == "three-band-parametric-eq" || id == "am-ring-mod" ||
           id == "tape-echo" || id == "octave-fuzz" ||
           id == "auto-swell" ||
           id == "rhythm-tap-delay" ||
           id == "pitch-sequence" ||
           id == "porta-preamp" ||
           id == "multi-delay" || id == "vibe" ||
           id == "dual-engine-distortion" ||
           id == "de-esser" ||
           id == "megatap-delay" ||
           id == "auto-pan" ||
           id == "ten-tap-delay" ||
           id == "shuffling-looper" ||
           id == "auto-swell-delay" ||
           id == "harmonic-tremolo" ||
           id == "resonant-delay" ||
           id == "enhancer" ||
           id == "phrase-looper" ||
           id == "convolution-reverb" ||
           id == "shimmer-reverb" ||
           id == "celestial-reverb" ||
           id == "feedback-generator" ||
           id == "pitch-feedback-delay" ||
           id == "grain-delay" ||
           id == "note-generator" ||
           id == "pitch-arpeggiator" ||
           id == "diatonic-harmonizer" ||
           id == "four-band-resonator" ||
           id == "triple-double-chorus" ||
           id == "dimension-chorus" ||
           id == "formant-filter" ||
           id == "sweep-delay" ||
           id == "filtered-delay" ||
           id == "modulated-delay" ||
           id == "ducking-delay" ||
           id == "reverse-delay" ||
           id == "step-filter" ||
           id == "rhythmic-slicer" ||
           id == "ring-mod" ||
           id == "rotary-speaker" ||
           id == "harmonic-resonator" ||
           id == "bit-crusher" ||
           id == "notch-filter" ||
           id == "five-band-parametric-eq" ||
           id == "bass-graphic-eq" ||
           id == "poly-pitch" ||
           id == "wah" || id == "high-pass" || id == "low-pass" ||
           id == "noise-gate" || id == "pedal-compressor" || id == "optical-compressor" || id == "fet-compressor" ||
           id == "tremolo" || id == "phaser" || id == "flanger" || id == "chorus" || id == "vibrato" ||
           id == "mice-distortion" || id == "treble-booster" ||
           id == "three-stage-distortion" ||
           id == "manual-thru-zero-flanger" ||
           id == "octobot" ||
           id == "plex-delay";
}

bool validate_numeric_stage(const Stage& stage, std::string& error) {
    const auto in_range = [&](std::string_view id, double low, double high) {
        for (const auto& parameter : stage.parameters) {
            if (parameter.id != id) continue;
            const auto* value = std::get_if<double>(&parameter.value);
            return parameter.type == ParameterType::number && value &&
                   *value >= low && *value <= high;
        }
        return false;
    };
    const auto count = stage.parameters.size();
    const auto& id = stage.effect_id;
    if (stage.effect_version != 1U) return fail(error, "unsupported numeric stage version");
    // Reject values that would be rounded by the browser on recall.
    const auto control = [&](std::string_view key, double low, double high, double step) {
        if (!in_range(key, low, high)) return false;
        for (const auto& p : stage.parameters) {
            if (p.id != key) continue;
            const double ticks = (std::get<double>(p.value) - low) / step;
            return std::abs(ticks - std::round(ticks)) < 1e-6;
        }
        return false;
    };
    if (id == "poly-pitch") {
        if (count != 10U ||
            !control("mode", 0.0, 2.0, 1.0) ||
            !control("pitch_semitones", -24.0, 24.0, 0.5) ||
            !control("expression_target_semitones", -24.0, 24.0, 0.5) ||
            !control("expression_position_percent", 0.0, 100.0, 1.0) ||
            !control("mix", 0.0, 1.0, 0.01) ||
            !control("level_db", -24.0, 12.0, 0.1) ||
            !control("global_mix_enabled", 0.0, 1.0, 1.0) ||
            !control("global_mix_offset_pp", -50.0, 50.0, 1.0) ||
            !control("pre_drop_pitch_semitones", -24.0, 24.0, 0.5) ||
            !control("pre_drop_mix", 0.0, 1.0, 0.01)) {
            return fail(error, "invalid Poly Pitch controls");
        }
        if (in_range("mode", 2.0, 2.0) &&
            (!control("pitch_semitones", -12.0, 0.0, 1.0) ||
             !in_range("mix", 1.0, 1.0))) {
            return fail(error, "Drop Tune requires -12 to 0 whole semitones and 100% shifted");
        }
        return true;
    }
    if (id == "plex-delay") {
        if (count != kPlexDelayParameters ||
            !control("pitch_mode", 0, 2, 1) ||
            !control("bypass_mode", 0, 1, 1) ||
            !control("pitch_granule_length_ms", 1, 20, 0.001) ||
            !control("active_lines", 1, 8, 1) ||
            !control("input_select", 0, 2, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("master_time", 0.25, 4, 0.01) ||
            !control("master_level_percent", 0, 200, 1) ||
            !control("master_pan_percent", 0, 200, 1) ||
            !control("decay_seconds", 0.1, 30, 0.1) ||
            !control("diffusion_percent", 0, 100, 1) ||
            !control("input_diffusion_mix_percent", 0, 100, 1) ||
            !control("input_diffusion_time_ms", 0.1, 50, 0.1) ||
            !control("low_cut_hz", 0, 5000, 10) ||
            !control("high_cut_hz", 1000, 20000, 100) ||
            !control("pre_delay_ms", 0, 600, 1) ||
            !control("stack_mode", 0, 2, 1) ||
            !control("master_pitch_percent", 0, 200, 1) ||
            !control("master_detune_percent", 0, 200, 1) ||
            !control("pitch_direction", 0, 1, 1) ||
            !control("input_gain_db", -24, 24, 0.5) ||
            !control("mix_percent", 0, 100, 1) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset_pp", -50, 50, 1) ||
            !control("kill_dry", 0, 1, 1) ||
            !control("level_db", -24, 12, 0.5) ||
            !control("balance_percent", -100, 100, 1) ||
            !control("wet_filter_type", 0, 8, 1) ||
            !control("wet_filter_frequency_hz", 20, 20000, 10) ||
            !control("wet_filter_q", 0.25, 12, 0.001) ||
            !control("wet_filter_gain_db", -18, 18, 0.1) ||
            !control("filter_lfo_enabled", 0, 1, 1) ||
            !control("filter_lfo_type", 0, 3, 1) ||
            !control("filter_lfo_rate_hz", 0.01, 10, 0.01) ||
            !control("filter_mod_frequency_hz", 20, 20000, 10) ||
            !control("delay_lfo_enabled", 0, 1, 1) ||
            !control("delay_lfo_rate_hz", 0.05, 10, 0.01) ||
            !control("delay_lfo_depth_ms", 0, 8, 0.05) ||
            !control("delay_lfo_tempo_sync", 0, 1, 1) ||
            !control("delay_lfo_division", 0, 13, 1) ||
            !control("envelope_enabled", 0, 1, 1) ||
            !control("envelope_threshold_db", -90, 0, 1) ||
            !control("envelope_attack_ms", 1, 5000, 1) ||
            !control("envelope_release_ms", 1, 5000, 1) ||
            !control("ducker_attenuation_db", 0, 36, 0.5) ||
            !control("ducker_threshold_db", -90, 0, 1) ||
            !control("ducker_release_ms", 1, 5000, 1) ||
            !control("stereo_spread_percent", -200, 200, 1))
            return fail(error, "invalid Plex Matrix Delay controls");
        for (int i = 1; i <= 8; ++i) {
            const auto line = "line_" + std::to_string(i);
            if (!control(line + "_time_ms", 1, 2000, 1) ||
                !control(line + "_time_mode", 0, 1, 1) ||
                !control(line + "_division", 0, 11, 1) ||
                !control(line + "_level_percent", 0, 200, 1) ||
                !control(line + "_pan_percent", -100, 100, 1) ||
                !control(line + "_pitch_shift_semitones", -24, 24, 1) ||
                !control(line + "_pitch_detune_cents", -50, 50, 1))
                return fail(error, "invalid Plex Matrix Delay line settings");
        }
        return true;
    }
    if (id == "multi-delay") {
        // Editor units, including integer percentages. Keep inactive pages.
        if (count != kMultiDelayParameters ||
                !control("topology", 0, 5, 1) ||
                !control("tempo", 20, 300, 1) ||
                !control("series_feedback", -90, 90, 1) ||
                !control("series_send", 0, 3, 1) ||
                !control("series_return", 0, 3, 1) ||
                !control("diffusor_master_time", 10, 200, 1) ||
                !control("diffusor_master_feedback", 0, 200, 1) ||
                !control("diffusor_frequency_left", 100, 10000, 10) ||
                !control("diffusor_frequency_right", 100, 10000, 10) ||
                !control("diffusor_q_left", 0, 8, 0.1) ||
                !control("diffusor_q_right", 0, 8, 0.1) ||
                !control("diffusor_master_frequency", 0.25, 4, 0.01) ||
                !control("diffusor_master_q", 0, 2, 0.01) ||
                !control("diffusor_stereo_spread", -100, 100, 1) ||
                !control("diff_lfo_waveform", 0, 9, 1) ||
                !control("diff_lfo_phase_degrees", 0, 180, 1) ||
                !control("diff_lfo_rate_mode", 0, 1, 1) ||
                !control("diff_lfo_rate_hz", 0.05, 10, 0.01) ||
                !control("diff_lfo_division", 0, 13, 1) ||
                !control("diff_lfo_depth_octaves", 0, 1, 0.01) ||
                !control("diffusor_swell_enabled", 0, 1, 1) ||
                !control("diffusor_swell_threshold", -100, 0, 1) ||
                !control("diffusor_swell_attack", 1, 5000, 1) ||
                !control("diffusor_swell_release", 1, 5000, 1) ||
                !control("motor_speed", 0.8, 1.2, 0.001) ||
                !control("mix", 0, 100, 1) ||
                !control("level", -24, 12, 0.5) ||
                !control("kill_dry_enabled", 0, 1, 1) ||
                !control("global_mix_enabled", 0, 1, 1) ||
                !control("global_mix_offset", -50, 50, 1) ||
                !control("input_select", 0, 2, 1) ||
                !control("input_gain", -24, 24, 0.5) ||
                !control("echo_drive_enabled", 0, 1, 1) ||
                !control("echo_drive_db", 0, 24, 0.5) ||
                !control("ducker_threshold", -90, 0, 1) ||
                !control("ducker_attenuation", 0, 36, 1) ||
                !control("ducker_release", 1, 5000, 1) ||
                !control("low_cut", 0, 20000, 10) ||
                !control("low_cut_slope", 6, 36, 6) ||
                !control("high_cut", 20, 20000, 10) ||
                !control("high_cut_slope", 6, 36, 6) ||
                !control("bandpass_master_frequency", 0.25, 4, 0.01) ||
                !control("bandpass_master_q", 0, 2, 0.01) ||
                !control("band_lfo_waveform", 0, 9, 1) ||
                !control("band_lfo_phase_degrees", 0, 180, 1) ||
                !control("band_lfo_rate_mode", 0, 1, 1) ||
                !control("band_lfo_rate_hz", 0.05, 10, 0.01) ||
                !control("band_lfo_division", 0, 13, 1) ||
                !control("band_lfo_depth_octaves", 0, 1, 0.01) ||
                !control("chorus_master_rate", 0.25, 4, 0.01) ||
                !control("chorus_master_depth", 0, 2, 0.01) ||
                !control("ring_mod_master_frequency", 0.25, 4, 0.01) ||
                !control("ring_mod_master_mix", 0, 100, 1) ||
                !control("comb_type", 0, 1, 1) ||
                !control("comb_master_time", 0.25, 4, 0.01) ||
                !control("comb_master_depth", 0, 100, 1))
            return fail(error, "invalid Multi-Delay controls");
        if (in_range("topology", 0, 2) && !in_range("diffusor_master_feedback", 0, 90))
            return fail(error, "Multi-Delay master feedback exceeds routing limit");
        for (int i = 1; i <= 2; ++i) {
            const auto lfo = "lfo" + std::to_string(i);
            if (!control(lfo + "_waveform", 0, 9, 1) ||
                !control(lfo + "_phase_degrees", 0, 180, 1) ||
                !control(lfo + "_rate_mode", 0, 1, 1) ||
                !control(lfo + "_rate_hz", 0.05, 20, 0.01) ||
                !control(lfo + "_division", 0, 13, 1) ||
                !control(lfo + "_depth_ms", 0, 20, 0.1))
                return fail(error, "invalid Multi-Delay time LFO");
        }
        for (int i = 1; i <= 4; ++i) {
            const auto line = "line" + std::to_string(i);
            if (!control(line + "_time_mode", 0, 1, 1) ||
                !control(line + "_time_ms", 1, 2000, 1) ||
                !control(line + "_division", 0, 11, 1) ||
                !control(line + "_feedback", -45, 45, 1) ||
                !control(line + "_cross_feedback", -45, 45, 1) ||
                !control(line + "_level", -200, 200, 1) ||
                !control(line + "_pan", 0, 100, 1) ||
                !control(line + "_ring_mod_frequency_hz", 20, 20000, 1) ||
                !control(line + "_ring_mod_mix", 0, 100, 1) ||
                !control(line + "_bandpass_frequency_hz", 100, 10000, 10) ||
                !control(line + "_bandpass_q", 0.5, 8, 0.1) ||
                !control(line + "_chorus_rate_hz", 0.05, 10, 0.05) ||
                !control(line + "_chorus_depth_ms", 0, 5, 0.1) ||
                !control(line + "_comb_time_ms", 0.25, 5, 0.05) ||
                !control(line + "_comb_feedback", -100, 100, 1))
                return fail(error, "invalid Multi-Delay line");
        }
        return true;
    }
    if (id == "rhythm-tap-delay") {
        if (count != 38U ||
            !control("tap_count", 1, 10, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("quantize", 0, 15, 1) ||
            !control("feedback_percent", 0, 95, 1) ||
            !control("decay_percent", 0, 100, 1) ||
            !control("spread_percent", 0, 100, 1) ||
            !control("pan_shape", 0, 3, 1) ||
            !control("pan_alpha_percent", 0, 100, 1) ||
            !control("low_cut_hz", 0, 5000, 10) ||
            !control("high_cut_hz", 1000, 20000, 10) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level_db", -24, 12, 0.5) ||
            !control("mono", 0, 1, 1) ||
            !control("input_gain_db", -24, 12, 0.5) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset", -50, 50, 1) ||
            !control("balance_percent", -100, 100, 1) ||
            !control("bypass_mode", 0, 1, 1))
            return fail(error, "invalid Rhythm Tap controls");
        const int limit = in_range("quantize", 0, 0) ? 2000 : 16;
        for (int i = 1; i <= 10; ++i) {
            if (!control("interval_" + std::to_string(i), 1, limit, 1) ||
                !control("tap_" + std::to_string(i) + "_db", -80, 20, 1))
                return fail(error, "invalid Rhythm Tap interval or level");
        }
        return true;
    }
    if (id == "pitch-sequence") {
        if (count != 44U ||
            !control("steps", 1, 16, 1) ||
            !control("run", 0, 1, 1) ||
            !control("time_mode", 0, 1, 1) ||
            !control("division", 0, 11, 1) ||
            !control("free_step_ms", 20, 2000, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("glide_ms", 0, 250, 1) ||
            !control("glitch_depth_semitones", 0, 12, 1) ||
            !control("glitch_interval_ms", 10, 250, 1) ||
            !control("freeze_window_ms", 10, 120, 1) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level", 0, 2, 0.01))
            return fail(error, "invalid Pitch Sequence controls");
        for (int i = 1; i <= 16; ++i) {
            if (!control("shift_" + std::to_string(i), -12, 12, 1) ||
                !control("mode_" + std::to_string(i), 0, 2, 1))
                return fail(error, "invalid Pitch Sequence step");
        }
        return true;
    }
    if (id == "porta-preamp") {
        if (count != 5U ||
            !control("gain_1_db", -12, 24, 0.5) ||
            !control("gain_2_db", -12, 24, 0.5) ||
            !control("bass_db", -12, 12, 0.5) ||
            !control("treble_db", -12, 12, 0.5) ||
            !control("level_db", -24, 12, 0.5))
            return fail(error, "invalid Porta Preamp settings");
        return true;
    }
    if (id == "vibe") {
        if (count != 9U ||
            !control("rate_hz", 0.1, 10, 0.1) ||
            !control("depth", 0, 1, 0.01) ||
            !control("trem", 0, 1, 0.01) ||
            !control("stages", 1, 2, 1) ||
            !control("spread", 0, 1, 0.01) ||
            !control("level", 0, 2, 0.01) ||
            !control("rate_mode", 0, 1, 1) ||
            !control("note_division", 0, 11, 1) ||
            !control("tempo_bpm", 20, 300, 1))
            return fail(error, "invalid vibe settings");
        return true;
    }
    if (id == "dual-engine-distortion") {
        if (count != 8U ||
            !control("gain_a", 0, 1, 0.01) ||
            !control("tone_a", 0, 1, 0.01) ||
            !control("gain_b", 0, 1, 0.01) ||
            !control("tone_b", 0, 1, 0.01) ||
            !control("blend", 0, 1, 0.01) ||
            !control("mode", 0, 1, 1) ||
            !control("bass_boost", 0, 1, 1) ||
            !control("level_db", -24, 12, 0.5))
            return fail(error, "invalid dual-engine distortion settings");
        return true;
    }
    if (id == "de-esser") {
        if (count != 6U ||
            !control("detector_frequency_hz", 1500, 12000, 100) ||
            !control("detector_q", 0.5, 8, 0.1) ||
            !control("threshold_dbfs", -72, -6, 1) ||
            !control("max_reduction_db", 0, 18, 0.5) ||
            !control("attack_ms", 0, 50, 1) ||
            !control("release_ms", 5, 500, 5))
            return fail(error, "invalid de-esser settings");
        return true;
    }
    if (id == "megatap-delay") {
        if (count != 29U ||
            !control("delay_time_ms", 1, 4000, 1) ||
            !control("tap_count", 1, 64, 1) ||
            !control("time_alpha", 0.25, 4, 0.01) ||
            !control("time_randomize_percent", 0, 100, 1) ||
            !control("amplitude_shape", 0, 4, 1) ||
            !control("amplitude_alpha", 0.25, 4, 0.01) ||
            !control("amplitude_randomize_percent", 0, 100, 1) ||
            !control("pan_shape", 0, 3, 1) ||
            !control("pan_alpha_percent", 0, 100, 1) ||
            !control("stereo_spread_percent", -100, 100, 1) ||
            !control("predelay_ms", 0, 1000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("feedback_tap", 1, 64, 1) ||
            !control("low_cut_hz", 0, 12000, 10) ||
            !control("high_cut_hz", 20, 20000, 10) ||
            !control("diffusion_mix", 0, 1, 0.01) ||
            !control("diffusion_time_ms", 0.1, 10, 0.1) ||
            !control("diffusion_lfo_rate_hz", 0.05, 5, 0.05) ||
            !control("diffusion_lfo_depth_ms", 0, 2, 0.01) ||
            !control("envelope_threshold_db", -90, 0, 1) ||
            !control("envelope_attack_ms", 1, 5000, 1) ||
            !control("envelope_release_ms", 1, 5000, 1) ||
            !control("input_gain_db", -24, 24, 0.5) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level_db", -24, 12, 0.5) ||
            !control("input_select", 0, 2, 1) ||
            !control("envelope_enabled", 0, 1, 1) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset", -0.5, 0.5, 0.01))
            return fail(error, "invalid megatap delay settings");
        for (const auto& p : stage.parameters) {
            if (p.id == "tap_count" && !in_range("feedback_tap", 1, std::get<double>(p.value)))
                return fail(error, "megatap feedback tap exceeds tap count");
        }
        return true;
    }
    if (id == "auto-pan") {
        if (count != 6U ||
            !control("rate_hz", 0.05, 20, 0.05) ||
            !control("depth", 0, 1, 0.01) ||
            !control("waveform", 0, 2, 1) ||
            !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("division", 1, 15, 1))
            return fail(error, "invalid auto-pan settings");
        return true;
    }
    if (id == "ten-tap-delay") {
        if (count != 27U ||
            !control("tap_count", 1, 10, 1) ||
            !control("delay_time_ms", 1, 2000, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("division", 0, 15, 1) ||
            !control("decay_percent", 0, 100, 1) ||
            !control("shuffle_percent", 0, 100, 1) ||
            !control("spread_percent", 0, 100, 1) ||
            !control("ratio_percent", 50, 200, 1) ||
            !control("pan_shape", 0, 3, 1) ||
            !control("pan_alpha_percent", 0, 100, 1) ||
            !control("low_cut_hz", 0, 5000, 10) ||
            !control("high_cut_hz", 1000, 20000, 10) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level_db", -24, 12, 0.5) ||
            !control("mono", 0, 1, 1) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset", -50, 50, 1))
            return fail(error, "invalid ten-tap delay settings");
        for (unsigned i = 1; i <= 10; ++i) {
            if (!control("tap_" + std::to_string(i) + "_db", -80, 20, 1))
                return fail(error, "invalid ten-tap delay level");
        }
        return true;
    }
    if (id == "shuffling-looper") {
        if (count != 15U ||
            !control("slices", 2, 16, 1) ||
            !control("sequence_length", 1, 32, 1) ||
            !control("shuffle", 0, 1, 0.01) ||
            !control("pitch_probability", 0, 1, 0.01) ||
            !control("reverse_probability", 0, 1, 0.01) ||
            !control("repeat_probability", 0, 1, 0.01) ||
            !control("smoothing", 0, 1, 0.01) ||
            !control("sequence_drift", 0, 1, 0.01) ||
            !control("playback", 0, 1, 0.01) ||
            !control("low_cut_hz", 0, 20000, 1) ||
            !control("high_cut_hz", 0, 20000, 1) ||
            !control("interval1_semitones", -12, 12, 1) ||
            !control("interval2_semitones", -12, 12, 1) ||
            !control("quantize_recording", 0, 1, 1) ||
            !control("tempo_bpm", 40, 300, 1) ||
            (!in_range("low_cut_hz", 0, 0) && !in_range("low_cut_hz", 20, 20000)) ||
            (!in_range("high_cut_hz", 0, 0) && !in_range("high_cut_hz", 20, 20000)))
            return fail(error, "invalid shuffling looper settings");
        return true;
    }
    if (id == "auto-swell-delay") {
        if (count != 13U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("time_mode", 0, 1, 1) ||
            !control("tap_division", 0, 11, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("swell_ms", 1, 5000, 1) ||
            !control("mod", 0, 1, 0.01) ||
            !control("tone", 0, 1, 0.01) ||
            !control("sense_db", -72, 0, 1) ||
            !control("taper", 0, 2, 1) ||
            !control("dry", 0, 1, 1) ||
            !control("spillover", 0, 1, 1))
            return fail(error, "invalid auto-swell delay settings");
        return true;
    }
    if (id == "harmonic-tremolo") {
        if (count != 10U ||
            !control("rate_hz", 0.05, 20, 0.01) ||
            !control("depth", 0, 1, 0.01) ||
            !control("crossover_hz", 80, 8000, 1) ||
            !control("waveform", 0, 2, 1) ||
            !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("division_index", 0, 8, 1) ||
            !control("stereo_alternation", 0, 1, 1) ||
            !control("smoothing_ms", 0, 1000, 1) ||
            !control("mode", 0, 1, 1))
            return fail(error, "invalid harmonic tremolo settings");
        return true;
    }
    if (id == "resonant-delay") {
        if (count != 5U || !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) || !control("center_hz", 50, 8000, 1) ||
            !control("resonance_q", 0.5, 12, 0.1) || !control("mix", 0, 1, 0.01))
            return fail(error, "invalid resonant delay settings");
        return true;
    }
    if (id == "enhancer") {
        if (count != 17U ||
            !control("mode", 0, 3, 1) ||
            !control("width", 0, 2, 0.01) ||
            !control("depth", 0, 1, 0.01) ||
            !control("low_cut_hz", 20, 2000, 1) ||
            !control("high_cut_hz", 200, 20000, 1) ||
            !control("classic_delay_ms", 0, 20, 0.1) ||
            !control("phase_invert", 0, 3, 1) ||
            !control("pan_left", 0, 1, 0.01) ||
            !control("pan_right", 0, 1, 0.01) ||
            !control("balance", -1, 1, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("adt_spread_offset_ms", -24, 24, 0.1) ||
            !control("adt_spread_wobble_percent", 0, 100, 1) ||
            !control("adt_spread_crossover_hz", 32.5, 520, 0.5) ||
            !control("adt_spread_wobble_enabled", 0, 1, 1) ||
            !control("adt_spread_crossover_enabled", 0, 1, 1) ||
            !control("adt_spread_diffuse_enabled", 0, 1, 1))
            return fail(error, "invalid stereo enhancer settings");
        return true;
    }
    if (id == "phrase-looper") {
        if (count != 13U ||
            !control("reverse", 0, 1, 1) ||
            !control("speed", 0, 2, 1) ||
            !control("overdub", 0, 1, 0.01) ||
            !control("doubler_db", -50, 0, 1) ||
            !control("playback_db", -50, 0, 0.1) ||
            !control("high_pass_hz", 0, 20000, 100) ||
            !control("low_pass_hz", 0, 20000, 100) ||
            !control("threshold_db", -90, 0, 1) ||
            !control("quantize", 0, 1, 1) ||
            !control("tempo_bpm", 40, 300, 1) ||
            !control("subdivision", 0, 4, 1) ||
            !control("speed_sync", 0, 1, 1) ||
            !control("quantize_speed", 0, 1, 1))
            return fail(error, "invalid phrase looper settings");
        return true;
    }
    if (id == "convolution-reverb") {
        if (count != 5U || !control("mix", 0, 1, 0.01) || !control("level_db", -24, 12, 0.5) ||
            !control("high_pass_hz", 0, 10000, 1) || !control("low_pass_hz", 0, 20000, 10) ||
            !control("tails", 0, 1, 1))
            return fail(error, "invalid convolution reverb controls");
        return true;
    }
    if (id == "shimmer-reverb") {
        if (count != 10U ||
            !control("decay_seconds", 0.2, 12, 0.05) ||
            !control("damping_hz", 200, 18000, 100) ||
            !control("diffusion", 0, 1, 0.01) ||
            !control("feedback", 0, 0.65, 0.01) ||
            !control("high_pass_hz", 20, 1500, 5) ||
            !control("pitch_semitones", 1, 12, 0.5) ||
            !control("shimmer_intensity", 0, 1, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level_db", -24, 12, 0.5) ||
            !control("spillover", 0, 1, 1))
            return fail(error, "invalid shimmer reverb controls");
        return true;
    }
    if (id == "celestial-reverb") {
        if (count != 8U ||
            !control("mix", 0, 1, 0.01) ||
            !control("decay_seconds", 0.2, 12, 0.05) ||
            !control("pitch_1_semitones", -12, 12, 0.5) ||
            !control("pitch_2_semitones", -12, 12, 0.5) ||
            !control("pitch_decay_seconds", 0.2, 12, 0.05) ||
            !control("high_cut_hz", 200, 20000, 100) ||
            !control("blend", 0, 1, 0.01) ||
            !control("spillover", 0, 1, 1))
            return fail(error, "invalid Celestial reverb controls");
        return true;
    }
    if (id == "feedback-generator") {
        if (count != 7U ||
            !control("interval_type", 0, 7, 1) ||
            !control("feedback_gain", 0, 1, 0.01) ||
            !control("attack_ms", 0, 2000, 1) ||
            !control("release_ms", 0, 5000, 1) ||
            !control("dry_kill", 0, 1, 1) ||
            !control("dry_level", 0, 1, 0.01) ||
            !control("silence_threshold_db", -90, 0, 1))
            return fail(error, "invalid feedback generator controls");
        return true;
    }
    if (id == "pitch-feedback-delay") {
        if (count != 4U || !control("time_ms", 40, 6000, 1) ||
            !control("feedback", 0, 0.95, 0.01) || !control("mix", 0, 1, 0.01) ||
            !control("pitch_semitones", -12, 12, 0.5))
            return fail(error, "invalid pitch feedback delay controls");
        return true;
    }
    if (id == "grain-delay") {
        if (count != 7U ||
            !control("time_ms", 20, 2000, 1) ||
            !control("feedback", 0, 0.9, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("grain_size_ms", 10, 250, 1) ||
            !control("overlap", 1, 4, 1) ||
            !control("pitch_semitones", -24, 24, 0.5) ||
            !control("spray_ms", 0, 100, 1))
            return fail(error, "invalid grain delay controls");
        return true;
    }
    if (id == "note-generator") {
        if (count != 14U || !control("voice_count", 1, 3, 1) ||
            !control("output_level", 0, 1, 0.01))
            return fail(error, "invalid note generator controls");
        for (unsigned i = 1; i <= 3; ++i) {
            const auto prefix = "voice_" + std::to_string(i) + "_";
            if (!control(prefix + "waveform", 0, 3, 1) ||
                !control(prefix + "note_number", 0, 127, 1) ||
                !control(prefix + "octave", -2, 2, 1) ||
                !control(prefix + "level", 0, 1, 0.01))
                return fail(error, "invalid note generator oscillator");
        }
        return true;
    }
    if (id == "pitch-arpeggiator") {
        if (count != 31U ||
            !control("run", 0, 1, 1) ||
            !control("mix", 0, 1, 0.01) ||
            !control("output_level", 0, 2, 0.01) ||
            !control("key", 0, 11, 1) ||
            !control("scale", 0, 12, 1) ||
            !control("steps", 1, 16, 1) ||
            !control("repeats", 0, 64, 1) ||
            !control("step_division", 0, 13, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("free_step_ms", 10, 2000, 1) ||
            !control("amplitude_shape", 0, 3, 1) ||
            !control("amplitude_alpha", 0, 1, 0.01) ||
            !control("pan_shape", 0, 3, 1) ||
            !control("pan_alpha", 0, 1, 0.01) ||
            !control("trigger_threshold_dbfs", -90, 0, 1))
            return fail(error, "invalid pitch arpeggiator controls");
        for (unsigned i = 1; i <= 16; ++i)
            if (!control("step_" + std::to_string(i), -24, 24, 1))
                return fail(error, "invalid pitch arpeggiator step");
        return true;
    }
    if (id == "diatonic-harmonizer") {
        if (count != 18U ||
            !control("mix", 0, 1, 0.01) ||
            !control("pitch_interval", -7, 14, 1) ||
            !control("key", 0, 11, 1) ||
            !control("scale", 0, 13, 1) ||
            !control("tone_hz", 500, 12000, 10) ||
            !control("delay_ms", 0, 600, 1) ||
            !control("feedback", 0, 0.85, 0.01) ||
            !control("tap_division", 0, 8, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("note_count", 4, 8, 1))
            return fail(error, "invalid diatonic controls");
        const auto value = [&](std::string_view key) {
            for (const auto& p : stage.parameters)
                if (p.id == key) return std::get<double>(p.value);
            return 0.0;
        };
        const auto notes = value("note_count");
        double previous = -1;
        for (unsigned i = 1; i <= 8; ++i) {
            const auto key = "note_" + std::to_string(i);
            if (!control(key, 0, 11, 1) ||
                (i <= notes ? value(key) <= previous : value(key) != 0))
                return fail(error, "invalid diatonic custom scale");
            previous = value(key);
        }
        return true;
    }
    if (id == "four-band-resonator") {
        if (count != 40U ||
            !control("mode", 0, 1, 1) ||
            !control("chord", 0, 8, 1) ||
            !control("master_frequency", 0.1, 10, 0.01) ||
            !control("chord_root_frequency_hz", 50, 5000, 0.1) ||
            !control("input_mode", 0, 1, 1) ||
            !control("master_level", 0, 2, 0.01) ||
            !control("master_pan", -1, 1, 0.01) ||
            !control("master_feedback", 0, 1, 0.01) ||
            !control("master_q", 0.1, 4, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("input_gain_db", -24, 12, 0.1) ||
            !control("bypass_mode", 0, 1, 1) ||
            !control("output_level_db", -24, 12, 0.1) ||
            !control("balance_percent", -100, 100, 1) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset_pp", -50, 50, 1))
            return fail(error, "invalid resonator controls");
        for (unsigned i = 1; i <= 4; ++i) {
            const auto prefix = "band_" + std::to_string(i) + "_";
            if (!control(prefix + "frequency_hz", 100, 10000, 0.01) ||
                !control(prefix + "feedback", 0, 0.98, 0.01) ||
                !control(prefix + "q", 0.5, 12, 0.01) ||
                !control(prefix + "level", 0, 2, 0.01) ||
                !control(prefix + "pan", -1, 1, 0.01) ||
                !control(prefix + "filter_location", 0, 1, 1))
                return fail(error, "invalid resonator band");
        }
        return true;
    }
    if (id == "triple-double-chorus") {
        if (count != 9U ||
            !control("preset_switch", 0, 1, 1) ||
            !control("manual_switch", 0, 1, 1) ||
            !control("rate_hz", 0.05, 8, 0.01) ||
            !control("left_depth_ms", 0, 20, 0.1) ||
            !control("center_depth_ms", 0, 20, 0.1) ||
            !control("right_depth_ms", 0, 20, 0.1) ||
            !control("feedback", -0.8, 0.8, 0.01) ||
            !control("sparkle", 0, 1, 0.01) ||
            !control("stereo_switch", 0, 1, 1))
            return fail(error, "invalid triple-double chorus controls");
        return true;
    }
    if (id == "dimension-chorus") {
        if (count != 4U || !control("version", 0, 1, 1) || !control("mode", 0, 9, 1) ||
            !control("mix", 0, 1, 0.01) || !control("level_db", -24, 12, 0.5))
            return fail(error, "invalid dimension chorus controls");
        return true;
    }
    if (id == "formant-filter") {
        if (count != 17U ||
            !control("vowel_position", 0, 4, 0.01) ||
            !control("resonance_q", 0.5, 12, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level_db", -24, 12, 0.1) ||
            !control("three_vowel_morph", 0, 1, 1) ||
            !control("start_vowel", 0, 9, 1) ||
            !control("middle_vowel", 0, 9, 1) ||
            !control("end_vowel", 0, 9, 1) ||
            !control("control_percent", 0, 100, 1) ||
            !control("balance_percent", -100, 100, 1) ||
            !control("control_source", 0, 2, 1) ||
            !control("control_lfo_waveform", 0, 2, 1) ||
            !control("control_lfo_rate_hz", 0.05, 8, 0.05) ||
            !control("control_lfo_min_percent", 0, 100, 1) ||
            !control("control_lfo_max_percent", 0, 100, 1) ||
            !control("bypass_mode", 0, 1, 1) ||
            !control("control_expression_position", 0, 1, 0.01))
            return fail(error, "invalid formant filter controls");
        return true;
    }
    if (id == "sweep-delay") {
        if (count != 13U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("start_hz", 20, 18000, 10) ||
            !control("stop_hz", 20, 18000, 10) ||
            !control("resonance_q", 0.5, 12, 0.1) ||
            !control("rate_hz", 0.05, 10, 0.01) ||
            !control("waveform", 0, 2, 1) ||
            !control("phase_degrees", 0, 360, 1) ||
            !control("filter_type", 0, 2, 1) ||
            !control("sweep_rate_mode", 0, 1, 1) ||
            !control("sweep_tempo_bpm", 20, 300, 1) ||
            !control("sweep_tempo_division", 0, 13, 1))
            return fail(error, "invalid sweep delay controls");
        return true;
    }
    if (id == "filtered-delay") {
        if (count != 8U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("low_cut_hz", 20, 1000, 1) ||
            !control("high_cut_hz", 2000, 20000, 10) ||
            !control("time_mode", 0, 1, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("division", 0, 13, 1))
            return fail(error, "invalid filtered delay controls");
        return true;
    }
    if (id == "modulated-delay") {
        if (count != 8U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("rate_hz", 0.05, 10, 0.05) ||
            !control("depth_ms", 0, 50, 0.1) ||
            !control("waveform", 0, 3, 1) ||
            !control("stereo_spread_degrees", 0, 180, 1) ||
            !control("trigger_threshold_db", -72, 0, 1))
            return fail(error, "invalid modulated delay controls");
        return true;
    }
    if (id == "ducking-delay") {
        if (count != 15U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("threshold_db", -72, 0, 1) ||
            !control("attenuation_db", 0, 60, 1) ||
            !control("release_ms", 1, 2000, 1) ||
            !control("spillover", 0, 1, 1) ||
            !control("time_mode", 0, 1, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("tap_division", 0, 13, 1) ||
            !control("low_cut_hz", 0, 1000, 10) ||
            !control("high_cut_hz", 0, 20000, 100) ||
            !control("mod_rate_hz", 0.05, 10, 0.05) ||
            !control("mod_depth_ms", 0, 50, 0.1) ||
            !control("modulation_mode", 0, 3, 1) ||
            in_range("low_cut_hz", 10, 10))
            return fail(error, "invalid ducking delay controls");
        return true;
    }
    if (id == "reverse-delay") {
        if (count != 12U ||
            !control("time_ms", 1, 2000, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("crossfade_ms", 0, 50, 0.1) ||
            !control("time_mode", 0, 1, 1) ||
            !control("division", 0, 11, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("low_cut_hz", 0, 1000, 1) ||
            !control("high_cut_hz", 0, 20000, 10) ||
            !control("forward_level", 0, 1, 0.01) ||
            !control("spillover", 0, 1, 1) ||
            !control("run", 0, 1, 1))
            return fail(error, "invalid reverse delay controls");
        const auto value = [&](std::string_view key) {
            for (const auto& p : stage.parameters)
                if (p.id == key) return std::get<double>(p.value);
            return 0.0;
        };
        constexpr double beats[]{4, 3, 2, 1.5, 1, 2.0/3, 0.75, 0.5, 1.0/3, 0.375, 0.25, 1.0/6};
        const double ms = value("time_mode") == 0 ? value("time_ms")
            : 60000 * beats[static_cast<unsigned>(value("division"))] / value("tempo_bpm");
        return value("crossfade_ms") * 2 <= ms || fail(error, "reverse crossfade exceeds half the delay");
    }
    if (id == "step-filter") {
        if (count != 29U || !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 30, 300, 1) || !control("division", 0, 12, 1) ||
            !control("rate_hz", 0.05, 60, 0.05) || !control("mode", 0, 3, 1) ||
            !control("minimum_cutoff_hz", 20, 18000, 1) ||
            !control("maximum_cutoff_hz", 20, 18000, 10) ||
            !control("resonance_q", 0.5, 12, 0.001) || !control("depth", 0, 1, 0.01) ||
            !control("shape", 0, 1, 0.01) || !control("smoothing_ms", 0, 100, 0.1) ||
            !control("mix", 0, 1, 0.01) || !control("phase", 0, 1, 0.01))
            return fail(error, "invalid step filter settings");
        for (const auto& p : stage.parameters)
            if (p.id == "minimum_cutoff_hz" &&
                !in_range("maximum_cutoff_hz", std::get<double>(p.value), 18000))
                return fail(error, "step filter cutoff range reversed");
        for (unsigned i = 1; i <= 16; ++i)
            if (!control("step_" + std::to_string(i), 0, 1, 0.01))
                return fail(error, "invalid step filter step");
        return true;
    }
    if (id == "rhythmic-slicer") {
        if (count != 25U || !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 30, 300, 1) || !control("division", 0, 12, 1) ||
            !control("rate_hz", 0.05, 60, 0.05) || !control("depth", 0, 1, 0.01) ||
            !control("shape", 0, 1, 0.01) || !control("attack_ms", 0, 100, 0.1) ||
            !control("release_ms", 0, 100, 0.1) || !control("phase", 0, 1, 0.01))
            return fail(error, "invalid rhythmic slicer settings");
        for (unsigned i = 1; i <= 16; ++i)
            if (!control("step_" + std::to_string(i), 0, 1, 0.01))
                return fail(error, "invalid rhythmic slicer step");
        return true;
    }
    if (id == "ring-mod") {
        if (count != 7U || !control("type", 0, 2, 1) ||
            !control("frequency_hz", 2, 2000, 1) || !control("frequency_multiplier", 0.25, 4, 0.01) ||
            !control("high_cut_hz", 20, 20000, 10) || !control("mix", 0, 1, 0.01) ||
            !control("pitch_tracking", 0, 1, 1) || !control("tracking_mode", 0, 1, 1))
            return fail(error, "invalid ring modulator settings");
        return true;
    }
    if (id == "rotary-speaker") {
        if (count != 23U ||
            !control("rate_hz", 0.1, 10, 0.01) ||
            !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("beats_per_rotation", 0.125, 8, 0.125) ||
            !control("speed", 0, 1, 1) ||
            !control("slow_speed_multiplier", 0.02, 0.5, 0.005) ||
            !control("drive", 0, 1, 0.01) ||
            !control("hi_depth", 0, 1, 0.01) ||
            !control("high_level", 0, 2, 0.01) ||
            !control("low_depth", 0, 1, 0.01) ||
            !control("rotor_length", 0, 1, 0.01) ||
            !control("low_rate_multi", 0, 1, 0.01) ||
            !control("low_time_constant_ms", 10, 5000, 10) ||
            !control("hi_time_constant_ms", 10, 5000, 10) ||
            !control("low_mic_spacing", 0, 1, 0.01) ||
            !control("high_mic_spacing", 0, 1, 0.01) ||
            !control("mic_distance", 0, 1, 0.01) ||
            !control("stereo_spread", -2, 2, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("level", 0, 2, 0.01) ||
            !control("balance", -1, 1, 0.01) ||
            !control("input_select", 0, 3, 1) ||
            !control("tone_db", -12, 12, 0.1))
            return fail(error, "invalid rotary speaker settings");
        return true;
    }
    if (id == "harmonic-resonator") {
        if (count != 4U || !control("root_frequency_hz", 20, 1000, 1) ||
            !control("decay_seconds", 0.05, 8, 0.01) ||
            !control("brightness", 0, 1, 0.01) || !control("mix", 0, 1, 0.01))
            return fail(error, "invalid harmonic resonator settings");
        return true;
    }
    if (id == "bit-crusher") {
        if (count != 3U || !control("bit_depth", 2, 24, 1) ||
            !control("sample_rate_divisor", 1, 128, 1) || !control("mix", 0, 1, 0.01))
            return fail(error, "invalid bit crusher settings");
        return true;
    }
    if (id == "notch-filter") {
        if (count != 3U || !control("frequency_hz", 20, 18000, 1) ||
            !control("q", 0.5, 12, 0.01) || !control("mix", 0, 1, 0.01))
            return fail(error, "invalid static notch settings");
        return true;
    }
    if (id == "five-band-parametric-eq") {
        if (count != 31U || !control("solo_band", 0, 5, 1))
            return fail(error, "invalid five-band EQ solo or parameter count");
        // Peaking on every band, shelves on each side and cuts at the ends.
        for (unsigned i = 0; i < 5; ++i) {
            const auto key = "band_" + std::to_string(i + 1);
            const bool outer = i == 0 || i == 4;
            if (!control(key + "_hz", i == 0 ? 20 : i == 4 ? 200 : 100,
                         i == 0 ? 2000 : i == 4 ? 20000 : 10000, 1) ||
                !control(key + "_db", -18, 18, 0.1) || !control(key + "_q", 0.25, 10, 0.001) ||
                !control(key + "_slope", outer ? 6 : 12, outer ? 36 : 12, 6) ||
                !control(key + "_enabled", 0, 1, 1))
                return fail(error, "invalid five-band EQ settings");
            const auto shape = [&](int code) { return in_range(key + "_shape", code, code); };
            if (!(shape(0) || shape(5) || (i < 2 && (shape(1) || shape(6))) ||
                  (i > 2 && (shape(2) || shape(7))) || (i == 0 && shape(3)) || (i == 4 && shape(4))))
                return fail(error, "unsupported five-band EQ shape");
        }
        return true;
    }
    if (id == "bass-graphic-eq") {
        if (count != 8U || !control("layout", 0, 1, 1))
            return fail(error, "invalid bass graphic EQ layout");
        for (unsigned band = 1; band <= 7; ++band) {
            if (!control("band_" + std::to_string(band) + "_db", -12, 12, 0.5))
                return fail(error, "invalid bass graphic EQ gain");
        }
        return true;
    }
    if (id == "wah") {
        if (count != 5U || !control("position", 0, 1, 0.01) ||
            !control("minimum_hz", 200, 800, 10) || !control("maximum_hz", 1000, 4000, 25) ||
            !control("resonance_q", 0.7, 10, 0.1) || !control("level_db", -24, 12, 0.5))
            return fail(error, "invalid pedal wah settings");
        return true;
    }
    if (id == "high-pass" || id == "low-pass") {
        if (count != 1U || !control("cutoff_hz", 20, 21600, 1))
            return fail(error, "invalid filter cutoff");
        return true;
    }
    if (id == "auto-swell") {
        if (count != 7U || !control("threshold_db", -90, 0, 1) ||
            !control("attack_ms", 1, 5000, 1) || !control("release_ms", 1, 5000, 1) ||
            !control("hysteresis_db", 0, 36, 0.5) || !control("taper", 0, 6, 1) ||
            !control("volume", 0, 2, 0.01) || !control("external_right", 0, 1, 1))
            return fail(error, "invalid Auto Swell settings");
        return true;
    }
    if (id == "noise-gate") {
        if (count != 7U || !control("threshold_db", -100, 0, 1) ||
            !control("attenuation_db", -96, 0, 1) || !control("hysteresis_db", 0, 24, 0.5) ||
            !control("attack_ms", 0, 200, 1) || !control("hold_ms", 0, 1000, 5) ||
            !control("release_ms", 0, 1000, 5) || !control("external_right", 0, 1, 1))
            return fail(error, "invalid Noise Gate settings");
        return true;
    }
    if (id == "pedal-compressor") {
        if (count != 5U || !control("sensitivity", 0, 1, 0.01) ||
            !control("sustain", 0, 1, 0.01) || !control("attack", 0, 1, 0.01) ||
            !control("level_db", -12, 12, 0.5) || !control("external_right", 0, 1, 1))
            return fail(error, "invalid Pedal compressor settings");
        return true;
    }
    if (id == "optical-compressor" || id == "fet-compressor") {
        const bool optical = id == "optical-compressor";
        if (count != (optical ? 9U : 7U) ||
            !control("threshold_db", -60, 0, 0.5) ||
            !control("ratio", 1, 20, 0.1) ||
            !control("knee_db", 0, 18, 0.5) ||
            !control("attack_ms", 0.1, 200, 0.1) ||
            !control("release_ms", 5, 2000, 1) ||
            !control("makeup_db", -12, 18, 0.5) ||
            !control("external_right", 0, 1, 1) ||
            (optical && (!control("program_release_ms", 5, 5000, 5) ||
                         !control("rms_window_ms", 1, 100, 1))))
            return fail(error, "invalid Optical or FET compressor settings");
        return true;
    }
    if (id == "tremolo") {
        if (count != 12U ||
            !control("rate_hz", 0.05, 20, 0.05) ||
            !control("depth", 0, 1, 0.01) ||
            !control("waveform", 0, 2, 1) ||
            !control("tempo_sync", 0, 1, 1) ||
            !control("tempo_bpm", 30, 300, 1) ||
            !control("division_index", 0, 10, 1) ||
            !control("lfo_clip_percent", 0, 100, 1) ||
            !control("duty_cycle_percent", 5, 95, 1) ||
            !control("ducking_amount", 0, 1, 0.01) ||
            !control("start_phase_degrees", 0, 360, 1) ||
            !control("start_phase_on_engage", 0, 1, 1) ||
            !control("shape_percent", 0, 100, 1))
            return fail(error, "invalid Tremolo settings");
        return true;
    }
    if (id == "phaser") {
        if (count != 11U ||
            !control("rate_hz", 0.05, 8, 0.05) ||
            !control("tap_division", -1, 13, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("stereo", 0, 1, 1) ||
            !control("minimum_hz", 40, 6000, 10) ||
            !control("maximum_hz", 40, 6000, 10) ||
            !control("feedback", -0.7, 0.7, 0.01) ||
            !control("stages", 4, 12, 2) ||
            !control("mix", 0, 1, 0.01) ||
            !control("global_mix_enabled", 0, 1, 1) ||
            !control("global_mix_offset_pp", -50, 50, 1))
            return fail(error, "invalid Phaser settings");
        double minimum = 0, maximum = 0;
        for (const auto& p : stage.parameters) {
            if (p.id == "minimum_hz") minimum = std::get<double>(p.value);
            if (p.id == "maximum_hz") maximum = std::get<double>(p.value);
        }
        if (minimum > maximum) return fail(error, "reversed Phaser sweep");
        return true;
    }
    if (id == "flanger") {
        if (count != 17U ||
            !in_range("mode", 0, 1) ||
            !in_range("rate_hz", 0.05, 8) ||
            !in_range("base_delay_ms", 0.5, 10) ||
            !in_range("depth_ms", 0, 4.5) ||
            !in_range("feedback", 0, 0.9) ||
            !in_range("feedback_polarity", 0, 1) ||
            !in_range("right_channel_phase_degrees", 0, 360) ||
            !in_range("mix", 0, 1) ||
            !in_range("tap_division", -1, 13) ||
            !in_range("tempo_bpm", 20, 300) ||
            !in_range("color", 0, 0.9) ||
            !in_range("global_mix_enabled", 0, 1) ||
            !in_range("global_mix_offset", -0.5, 0.5) ||
            !in_range("auto_depth", 0, 3) ||
            !in_range("lfo_waveform", 0, 5) ||
            !in_range("lfo_quantize_steps", 0, 16) ||
            !in_range("lfo_high_cut_hz", 1, 50))
            return fail(error, "invalid Flanger settings");
        double delay = 0, depth = 0;
        for (const auto& p : stage.parameters) {
            const double value = std::get<double>(p.value);
            if (p.id == "base_delay_ms") delay = value;
            if (p.id == "depth_ms") depth = value;
            if (p.id == "lfo_quantize_steps" && value == 1)
                return fail(error, "Flanger quantization requires zero or at least two steps");
            if ((p.id == "mode" || p.id == "feedback_polarity" || p.id == "tap_division" ||
                 p.id == "global_mix_enabled" || p.id == "auto_depth" ||
                 p.id == "lfo_waveform" || p.id == "lfo_quantize_steps") && std::floor(value) != value)
                return fail(error, "invalid Flanger choice");
        }
        if (depth > delay - 0.25 + 1e-9 || depth + delay > 12 + 1e-9)
            return fail(error, "Flanger depth exceeds delay limits");
        return true;
    }
    if (id == "chorus") {
        if (count != 16U ||
            !in_range("rate_hz", 0.05, 8) ||
            !in_range("minimum_delay_ms", 0.1, 50) ||
            !in_range("delay_range_ms", 1, 40) ||
            !in_range("mix", 0, 1) ||
            !in_range("rate_mode", 0, 2) ||
            !in_range("tempo_bpm", 20, 300) ||
            !in_range("voices", 1, 8) ||
            !in_range("low_cut_hz", 0, 1200) ||
            !in_range("high_cut_hz", 0, 20000) ||
            !in_range("stereo_width", 0, 2) ||
            !in_range("phase_reverse", 0, 3) ||
            !in_range("global_mix_enabled", 0, 1) ||
            !in_range("global_mix_offset", -0.5, 0.5) ||
            !in_range("lfo_phase_degrees", 0, 180) ||
            !in_range("right_delay_width_percent", 0, 100) ||
            !in_range("lfo1_rate_hz", 0.05, 8))
            return fail(error, "invalid Chorus settings");
        for (const auto& p : stage.parameters) {
            if (p.id == "rate_mode" || p.id == "voices" || p.id == "phase_reverse" ||
                p.id == "global_mix_enabled") {
                const double value = std::get<double>(p.value);
                if (std::floor(value) != value) return fail(error, "invalid Chorus choice");
            }
        }
        return true;
    }
    if (id == "vibrato") {
        if (count != 3U || !in_range("rate_hz", 0.1, 10) ||
            !in_range("depth_ms", 0, 1.5) || !in_range("mix", 0, 1))
            return fail(error, "invalid Vibrato settings");
        return true;
    }
    if (id == "mice-distortion") {
        if (count != 5U || !in_range("distortion", 0, 1) || !in_range("filter", 0, 1) ||
            !in_range("volume_db", -24, 12) || !in_range("mix", 0, 1) ||
            !in_range("smoothing_ms", 0, 100))
            return fail(error, "invalid Mice Distortion settings");
        return true;
    }
    if (id == "three-stage-distortion") {
        if (count != 8U ||
            !control("drive", 0, 1, 0.01) ||
            !control("drive_2", 0, 1, 0.01) ||
            !control("bass_db", -12, 12, 0.1) ||
            !control("mid_db", -12, 12, 0.1) ||
            !control("treble_db", -12, 12, 0.1) ||
            !control("bright_1", 0, 1, 1) ||
            !control("bright_2", 0, 1, 1) ||
            !control("level_db", -24, 12, 0.1))
            return fail(error, "invalid Three-Stage Distortion settings");
        return true;
    }
    if (id == "manual-thru-zero-flanger") {
        if (count != 24U ||
            !control("minimum_time_ms", 0.34, 19.99, 0.01) ||
            !control("maximum_time_ms", 0.35, 20.0, 0.01) ||
            !control("manual", 0.0, 10.0, 0.01) ||
            !control("dry_delay_position", 0.0, 1.0, 0.01) ||
            !control("feedback_percent", -100.0, 100.0, 1.0) ||
            !control("phase_reverse", 0.0, 3.0, 1.0) ||
            !control("mix", 0.0, 1.0, 0.01) ||
            !control("smoothing_ms", 0.0, 1000.0, 1.0) ||
            !control("mode", 0.0, 2.0, 1.0) ||
            !control("lfo_rate_hz", 0.05, 8.0, 0.01) ||
            !control("lfo_depth", 0.0, 10.0, 0.1) ||
            !control("lfo_waveform", 0.0, 2.0, 1.0) ||
            !control("lfo_phase_degrees", 0.0, 360.0, 1.0) ||
            !control("vco_response", 0.0, 2.0, 1.0) ||
            !control("vco_exponent", 0.25, 4.0, 0.01) ||
            !control("lfo_high_cut_hz", 1.0, 50.0, 0.1) ||
            !control("lfo_bypass_reset", 0.0, 1.0, 1.0) ||
            !control("auto_depth", 0.0, 3.0, 1.0) ||
            !control("bass_focus_amount", 0.0, 1.0, 0.01) ||
            !control("lfo_quantize_steps", 0.0, 16.0, 1.0) ||
            !control("tempo_sync", 0.0, 1.0, 1.0) ||
            !control("tempo_bpm", 20.0, 300.0, 1.0) ||
            !control("tap_division", 0.0, 13.0, 1.0) ||
            !control("lfo1_sync", 0.0, 1.0, 1.0)) {
            return fail(error, "invalid Through-Zero Flanger controls");
        }
        const auto numeric_value = [&](std::string_view key) {
            for (const auto& parameter : stage.parameters) {
                if (parameter.id == key) return std::get<double>(parameter.value);
            }
            return 0.0;
        };
        if (numeric_value("maximum_time_ms") + 1e-9 <
                numeric_value("minimum_time_ms") + 0.01 ||
            numeric_value("lfo_quantize_steps") == 1.0 ||
            (numeric_value("tempo_sync") == 1.0 &&
             numeric_value("lfo1_sync") == 1.0)) {
            return fail(error, "invalid Through-Zero Flanger delay, quantize, or sync combination");
        }
        return true;
    }
    if (id == "octobot") {
        if (stage.effect_version != 1U || count != 3U ||
            !control("direct", 0.0, 1.0, 0.01) ||
            !control("down", 0.0, 1.0, 0.01) ||
            !control("sizzle", 0.0, 1.0, 0.01)) {
            return fail(error, "invalid Octobot branch levels");
        }
        return true;
    }
    if (id == "treble-booster") {
        if (count != 5U || !in_range("cutoff_hz", 200, 1800) || !in_range("boost_db", 0, 18) ||
            !in_range("level_db", -24, 12) || !in_range("mix", 0, 1) ||
            !in_range("smoothing_ms", 0, 100))
            return fail(error, "invalid Treble Booster settings");
        return true;
    }
    if (id == "am-ring-mod") {
        if (count != 4U || !in_range("rate_hz", 0.1, 2000) || !in_range("depth", 0, 1) ||
            !in_range("mix", 0, 1) || !in_range("level_db", -24, 12))
            return fail(error, "invalid AM Ring Mod settings");
        return true;
    }
    if (id == "tape-echo") {
        if (count != 16U ||
            !control("time_mode", 0, 1, 1) ||
            !control("time_ms", 1, 2000, 1) ||
            !control("tempo_bpm", 20, 300, 1) ||
            !control("tap_division", 0, 13, 1) ||
            !control("feedback", 0, 0.95, 0.01) ||
            !control("mix", 0, 1, 0.01) ||
            !control("record_level", 0, 1, 0.01) ||
            !control("tape_bias", 0, 1, 0.01) ||
            !control("tape_noise", 0, 1, 0.01) ||
            !control("wow_flutter", 0, 1, 0.01) ||
            !control("spillover", 0, 1, 1) ||
            !control("independent_stereo_times", 0, 1, 1) ||
            !control("left_time_ms", 1, 2000, 1) ||
            !control("right_time_ms", 1, 2000, 1) ||
            !control("left_tap_division", 0, 13, 1) ||
            !control("right_tap_division", 0, 13, 1)) {
            return fail(error, "invalid Tape Echo controls");
        }
        return true;
    }
    if (id == "octave-fuzz") {
        if (count != 3U ||
            !control("boost", 0, 1, 0.01) ||
            !control("volume", 0, 2, 0.01) ||
            !control("octave_switch", 0, 1, 1)) {
            return fail(error, "invalid Octave Fuzz controls");
        }
        return true;
    }
    if (id == "three-band-parametric-eq") {
        if (count != 9U) return fail(error, "expected three complete EQ bands");
        for (int band = 1; band <= 3; ++band) {
            const auto prefix = "band_" + std::to_string(band);
            if (!in_range(prefix + "_hz", 20, 20000) ||
                !in_range(prefix + "_db", -18, 18) ||
                !in_range(prefix + "_q", 0.25, 10))
                return fail(error, "invalid EQ band");
        }
        return true;
    }
    if (id == "soft-drive") {
        return (count == 1 && in_range("drive", 1, 20)) || fail(error, "invalid Soft Drive");
    }
    if (!in_range("level_db", -24, 12) || !in_range("mix", 0, 1)) {
        return fail(error, "invalid drive level or mix");
    }
    if (id == "transparent-overdrive" && count == 3 && in_range("drive", 0, 0.5)) return true;
    if (id == "mid-focused-overdrive" && count == 4 && in_range("drive", 0, 0.5) &&
        in_range("mid_boost_db", 0, 12)) return true;
    if (id == "round-fuzz" && count == 3 && in_range("fuzz", 0, 1)) return true;
    if (id == "high-gain-distortion" && count == 6 && in_range("drive", 0, 1) &&
        in_range("pre_low_cut_hz", 20, 1000) && in_range("post_tone_hz", 500, 18000)) {
        for (const auto& parameter : stage.parameters) {
            if (parameter.id == "pre_low_cut_hz" &&
                in_range("pre_high_cut_hz", std::max(1000.0, 1.5 * std::get<double>(parameter.value)),
                         18000)) return true;
        }
    }
    return fail(error, "invalid parameters for " + id);
}

bool validate_pick_burst_stage(const Stage& stage, std::string& error) {
    if (stage.effect_version != 1U) {
        return fail(error, "unsupported Pick Burst stage effect version");
    }
    constexpr std::array<std::string_view, 6U> parameter_ids{
        "threshold_db", "decay_ms", "power", "tone_hz", "mix", "level_db"};
    constexpr std::array<double, 6U> minimums{
        -48.0, 80.0, 0.0, 300.0, 0.0, -24.0};
    constexpr std::array<double, 6U> maximums{
        -6.0, 1200.0, 1.0, 12000.0, 1.0, 12.0};
    if (stage.parameters.size() != parameter_ids.size()) {
        return fail(error, "Pick Burst requires exactly six parameters");
    }
    for (std::size_t index = 0U; index < parameter_ids.size(); ++index) {
        const Parameter* parameter = find_parameter(stage, parameter_ids[index]);
        const auto* value = parameter == nullptr ||
                parameter->type != ParameterType::number
            ? nullptr : std::get_if<double>(&parameter->value);
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimums[index] || *value > maximums[index]) {
            return fail(error, "Pick Burst parameter '" +
                               std::string(parameter_ids[index]) +
                               "' is outside its supported finite range");
        }
    }
    return true;
}

bool validate_multiband_parameters(std::span<const Parameter> parameters,
                                   bool require_complete,
                                   std::string& error) {
    if (require_complete && parameters.size() !=
                                kMultibandCompressorParameters.size()) {
        return fail(error,
                    "Multiband Compressor v2 requires exactly 38 parameters");
    }
    for (const auto& parameter : parameters) {
        if (std::find(kMultibandCompressorParameters.begin(),
                      kMultibandCompressorParameters.end(), parameter.id) ==
            kMultibandCompressorParameters.end()) {
            return fail(error, "unsupported Multiband Compressor parameter '" +
                               parameter.id + "'");
        }
    }
    const auto find = [parameters](std::string_view id) -> const Parameter* {
        const auto found = std::find_if(
            parameters.begin(), parameters.end(), [id](const Parameter& value) {
                return value.id == id;
            });
        return found == parameters.end() ? nullptr : &*found;
    };
    const auto number = [&](std::string_view id, double minimum,
                            double maximum, double* result = nullptr) {
        const Parameter* parameter = find(id);
        if (parameter == nullptr) return !require_complete;
        const auto* value = parameter->type == ParameterType::number
            ? std::get_if<double>(&parameter->value) : nullptr;
        if (value == nullptr || !std::isfinite(*value) ||
            *value < minimum || *value > maximum) {
            return fail(error, "Multiband Compressor parameter '" +
                               std::string(id) + "' must be finite and within its supported range");
        }
        if (result != nullptr) *result = *value;
        return true;
    };
    const auto boolean = [&](std::string_view id) {
        const Parameter* parameter = find(id);
        if (parameter == nullptr) return !require_complete;
        if (parameter->type != ParameterType::boolean ||
            std::get_if<bool>(&parameter->value) == nullptr) {
            return fail(error, "Multiband Compressor parameter '" +
                               std::string(id) + "' must be boolean");
        }
        return true;
    };
    const auto choice = [&](std::string_view id,
                            std::span<const std::string_view> choices) {
        const Parameter* parameter = find(id);
        if (parameter == nullptr) return !require_complete;
        const auto* value = parameter->type == ParameterType::choice
            ? std::get_if<std::string>(&parameter->value) : nullptr;
        if (value == nullptr ||
            std::find(choices.begin(), choices.end(), *value) == choices.end()) {
            return fail(error, "Multiband Compressor parameter '" +
                               std::string(id) + "' has an unsupported choice");
        }
        return true;
    };

    double low_mid = 0.0;
    double mid_high = 0.0;
    if (!number("low_mid_crossover_hz", 50.0, 5000.0, &low_mid) ||
        !number("mid_high_crossover_hz", 100.0, 10000.0, &mid_high) ||
        !choice("crossover_slope", kMultibandSlopeChoices) ||
        !boolean("auto_attack_release")) {
        return false;
    }
    constexpr std::array<std::string_view, 3U> bands{"low", "mid", "high"};
    for (const std::string_view band : bands) {
        const std::string prefix{band};
        if (!number(prefix + "_threshold_db", -60.0, 0.0) ||
            !number(prefix + "_ratio", 1.0, 20.0) ||
            !number(prefix + "_knee_db", 0.0, 18.0) ||
            !number(prefix + "_attack_ms", 0.1, 200.0) ||
            !number(prefix + "_release_ms", 5.0, 2000.0) ||
            !number(prefix + "_level_db", -24.0, 24.0) ||
            !choice(prefix + "_detector", kMultibandDetectorChoices) ||
            !boolean(prefix + "_muted")) {
            return false;
        }
    }
    if (!number("output_level_db", -24.0, 12.0) ||
        !number("balance_percent", -100.0, 100.0) ||
        !choice("bypass_mode", kMultibandBypassChoices) ||
        !number("cross_band_link", 0.0, 1.0) ||
        !boolean("low_band_audio_high_pass") ||
        !boolean("peak_maximize") || !number("mix", 0.0, 1.0) ||
        !choice("low_harmonic_mode", kMultibandHarmonicChoices) ||
        !choice("mid_harmonic_mode", kMultibandHarmonicChoices) ||
        !choice("high_harmonic_mode", kMultibandHarmonicChoices)) {
        return false;
    }
    if (find("low_mid_crossover_hz") != nullptr &&
        find("mid_high_crossover_hz") != nullptr &&
        mid_high < low_mid + 10.0) {
        return fail(error,
                    "Multiband Compressor crossovers must be separated by at least 10 Hz");
    }
    return true;
}

std::vector<Parameter> default_multiband_parameters() {
    const MultibandCompressorParameters defaults;
    std::vector<Parameter> parameters;
    parameters.reserve(kMultibandCompressorParameters.size());
    parameters.push_back(Parameter{"low_mid_crossover_hz", ParameterType::number,
                                   static_cast<double>(defaults.low_mid_crossover_hz)});
    parameters.push_back(Parameter{"mid_high_crossover_hz", ParameterType::number,
                                   static_cast<double>(defaults.mid_high_crossover_hz)});
    parameters.push_back(Parameter{
        "crossover_slope", ParameterType::choice,
        std::string(defaults.crossover_slope ==
                            MultibandCrossoverSlope::TwelveDbPerOctave
                        ? "12db-per-octave" : "24db-per-octave")});
    parameters.push_back(Parameter{"auto_attack_release", ParameterType::boolean,
                                   defaults.auto_attack_release});
    constexpr std::array<std::string_view, 3U> bands{"low", "mid", "high"};
    for (std::size_t index = 0U; index < bands.size(); ++index) {
        const std::string prefix{bands[index]};
        const auto& value = defaults.bands[index];
        parameters.push_back(Parameter{prefix + "_threshold_db", ParameterType::number,
                                       static_cast<double>(value.threshold_db)});
        parameters.push_back(Parameter{prefix + "_ratio", ParameterType::number,
                                       static_cast<double>(value.ratio)});
        parameters.push_back(Parameter{prefix + "_knee_db", ParameterType::number,
                                       static_cast<double>(value.knee_db)});
        parameters.push_back(Parameter{prefix + "_attack_ms", ParameterType::number,
                                       static_cast<double>(value.attack_ms)});
        parameters.push_back(Parameter{prefix + "_release_ms", ParameterType::number,
                                       static_cast<double>(value.release_ms)});
        parameters.push_back(Parameter{prefix + "_level_db", ParameterType::number,
                                       static_cast<double>(value.level_db)});
        parameters.push_back(Parameter{
            prefix + "_detector", ParameterType::choice,
            std::string(value.detector == MultibandDetector::Peak ? "peak" : "rms")});
        parameters.push_back(Parameter{prefix + "_muted", ParameterType::boolean,
                                       value.muted});
    }
    parameters.push_back(Parameter{"output_level_db", ParameterType::number,
                                   static_cast<double>(defaults.output_level_db)});
    parameters.push_back(Parameter{"balance_percent", ParameterType::number,
                                   static_cast<double>(defaults.balance_percent)});
    parameters.push_back(Parameter{
        "bypass_mode", ParameterType::choice,
        std::string(defaults.bypass_mode == MultibandBypassMode::Mute
                        ? "mute" : "thru")});
    parameters.push_back(Parameter{"cross_band_link", ParameterType::number,
                                   static_cast<double>(defaults.cross_band_link)});
    parameters.push_back(Parameter{"low_band_audio_high_pass", ParameterType::boolean,
                                   defaults.low_band_audio_high_pass});
    parameters.push_back(Parameter{"peak_maximize", ParameterType::boolean,
                                   defaults.peak_maximize});
    parameters.push_back(Parameter{"mix", ParameterType::number,
                                   static_cast<double>(defaults.mix)});
    const auto harmonic_mode_name = [](MultibandHarmonicMode mode) {
        switch (mode) {
        case MultibandHarmonicMode::Clean: return "clean";
        case MultibandHarmonicMode::Dist2: return "dist2";
        case MultibandHarmonicMode::Dist3: return "dist3";
        }
        return "clean";
    };
    parameters.push_back(Parameter{"low_harmonic_mode", ParameterType::choice,
                                   std::string(harmonic_mode_name(
                                       defaults.bands[0U].harmonic_mode))});
    parameters.push_back(Parameter{"mid_harmonic_mode", ParameterType::choice,
                                   std::string(harmonic_mode_name(
                                       defaults.bands[1U].harmonic_mode))});
    parameters.push_back(Parameter{"high_harmonic_mode", ParameterType::choice,
                                   std::string(harmonic_mode_name(
                                       defaults.bands[2U].harmonic_mode))});
    return parameters;
}

const Stage* find_stage(const std::unordered_map<std::string, const Stage*>& stages,
                        std::string_view id) {
    const auto iterator = stages.find(std::string(id));
    return iterator == stages.end() ? nullptr : iterator->second;
}

bool valid_parameter(const Parameter& parameter, std::string& error) {
    if (!valid_identifier(parameter.id)) {
        return fail(error, "parameter ID is not a stable identifier");
    }
    if (!parameter_storage_matches(parameter)) {
        return fail(error, "parameter value does not match its declared type or bounds");
    }
    return true;
}

bool validate_parameters(const std::vector<Parameter>& parameters,
                         std::size_t limit, std::size_t& total,
                         std::string& error) {
    if (parameters.size() > limit) {
        return fail(error, "parameter count exceeds its configured limit");
    }
    std::unordered_set<std::string> ids;
    ids.reserve(parameters.size());
    for (const auto& parameter : parameters) {
        if (!valid_parameter(parameter, error)) return false;
        if (!ids.insert(parameter.id).second) {
            return fail(error, "duplicate parameter ID");
        }
        ++total;
        if (total > kMaxTotalParameterValues) {
            return fail(error, "total parameter values exceed the configured limit");
        }
    }
    return true;
}

bool parameter_type_is_numeric(ParameterType type) noexcept {
    return type == ParameterType::number || type == ParameterType::integer;
}

Json parameter_to_json(const Parameter& parameter) {
    Json value;
    switch (parameter.type) {
    case ParameterType::number:
        value = std::get<double>(parameter.value);
        break;
    case ParameterType::integer:
        value = std::get<std::int64_t>(parameter.value);
        break;
    case ParameterType::boolean:
        value = std::get<bool>(parameter.value);
        break;
    case ParameterType::choice:
    case ParameterType::string:
    case ParameterType::asset:
        value = std::get<std::string>(parameter.value);
        break;
    }
    std::string_view type;
    switch (parameter.type) {
    case ParameterType::number: type = "number"; break;
    case ParameterType::integer: type = "integer"; break;
    case ParameterType::boolean: type = "boolean"; break;
    case ParameterType::choice: type = "choice"; break;
    case ParameterType::string: type = "string"; break;
    case ParameterType::asset: type = "asset"; break;
    }
    return Json{{"id", parameter.id}, {"type", type}, {"value", std::move(value)}};
}

Json stage_to_json(const Stage& stage) {
    Json parameters = Json::array();
    for (const auto& parameter : stage.parameters) {
        parameters.push_back(parameter_to_json(parameter));
    }
    Json object{{"id", stage.id},
                {"effect_id", stage.effect_id},
                {"effect_version", stage.effect_version},
                {"enabled", stage.enabled},
                {"parameters", std::move(parameters)}};
    if (stage.effect_id == "three-band-drive" && stage.effect_version == 2U) {
        object["cabinet_fir_coefficients"] = stage.cabinet_fir_coefficients;
        object["cabinet_fir_sample_rate_hz"] =
            stage.cabinet_fir_sample_rate_hz;
    }
    return object;
}

Json asset_to_json(const AssetRef& asset) {
    return Json{{"id", asset.id},
                {"kind", asset_kind_name(asset.kind)},
                {"path", asset.relative_path},
                {"sha256", asset.sha256},
                {"provenance", Json{{"origin", asset.provenance.origin},
                                     {"license", asset.provenance.license},
                                     {"attribution", asset.provenance.attribution}}}};
}

Json controller_to_json(const ControllerAssignment& controller) {
    return Json{{"id", controller.id},
                {"source_id", controller.source_id},
                {"target_stage_id", controller.target_stage_id},
                {"target_parameter_id", controller.target_parameter_id},
                {"minimum", controller.minimum},
                {"maximum", controller.maximum},
                {"curve", "linear"},
                {"inverted", controller.inverted}};
}

Json output_dsp_to_json(const OutputDspSettings& settings) {
    constexpr std::array<std::string_view, 4U> names{
        "chorus", "tremolo", "phaser", "flanger"};
    Json voices = Json::object();
    for (std::size_t index = 0U; index < names.size(); ++index) {
        const auto& voice = settings.modulation.voices[index];
        voices[std::string(names[index])] = Json{
            {"rate_hz", voice.rate_hz},
            {"depth_percent", voice.depth_percent},
            {"level_percent", voice.level_percent}};
    }
    return Json{
        {"modulation", Json{
            {"enabled", settings.modulation.enabled},
            {"type", output_modulation_type_name(settings.modulation.type)},
            {"voices", std::move(voices)}}},
        {"delay", Json{
            {"enabled", settings.delay.enabled},
            {"time_ms", settings.delay.time_ms},
            {"feedback_percent", settings.delay.feedback_percent},
            {"mix_percent", settings.delay.mix_percent}}},
        {"reverb", Json{
            {"enabled", settings.reverb.enabled},
            {"mode", output_reverb_mode_name(settings.reverb.mode)},
            {"time_seconds", settings.reverb.time_seconds},
            {"predelay_ms", settings.reverb.predelay_ms},
            {"color_percent", settings.reverb.color_percent},
            {"mix_percent", settings.reverb.mix_percent}}},
        {"spread", Json{
            {"enabled", settings.spread.enabled},
            {"offset_ms", settings.spread.offset_ms},
            {"wobble_percent", settings.spread.wobble_percent},
            {"crossover_hz", settings.spread.crossover_hz},
            {"mix_percent", settings.spread.mix_percent},
            {"wobble_enabled", settings.spread.wobble_enabled},
            {"crossover_enabled", settings.spread.crossover_enabled},
            {"diffuse_enabled", settings.spread.diffuse_enabled}}}};
}

Json scene_to_json(const Scene& scene) {
    Json overrides = Json::array();
    for (const auto& override_value : scene.overrides) {
        Json parameters = Json::array();
        for (const auto& parameter : override_value.parameters) {
            parameters.push_back(parameter_to_json(parameter));
        }
        Json object{{"stage_id", override_value.stage_id}};
        if (override_value.enabled.has_value()) {
            object["enabled"] = *override_value.enabled;
        }
        object["parameters"] = std::move(parameters);
        overrides.push_back(std::move(object));
    }
    Json object{{"id", scene.id}, {"name", scene.name},
                {"overrides", std::move(overrides)}};
    if (scene.output_dsp.has_value()) {
        object["output_dsp"] = output_dsp_to_json(*scene.output_dsp);
    }
    return object;
}

Json document_to_json(const PresetDocument& document) {
    Json stages = Json::array();
    for (const auto& stage : document.stages) stages.push_back(stage_to_json(stage));
    Json assets = Json::array();
    for (const auto& asset : document.assets) assets.push_back(asset_to_json(asset));
    Json controllers = Json::array();
    for (const auto& controller : document.controllers) {
        controllers.push_back(controller_to_json(controller));
    }
    Json scenes = Json::array();
    for (const auto& scene : document.scenes) scenes.push_back(scene_to_json(scene));

    return Json{{"format", kFormatId},
                {"schema_version", kCurrentSchemaVersion},
                {"id", document.id},
                {"name", document.name},
                {"revision", document.revision},
                {"routing", Json{{"mode", "serial"},
                                  {"input_layout", layout_name(document.routing.input_layout)},
                                  {"output_layout", layout_name(document.routing.output_layout)}}},
                {"tempo", Json{{"bpm", document.tempo.bpm}, {"sync", document.tempo.sync}}},
                {"quality", Json{{"profile", profile_name(document.quality.profile)},
                                 {"oversampling", document.quality.oversampling}}},
                {"output_dsp", output_dsp_to_json(document.output_dsp)},
                {"stages", std::move(stages)},
                {"assets", std::move(assets)},
                {"controllers", std::move(controllers)},
                {"scenes", std::move(scenes)}};
}

std::uint64_t current_process_id() noexcept {
#if defined(_WIN32)
    return static_cast<std::uint64_t>(GetCurrentProcessId());
#else
    return static_cast<std::uint64_t>(::getpid());
#endif
}

bool unique_sibling_path(const std::filesystem::path& destination,
                         std::string_view suffix,
                         std::filesystem::path& output,
                         std::string& error) {
    for (std::size_t attempt = 0U; attempt < 1024U; ++attempt) {
        const auto sequence = g_temporary_file_sequence.fetch_add(
            1U, std::memory_order_relaxed);
        auto candidate = destination;
        candidate += ".";
        candidate += suffix;
        candidate += "." + std::to_string(current_process_id()) + "." +
                     std::to_string(sequence);
        std::error_code filesystem_error;
        const bool exists = std::filesystem::exists(candidate, filesystem_error);
        if (filesystem_error) {
            return fail(error, "could not inspect a sibling save path: " +
                               filesystem_error.message());
        }
        if (!exists) {
            output = std::move(candidate);
            return true;
        }
    }
    return fail(error, "could not reserve a unique sibling save path");
}

bool replace_file(const std::filesystem::path& temporary,
                  const std::filesystem::path& destination,
                  std::string& error) {
#if defined(_WIN32)
    if (MoveFileExW(temporary.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
        const auto code = static_cast<int>(GetLastError());
        return fail(error, "atomic preset replacement failed: " +
                           std::error_code(code, std::system_category()).message());
    }
#else
    if (std::rename(temporary.c_str(), destination.c_str()) != 0) {
        return fail(error, "atomic preset replacement failed: " +
                           std::error_code(errno, std::generic_category()).message());
    }
#endif
    return true;
}

} // namespace

bool validate(const PresetDocument& document, std::string& error) {
    error.clear();
    if (document.schema_version != kCurrentSchemaVersion) {
        return fail(error, "in-memory preset must use the current schema version");
    }
    std::string output_dsp_error;
    if (!validate_output_dsp_settings(document.output_dsp, output_dsp_error)) {
        return fail(error, std::move(output_dsp_error));
    }
    if (!valid_identifier(document.id) ||
        !valid_utf8_text(document.name, kMaxNameBytes, false) ||
        document.revision == 0U) {
        return fail(error, "preset ID, name, or revision is invalid");
    }
    if (document.stages.size() > kMaxStages) {
        return fail(error, "preset contains more than " + std::to_string(kMaxStages) + " stages");
    }
    if (document.assets.size() > kMaxAssets ||
        document.controllers.size() > kMaxControllers ||
        document.scenes.size() > kMaxScenes) {
        return fail(error, "asset, controller, or scene count exceeds its limit");
    }
    if (document.routing.input_layout != ChannelLayout::mono &&
        document.routing.input_layout != ChannelLayout::stereo) {
        return fail(error, "unsupported input channel layout");
    }
    if (document.routing.output_layout != ChannelLayout::mono &&
        document.routing.output_layout != ChannelLayout::stereo) {
        return fail(error, "unsupported output channel layout");
    }
    if (!std::isfinite(document.tempo.bpm) || document.tempo.bpm < 20.0 ||
        document.tempo.bpm > 300.0) {
        return fail(error, "tempo must be finite and within 20 through 300 BPM");
    }
    if (document.quality.profile != QualityProfile::low_latency &&
        document.quality.profile != QualityProfile::balanced &&
        document.quality.profile != QualityProfile::high_quality) {
        return fail(error, "unsupported quality profile");
    }
    if (document.quality.oversampling != 1U && document.quality.oversampling != 2U &&
        document.quality.oversampling != 4U && document.quality.oversampling != 8U) {
        return fail(error, "oversampling must be one of 1, 2, 4, or 8");
    }

    std::unordered_map<std::string, const Stage*> stage_by_id;
    stage_by_id.reserve(document.stages.size());
    std::size_t total_parameters = 0U;
    bool has_shuffling_looper = false;
    bool has_phrase_looper = false;
    for (const auto& stage : document.stages) {
        if (stage.effect_id == "shuffling-looper") {
            if (has_shuffling_looper) return fail(error, "only one shuffling looper per preset");
            has_shuffling_looper = true;
        }
        if (stage.effect_id == "phrase-looper") {
            if (has_phrase_looper) return fail(error, "only one phrase looper per preset");
            has_phrase_looper = true;
        }
        if (!valid_identifier(stage.id) || !valid_identifier(stage.effect_id) ||
            stage.effect_version == 0U) {
            return fail(error, "stage ID, effect ID, or effect version is invalid");
        }
        if (!stage_by_id.emplace(stage.id, &stage).second) {
            return fail(error, "duplicate stage ID");
        }
        if (!validate_parameters(stage.parameters, parameter_limit(stage.effect_id),
                                 total_parameters, error)) {
            return false;
        }
        if (stage.effect_id == "multiband-compressor") {
            if (stage.effect_version != 2U) {
                return fail(error,
                            "Multiband Compressor stage effect version 2 is required");
            }
            if (!validate_multiband_parameters(stage.parameters, true, error)) {
                return false;
            }
        } else if (stage.effect_id == "delay") {
            if (!validate_delay_stage(stage, error)) return false;
        } else if (stage.effect_id == "three-band-drive") {
            if (!validate_three_band_drive_stage(stage, error)) return false;
        } else if (stage.effect_id == "mono-guitar-synth") {
            if (!validate_mono_guitar_synth_stage(stage, error)) return false;
        } else if (stage.effect_id == "bass-attack-softener") {
            if (!validate_bass_attack_softener_stage(stage, error)) return false;
        } else if (is_numeric_stage(stage.effect_id)) {
            if (!validate_numeric_stage(stage, error)) return false;
        } else if (stage.effect_id == "pick-burst") {
            if (!validate_pick_burst_stage(stage, error)) return false;
        } else if (find_parameter(stage, "peak_maximize") != nullptr) {
            return fail(error,
                        "peak_maximize is supported only on Multiband Compressor stages");
        }
        if (stage.effect_id == "nam-amp") {
            if (stage.effect_version != 1U && stage.effect_version != 2U) {
                return fail(error, "unsupported NAM stage effect version");
            }
            const Parameter* tone_tilt =
                find_parameter(stage, "tone_tilt_gain_db");
            const auto* gain = tone_tilt == nullptr ||
                    tone_tilt->type != ParameterType::number
                ? nullptr : std::get_if<double>(&tone_tilt->value);
            if (gain == nullptr || !std::isfinite(*gain) || *gain < -6.0 ||
                *gain > 6.0) {
                return fail(error,
                            "NAM stage requires tone_tilt_gain_db within -6 through +6 dB");
            }
            const Parameter* model_quality =
                find_parameter(stage, "model_quality");
            const Parameter* quality_identity =
                find_parameter(stage, "model_quality_sha256");
            if (stage.effect_version == 1U) {
                if (model_quality != nullptr || quality_identity != nullptr) {
                    return fail(error,
                                "NAM quality preferences require stage effect version 2");
                }
            } else {
                const auto* quality = model_quality == nullptr ||
                        model_quality->type != ParameterType::choice
                    ? nullptr : std::get_if<std::string>(&model_quality->value);
                const auto* identity = quality_identity == nullptr ||
                        quality_identity->type != ParameterType::string
                    ? nullptr : std::get_if<std::string>(&quality_identity->value);
                if (quality == nullptr ||
                    (*quality != "full" && *quality != "lite") ||
                    identity == nullptr || !valid_sha256(*identity)) {
                    return fail(error,
                                "NAM v2 requires Full/Lite quality and an exact model SHA-256 identity");
                }
            }
        }
    }

    std::unordered_set<std::string> asset_ids;
    std::unordered_set<std::string> asset_paths;
    asset_ids.reserve(document.assets.size());
    asset_paths.reserve(document.assets.size());
    for (const auto& asset : document.assets) {
        if (!valid_identifier(asset.id) || !asset_ids.insert(asset.id).second) {
            return fail(error, "asset ID is invalid or duplicated");
        }
        if (asset.kind != AssetKind::nam_model &&
            asset.kind != AssetKind::impulse_response &&
            asset.kind != AssetKind::loop_audio && asset.kind != AssetKind::other) {
            return fail(error, "asset kind is unsupported");
        }
        if (!valid_asset_path(asset.relative_path)) {
            return fail(error, "asset path must be a safe portable relative path");
        }
        if (!asset_paths.insert(canonical_asset_path(asset.relative_path)).second) {
            return fail(error, "asset paths collide on case-insensitive filesystems");
        }
        if (!valid_sha256(asset.sha256)) {
            return fail(error, "asset SHA-256 must be 64 lowercase hexadecimal characters");
        }
        if (!valid_utf8_text(asset.provenance.origin, kMaxProvenanceFieldBytes, false) ||
            !valid_utf8_text(asset.provenance.license, kMaxProvenanceFieldBytes, false) ||
            !valid_utf8_text(asset.provenance.attribution, kMaxProvenanceFieldBytes, false)) {
            return fail(error, "asset provenance fields must be present bounded text");
        }
    }

    for (const auto& stage : document.stages) {
        for (const auto& parameter : stage.parameters) {
            if (!asset_id_exists(asset_ids, parameter)) {
                return fail(error, "stage parameter references an unknown asset ID");
            }
        }
        if (stage.effect_id == "nam-amp" && stage.effect_version == 2U) {
            const Parameter* model = find_parameter(stage, "model");
            const Parameter* quality_identity_parameter =
                find_parameter(stage, "model_quality_sha256");
            const auto* model_id = model == nullptr ||
                    model->type != ParameterType::asset
                ? nullptr : std::get_if<std::string>(&model->value);
            const auto* quality_identity =
                quality_identity_parameter == nullptr ||
                        quality_identity_parameter->type != ParameterType::string
                    ? nullptr
                    : std::get_if<std::string>(&quality_identity_parameter->value);
            const auto asset = model_id == nullptr
                ? document.assets.end()
                : std::find_if(document.assets.begin(), document.assets.end(),
                    [model_id](const AssetRef& item) {
                        return item.id == *model_id &&
                               item.kind == AssetKind::nam_model;
                    });
            if (asset == document.assets.end() || quality_identity == nullptr ||
                asset->sha256 != *quality_identity) {
                return fail(error,
                            "NAM quality preference SHA-256 must match its exact NAM AssetRef");
            }
        }
    }

    std::unordered_set<std::string> controller_ids;
    std::unordered_set<std::string> controller_targets;
    controller_ids.reserve(document.controllers.size());
    controller_targets.reserve(document.controllers.size());
    for (const auto& controller : document.controllers) {
        if (!valid_identifier(controller.id) || !controller_ids.insert(controller.id).second ||
            !valid_identifier(controller.source_id) ||
            !valid_identifier(controller.target_stage_id) ||
            !valid_identifier(controller.target_parameter_id)) {
            return fail(error, "controller IDs, source, or target are invalid");
        }
        if (!std::isfinite(controller.minimum) || !std::isfinite(controller.maximum) ||
            std::abs(controller.minimum) > kMaximumAbsoluteParameter ||
            std::abs(controller.maximum) > kMaximumAbsoluteParameter ||
            controller.minimum > controller.maximum) {
            return fail(error, "controller range must be finite and ordered");
        }
        if (controller.curve != ControllerCurve::linear) {
            return fail(error, "unsupported controller curve");
        }
        const auto* stage = find_stage(stage_by_id, controller.target_stage_id);
        const auto* parameter = stage == nullptr
            ? nullptr : find_parameter(*stage, controller.target_parameter_id);
        if (parameter == nullptr || !parameter_type_is_numeric(parameter->type)) {
            return fail(error, "controller must target an existing numeric parameter");
        }
        const std::string target_key = controller.target_stage_id + ":" +
                                       controller.target_parameter_id;
        if (!controller_targets.insert(target_key).second) {
            return fail(error, "a parameter may have only one controller assignment");
        }
    }

    std::unordered_set<std::string> scene_ids;
    std::unordered_set<std::string> scene_names;
    scene_ids.reserve(document.scenes.size());
    scene_names.reserve(document.scenes.size());
    for (const auto& scene : document.scenes) {
        if (!valid_identifier(scene.id) || !scene_ids.insert(scene.id).second ||
            !valid_utf8_text(scene.name, kMaxNameBytes, false) ||
            !scene_names.insert(scene.name).second) {
            return fail(error, "scene ID or name is invalid or duplicated");
        }
        if (scene.output_dsp.has_value() &&
            !validate_output_dsp_settings(*scene.output_dsp, output_dsp_error)) {
            return fail(error, "scene output DSP is invalid: " + output_dsp_error);
        }
        if (scene.overrides.size() > kMaxOverridesPerScene) {
            return fail(error, "scene contains too many stage overrides");
        }
        std::unordered_set<std::string> override_stage_ids;
        override_stage_ids.reserve(scene.overrides.size());
        for (const auto& override_value : scene.overrides) {
            if (!valid_identifier(override_value.stage_id) ||
                !override_stage_ids.insert(override_value.stage_id).second) {
                return fail(error, "scene stage override is invalid or duplicated");
            }
            const auto* stage = find_stage(stage_by_id, override_value.stage_id);
            if (stage == nullptr) {
                return fail(error, "scene override references an unknown stage");
            }
            if (!override_value.enabled.has_value() &&
                override_value.parameters.empty()) {
                return fail(error, "empty scene stage overrides are not allowed");
            }
            if (!validate_parameters(override_value.parameters,
                                     parameter_limit(stage->effect_id, kMaxParametersPerOverride),
                                     total_parameters, error)) {
                return false;
            }
            if (stage->effect_id == "multiband-compressor") {
                if (!validate_multiband_parameters(
                        override_value.parameters, false, error)) {
                    return false;
                }
                const auto merged_crossover = [&](std::string_view id) {
                    const auto scene_value = std::find_if(
                        override_value.parameters.begin(),
                        override_value.parameters.end(),
                        [id](const Parameter& parameter) {
                            return parameter.id == id;
                        });
                    const Parameter* parameter =
                        scene_value == override_value.parameters.end()
                            ? find_parameter(*stage, id) : &*scene_value;
                    const auto* number = parameter == nullptr
                        ? nullptr : std::get_if<double>(&parameter->value);
                    return number == nullptr ? 0.0 : *number;
                };
                if (merged_crossover("mid_high_crossover_hz") <
                    merged_crossover("low_mid_crossover_hz") + 10.0) {
                    return fail(error,
                                "Multiband Compressor scene crossovers must be separated by at least 10 Hz");
                }
            }
            for (const auto& parameter : override_value.parameters) {
                if (stage->effect_id == "nam-amp" &&
                    parameter.id == "model_quality_sha256") {
                    return fail(error,
                                "scene overrides cannot change a NAM quality identity");
                }
                if (stage->effect_id == "nam-amp" &&
                    parameter.id == "model_quality") {
                    const auto* quality = parameter.type == ParameterType::choice
                        ? std::get_if<std::string>(&parameter.value) : nullptr;
                    if (stage->effect_version != 2U || quality == nullptr ||
                        (*quality != "full" && *quality != "lite")) {
                        return fail(error,
                                    "NAM scene quality must be Full or Lite on a v2 stage");
                    }
                }
                const auto* base_parameter = find_parameter(*stage, parameter.id);
                if (base_parameter == nullptr || base_parameter->type != parameter.type) {
                    return fail(error, "scene parameter must match an existing stage parameter type");
                }
                if (!asset_id_exists(asset_ids, parameter)) {
                    return fail(error, "scene parameter references an unknown asset ID");
                }
            }
            if (stage->effect_id == "delay") {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    // The scene checks above already matched each key and type.
                    for (auto& base : merged.parameters)
                        if (base.id == parameter.id) base = parameter;
                }
                if (!validate_delay_stage(merged, error)) return false;
            } else if (stage->effect_id == "three-band-drive") {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    const auto base_parameter = std::find_if(
                        merged.parameters.begin(), merged.parameters.end(),
                        [&parameter](const Parameter& item) {
                            return item.id == parameter.id;
                        });
                    if (base_parameter == merged.parameters.end()) {
                        return fail(error,
                                    "ThreeBandDrive scene parameter has no base value");
                    }
                    *base_parameter = parameter;
                }
                if (!validate_three_band_drive_stage(merged, error)) return false;
            } else if (stage->effect_id == "mono-guitar-synth") {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    const auto base_parameter = std::find_if(
                        merged.parameters.begin(), merged.parameters.end(),
                        [&parameter](const Parameter& item) {
                            return item.id == parameter.id;
                        });
                    if (base_parameter == merged.parameters.end()) {
                        return fail(error,
                                    "Mono Guitar Synth scene parameter has no base value");
                    }
                    *base_parameter = parameter;
                }
                if (!validate_mono_guitar_synth_stage(merged, error)) {
                    return false;
                }
            } else if (stage->effect_id == "bass-attack-softener") {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    const auto base_parameter = std::find_if(
                        merged.parameters.begin(), merged.parameters.end(),
                        [&parameter](const Parameter& item) {
                            return item.id == parameter.id;
                        });
                    if (base_parameter == merged.parameters.end()) {
                        return fail(error,
                                    "Bass Attack Softener scene parameter has no base value");
                    }
                    *base_parameter = parameter;
                }
                if (!validate_bass_attack_softener_stage(merged, error)) {
                    return false;
                }
            } else if (is_numeric_stage(stage->effect_id)) {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    const auto base = std::find_if(merged.parameters.begin(), merged.parameters.end(),
                        [&](const Parameter& item) { return item.id == parameter.id; });
                    if (base == merged.parameters.end()) return fail(error, "unknown numeric parameter");
                    *base = parameter;
                }
                if (!validate_numeric_stage(merged, error)) return false;
            } else if (stage->effect_id == "pick-burst") {
                Stage merged = *stage;
                for (const auto& parameter : override_value.parameters) {
                    const auto base_parameter = std::find_if(
                        merged.parameters.begin(), merged.parameters.end(),
                        [&parameter](const Parameter& item) {
                            return item.id == parameter.id;
                        });
                    if (base_parameter == merged.parameters.end()) {
                        return fail(error,
                                    "Pick Burst scene parameter has no base value");
                    }
                    *base_parameter = parameter;
                }
                if (!validate_pick_burst_stage(merged, error)) return false;
            }
        }
    }

    return true;
}

bool set_stage_enabled(PresetDocument& document, const std::string_view scene_id,
                       const std::string_view stage_id, const bool enabled,
                       std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    const auto stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const Stage& item) { return item.id == stage_id; });
    if (stage == candidate.stages.end()) {
        return fail(error, "stage enabled edit refers to an unknown stage");
    }

    if (scene_id.empty()) {
        stage->enabled = enabled;
    } else {
        const auto scene = std::find_if(
            candidate.scenes.begin(), candidate.scenes.end(),
            [scene_id](const Scene& item) { return item.id == scene_id; });
        if (scene == candidate.scenes.end()) {
            return fail(error, "stage enabled edit refers to an unknown scene");
        }

        auto override_value = std::find_if(
            scene->overrides.begin(), scene->overrides.end(),
            [stage_id](const SceneOverride& item) {
                return item.stage_id == stage_id;
            });
        if (enabled == stage->enabled) {
            if (override_value != scene->overrides.end()) {
                override_value->enabled.reset();
                if (override_value->parameters.empty()) {
                    scene->overrides.erase(override_value);
                }
            }
        } else if (override_value == scene->overrides.end()) {
            scene->overrides.push_back(
                SceneOverride{std::string(stage_id), enabled, {}});
        } else {
            override_value->enabled = enabled;
        }
    }

    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool set_stage_parameter(PresetDocument& document,
                         const std::string_view scene_id,
                         const std::string_view stage_id,
                         const Parameter& parameter, std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    const auto stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const Stage& item) { return item.id == stage_id; });
    if (stage == candidate.stages.end()) {
        return fail(error, "stage parameter edit refers to an unknown stage");
    }
    const auto base_parameter = std::find_if(
        stage->parameters.begin(), stage->parameters.end(),
        [&parameter](const Parameter& item) { return item.id == parameter.id; });
    if (base_parameter == stage->parameters.end()) {
        return fail(error, "stage parameter edit refers to an unknown parameter");
    }
    if (base_parameter->type != parameter.type) {
        return fail(error, "stage parameter edit has a mismatched parameter type");
    }

    if (scene_id.empty()) {
        *base_parameter = parameter;
    } else {
        const auto scene = std::find_if(
            candidate.scenes.begin(), candidate.scenes.end(),
            [scene_id](const Scene& item) { return item.id == scene_id; });
        if (scene == candidate.scenes.end()) {
            return fail(error, "stage parameter edit refers to an unknown scene");
        }
        auto override_value = std::find_if(
            scene->overrides.begin(), scene->overrides.end(),
            [stage_id](const SceneOverride& item) {
                return item.stage_id == stage_id;
            });
        if (override_value == scene->overrides.end()) {
            scene->overrides.push_back(SceneOverride{
                std::string(stage_id), std::nullopt, {parameter}});
        } else {
            auto parameter_override = std::find_if(
                override_value->parameters.begin(),
                override_value->parameters.end(),
                [&parameter](const Parameter& item) {
                    return item.id == parameter.id;
                });
            if (parameter_override == override_value->parameters.end()) {
                override_value->parameters.push_back(parameter);
            } else {
                *parameter_override = parameter;
            }
        }
    }

    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool set_output_dsp(PresetDocument& document, const std::string_view scene_id,
                    const OutputDspSettings& settings, std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    if (scene_id.empty()) {
        candidate.output_dsp = settings;
    } else {
        auto scene = std::find_if(
            candidate.scenes.begin(), candidate.scenes.end(),
            [scene_id](const Scene& item) { return item.id == scene_id; });
        if (scene == candidate.scenes.end()) {
            return fail(error, "output DSP target scene does not exist");
        }
        scene->output_dsp = settings;
    }
    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool create_scene(PresetDocument& document, const std::string_view scene_id,
                  const std::string_view name, std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    candidate.scenes.push_back(Scene{
        std::string(scene_id), std::string(name), {}, std::nullopt});
    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool move_stage(PresetDocument& document, const std::string_view stage_id,
                const std::size_t target_index, std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    if (target_index >= candidate.stages.size()) {
        return fail(error, "stage move target is outside the preset order");
    }
    const auto source = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const Stage& item) { return item.id == stage_id; });
    if (source == candidate.stages.end()) {
        return fail(error, "stage move refers to an unknown stage");
    }
    const auto source_index = static_cast<std::size_t>(
        source - candidate.stages.begin());
    if (source_index != target_index) {
        Stage moved = std::move(*source);
        candidate.stages.erase(source);
        candidate.stages.insert(
            candidate.stages.begin() +
                static_cast<std::vector<Stage>::difference_type>(target_index),
            std::move(moved));
    }

    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool insert_stage(PresetDocument& document, Stage stage,
                  const std::size_t target_index, std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    if (target_index > candidate.stages.size()) {
        return fail(error, "stage insertion target is outside the preset order");
    }
    if (candidate.stages.size() >= kMaxStages) {
        return fail(error, "preset already contains the maximum stage count");
    }
    candidate.stages.insert(
        candidate.stages.begin() +
            static_cast<std::vector<Stage>::difference_type>(target_index),
        std::move(stage));
    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool remove_stage(PresetDocument& document, const std::string_view stage_id,
                  std::string& error) {
    error.clear();
    PresetDocument candidate = document;
    const auto stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [stage_id](const Stage& item) { return item.id == stage_id; });
    if (stage == candidate.stages.end()) {
        return fail(error, "stage removal refers to an unknown stage");
    }

    candidate.stages.erase(stage);
    for (auto& scene : candidate.scenes) {
        std::erase_if(scene.overrides, [stage_id](const SceneOverride& item) {
            return item.stage_id == stage_id;
        });
    }
    std::erase_if(candidate.controllers,
                  [stage_id](const ControllerAssignment& item) {
                      return item.target_stage_id == stage_id;
                  });

    if (!validate(candidate, error)) return false;
    document = std::move(candidate);
    return true;
}

bool parse(std::string_view json_text, PresetDocument& document,
           std::string& error) {
    error.clear();
    Json root;
    if (!unique_json_object_keys(json_text, root, error)) return false;
    if (!root.is_object() || !root.contains("format") || !root.at("format").is_string() ||
        root.at("format").get<std::string>() != kFormatId) {
        return fail(error, "preset format identifier is missing or unsupported");
    }

    std::uint64_t version = 0U;
    if (!read_unsigned(root, "schema_version", version)) {
        return fail(error, "preset schema_version must be an unsigned integer");
    }
    const bool is_v1 = version == 1U;
    const bool is_v2 = version == 2U;
    const bool is_v3 = version == 3U;
    const bool is_v4 = version == 4U;
    const bool is_v5 = version == 5U;
    const bool is_v6 = version == 6U;
    const bool is_v7 = version == 7U;
    const bool is_v8 = version == 8U;
    const bool is_v9 = version == 9U;
    const bool is_v10 = version == 10U;
    const bool is_v11 = version == 11U;
    const bool is_v12 = version == 12U;
    const bool is_v13 = version == 13U;
    const bool is_v11_or_later = is_v11 || is_v12 || is_v13;
    const bool has_output_reverb =
        is_v4 || is_v5 || is_v6 || is_v7 || is_v8 || is_v9 || is_v10 ||
        is_v11_or_later;
    const bool has_spread =
        is_v6 || is_v7 || is_v8 || is_v9 || is_v10 || is_v11_or_later;
    if (!is_v1 && !is_v2 && !is_v3 && !is_v4 && !is_v5 && !is_v6 &&
        !is_v7 && !is_v8 && !is_v9 && !is_v10 && !is_v11 && !is_v12 &&
        !is_v13) {
        return fail(error, "preset schema version is unsupported");
    }
    const bool known_root_keys = is_v1
        ? only_keys(root, {"format", "schema_version", "id", "name", "revision",
                           "routing", "tempo", "quality", "stages"})
        : is_v2
            ? only_keys(root, {"format", "schema_version", "id", "name", "revision",
                               "routing", "tempo", "quality", "stages", "assets",
                               "controllers", "scenes"})
            : only_keys(root, {"format", "schema_version", "id", "name", "revision",
                               "routing", "tempo", "quality", "output_dsp", "stages",
                               "assets", "controllers", "scenes"});
    if (!known_root_keys) {
        return fail(error, "preset has missing or unsupported top-level fields");
    }

    PresetDocument parsed;
    parsed.schema_version = kCurrentSchemaVersion;
    std::uint64_t revision = 0U;
    if (!read_string(root, "id", parsed.id) || !read_string(root, "name", parsed.name) ||
        !read_unsigned(root, "revision", revision) ||
        !parse_routing(root.at("routing"), parsed.routing) ||
        !parse_tempo(root.at("tempo"), parsed.tempo) ||
        !parse_quality(root.at("quality"), parsed.quality) ||
        !parse_array(root, "stages", kMaxStages, parsed.stages)) {
        return fail(error, "preset contains an invalid routing, tempo, quality, or stage field");
    }
    parsed.revision = revision;

    for (auto& stage : parsed.stages) {
        if (stage.effect_id == "nam-amp") {
            const Parameter* tone_tilt =
                find_parameter(stage, "tone_tilt_gain_db");
            if (is_v7 || is_v8 || is_v9 || is_v10 || is_v11_or_later) {
                if (tone_tilt == nullptr) {
                    return fail(error,
                                "native v7+ NAM stage requires tone_tilt_gain_db");
                }
            } else {
                if (tone_tilt != nullptr) {
                    return fail(error,
                                "per-NAM Tone Tilt requires preset schema v7");
                }
                stage.parameters.push_back(
                    Parameter{"tone_tilt_gain_db", ParameterType::number, 0.0});
            }
        }
        if (stage.effect_id == "pick-burst" && !is_v12 && !is_v13) {
            return fail(error, "Pick Burst requires preset schema v12");
        }
        if (stage.effect_id == "poly-pitch" && !is_v13) {
            return fail(error, "Poly Pitch requires preset schema v13");
        }
        if (stage.effect_id == "mono-guitar-synth" &&
            stage.effect_version == 3U && !is_v13) {
            return fail(error,
                        "Mono Guitar Synth v3 requires preset schema v13");
        }
        if (stage.effect_id == "multiband-compressor") {
            if (is_v11_or_later) {
                if (stage.effect_version != 2U) {
                    return fail(error,
                                "native v11+ Multiband Compressor requires stage effect version 2");
                }
                continue;
            }
            if (stage.effect_version != 1U) {
                return fail(error,
                            "native v1-v10 Multiband Compressor requires stage effect version 1");
            }
            if (std::any_of(stage.parameters.begin(), stage.parameters.end(),
                            [](const Parameter& parameter) {
                                return std::find(
                                    kMultibandV11OnlyParameters.begin(),
                                    kMultibandV11OnlyParameters.end(),
                                    parameter.id) !=
                                    kMultibandV11OnlyParameters.end();
                            })) {
                return fail(error,
                            "Multiband Compressor v2 parameters require preset schema v11");
            }
            const Parameter* peak_maximize =
                find_parameter(stage, "peak_maximize");
            if (is_v8 || is_v9 || is_v10) {
                if (peak_maximize == nullptr) {
                    return fail(error,
                                "native v8+ Multiband Compressor requires peak_maximize");
                }
            } else {
                if (peak_maximize != nullptr) {
                    return fail(error,
                                "MBC Peak Maximize requires preset schema v8");
                }
                stage.parameters.push_back(
                    Parameter{"peak_maximize", ParameterType::boolean, false});
            }

            const Parameter* mix = find_parameter(stage, "mix");
            if (is_v9 || is_v10) {
                if (mix == nullptr) {
                    return fail(error,
                                "native v9 Multiband Compressor requires mix");
                }
            } else {
                if (mix != nullptr) {
                    return fail(error,
                                "MBC Mix requires preset schema v9");
                }
                stage.parameters.push_back(
                    Parameter{"mix", ParameterType::number, 1.0});
            }

            constexpr std::array<std::string_view, 3U> harmonic_parameter_ids{
                "low_harmonic_mode", "mid_harmonic_mode",
                "high_harmonic_mode"};
            for (const std::string_view parameter_id : harmonic_parameter_ids) {
                const Parameter* harmonic_mode =
                    find_parameter(stage, parameter_id);
                if (is_v10) {
                    if (harmonic_mode == nullptr) {
                        return fail(error,
                                    "native v10 Multiband Compressor requires a harmonic mode for every band");
                    }
                } else {
                    if (harmonic_mode != nullptr) {
                        return fail(error,
                                    "MBC per-band harmonic modes require preset schema v10");
                    }
                    stage.parameters.push_back(Parameter{
                        std::string(parameter_id), ParameterType::choice,
                        std::string("clean")});
                }
            }
            for (const Parameter& default_parameter :
                 default_multiband_parameters()) {
                if (find_parameter(stage, default_parameter.id) == nullptr) {
                    stage.parameters.push_back(default_parameter);
                }
            }
            stage.effect_version = 2U;
        }
    }

    const bool has_v3_collections =
        is_v2 || is_v3 || is_v4 || is_v5 || is_v6 || is_v7 || is_v8 ||
        is_v9 || is_v10 || is_v11_or_later;
    if (has_v3_collections &&
        (!parse_collection(root, "assets", kMaxAssets, parsed.assets, parse_asset) ||
         !parse_collection(root, "controllers", kMaxControllers,
                           parsed.controllers, parse_controller) ||
         !parse_collection(root, "scenes", kMaxScenes, parsed.scenes,
                           [has_output_reverb, is_v5, is_v6, is_v7, is_v8,
                           is_v9, is_v10, is_v11_or_later](
                               const Json& value, Scene& scene) {
                               return parse_scene(value, scene, has_output_reverb,
                                                  is_v5 || is_v6 || is_v7 ||
                                                      is_v8 || is_v9 || is_v10 ||
                                                      is_v11_or_later,
                                                  is_v6 || is_v7 || is_v8 ||
                                                      is_v9 || is_v10 ||
                                                      is_v11_or_later);
                           }))) {
        return fail(error, "preset contains an invalid asset, controller, or scene field");
    }
    for (const auto& scene : parsed.scenes) {
        for (const auto& override_value : scene.overrides) {
            const auto stage = std::find_if(
                parsed.stages.begin(), parsed.stages.end(),
                [&](const Stage& candidate) {
                    return candidate.id == override_value.stage_id;
                });
            if (stage == parsed.stages.end() ||
                stage->effect_id != "multiband-compressor") {
                continue;
            }
            for (const auto& parameter : override_value.parameters) {
                if (stage->effect_id == "multiband-compressor" &&
                    !is_v11_or_later &&
                    std::find(kMultibandV11OnlyParameters.begin(),
                              kMultibandV11OnlyParameters.end(), parameter.id) !=
                        kMultibandV11OnlyParameters.end()) {
                    return fail(error,
                                "Multiband Compressor v2 scene overrides require preset schema v11");
                }
                if (!is_v8 && !is_v9 && !is_v10 && !is_v11_or_later &&
                    parameter.id == "peak_maximize") {
                    return fail(error,
                                "MBC Peak Maximize scene overrides require preset schema v8");
                }
                if (!is_v9 && !is_v10 && !is_v11_or_later &&
                    parameter.id == "mix") {
                    return fail(error,
                                "MBC Mix scene overrides require preset schema v9");
                }
                constexpr std::array<std::string_view, 3U> harmonic_parameter_ids{
                    "low_harmonic_mode", "mid_harmonic_mode",
                    "high_harmonic_mode"};
                if (!is_v10 && !is_v11_or_later &&
                    std::find(harmonic_parameter_ids.begin(),
                              harmonic_parameter_ids.end(), parameter.id) !=
                        harmonic_parameter_ids.end()) {
                    return fail(error,
                                "MBC harmonic-mode scene overrides require preset schema v10");
                }
            }
        }
    }
    if (is_v3 || has_output_reverb) {
        if (!parse_output_dsp(root.at("output_dsp"), parsed.output_dsp,
                              has_output_reverb,
                              is_v5 || is_v6 || is_v7 || is_v8 || is_v9 ||
                                  is_v10 || is_v11_or_later,
                              has_spread)) {
            return fail(error, "preset output DSP settings are invalid");
        }
    } else if (std::any_of(parsed.scenes.begin(), parsed.scenes.end(),
                           [](const Scene& scene) {
                               return scene.output_dsp.has_value();
                           })) {
        return fail(error, "output DSP scene overrides require preset schema v3");
    }
    if (!validate(parsed, error)) return false;
    document = std::move(parsed);
    return true;
}

bool serialize(const PresetDocument& document, std::string& json_text,
               std::string& error) {
    error.clear();
    if (!validate(document, error)) return false;
    try {
        const auto serialized = document_to_json(document).dump(2, ' ', false,
                                                                 Json::error_handler_t::strict) + "\n";
        if (serialized.size() > kMaxDocumentBytes) {
            return fail(error, "serialized preset exceeds the 1 MiB document limit");
        }
        json_text = serialized;
    } catch (const std::exception& exception) {
        return fail(error, std::string("preset serialization failed: ") + exception.what());
    }
    return true;
}

bool load_file(const std::filesystem::path& path, PresetDocument& document,
               std::string& error) {
    error.clear();
    std::error_code filesystem_error;
    if (!std::filesystem::is_regular_file(path, filesystem_error) ||
        filesystem_error) {
        return fail(error, "preset source must be a regular file" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }
    const auto file_size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error) {
        return fail(error, "could not inspect preset file size: " +
                           filesystem_error.message());
    }
    if (file_size > kMaxDocumentBytes) {
        return fail(error, "preset file exceeds the 1 MiB document limit");
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "could not open preset file");
    std::string contents(static_cast<std::size_t>(file_size), '\0');
    if (!contents.empty()) {
        input.read(contents.data(), static_cast<std::streamsize>(contents.size()));
        if (input.gcount() != static_cast<std::streamsize>(contents.size())) {
            return fail(error, "preset file changed or ended while being read");
        }
    }
    char extra_byte = 0;
    if (input.read(&extra_byte, 1)) {
        return fail(error, "preset file grew beyond the configured byte limit");
    }
    if (input.bad()) return fail(error, "preset file read failed");
    return parse(contents, document, error);
}

bool save_atomic(const std::filesystem::path& path,
                 const PresetDocument& document,
                 std::filesystem::path* backup_path,
                 std::string& error) {
    error.clear();
    if (backup_path != nullptr) backup_path->clear();
    if (path.empty() || path.filename().empty()) {
        return fail(error, "preset destination path must name a file");
    }
    std::string json_text;
    if (!serialize(document, json_text, error)) return false;

    return save_text_atomic(path, json_text, backup_path, error);
}

bool save_text_atomic(const std::filesystem::path& path,
                      const std::string_view json_text,
                      std::filesystem::path* backup_path,
                      std::string& error) {
    error.clear();
    if (backup_path != nullptr) backup_path->clear();
    if (path.empty() || path.filename().empty()) {
        return fail(error, "preset destination path must name a file");
    }
    if (json_text.size() > kMaxDocumentBytes) {
        return fail(error, "preset JSON exceeds the 1 MiB document limit");
    }

    std::error_code filesystem_error;
    const auto parent = path.has_parent_path() ? path.parent_path()
                                                : std::filesystem::path{"."};
    if (!std::filesystem::is_directory(parent, filesystem_error) || filesystem_error) {
        return fail(error, "preset destination directory is unavailable" +
                           (filesystem_error ? ": " + filesystem_error.message() : ""));
    }

    std::filesystem::path temporary_path;
    if (!unique_sibling_path(path, "tmp", temporary_path, error)) return false;
    std::ofstream temporary(temporary_path, std::ios::binary | std::ios::out);
    if (!temporary) return fail(error, "could not create temporary preset file");
    temporary.write(json_text.data(), static_cast<std::streamsize>(json_text.size()));
    temporary.flush();
    if (!temporary) {
        temporary.close();
        std::filesystem::remove(temporary_path, filesystem_error);
        return fail(error, "could not write complete temporary preset file");
    }
    temporary.close();
    if (!temporary) {
        std::filesystem::remove(temporary_path, filesystem_error);
        return fail(error, "could not close temporary preset file");
    }

    std::filesystem::path local_backup;
    filesystem_error.clear();
    const bool destination_exists = std::filesystem::exists(path, filesystem_error);
    if (filesystem_error) {
        const auto inspect_error = filesystem_error;
        std::error_code cleanup_error;
        std::filesystem::remove(temporary_path, cleanup_error);
        return fail(error, "could not inspect preset destination: " +
                           inspect_error.message());
    }
    if (destination_exists) {
        if (!std::filesystem::is_regular_file(path, filesystem_error) ||
            filesystem_error) {
            const auto destination_error = filesystem_error;
            std::error_code cleanup_error;
            std::filesystem::remove(temporary_path, cleanup_error);
            return fail(error, "preset destination must be a regular file" +
                               (destination_error ? ": " + destination_error.message() : ""));
        }
        if (!unique_sibling_path(path, "bak", local_backup, error)) {
            std::filesystem::remove(temporary_path, filesystem_error);
            return false;
        }
        filesystem_error.clear();
        std::filesystem::copy_file(path, local_backup,
                                   std::filesystem::copy_options::none,
                                   filesystem_error);
        if (filesystem_error) {
            const auto backup_error = filesystem_error;
            std::error_code cleanup_error;
            std::filesystem::remove(temporary_path, cleanup_error);
            return fail(error, "could not preserve prior preset as a backup: " +
                               backup_error.message());
        }
    }

    if (!replace_file(temporary_path, path, error)) {
        filesystem_error.clear();
        std::filesystem::remove(temporary_path, filesystem_error);
        if (!local_backup.empty() && backup_path != nullptr) {
            *backup_path = local_backup;
        }
        return false;
    }
    if (backup_path != nullptr) *backup_path = std::move(local_backup);
    return true;
}

bool validate_save_as_destination(
    const std::filesystem::path& destination,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error) {
    error.clear();
    if (destination.empty() || destination.filename().empty()) {
        return fail(error, "Save As destination must name a file");
    }

    std::error_code filesystem_error;
    const auto destination_canonical =
        std::filesystem::weakly_canonical(destination, filesystem_error);
    if (filesystem_error) {
        return fail(error, "could not resolve Save As destination: " +
                           filesystem_error.message());
    }
    for (const auto& source : protected_sources) {
        filesystem_error.clear();
        const auto source_canonical =
            std::filesystem::weakly_canonical(source, filesystem_error);
        if (filesystem_error) {
            return fail(error, "could not resolve loaded preset path: " +
                               filesystem_error.message());
        }

        filesystem_error.clear();
        const bool destination_exists =
            std::filesystem::exists(destination, filesystem_error);
        if (filesystem_error) {
            return fail(error, "could not inspect Save As destination: " +
                               filesystem_error.message());
        }
        filesystem_error.clear();
        const bool source_exists =
            std::filesystem::exists(source, filesystem_error);
        if (filesystem_error) {
            return fail(error, "could not inspect loaded preset path: " +
                               filesystem_error.message());
        }
        if (destination_exists && source_exists) {
            filesystem_error.clear();
            const bool same_file = std::filesystem::equivalent(
                destination, source, filesystem_error);
            if (filesystem_error) {
                return fail(error, "could not compare preset paths: " +
                                   filesystem_error.message());
            }
            if (same_file) {
                return fail(error, "Save As must not overwrite a loaded preset");
            }
        }
        if (destination_canonical == source_canonical) {
            return fail(error, "Save As must not overwrite a loaded preset");
        }
    }
    return true;
}

bool save_as_file(
    const std::filesystem::path& destination,
    const PresetDocument& document,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error) {
    if (!validate_save_as_destination(destination, protected_sources, error)) {
        return false;
    }
    return save_atomic(destination, document, nullptr, error);
}

bool save_text_as_file(
    const std::filesystem::path& destination, const std::string_view json_text,
    const std::vector<std::filesystem::path>& protected_sources,
    std::string& error) {
    if (!validate_save_as_destination(destination, protected_sources, error)) {
        return false;
    }
    return save_text_atomic(destination, json_text, nullptr, error);
}

} // namespace tabletfx::audio::preset
