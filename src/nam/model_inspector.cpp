#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/nam/sha256.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <limits>
#include <system_error>
#include <utility>
#include <vector>

namespace tabletfx::nam {
namespace {

constexpr std::size_t kNoLimit = std::numeric_limits<std::size_t>::max();
constexpr std::size_t kHardMaxFileBytes = 64U * 1024U * 1024U;
constexpr std::size_t kHardMaxWeights = 8U * 1024U * 1024U;
constexpr std::size_t kHardMaxJsonValues = 8U * 1024U * 1024U + 4096U;
constexpr std::size_t kHardMaxDepth = 64U;
constexpr std::size_t kHardMaxObjectMembers = 1024U;
constexpr std::size_t kHardMaxKeyBytes = 128U;
constexpr std::size_t kHardMaxStringBytes = 8192U;

enum class ObjectKind {
    Generic,
    Root,
    Metadata,
    ToneGridNormalization,
};

class Parser final {
public:
    Parser(std::string_view document, const InspectionLimits& limits)
        : document_(document), limits_(limits) {}

    Inspection run() {
        if (document_.size() > std::min(limits_.max_file_bytes,
                                         kHardMaxFileBytes)) {
            fail(InspectionErrorCode::FileTooLarge,
                 "NAM model document exceeds the configured byte limit");
        }
        skip_whitespace();
        count_value(0U);
        if (peek() != '{') {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM model root must be a JSON object");
        }
        advance();
        parse_object_body(0U, ObjectKind::Root);
        skip_whitespace();
        if (position_ != document_.size()) {
            fail(InspectionErrorCode::MalformedJson,
                 "unexpected data after NAM model JSON object");
        }

        constexpr unsigned kRequired = 0x0fU;
        if ((root_fields_ & kRequired) != kRequired) {
            fail(InspectionErrorCode::MissingField,
                 "NAM model is missing version, architecture, config, or weights");
        }
        if (result_.format_version.empty() || result_.architecture_name.empty()) {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM model version and architecture must be non-empty strings");
        }
        result_.architecture_id = architecture_id_from_name(result_.architecture_name);
        result_.file_sha256 = sha256_hex(document_);
        return std::move(result_);
    }

private:
    [[noreturn]] static void fail(InspectionErrorCode code, const char* message) {
        throw InspectionError(code, message);
    }

    [[nodiscard]] char peek() const noexcept {
        return position_ < document_.size() ? document_[position_] : '\0';
    }

    char advance() noexcept {
        return position_ < document_.size() ? document_[position_++] : '\0';
    }

    void expect(char expected) {
        if (advance() != expected) {
            fail(InspectionErrorCode::MalformedJson,
                 "unexpected character in NAM model JSON");
        }
    }

    void skip_whitespace() noexcept {
        while (position_ < document_.size()) {
            const char ch = document_[position_];
            if (ch != ' ' && ch != '\t' && ch != '\n' && ch != '\r') {
                break;
            }
            ++position_;
        }
    }

    void count_value(std::size_t depth) {
        if (depth > std::min(limits_.max_depth, kHardMaxDepth)) {
            fail(InspectionErrorCode::DepthLimitExceeded,
                 "NAM model JSON nesting exceeds the configured limit");
        }
        if (value_count_ >= std::min(limits_.max_json_values,
                                     kHardMaxJsonValues)) {
            fail(InspectionErrorCode::TokenLimitExceeded,
                 "NAM model JSON contains too many values");
        }
        ++value_count_;
    }

    void count_member(std::size_t& members) {
        if (members >= std::min(limits_.max_object_members,
                                kHardMaxObjectMembers)) {
            fail(InspectionErrorCode::MemberLimitExceeded,
                 "NAM model JSON object has too many members");
        }
        ++members;
    }

    void append_byte(std::string& output, unsigned char byte,
                     std::size_t max_bytes) {
        if (output.size() >= max_bytes) {
            fail(InspectionErrorCode::StringLimitExceeded,
                 "NAM model JSON string exceeds the configured limit");
        }
        output.push_back(static_cast<char>(byte));
    }

    void append_code_point(std::string& output, std::uint32_t code_point,
                           std::size_t max_bytes) {
        if (code_point <= 0x7fU) {
            append_byte(output, static_cast<unsigned char>(code_point), max_bytes);
        } else if (code_point <= 0x7ffU) {
            append_byte(output,
                        static_cast<unsigned char>(0xc0U | (code_point >> 6U)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | (code_point & 0x3fU)),
                        max_bytes);
        } else if (code_point <= 0xffffU) {
            append_byte(output,
                        static_cast<unsigned char>(0xe0U | (code_point >> 12U)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | ((code_point >> 6U) & 0x3fU)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | (code_point & 0x3fU)),
                        max_bytes);
        } else {
            append_byte(output,
                        static_cast<unsigned char>(0xf0U | (code_point >> 18U)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | ((code_point >> 12U) & 0x3fU)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | ((code_point >> 6U) & 0x3fU)),
                        max_bytes);
            append_byte(output,
                        static_cast<unsigned char>(0x80U | (code_point & 0x3fU)),
                        max_bytes);
        }
    }

    [[nodiscard]] std::uint16_t parse_hex_quad() {
        std::uint16_t value = 0U;
        for (std::size_t index = 0U; index < 4U; ++index) {
            const char ch = advance();
            std::uint16_t digit = 0U;
            if (ch >= '0' && ch <= '9') {
                digit = static_cast<std::uint16_t>(ch - '0');
            } else if (ch >= 'a' && ch <= 'f') {
                digit = static_cast<std::uint16_t>(ch - 'a' + 10);
            } else if (ch >= 'A' && ch <= 'F') {
                digit = static_cast<std::uint16_t>(ch - 'A' + 10);
            } else {
                fail(InspectionErrorCode::MalformedJson,
                     "invalid Unicode escape in NAM model JSON");
            }
            value = static_cast<std::uint16_t>((value << 4U) | digit);
        }
        return value;
    }

    void append_raw_utf8(std::string& output, unsigned char first,
                         std::size_t max_bytes) {
        std::array<unsigned char, 4U> sequence{};
        sequence[0] = first;
        std::size_t length = 0U;
        std::uint32_t code_point = 0U;
        std::uint32_t minimum = 0U;
        if (first >= 0xc2U && first <= 0xdfU) {
            length = 2U;
            code_point = first & 0x1fU;
            minimum = 0x80U;
        } else if (first >= 0xe0U && first <= 0xefU) {
            length = 3U;
            code_point = first & 0x0fU;
            minimum = 0x800U;
        } else if (first >= 0xf0U && first <= 0xf4U) {
            length = 4U;
            code_point = first & 0x07U;
            minimum = 0x10000U;
        } else {
            fail(InspectionErrorCode::MalformedJson,
                 "invalid UTF-8 in NAM model JSON string");
        }
        for (std::size_t index = 1U; index < length; ++index) {
            const auto byte = static_cast<unsigned char>(advance());
            if ((byte & 0xc0U) != 0x80U) {
                fail(InspectionErrorCode::MalformedJson,
                     "invalid UTF-8 continuation in NAM model JSON string");
            }
            sequence[index] = byte;
            code_point = (code_point << 6U) | (byte & 0x3fU);
        }
        if (code_point < minimum || code_point > 0x10ffffU ||
            (code_point >= 0xd800U && code_point <= 0xdfffU)) {
            fail(InspectionErrorCode::MalformedJson,
                 "invalid UTF-8 code point in NAM model JSON string");
        }
        if (output.size() > max_bytes || length > max_bytes - output.size()) {
            fail(InspectionErrorCode::StringLimitExceeded,
                 "NAM model JSON string exceeds the configured limit");
        }
        for (std::size_t index = 0U; index < length; ++index) {
            output.push_back(static_cast<char>(sequence[index]));
        }
    }

    [[nodiscard]] std::string parse_string(std::size_t max_bytes) {
        max_bytes = std::min(max_bytes, kHardMaxStringBytes);
        expect('"');
        std::string output;
        while (position_ < document_.size()) {
            const auto byte = static_cast<unsigned char>(advance());
            if (byte == static_cast<unsigned char>('"')) {
                return output;
            }
            if (byte == static_cast<unsigned char>('\\')) {
                const char escaped = advance();
                switch (escaped) {
                case '"': append_byte(output, '"', max_bytes); break;
                case '\\': append_byte(output, '\\', max_bytes); break;
                case '/': append_byte(output, '/', max_bytes); break;
                case 'b': append_byte(output, '\b', max_bytes); break;
                case 'f': append_byte(output, '\f', max_bytes); break;
                case 'n': append_byte(output, '\n', max_bytes); break;
                case 'r': append_byte(output, '\r', max_bytes); break;
                case 't': append_byte(output, '\t', max_bytes); break;
                case 'u': {
                    std::uint32_t code_point = parse_hex_quad();
                    if (code_point >= 0xd800U && code_point <= 0xdbffU) {
                        if (advance() != '\\' || advance() != 'u') {
                            fail(InspectionErrorCode::MalformedJson,
                                 "unpaired high surrogate in NAM model JSON string");
                        }
                        const std::uint32_t low = parse_hex_quad();
                        if (low < 0xdc00U || low > 0xdfffU) {
                            fail(InspectionErrorCode::MalformedJson,
                                 "invalid low surrogate in NAM model JSON string");
                        }
                        code_point = 0x10000U +
                            ((code_point - 0xd800U) << 10U) + (low - 0xdc00U);
                    } else if (code_point >= 0xdc00U && code_point <= 0xdfffU) {
                        fail(InspectionErrorCode::MalformedJson,
                             "unpaired low surrogate in NAM model JSON string");
                    }
                    append_code_point(output, code_point, max_bytes);
                    break;
                }
                default:
                    fail(InspectionErrorCode::MalformedJson,
                         "invalid escape in NAM model JSON string");
                }
            } else if (byte < 0x20U) {
                fail(InspectionErrorCode::MalformedJson,
                     "unescaped control byte in NAM model JSON string");
            } else if (byte < 0x80U) {
                append_byte(output, byte, max_bytes);
            } else {
                append_raw_utf8(output, byte, max_bytes);
            }
        }
        fail(InspectionErrorCode::MalformedJson,
             "unterminated string in NAM model JSON");
    }

    [[nodiscard]] double parse_number(
        InspectionErrorCode range_error = InspectionErrorCode::InvalidNumber) {
        const std::size_t start = position_;
        if (peek() == '-') {
            advance();
        }
        if (peek() == '0') {
            advance();
            if (peek() >= '0' && peek() <= '9') {
                fail(InspectionErrorCode::MalformedJson,
                     "leading zero in NAM model JSON number");
            }
        } else if (peek() >= '1' && peek() <= '9') {
            while (peek() >= '0' && peek() <= '9') {
                advance();
            }
        } else {
            fail(InspectionErrorCode::MalformedJson,
                 "invalid number in NAM model JSON");
        }
        if (peek() == '.') {
            advance();
            if (peek() < '0' || peek() > '9') {
                fail(InspectionErrorCode::MalformedJson,
                     "fraction has no digits in NAM model JSON number");
            }
            while (peek() >= '0' && peek() <= '9') {
                advance();
            }
        }
        if (peek() == 'e' || peek() == 'E') {
            advance();
            if (peek() == '+' || peek() == '-') {
                advance();
            }
            if (peek() < '0' || peek() > '9') {
                fail(InspectionErrorCode::MalformedJson,
                     "exponent has no digits in NAM model JSON number");
            }
            while (peek() >= '0' && peek() <= '9') {
                advance();
            }
        }

        double value = 0.0;
        const char* begin = document_.data() + start;
        const char* end = document_.data() + position_;
        const auto parsed = std::from_chars(begin, end, value,
                                            std::chars_format::general);
        if (parsed.ec != std::errc{} || parsed.ptr != end || !std::isfinite(value)) {
            fail(range_error,
                 "NAM model JSON number is outside finite double precision");
        }
        return value;
    }

    [[nodiscard]] double parse_number_value(
        std::size_t depth,
        InspectionErrorCode range_error = InspectionErrorCode::InvalidNumber) {
        count_value(depth);
        skip_whitespace();
        return parse_number(range_error);
    }

    [[nodiscard]] std::string parse_string_value(std::size_t depth,
                                                std::size_t max_bytes) {
        count_value(depth);
        skip_whitespace();
        if (peek() != '"') {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM model JSON field must be a string");
        }
        return parse_string(max_bytes);
    }

    void parse_literal(std::string_view literal) {
        for (const char expected : literal) {
            if (advance() != expected) {
                fail(InspectionErrorCode::MalformedJson,
                     "invalid literal in NAM model JSON");
            }
        }
    }

    void parse_value(std::size_t depth) {
        count_value(depth);
        parse_value_body(depth);
    }

    void parse_value_body(std::size_t depth) {
        skip_whitespace();
        switch (peek()) {
        case '"':
            (void)parse_string(limits_.max_string_bytes);
            return;
        case '{':
            advance();
            parse_object_body(depth, ObjectKind::Generic);
            return;
        case '[':
            advance();
            parse_array_body(depth);
            return;
        case 't': parse_literal("true"); return;
        case 'f': parse_literal("false"); return;
        case 'n': parse_literal("null"); return;
        default:
            (void)parse_number();
            return;
        }
    }

    void parse_generic_object_value(std::size_t depth) {
        count_value(depth);
        skip_whitespace();
        if (peek() != '{') {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM model config must be a JSON object");
        }
        advance();
        parse_object_body(depth, ObjectKind::Generic);
    }

    void parse_metadata_value(std::size_t depth) {
        count_value(depth);
        skip_whitespace();
        if (peek() == 'n') {
            parse_literal("null");
            return;
        }
        if (peek() != '{') {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM model metadata must be a JSON object or null");
        }
        advance();
        parse_object_body(depth, ObjectKind::Metadata);
    }

    void parse_tonegrid_normalization_value(std::size_t depth) {
        count_value(depth);
        skip_whitespace();
        if (peek() == 'n') {
            parse_literal("null");
            return;
        }
        if (peek() != '{') {
            // ToneGrid treats a missing or non-object optional subsection as
            // absent metadata, while the normal NAM JSON parser still checks
            // that its value is structurally valid.
            parse_value_body(depth);
            return;
        }

        advance();
        tonegrid_normalization_version_one_ = false;
        tonegrid_normalization_trim_db_.reset();
        parse_object_body(depth, ObjectKind::ToneGridNormalization);
        if (tonegrid_normalization_version_one_ &&
            tonegrid_normalization_trim_db_.has_value()) {
            result_.metadata.tonegrid_normalization_trim_db =
                tonegrid_normalization_trim_db_;
        }
    }

    void parse_tonegrid_normalization_member(std::string_view key,
                                             std::size_t depth) {
        if (key == "version") {
            count_value(depth);
            skip_whitespace();
            if (peek() == '-' || (peek() >= '0' && peek() <= '9')) {
                const std::size_t start = position_;
                (void)parse_number();
                const std::string_view token = document_.substr(
                    start, position_ - start);
                tonegrid_normalization_version_one_ = token == "1";
            } else {
                parse_value_body(depth);
                tonegrid_normalization_version_one_ = false;
            }
            return;
        }

        if (key == "trim_db") {
            count_value(depth);
            skip_whitespace();
            if (peek() == '-' || (peek() >= '0' && peek() <= '9')) {
                const double value = parse_number();
                if (value >= kToneGridNormalizationTrimMinDb &&
                    value <= kToneGridNormalizationTrimMaxDb) {
                    tonegrid_normalization_trim_db_ = value;
                } else {
                    tonegrid_normalization_trim_db_.reset();
                }
            } else {
                parse_value_body(depth);
                tonegrid_normalization_trim_db_.reset();
            }
            return;
        }

        parse_value(depth);
    }

    [[nodiscard]] std::optional<std::string>* metadata_string_field(
        std::string_view key) noexcept {
        if (key == "name") return &result_.metadata.name;
        if (key == "modeled_by") return &result_.metadata.modeled_by;
        if (key == "gear_make") return &result_.metadata.gear_make;
        if (key == "gear_model") return &result_.metadata.gear_model;
        if (key == "gear_type") return &result_.metadata.gear_type;
        if (key == "tone_type") return &result_.metadata.tone_type;
        return nullptr;
    }

    [[nodiscard]] std::optional<double>* metadata_number_field(
        std::string_view key) noexcept {
        if (key == "input_level_dbu") return &result_.metadata.input_level_dbu;
        if (key == "output_level_dbu") return &result_.metadata.output_level_dbu;
        if (key == "loudness") return &result_.metadata.loudness_db;
        if (key == "gain") return &result_.metadata.gain;
        return nullptr;
    }

    void parse_metadata_member(std::string_view key, std::size_t depth) {
        if (key == "Tonegrid_Normalization") {
            parse_tonegrid_normalization_value(depth);
            return;
        }
        if (auto* field = metadata_string_field(key); field != nullptr) {
            *field = parse_string_value(depth, limits_.max_string_bytes);
            return;
        }
        if (auto* field = metadata_number_field(key); field != nullptr) {
            const double value = parse_number_value(depth);
            if (key == "gain" && (value < 0.0 || value > 1.0)) {
                fail(InspectionErrorCode::InvalidMetadata,
                     "NAM gain metadata must be between 0 and 1");
            }
            *field = value;
            return;
        }
        parse_value(depth);
    }

    void parse_root_member(std::string_view key, std::size_t depth) {
        if (key == "version") {
            result_.format_version = parse_string_value(depth, 64U);
            root_fields_ |= 0x01U;
        } else if (key == "architecture") {
            result_.architecture_name = parse_string_value(depth, 128U);
            root_fields_ |= 0x02U;
        } else if (key == "config") {
            parse_generic_object_value(depth);
            root_fields_ |= 0x04U;
        } else if (key == "weights") {
            parse_weights_value(depth);
            root_fields_ |= 0x08U;
        } else if (key == "sample_rate") {
            const double sample_rate = parse_number_value(
                depth, InspectionErrorCode::InvalidSampleRate);
            if (sample_rate < limits_.min_sample_rate_hz ||
                sample_rate > limits_.max_sample_rate_hz) {
                fail(InspectionErrorCode::InvalidSampleRate,
                     "NAM sample rate is outside the configured range");
            }
            result_.sample_rate_hz = sample_rate;
            result_.sample_rate_assumed = false;
        } else if (key == "metadata") {
            parse_metadata_value(depth);
        } else if (key == "weights_hash") {
            count_value(depth);
            skip_whitespace();
            if (peek() == 'n') {
                parse_literal("null");
                result_.claimed_weights_hash.reset();
                result_.claimed_weights_hash_well_formed = false;
            } else if (peek() == '"') {
                result_.claimed_weights_hash =
                    parse_string(std::min(limits_.max_string_bytes,
                                          kHardMaxStringBytes));
                result_.claimed_weights_hash_well_formed =
                    is_nam_weights_hash(*result_.claimed_weights_hash);
            } else {
                fail(InspectionErrorCode::InvalidFieldType,
                     "NAM weights_hash must be a string or null");
            }
        } else {
            parse_value(depth);
        }
    }

    void parse_object_body(std::size_t depth, ObjectKind kind) {
        skip_whitespace();
        if (peek() == '}') {
            advance();
            return;
        }
        std::vector<std::string> keys;
        std::size_t members = 0U;
        while (true) {
            skip_whitespace();
            count_member(members);
            if (peek() != '"') {
                fail(InspectionErrorCode::MalformedJson,
                     "object key is not a string in NAM model JSON");
            }
            std::string key = parse_string(std::min(limits_.max_key_bytes,
                                                    kHardMaxKeyBytes));
            skip_whitespace();
            expect(':');
            skip_whitespace();
            const std::size_t value_depth = depth + 1U;
            if (kind == ObjectKind::Root) {
                parse_root_member(key, value_depth);
            } else if (kind == ObjectKind::Metadata) {
                parse_metadata_member(key, value_depth);
            } else if (kind == ObjectKind::ToneGridNormalization) {
                parse_tonegrid_normalization_member(key, value_depth);
            } else if (key == "weights") {
                parse_weights_value(value_depth);
            } else {
                parse_value(value_depth);
            }
            keys.push_back(std::move(key));
            skip_whitespace();
            const char delimiter = advance();
            if (delimiter == '}') {
                std::sort(keys.begin(), keys.end());
                if (std::adjacent_find(keys.begin(), keys.end()) != keys.end()) {
                    fail(InspectionErrorCode::DuplicateKey,
                         "duplicate key in NAM model JSON object");
                }
                return;
            }
            if (delimiter != ',') {
                fail(InspectionErrorCode::MalformedJson,
                     "expected comma or object end in NAM model JSON");
            }
        }
    }

    void parse_array_body(std::size_t depth) {
        skip_whitespace();
        if (peek() == ']') {
            advance();
            return;
        }
        while (true) {
            parse_value(depth + 1U);
            skip_whitespace();
            const char delimiter = advance();
            if (delimiter == ']') {
                return;
            }
            if (delimiter != ',') {
                fail(InspectionErrorCode::MalformedJson,
                     "expected comma or array end in NAM model JSON");
            }
        }
    }

    void parse_weights_value(std::size_t depth) {
        count_value(depth);
        skip_whitespace();
        if (peek() != '[') {
            fail(InspectionErrorCode::InvalidFieldType,
                 "NAM weights must be a JSON array");
        }
        advance();
        skip_whitespace();
        if (peek() == ']') {
            advance();
            return;
        }
        while (true) {
            skip_whitespace();
            const char weight_start = peek();
            if (weight_start == ']' || weight_start == ',' || weight_start == '\0') {
                fail(InspectionErrorCode::MalformedJson,
                     "expected a value in NAM weights array");
            }
            if (weight_start != '-' &&
                (weight_start < '0' || weight_start > '9')) {
                fail(InspectionErrorCode::InvalidWeight,
                     "NAM weights must be finite numeric values");
            }
            const double weight = parse_number_value(
                depth + 1U, InspectionErrorCode::InvalidWeight);
            if (std::abs(weight) >
                static_cast<double>(std::numeric_limits<float>::max())) {
                fail(InspectionErrorCode::InvalidWeight,
                     "NAM weight is outside finite float32 range");
            }
            if (result_.weight_count >= std::min(limits_.max_weight_count,
                                                 kHardMaxWeights)) {
                fail(InspectionErrorCode::WeightLimitExceeded,
                     "NAM model exceeds the configured weight-count limit");
            }
            ++result_.weight_count;
            skip_whitespace();
            const char delimiter = advance();
            if (delimiter == ']') {
                return;
            }
            if (delimiter != ',') {
                fail(InspectionErrorCode::MalformedJson,
                     "expected comma or end of NAM weights array");
            }
        }
    }

    [[nodiscard]] static bool is_nam_weights_hash(std::string_view value) noexcept {
        constexpr std::string_view prefix = "nam-content-v1:";
        if (!value.starts_with(prefix) || value.size() != prefix.size() + 64U) {
            return false;
        }
        return std::all_of(value.begin() + static_cast<std::ptrdiff_t>(prefix.size()),
                           value.end(), [](char ch) {
            return (ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'f');
        });
    }

    std::string_view document_;
    const InspectionLimits& limits_;
    std::size_t position_ = 0U;
    std::size_t value_count_ = 0U;
    unsigned root_fields_ = 0U;
    bool tonegrid_normalization_version_one_ = false;
    std::optional<double> tonegrid_normalization_trim_db_;
    Inspection result_;
};

} // namespace

InspectionError::InspectionError(InspectionErrorCode code, const char* message)
    : std::runtime_error(message), code_(code) {}

InspectionErrorCode InspectionError::code() const noexcept {
    return code_;
}

CalibrationMetadataStatus calibration_metadata_status(
    const ModelMetadata& metadata) noexcept {
    const auto valid_level = [](const std::optional<double>& value) noexcept {
        return !value.has_value() ||
            (std::isfinite(*value) &&
             *value >= kProjectNamCalibrationMetadataMinDbU &&
             *value <= kProjectNamCalibrationMetadataMaxDbU);
    };
    if (!valid_level(metadata.input_level_dbu) ||
        !valid_level(metadata.output_level_dbu)) {
        return CalibrationMetadataStatus::Invalid;
    }
    const bool has_input = metadata.input_level_dbu.has_value();
    const bool has_output = metadata.output_level_dbu.has_value();
    if (has_input && has_output) return CalibrationMetadataStatus::Complete;
    if (has_input || has_output) return CalibrationMetadataStatus::Partial;
    return CalibrationMetadataStatus::Missing;
}

Inspection inspect_nam_document(std::string_view document,
                                const InspectionLimits& limits) {
    return Parser(document, limits).run();
}

Inspection inspect_nam_file(const std::filesystem::path& path,
                            const InspectionLimits& limits) {
    std::error_code file_size_error;
    const std::uintmax_t file_size = std::filesystem::file_size(path, file_size_error);
    if (file_size_error) {
        throw InspectionError(InspectionErrorCode::IoFailure,
                              "NAM model file size could not be read");
    }
    if (file_size > std::min(limits.max_file_bytes, kHardMaxFileBytes) ||
        file_size > kNoLimit ||
        file_size > static_cast<std::uintmax_t>(
                        std::numeric_limits<std::streamsize>::max())) {
        throw InspectionError(InspectionErrorCode::FileTooLarge,
                              "NAM model file exceeds the configured byte limit");
    }

    std::ifstream input(path, std::ios::binary);
    if (!input.is_open()) {
        throw InspectionError(InspectionErrorCode::IoFailure,
                              "NAM model file could not be opened");
    }
    std::string document(static_cast<std::size_t>(file_size), '\0');
    if (!document.empty()) {
        input.read(document.data(), static_cast<std::streamsize>(document.size()));
        if (input.gcount() != static_cast<std::streamsize>(document.size())) {
            throw InspectionError(InspectionErrorCode::IoFailure,
                                  "NAM model file changed or ended during reading");
        }
    }
    if (input.peek() != std::char_traits<char>::eof()) {
        throw InspectionError(InspectionErrorCode::FileTooLarge,
                              "NAM model file grew beyond the configured byte limit");
    }
    if (input.bad()) {
        throw InspectionError(InspectionErrorCode::IoFailure,
                              "NAM model file could not be read completely");
    }
    return inspect_nam_document(document, limits);
}

std::string sha256_hex(std::string_view bytes) {
    detail::Sha256 hash;
    hash.update(bytes);
    return hash.finish_hex();
}

ArchitectureId architecture_id_from_name(std::string_view name) noexcept {
    if (name == "WaveNet") return ArchitectureId::WaveNet;
    if (name == "LSTM") return ArchitectureId::Lstm;
    if (name == "ConvNet") return ArchitectureId::ConvNet;
    if (name == "Linear") return ArchitectureId::Linear;
    if (name == "Sequential") return ArchitectureId::Sequential;
    if (name == "SlimmableContainer") return ArchitectureId::SlimmableContainer;
    return ArchitectureId::Unknown;
}

} // namespace tabletfx::nam
