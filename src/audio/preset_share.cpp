#include "tabletfx/audio/preset_share.hpp"

#include "json.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <initializer_list>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace tabletfx::audio::preset_share {
namespace {

using Json = nlohmann::json;

constexpr std::size_t kMaxShareBytes = 1024U * 1024U;
constexpr std::size_t kMaxJsonDepth = 32U;
// Filters precede the pitch tap. Remaining blocks stay in their DSP pass.
constexpr std::array<std::string_view, 77U> kPipelineEffects{
    "harmonic-resonator",
    "bit-crusher",
    "notch-filter",
    "five-band-parametric-eq",
    "high-pass", "low-pass",
    "note-generator", "grain-delay", "pitch-feedback-delay", "feedback-generator", "shimmer-reverb",
    "convolution-reverb", "phrase-looper", "enhancer", "resonant-delay", "harmonic-tremolo",
    "auto-swell-delay", "shuffling-looper", "ten-tap-delay", "auto-pan", "megatap-delay", "de-esser",
    "dual-engine-distortion", "vibe", "multi-delay", "porta-preamp", "pitch-sequence", "rhythm-tap-delay",
    "plex-delay", "celestial-reverb",
    "pitch-arpeggiator",
    "diatonic-harmonizer",
    "four-band-resonator",
    "triple-double-chorus",
    "dimension-chorus",
    "formant-filter",
    "sweep-delay",
    "filtered-delay",
    "modulated-delay",
    "ducking-delay",
    "reverse-delay",
    "step-filter",
    "rhythmic-slicer",
    "ring-mod",
    "rotary-speaker",
    "auto-swell",
    "noise-gate",
    "pedal-compressor",
    "compressor", "wah", "envelope-wah", "clean-boost", "transparent-overdrive",
    "mid-focused-overdrive", "high-gain-distortion", "round-fuzz", "soft-drive",
    "tremolo", "chorus", "flanger", "manual-thru-zero-flanger", "octobot", "phaser", "vibrato", "three-band-parametric-eq",
    "am-ring-mod", "tape-echo", "octave-fuzz",
    "delay", "poly-pitch", "optical-compressor", "fet-compressor", "guitar-graphic-eq", "bass-graphic-eq",
    "tone-tilt", "multiband-compressor", "mono-guitar-synth"};
constexpr std::array<std::string_view, 8U> kExtraEffects{
    "mice-distortion", "treble-booster",
    "grunt-boost-project-authored", "dattorro-reverb", "three-band-drive",
    "bass-attack-softener", "pick-burst", "three-stage-distortion"};

bool supported_version(std::string_view id, std::uint64_t version, std::uint32_t schema) {
    if (id == "multiband-compressor") return version == (schema < 11U ? 1U : 2U);
    if (id == "mono-guitar-synth") {
        return (schema >= 11U && (version == 1U || version == 2U)) ||
               (schema >= 13U && version == 3U);
    }
    if (id == "delay") return version == 1U || version == 2U;
    if (id == "three-band-drive" && version == 2U) return schema >= 11U;
    if (id == "bass-attack-softener" && schema < 11U) return false;
    if (id == "pick-burst" && schema < 12U) return false;
    if (id == "poly-pitch" && schema < 13U) return false;
    return version == 1U;
}

bool allows_boolean(std::string_view id, std::uint32_t schema) {
    return (id == "multiband-compressor" && schema >= 8U) ||
           id == "three-band-drive" || (id == "mono-guitar-synth" && schema >= 11U);
}

bool valid_tilt(const preset::Parameter& parameter) {
    const auto* gain = std::get_if<double>(&parameter.value);
    return parameter.id == "gain_db" && parameter.type == preset::ParameterType::number &&
           gain && *gain >= -6.0 && *gain <= 6.0;
}

bool fail(std::string& error, std::string message) {
    error = std::move(message);
    return false;
}

bool only_keys(const Json& value,
               const std::initializer_list<std::string_view> expected) noexcept {
    if (!value.is_object() || value.size() != expected.size()) return false;
    for (const auto& item : value.items()) {
        if (std::find(expected.begin(), expected.end(), item.key()) ==
            expected.end()) {
            return false;
        }
    }
    return true;
}

bool scan_depth(const std::string_view text, std::string& error) {
    std::size_t depth = 0U;
    bool in_string = false;
    bool escaped = false;
    for (const char raw : text) {
        const auto byte = static_cast<unsigned char>(raw);
        if (in_string) {
            if (escaped) escaped = false;
            else if (byte == '\\') escaped = true;
            else if (byte == '"') in_string = false;
            continue;
        }
        if (byte == '"') in_string = true;
        else if (byte == '{' || byte == '[') {
            ++depth;
            if (depth > kMaxJsonDepth) {
                return fail(error, "preset share JSON exceeds the 32-level nesting limit");
            }
        } else if (byte == '}' || byte == ']') {
            if (depth == 0U) {
                return fail(error, "preset share JSON closes an unopened container");
            }
            --depth;
        }
    }
    return true;
}

bool parse_unique_json(const std::string_view text, Json& root,
                       std::string& error) {
    if (text.size() > kMaxShareBytes) {
        return fail(error, "preset share exceeds the 1 MiB limit");
    }
    if (!scan_depth(text, error)) return false;

    std::vector<std::unordered_set<std::string>> keys_by_depth;
    const auto callback = [&keys_by_depth](const int depth,
                                           const Json::parse_event_t event,
                                           Json& parsed) {
        if (depth < 0) throw std::invalid_argument("negative JSON parser depth");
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
                throw std::invalid_argument("JSON key has no active object");
            }
            if (!keys_by_depth[object_depth].insert(
                    parsed.get<std::string>()).second) {
                throw std::invalid_argument("duplicate JSON object key");
            }
        } else if (event == Json::parse_event_t::object_end &&
                   keys_by_depth.size() > depth_index) {
            keys_by_depth[depth_index].clear();
        }
        return true;
    };
    try {
        root = Json::parse(text.begin(), text.end(), callback);
        (void)root.dump(-1, ' ', false, Json::error_handler_t::strict);
    } catch (const std::exception& exception) {
        return fail(error, std::string("preset share JSON is invalid: ") +
                               exception.what());
    }
    return true;
}

bool read_unsigned(const Json& value, std::uint64_t& output) {
    if (!value.is_number_integer()) return false;
    if (value.is_number_unsigned()) {
        output = value.get<std::uint64_t>();
        return true;
    }
    const auto signed_value = value.get<std::int64_t>();
    if (signed_value < 0) return false;
    output = static_cast<std::uint64_t>(signed_value);
    return true;
}

bool supported_parameter(const preset::Parameter& parameter,
                         const bool allow_boolean) {
    using preset::ParameterType;
    if (parameter.type == ParameterType::number) {
        const auto* number = std::get_if<double>(&parameter.value);
        return number != nullptr && std::isfinite(*number);
    }
    if (parameter.type == ParameterType::choice) {
        const auto* choice = std::get_if<std::string>(&parameter.value);
        return choice != nullptr && choice->size() <= 128U;
    }
    if (allow_boolean && parameter.type == ParameterType::boolean) {
        return std::holds_alternative<bool>(parameter.value);
    }
    return false;
}

bool validate_raw_parameter_types(const Json& raw_preset,
                                  const std::uint32_t source_schema,
                                  std::string& error) {
    if (!raw_preset.contains("stages") || !raw_preset.at("stages").is_array() ||
        !raw_preset.contains("scenes") || !raw_preset.at("scenes").is_array()) {
        return fail(error, "preset share stage or scene collection is invalid");
    }
    std::unordered_map<std::string, std::string> effects_by_stage;
    const auto check_parameters = [&](const Json& parameters,
                                      const std::string_view effect_id,
                                      const std::string_view label) {
        if (!parameters.is_array() || parameters.size() >
                preset::parameter_limit(effect_id)) {
            return fail(error, std::string(label) + " parameters are invalid");
        }
        const bool allow_boolean = allows_boolean(effect_id, source_schema);
        for (const auto& parameter : parameters) {
            if (!parameter.is_object() || !parameter.contains("type") ||
                !parameter.at("type").is_string() ||
                !parameter.contains("value")) {
                return fail(error, std::string(label) + " parameter is invalid");
            }
            const auto& type = parameter.at("type").get_ref<const std::string&>();
            const auto& value = parameter.at("value");
            if (type == "number") {
                if (!value.is_number() || !std::isfinite(value.get<double>())) {
                    return fail(error, std::string(label) + " has a non-finite numeric parameter");
                }
            } else if (type == "choice") {
                if (!value.is_string() || value.get_ref<const std::string&>().size() > 128U) {
                    return fail(error, std::string(label) + " has an invalid choice parameter");
                }
            } else if (type == "boolean") {
                if (!allow_boolean || !value.is_boolean()) {
                    return fail(error, std::string(label) + " has an unsupported boolean parameter");
                }
            } else {
                return fail(error, std::string(label) + " has an unsupported parameter type");
            }
        }
        return true;
    };

    const auto& stages = raw_preset.at("stages");
    for (std::size_t index = 0U; index < stages.size(); ++index) {
        const auto& stage = stages[index];
        const auto& stage_id = stage.at("id").get_ref<const std::string&>();
        const auto& effect_id = stage.at("effect_id").get_ref<const std::string&>();
        effects_by_stage.emplace(stage_id, effect_id);
        if (!check_parameters(stage.at("parameters"), effect_id,
                              "preset stage " + std::to_string(index + 1U))) {
            return false;
        }
    }
    const auto& scenes = raw_preset.at("scenes");
    for (std::size_t scene_index = 0U; scene_index < scenes.size(); ++scene_index) {
        const auto& overrides = scenes[scene_index].at("overrides");
        for (std::size_t override_index = 0U; override_index < overrides.size();
             ++override_index) {
            const auto& override_value = overrides[override_index];
            const auto& stage_id =
                override_value.at("stage_id").get_ref<const std::string&>();
            const auto stage = effects_by_stage.find(stage_id);
            if (stage == effects_by_stage.end() ||
                !check_parameters(
                    override_value.at("parameters"), stage->second,
                    "preset scene override " + std::to_string(scene_index + 1U) +
                        "." + std::to_string(override_index + 1U))) {
                if (stage == effects_by_stage.end()) {
                    return fail(error, "preset scene override refers to an unknown stage");
                }
                return false;
            }
        }
    }
    return true;
}

bool validate_share_document(const preset::PresetDocument& document,
                             const std::uint32_t source_schema,
                             std::string& error) {
    using preset::ParameterType;
    if (source_schema < 2U || source_schema > preset::kCurrentSchemaVersion) {
        return fail(error, "preset share requires native schema version 2 through " +
                           std::to_string(preset::kCurrentSchemaVersion));
    }
    if (!preset::validate(document, error)) return false;
    if (!document.assets.empty() || !document.controllers.empty()) {
        return fail(error,
                    "preset shares cannot include external assets or controllers");
    }

    std::unordered_map<std::string, const preset::Stage*> stages_by_id;
    stages_by_id.reserve(document.stages.size());
    std::unordered_set<std::string> effect_ids;
    effect_ids.reserve(document.stages.size());
    int previous_pass = 0;
    for (const auto& stage : document.stages) {
        const auto& id = stage.effect_id;
        const bool extra = std::find(kExtraEffects.begin(), kExtraEffects.end(), id) != kExtraEffects.end();
        if (!extra && std::find(kPipelineEffects.begin(), kPipelineEffects.end(), id) == kPipelineEffects.end())
            return fail(error, "preset contains an effect outside the browser share allowlist");
        const int pass = (id == "high-pass" || id == "low-pass") ? 0 :
                         id == "noise-gate" ? 1 : extra ? 3 : 2;
        if (pass < previous_pass) return fail(error, "preset crosses a browser processing boundary");
        previous_pass = pass;
        // Native parsing has already migrated older multiband stages to v2.
        if (!effect_ids.insert(id).second ||
            !supported_version(id, stage.effect_version, document.schema_version)) {
            return fail(error, "preset effects are duplicate or use an unsupported version");
        }
        if (id == "tone-tilt" && (stage.parameters.size() != 1 || !valid_tilt(stage.parameters.front())))
            return fail(error, "Tone Tilt needs gain_db between -6 and 6");
        stages_by_id.emplace(stage.id, &stage);

        const bool allow_boolean = allows_boolean(id, document.schema_version);
        if (std::any_of(stage.parameters.begin(), stage.parameters.end(),
                        [allow_boolean](const preset::Parameter& parameter) {
                            return !supported_parameter(parameter, allow_boolean);
                        })) {
            return fail(error,
                        "preset contains a parameter type unsupported by browser sharing");
        }
    }

    for (const auto& scene : document.scenes) {
        for (const auto& override_value : scene.overrides) {
            const auto stage = stages_by_id.find(override_value.stage_id);
            if (stage == stages_by_id.end()) {
                return fail(error, "preset scene refers to an unknown stage");
            }
            const auto& base_stage = *stage->second;
            if (base_stage.effect_id == "tone-tilt" &&
                !std::all_of(override_value.parameters.begin(), override_value.parameters.end(), valid_tilt))
                return fail(error, "invalid Tone Tilt scene gain");
            const bool allow_boolean = allows_boolean(base_stage.effect_id, document.schema_version);
            if (std::any_of(override_value.parameters.begin(),
                            override_value.parameters.end(),
                            [allow_boolean](const preset::Parameter& parameter) {
                                return !supported_parameter(parameter, allow_boolean);
                            })) {
                return fail(error,
                            "preset scene contains an unsupported parameter type");
            }
        }
    }
    return true;
}

preset::PresetDocument sanitized(preset::PresetDocument document) {
    document.schema_version = preset::kCurrentSchemaVersion;
    document.id = "shared-preset";
    document.name = "Shared preset";
    std::unordered_map<std::string, std::string> stage_ids;
    stage_ids.reserve(document.stages.size());
    for (std::size_t index = 0U; index < document.stages.size(); ++index) {
        auto& stage = document.stages[index];
        const auto replacement = "stage-" + std::to_string(index + 1U);
        stage_ids.emplace(stage.id, replacement);
        stage.id = replacement;
    }
    for (std::size_t index = 0U; index < document.scenes.size(); ++index) {
        auto& scene = document.scenes[index];
        scene.id = "scene-" + std::to_string(index + 1U);
        scene.name = "Scene " + std::to_string(index + 1U);
        for (auto& override_value : scene.overrides) {
            override_value.stage_id = stage_ids.at(override_value.stage_id);
        }
    }
    return document;
}

bool validate_dependencies(const Json& dependencies, const Json& raw_preset,
                           const std::uint32_t source_schema,
                           std::string& error) {
    if (!only_keys(dependencies, {"preset_schema_version", "effects",
                                  "external_assets", "controllers"})) {
        return fail(error, "preset share dependencies have missing or unsupported fields");
    }
    std::uint64_t dependency_schema = 0U;
    if (!read_unsigned(dependencies.at("preset_schema_version"),
                       dependency_schema) || dependency_schema != source_schema) {
        return fail(error, "preset dependency schema does not match the included preset");
    }
    if (!dependencies.at("effects").is_array() ||
        !dependencies.at("external_assets").is_array() ||
        !dependencies.at("external_assets").empty() ||
        !dependencies.at("controllers").is_array() ||
        !dependencies.at("controllers").empty()) {
        return fail(error,
                    "preset share dependencies must list effects and no assets or controllers");
    }
    const auto& stages = raw_preset.at("stages");
    const auto& effects = dependencies.at("effects");
    if (!stages.is_array() || effects.size() != stages.size()) {
        return fail(error, "preset effect dependency list does not match the included graph");
    }
    for (std::size_t index = 0U; index < stages.size(); ++index) {
        const auto& stage = stages[index];
        const auto& effect = effects[index];
        std::uint64_t stage_version = 0U;
        std::uint64_t dependency_version = 0U;
        if (!only_keys(effect, {"id", "version"}) ||
            !stage.contains("effect_id") || !stage.at("effect_id").is_string() ||
            !stage.contains("effect_version") ||
            !read_unsigned(stage.at("effect_version"), stage_version) ||
            !effect.contains("id") || !effect.at("id").is_string() ||
            effect.at("id") != stage.at("effect_id") ||
            !effect.contains("version") ||
            !read_unsigned(effect.at("version"), dependency_version) ||
            dependency_version != stage_version) {
            return fail(error,
                        "preset effect dependency version does not match the included graph");
        }
        const auto& effect_id = stage.at("effect_id").get_ref<const std::string&>();
        if (!supported_version(effect_id, stage_version, source_schema)) {
            return fail(error, "preset uses an unsupported effect version");
        }
    }
    return true;
}

} // namespace

bool serialize(const preset::PresetDocument& document, std::string& json_text,
               std::string& error) {
    error.clear();
    json_text.clear();
    auto normalized = document;
    normalized.schema_version = preset::kCurrentSchemaVersion;
    if (!validate_share_document(normalized, preset::kCurrentSchemaVersion,
                                 error)) {
        return false;
    }
    const auto safe_document = sanitized(std::move(normalized));
    std::string preset_text;
    if (!preset::serialize(safe_document, preset_text, error)) return false;
    Json native_preset;
    try {
        native_preset = Json::parse(preset_text);
    } catch (const std::exception& exception) {
        return fail(error, std::string("could not encode shared preset: ") +
                               exception.what());
    }
    Json effects = Json::array();
    for (const auto& stage : safe_document.stages) {
        effects.push_back(Json{{"id", stage.effect_id},
                               {"version", stage.effect_version}});
    }
    const Json share{
        {"format", kFormatId},
        {"share_schema_version", kCurrentSchemaVersion},
        {"dependencies", Json{{"preset_schema_version",
                                safe_document.schema_version},
                               {"effects", std::move(effects)},
                               {"external_assets", Json::array()},
                               {"controllers", Json::array()}}},
        {"preset", std::move(native_preset)}};
    json_text = share.dump(2);
    if (json_text.size() > kMaxShareBytes) {
        json_text.clear();
        return fail(error, "preset share exceeds the 1 MiB limit");
    }
    return true;
}

bool parse(const std::string_view json_text, preset::PresetDocument& document,
           std::string& error) {
    error.clear();
    Json root;
    if (!parse_unique_json(json_text, root, error)) return false;
    if (!only_keys(root, {"format", "share_schema_version", "dependencies",
                          "preset"}) ||
        !root.at("format").is_string() || root.at("format") != kFormatId) {
        return fail(error, "preset share format identifier or fields are unsupported");
    }
    std::uint64_t share_schema = 0U;
    if (!read_unsigned(root.at("share_schema_version"), share_schema) ||
        share_schema != kCurrentSchemaVersion) {
        return fail(error, "preset share version is unsupported");
    }
    const auto& raw_preset = root.at("preset");
    if (!raw_preset.is_object() || !raw_preset.contains("schema_version")) {
        return fail(error, "preset share does not contain a versioned preset");
    }
    std::uint64_t source_schema = 0U;
    if (!read_unsigned(raw_preset.at("schema_version"), source_schema) ||
        source_schema < 2U || source_schema > preset::kCurrentSchemaVersion) {
        return fail(error, "preset share requires native schema version 2 through " +
                           std::to_string(preset::kCurrentSchemaVersion));
    }
    if (!validate_dependencies(root.at("dependencies"), raw_preset,
                               static_cast<std::uint32_t>(source_schema), error)) {
        return false;
    }

    preset::PresetDocument parsed;
    const auto native_text = raw_preset.dump();
    if (!preset::parse(native_text, parsed, error)) return false;
    if (!validate_raw_parameter_types(
            raw_preset, static_cast<std::uint32_t>(source_schema), error)) {
        return false;
    }
    if (!validate_share_document(parsed,
                                 static_cast<std::uint32_t>(source_schema), error)) {
        return false;
    }
    document = sanitized(std::move(parsed));
    return true;
}

bool load_file(const std::filesystem::path& path,
               preset::PresetDocument& document, std::string& error) {
    error.clear();
    std::error_code filesystem_error;
    if (!std::filesystem::is_regular_file(path, filesystem_error) ||
        filesystem_error) {
        return fail(error, "preset share source must be a regular file");
    }
    const auto size = std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error) {
        return fail(error, "could not inspect preset share: " +
                               filesystem_error.message());
    }
    if (size > kMaxShareBytes) {
        return fail(error, "preset share exceeds the 1 MiB limit");
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) return fail(error, "could not open preset share");
    std::string contents(static_cast<std::size_t>(size), '\0');
    if (!contents.empty()) {
        input.read(contents.data(), static_cast<std::streamsize>(contents.size()));
    }
    if (!input && !input.eof()) return fail(error, "preset share read failed");
    char extra = 0;
    if (input.read(&extra, 1)) {
        return fail(error, "preset share grew beyond the 1 MiB limit");
    }
    if (input.bad()) return fail(error, "preset share read failed");
    return tabletfx::audio::preset_share::parse(contents, document, error);
}

bool export_file(const std::filesystem::path& preset_source,
                 const std::filesystem::path& share_destination,
                 std::string& error) {
    preset::PresetDocument document;
    if (!preset::load_file(preset_source, document, error)) return false;
    std::string text;
    if (!tabletfx::audio::preset_share::serialize(document, text, error)) {
        return false;
    }
    return preset::save_text_as_file(share_destination, text,
                                     {preset_source}, error);
}

bool import_file(const std::filesystem::path& share_source,
                 const std::filesystem::path& preset_destination,
                 std::string& error) {
    preset::PresetDocument document;
    if (!tabletfx::audio::preset_share::load_file(share_source, document,
                                                  error)) {
        return false;
    }
    return preset::save_as_file(preset_destination, document, {share_source},
                                error);
}

} // namespace tabletfx::audio::preset_share
