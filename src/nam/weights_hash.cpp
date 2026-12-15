#include "tabletfx/nam/model_runtime.hpp"

#include "tabletfx/nam/sha256.hpp"

#include "json.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>

namespace tabletfx::nam {
namespace {

using Json = nlohmann::json;

[[noreturn]] void hash_error(const char* message) {
    throw InspectionError(InspectionErrorCode::InvalidWeight, message);
}

void update_u64_le(detail::Sha256& hash, std::uint64_t value) noexcept {
    std::array<std::byte, 8U> bytes{};
    for (std::size_t index = 0U; index < bytes.size(); ++index) {
        bytes[index] = static_cast<std::byte>(value & 0xffU);
        value >>= 8U;
    }
    hash.update(bytes);
}

void update_float_le(detail::Sha256& hash, const Json& value) {
    if (!value.is_number()) {
        hash_error("NAM content hash encountered a non-numeric weight");
    }
    const double number = value.get<double>();
    if (!std::isfinite(number) ||
        number > static_cast<double>(std::numeric_limits<float>::max()) ||
        number < -static_cast<double>(std::numeric_limits<float>::max())) {
        hash_error("NAM content hash encountered a non-finite or out-of-range weight");
    }
    float weight = static_cast<float>(number);
    if (!std::isfinite(weight)) {
        hash_error("NAM content hash encountered a non-finite float32 weight");
    }
    if (weight == 0.0F) {
        weight = 0.0F; // Canonicalize negative zero.
    }
    std::uint32_t bits = std::bit_cast<std::uint32_t>(weight);
    std::array<std::byte, 4U> bytes{};
    for (std::size_t index = 0U; index < bytes.size(); ++index) {
        bytes[index] = static_cast<std::byte>(bits & 0xffU);
        bits >>= 8U;
    }
    hash.update(bytes);
}

void hash_node(detail::Sha256& hash, const Json& model,
               std::size_t depth, std::size_t maximum_depth,
               std::size_t& total_weights, std::size_t maximum_weights) {
    if (depth > maximum_depth || !model.is_object() ||
        !model.contains("architecture") || !model["architecture"].is_string() ||
        !model.contains("config") || !model["config"].is_object()) {
        throw InspectionError(InspectionErrorCode::InvalidFieldType,
                              "NAM weight hash encountered an invalid nested model");
    }

    const std::string architecture = model["architecture"].get<std::string>();
    const Json& config = model["config"];
    if (architecture == "Sequential") {
        if (!config.contains("models") || !config["models"].is_array()) {
            throw InspectionError(InspectionErrorCode::InvalidFieldType,
                                  "NAM Sequential hash requires config.models");
        }
        for (const Json& child : config["models"]) {
            hash_node(hash, child, depth + 1U, maximum_depth,
                      total_weights, maximum_weights);
        }
        return;
    }
    if (architecture == "SlimmableContainer") {
        if (!config.contains("submodels") || !config["submodels"].is_array()) {
            throw InspectionError(InspectionErrorCode::InvalidFieldType,
                                  "NAM SlimmableContainer hash requires config.submodels");
        }
        std::vector<const Json*> sorted;
        sorted.reserve(config["submodels"].size());
        for (const Json& submodel : config["submodels"]) {
            if (!submodel.is_object() || !submodel.contains("max_value") ||
                !submodel["max_value"].is_number() || !submodel.contains("model")) {
                throw InspectionError(InspectionErrorCode::InvalidFieldType,
                                      "NAM submodel hash entry is malformed");
            }
            const double maximum = submodel["max_value"].get<double>();
            if (!std::isfinite(maximum)) {
                throw InspectionError(InspectionErrorCode::InvalidNumber,
                                      "NAM submodel max_value must be finite");
            }
            sorted.push_back(&submodel);
        }
        std::sort(sorted.begin(), sorted.end(), [](const Json* left, const Json* right) {
            return (*left)["max_value"].get<double>() <
                   (*right)["max_value"].get<double>();
        });
        for (std::size_t index = 1U; index < sorted.size(); ++index) {
            if ((*sorted[index - 1U])["max_value"].get<double>() ==
                (*sorted[index])["max_value"].get<double>()) {
                throw InspectionError(InspectionErrorCode::InvalidNumber,
                                      "NAM submodel max_value entries must be unique");
            }
        }
        for (const Json* submodel : sorted) {
            hash_node(hash, (*submodel)["model"], depth + 1U, maximum_depth,
                      total_weights, maximum_weights);
        }
        return;
    }

    if (architecture != "WaveNet" && architecture != "LSTM" &&
        architecture != "ConvNet" && architecture != "Linear") {
        throw InspectionError(InspectionErrorCode::InvalidFieldType,
                              "NAM weight hash does not support this architecture");
    }
    if (!model.contains("weights") || !model["weights"].is_array()) {
        throw InspectionError(InspectionErrorCode::MissingField,
                              "NAM weight hash requires a leaf weights array");
    }
    const Json& weights = model["weights"];
    if (weights.size() > maximum_weights - std::min(total_weights, maximum_weights)) {
        throw InspectionError(InspectionErrorCode::WeightLimitExceeded,
                              "NAM weight hash exceeds the configured weight limit");
    }
    total_weights += weights.size();
    update_u64_le(hash, static_cast<std::uint64_t>(weights.size()));
    for (const Json& weight : weights) {
        update_float_le(hash, weight);
    }
}

} // namespace

std::string calculate_nam_weights_hash(std::string_view document,
                                       const InspectionLimits& limits) {
    (void)inspect_nam_document(document, limits);
    const Json model = Json::parse(document.begin(), document.end());
    detail::Sha256 hash;
    hash.update("nam-content-v1");
    const std::array<std::byte, 1U> separator{std::byte{0}};
    hash.update(separator);
    std::size_t total_weights = 0U;
    hash_node(hash, model, 0U, limits.max_depth, total_weights,
              limits.max_weight_count);
    return "nam-content-v1:" + hash.finish_hex();
}

} // namespace tabletfx::nam
