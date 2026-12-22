#include "tabletfx/nam/model_inspector.hpp"

#include <charconv>
#include <cstddef>
#include <cstdlib>
#include <cstring>
#include <optional>
#include <string>
#include <string_view>

namespace {

constexpr std::size_t kBrowserFileLimit = 16U * 1024U * 1024U;

void append_json_string(std::string& output, std::string_view value) {
    constexpr char kHex[] = "0123456789abcdef";
    output.push_back('"');
    for (const char character : value) {
        const auto byte = static_cast<unsigned char>(character);
        switch (byte) {
        case '"': output += "\\\""; break;
        case '\\': output += "\\\\"; break;
        case '\b': output += "\\b"; break;
        case '\f': output += "\\f"; break;
        case '\n': output += "\\n"; break;
        case '\r': output += "\\r"; break;
        case '\t': output += "\\t"; break;
        default:
            if (byte < 0x20U) {
                output += "\\u00";
                output.push_back(kHex[byte >> 4U]);
                output.push_back(kHex[byte & 0x0fU]);
            } else {
                output.push_back(static_cast<char>(byte));
            }
        }
    }
    output.push_back('"');
}

void append_optional_string(std::string& output,
                            const std::optional<std::string>& value) {
    if (!value) {
        output += "null";
        return;
    }
    append_json_string(output, *value);
}

void append_optional_number(std::string& output,
                            const std::optional<double>& value) {
    if (!value) {
        output += "null";
        return;
    }
    char buffer[48]{};
    const auto result = std::to_chars(buffer, buffer + sizeof(buffer), *value);
    if (result.ec != std::errc{}) {
        output += "null";
        return;
    }
    output.append(buffer, result.ptr);
}

char* copy_result(std::string_view value) noexcept {
    auto* result = static_cast<char*>(std::malloc(value.size() + 1U));
    if (result == nullptr) {
        return nullptr;
    }
    std::memcpy(result, value.data(), value.size());
    result[value.size()] = '\0';
    return result;
}

char* error_result(std::string_view message) noexcept {
    try {
        std::string json = "{\"ok\":false,\"error\":";
        append_json_string(json, message);
        json.push_back('}');
        return copy_result(json);
    } catch (...) {
        return nullptr;
    }
}

const char* architecture_kind(tabletfx::nam::ArchitectureId architecture) noexcept {
    using tabletfx::nam::ArchitectureId;
    switch (architecture) {
    case ArchitectureId::WaveNet: return "WaveNet";
    case ArchitectureId::Lstm: return "LSTM";
    case ArchitectureId::ConvNet: return "ConvNet";
    case ArchitectureId::Linear: return "Linear";
    case ArchitectureId::Sequential: return "Sequential";
    case ArchitectureId::SlimmableContainer: return "SlimmableContainer";
    case ArchitectureId::Unknown: return "Unknown";
    }
    return "Unknown";
}

void append_metadata(std::string& json,
                     const tabletfx::nam::ModelMetadata& metadata) {
    json += "\"metadata\":{";
    json += "\"name\":";
    append_optional_string(json, metadata.name);
    json += ",\"modeledBy\":";
    append_optional_string(json, metadata.modeled_by);
    json += ",\"gearMake\":";
    append_optional_string(json, metadata.gear_make);
    json += ",\"gearModel\":";
    append_optional_string(json, metadata.gear_model);
    json += ",\"gearType\":";
    append_optional_string(json, metadata.gear_type);
    json += ",\"toneType\":";
    append_optional_string(json, metadata.tone_type);
    json += ",\"inputLevelDbU\":";
    append_optional_number(json, metadata.input_level_dbu);
    json += ",\"outputLevelDbU\":";
    append_optional_number(json, metadata.output_level_dbu);
    json += ",\"loudnessDb\":";
    append_optional_number(json, metadata.loudness_db);
    json += ",\"gain\":";
    append_optional_number(json, metadata.gain);
    json += ",\"tonegridNormalizationTrimDb\":";
    append_optional_number(json, metadata.tonegrid_normalization_trim_db);
    json.push_back('}');
}

char* inspect(const unsigned char* bytes, std::size_t size) noexcept {
    if (bytes == nullptr || size == 0U) {
        return error_result("Choose a non-empty NAM JSON file.");
    }
    if (size > kBrowserFileLimit) {
        return error_result("NAM JSON exceeds the 16 MiB browser inspection limit.");
    }

    try {
        tabletfx::nam::InspectionLimits limits;
        limits.max_file_bytes = kBrowserFileLimit;
        limits.max_weight_count = 750'000U;
        limits.max_json_values = 1'000'000U;
        limits.max_depth = 32U;
        limits.max_object_members = 256U;
        limits.max_key_bytes = 128U;
        limits.max_string_bytes = 2048U;

        const std::string_view document(
            reinterpret_cast<const char*>(bytes), size);
        const tabletfx::nam::Inspection result =
            tabletfx::nam::inspect_nam_document(document, limits);

        std::string json;
        json.reserve(4096U);
        json += "{\"ok\":true,\"formatVersion\":";
        append_json_string(json, result.format_version);
        json += ",\"architecture\":";
        append_json_string(json, result.architecture_name);
        json += ",\"recognizedArchitectureLabel\":";
        append_json_string(json, architecture_kind(result.architecture_id));
        json += ",\"sampleRateHz\":";
        char sample_rate[48]{};
        const auto sample_rate_result = std::to_chars(
            sample_rate, sample_rate + sizeof(sample_rate), result.sample_rate_hz);
        if (sample_rate_result.ec == std::errc{}) {
            json.append(sample_rate, sample_rate_result.ptr);
        } else {
            json += "48000";
        }
        json += result.sample_rate_assumed
            ? ",\"sampleRateAssumed\":true"
            : ",\"sampleRateAssumed\":false";
        json += ",\"weightCount\":";
        json += std::to_string(result.weight_count);
        json += ",\"fileSha256\":";
        append_json_string(json, result.file_sha256);
        json += ",\"claimedWeightsHash\":";
        append_optional_string(json, result.claimed_weights_hash);
        json += result.claimed_weights_hash_well_formed
            ? ",\"claimedWeightsHashWellFormed\":true"
            : ",\"claimedWeightsHashWellFormed\":false";
        json.push_back(',');
        append_metadata(json, result.metadata);
        json.push_back('}');
        return copy_result(json);
    } catch (const tabletfx::nam::InspectionError& error) {
        return error_result(error.what());
    } catch (...) {
        return error_result("NAM JSON inspection failed within the browser resource limits.");
    }
}

} // namespace

extern "C" {

char* tf_nam_inspect(const unsigned char* bytes, std::size_t size) noexcept {
    return inspect(bytes, size);
}

void tf_nam_free_result(char* result) noexcept {
    std::free(result);
}

} // extern "C"
