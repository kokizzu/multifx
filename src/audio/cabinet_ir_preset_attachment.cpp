#include "tabletfx/audio/cabinet_ir_preset_attachment.hpp"

#include <algorithm>
#include <array>
#include <string_view>
#include <utility>

namespace tabletfx::audio {
namespace {

constexpr std::string_view kCabinetIrEffectId = "cabinet-ir";
constexpr std::string_view kCabinetIrParameterId = "ir";

bool valid_sha256(std::string_view value) noexcept {
    return value.size() == 64U &&
        std::all_of(value.begin(), value.end(), [](const char character) {
            return (character >= '0' && character <= '9') ||
                   (character >= 'a' && character <= 'f');
        });
}

std::string explicit_provenance(const std::string& value) {
    return value.empty() ? std::string("Unknown") : value;
}

const CabinetIrLibraryEntry* find_fresh_entry(
    const CabinetIrLibraryScan& snapshot,
    const CabinetIrLibraryEntry& selected) noexcept {
    const auto found = std::find_if(
        snapshot.entries.begin(), snapshot.entries.end(),
        [&selected](const CabinetIrLibraryEntry& item) {
            return item.collection == selected.collection &&
                   item.relative_path == selected.relative_path &&
                   item.sha256 == selected.sha256;
        });
    return found == snapshot.entries.end() ? nullptr : &*found;
}

bool find_cabinet_ir_slot(
    preset::PresetDocument& document,
    preset::Stage*& cabinet_stage,
    preset::Parameter*& cabinet_ir_parameter,
    std::string& error) {
    cabinet_stage = nullptr;
    cabinet_ir_parameter = nullptr;
    for (auto& stage : document.stages) {
        if (stage.effect_id != kCabinetIrEffectId) continue;
        if (cabinet_stage != nullptr) {
            error = "preset contains more than one Cabinet IR stage";
            return false;
        }
        cabinet_stage = &stage;
    }
    if (cabinet_stage == nullptr) {
        error = "preset does not contain a Cabinet IR stage";
        return false;
    }

    for (auto& parameter : cabinet_stage->parameters) {
        if (parameter.id != kCabinetIrParameterId) continue;
        if (cabinet_ir_parameter != nullptr) {
            error = "Cabinet IR stage contains duplicate ir parameters";
            return false;
        }
        cabinet_ir_parameter = &parameter;
    }
    if (cabinet_ir_parameter == nullptr ||
        cabinet_ir_parameter->type != preset::ParameterType::asset ||
        std::get_if<std::string>(&cabinet_ir_parameter->value) == nullptr) {
        error = "Cabinet IR stage requires one asset-valued ir parameter";
        return false;
    }
    return true;
}

} // namespace

CabinetIrPresetAttachmentResult attach_cabinet_ir_library_entry(
    const CabinetIrLibraryScan& fresh_snapshot,
    const CabinetIrLibraryEntry& selected_entry,
    preset::PresetDocument& document,
    const std::filesystem::path& preset_asset_root) {
    CabinetIrPresetAttachmentResult result;
    if (!fresh_snapshot.complete || fresh_snapshot.from_persistent_cache) {
        result.error = "Cabinet IR selection requires a complete fresh library scan";
        return result;
    }
    const auto* source_entry = find_fresh_entry(fresh_snapshot, selected_entry);
    if (source_entry == nullptr || !valid_sha256(source_entry->sha256)) {
        result.error = "selected Cabinet IR entry is absent or has an invalid content hash";
        return result;
    }

    std::string validation_error;
    if (!preset::validate(document, validation_error)) {
        result.error = "preset document is invalid: " + validation_error;
        return result;
    }

    preset::Stage* base_stage = nullptr;
    preset::Parameter* base_ir_parameter = nullptr;
    if (!find_cabinet_ir_slot(document, base_stage, base_ir_parameter,
                              result.error)) {
        return result;
    }
    (void)base_ir_parameter;

    const std::string relative_path =
        "cabinet-ir/" + source_entry->sha256 + ".wav";
    preset::AssetRef expected_asset{
        "ir-" + source_entry->sha256.substr(0U, 61U),
        preset::AssetKind::impulse_response,
        relative_path,
        source_entry->sha256,
        preset::AssetProvenance{
            explicit_provenance(source_entry->provenance.origin),
            explicit_provenance(source_entry->provenance.license),
            explicit_provenance(source_entry->provenance.attribution)}};

    const auto existing_asset = std::find_if(
        document.assets.begin(), document.assets.end(),
        [&expected_asset](const preset::AssetRef& item) {
            return item.id == expected_asset.id;
        });
    const bool reuses_document_asset = existing_asset != document.assets.end();
    if (reuses_document_asset && *existing_asset != expected_asset) {
        result.error = "preset asset ID collides with different Cabinet IR metadata";
        return result;
    }
    if (!reuses_document_asset &&
        document.assets.size() >= preset::kMaxAssets) {
        result.error = "preset has no available asset slot for the selected Cabinet IR";
        return result;
    }

    preset::PresetDocument candidate = document;
    auto candidate_stage = std::find_if(
        candidate.stages.begin(), candidate.stages.end(),
        [base_stage](const preset::Stage& stage) {
            return stage.id == base_stage->id;
        });
    auto candidate_ir = std::find_if(
        candidate_stage->parameters.begin(), candidate_stage->parameters.end(),
        [](const preset::Parameter& parameter) {
            return parameter.id == kCabinetIrParameterId;
        });
    candidate_ir->value = expected_asset.id;
    if (!reuses_document_asset) candidate.assets.push_back(expected_asset);

    for (auto& scene : candidate.scenes) {
        const auto override_value = std::find_if(
            scene.overrides.begin(), scene.overrides.end(),
            [&candidate_stage](const preset::SceneOverride& item) {
                return item.stage_id == candidate_stage->id;
            });
        if (override_value == scene.overrides.end()) continue;
        for (auto& parameter : override_value->parameters) {
            if (parameter.id == kCabinetIrParameterId) {
                parameter.value = expected_asset.id;
            }
        }
    }
    if (!preset::validate(candidate, validation_error)) {
        result.error = "Cabinet IR attachment would make the preset invalid: " +
                       validation_error;
        return result;
    }

    const auto packaged = package_cabinet_ir_library_asset(
        fresh_snapshot, *source_entry, preset_asset_root);
    if (!packaged.committed || packaged.asset != expected_asset) {
        result.error = packaged.error.empty()
            ? "packaged Cabinet IR metadata did not match the validated selection"
            : packaged.error;
        return result;
    }

    document = std::move(candidate);
    result.committed = true;
    result.reused_existing_asset = reuses_document_asset;
    result.asset = packaged.asset;
    return result;
}

CabinetIrPresetAttachmentResult attach_cabinet_ir_library_entry(
    const CabinetIrLibraryScan& fresh_snapshot,
    const CabinetIrLibraryCollection collection,
    const std::filesystem::path& relative_path,
    preset::PresetDocument& document,
    const std::filesystem::path& preset_asset_root) {
    CabinetIrPresetAttachmentResult result;
    if (relative_path.empty() || relative_path.is_absolute() ||
        relative_path.has_root_name() || relative_path.has_root_directory()) {
        result.error = "Cabinet IR selection requires a relative library path";
        return result;
    }
    for (const auto& component : relative_path) {
        if (component == "." || component == "..") {
            result.error = "Cabinet IR selection path must not contain traversal components";
            return result;
        }
    }
    if (!fresh_snapshot.complete || fresh_snapshot.from_persistent_cache) {
        result.error = "Cabinet IR selection requires a complete fresh library scan";
        return result;
    }

    const auto normalized_path = relative_path.lexically_normal();
    const CabinetIrLibraryEntry* match = nullptr;
    for (const auto& item : fresh_snapshot.entries) {
        if (item.collection != collection ||
            item.relative_path.lexically_normal() != normalized_path) {
            continue;
        }
        if (match != nullptr) {
            result.error = "Cabinet IR selection path is ambiguous in this collection";
            return result;
        }
        match = &item;
    }
    if (match == nullptr) {
        result.error = "Cabinet IR selection is not present in the requested collection";
        return result;
    }
    return attach_cabinet_ir_library_entry(
        fresh_snapshot, *match, document, preset_asset_root);
}

} // namespace tabletfx::audio
