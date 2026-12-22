#include "tabletfx/nam/model_inspector.hpp"

#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

void require(bool condition, const char* message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

template <typename Function>
void expect_error(tabletfx::nam::InspectionErrorCode expected,
                  Function&& function,
                  const char* message) {
    try {
        function();
    } catch (const tabletfx::nam::InspectionError& error) {
        require(error.code() == expected, message);
        return;
    }
    throw std::runtime_error(message);
}

void test_sha256_vectors() {
    require(tabletfx::nam::sha256_hex("") ==
                "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "empty SHA-256 test vector changed");
    require(tabletfx::nam::sha256_hex("abc") ==
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "abc SHA-256 test vector changed");
    require(tabletfx::nam::sha256_hex(
                "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq") ==
                "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
            "multi-block SHA-256 test vector changed");
}

void test_inspects_bounded_metadata_without_loading_weights() {
    const std::string document =
        R"({"version":"0.7.0","architecture":"WaveNet","config":{"layers":2},"weights":[0.25,-0.5],"sample_rate":44100,"weights_hash":"nam-content-v1:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef","metadata":{"name":"Amp \u00e9","modeled_by":"tester","gear_make":"Example","gear_model":"Head","gear_type":"amp","tone_type":"clean","input_level_dbu":12.0,"output_level_dbu":9.0,"loudness":-21.5,"gain":0.4}})";
    const auto info = tabletfx::nam::inspect_nam_document(document);
    require(info.file_sha256 == tabletfx::nam::sha256_hex(document),
            "inspection did not hash the exact source bytes");
    require(info.format_version == "0.7.0" &&
                info.architecture_name == "WaveNet" &&
                info.architecture_id == tabletfx::nam::ArchitectureId::WaveNet,
            "known NAM identity was not mapped");
    require(info.sample_rate_hz == 44100.0 && !info.sample_rate_assumed,
            "explicit sample rate was not retained");
    require(info.weight_count == 2U,
            "weight count was not collected without retaining model weights");
    require(info.claimed_weights_hash_well_formed,
            "well-formed NAM content-hash field was rejected");
    require(info.metadata.name == "Amp é" &&
                info.metadata.modeled_by == "tester" &&
                info.metadata.input_level_dbu == 12.0 &&
                info.metadata.loudness_db == -21.5,
            "model metadata or Unicode escape decoding changed");
    require(tabletfx::nam::calibration_metadata_status(info.metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Complete,
            "complete embedded input/output calibration metadata was not identified");
}

void test_calibration_metadata_status_is_bounded_and_non_mutating() {
    tabletfx::nam::ModelMetadata metadata;
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Missing,
            "absent embedded calibration metadata was not reported as missing");

    metadata.input_level_dbu = 14.76;
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Partial,
            "one embedded calibration level was not reported as partial");
    metadata.output_level_dbu = -12.0;
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Complete,
            "two supported embedded calibration levels were not reported as complete");
    metadata.input_level_dbu = tabletfx::nam::kProjectNamCalibrationMetadataMinDbU;
    metadata.output_level_dbu = tabletfx::nam::kProjectNamCalibrationMetadataMaxDbU;
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Complete,
            "inclusive project calibration metadata boundaries were rejected");
    metadata.input_level_dbu = 14.76;
    metadata.output_level_dbu = tabletfx::nam::kProjectNamCalibrationMetadataMaxDbU + 0.01;
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Invalid &&
                metadata.input_level_dbu == 14.76,
            "out-of-policy output metadata was not reported invalid or was modified");
    metadata.output_level_dbu = std::numeric_limits<double>::quiet_NaN();
    require(tabletfx::nam::calibration_metadata_status(metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Invalid &&
                metadata.input_level_dbu == 14.76,
            "non-finite metadata was not reported invalid or mutated its input level");
}

void test_tonegrid_normalization_trim_metadata_is_optional_and_bounded() {
    const auto trim_for = [](std::string_view metadata) {
        const std::string document =
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":)" +
            std::string(metadata) + "}";
        return tabletfx::nam::inspect_nam_document(document)
            .metadata.tonegrid_normalization_trim_db;
    };

    require(trim_for(R"({"Tonegrid_Normalization":{"version":1,"trim_db":6.25}})") == 6.25,
            "version-1 ToneGrid normalization trim was not inspected");
    require(trim_for(R"({"Tonegrid_Normalization":{"version":1,"trim_db":-24}})") ==
                    tabletfx::nam::kToneGridNormalizationTrimMinDb &&
                trim_for(R"({"Tonegrid_Normalization":{"version":1,"trim_db":24}})") ==
                    tabletfx::nam::kToneGridNormalizationTrimMaxDb,
            "inclusive ToneGrid trim bounds were not preserved");
    require(!trim_for(R"({})") &&
                !trim_for(R"({"Tonegrid_Normalization":{"version":1}})"),
            "missing ToneGrid normalization trim metadata was not represented as optional");
    require(trim_for(R"({"Tonegrid_Normalization":{"version":1,"trim_db":0}})") == 0.0,
            "valid neutral ToneGrid normalization trim was not preserved");
}

void test_invalid_tonegrid_normalization_metadata_is_ignored_not_applied() {
    const auto has_trim = [](std::string_view metadata) {
        const std::string document =
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":)" +
            std::string(metadata) + "}";
        return tabletfx::nam::inspect_nam_document(document)
            .metadata.tonegrid_normalization_trim_db.has_value();
    };

    require(!has_trim(R"({"Tonegrid_Normalization":{"version":2,"trim_db":3}})"),
            "unsupported ToneGrid normalization metadata version was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1.0,"trim_db":3}})"),
            "non-integer ToneGrid normalization metadata version was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":"1","trim_db":3}})"),
            "string ToneGrid normalization metadata version was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1,"trim_db":"3"}})"),
            "string ToneGrid normalization trim was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1,"trim_db":null}})"),
            "null ToneGrid normalization trim was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1,"trim_db":true}})"),
            "boolean ToneGrid normalization trim was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1,"trim_db":24.01}})"),
            "out-of-range positive ToneGrid normalization trim was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":{"version":1,"trim_db":-24.01}})"),
            "out-of-range negative ToneGrid normalization trim was accepted");
    require(!has_trim(R"({"Tonegrid_Normalization":null})") &&
                !has_trim(R"({"Tonegrid_Normalization":3})"),
            "non-object ToneGrid normalization metadata was treated as applicable");
    expect_error(tabletfx::nam::InspectionErrorCode::MalformedJson,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"Tonegrid_Normalization":{"version":1,"trim_db":,}}})"); },
        "malformed nested ToneGrid normalization metadata was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::DuplicateKey,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"Tonegrid_Normalization":{"version":1,"trim_db":1,"trim_db":2}}})"); },
        "duplicate ToneGrid normalization trim metadata was accepted");
}

void test_unknown_architecture_is_inspectable_but_not_guessed() {
    const auto info = tabletfx::nam::inspect_nam_document(
        R"({"version":"0.7.0","architecture":"FutureNet","config":{},"weights":[]})");
    require(info.architecture_id == tabletfx::nam::ArchitectureId::Unknown &&
                info.architecture_name == "FutureNet",
            "unknown architecture was silently mapped to a known engine");
}

void test_missing_sample_rate_is_explicitly_assumed() {
    const auto info = tabletfx::nam::inspect_nam_document(
        R"({"version":"0.5.0","architecture":"Linear","config":{},"weights":[]})");
    require(info.sample_rate_hz == 48000.0 && info.sample_rate_assumed,
            "missing sample rate did not record its documented 48 kHz assumption");
}

void test_nested_model_weights_are_counted() {
    const auto info = tabletfx::nam::inspect_nam_document(
        R"({"version":"0.7.0","architecture":"Sequential","config":{"models":[{"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2]}]},"weights":[]})");
    require(info.architecture_id == tabletfx::nam::ArchitectureId::Sequential &&
                info.weight_count == 2U,
            "nested Sequential child weights were omitted from the resource count");
}

void test_rejects_missing_duplicate_and_malformed_fields() {
    expect_error(tabletfx::nam::InspectionErrorCode::MissingField,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"WaveNet","config":{}})"); },
        "missing weights field was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::DuplicateKey,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","version":"0.7.0","architecture":"Linear","config":{},"weights":[]})"); },
        "duplicate root field was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::MalformedJson,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,]})"); },
        "malformed JSON was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidFieldType,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":[],"weights":[]})"); },
        "non-object model config was accepted");
}

void test_rejects_invalid_utf8_and_unpaired_surrogates() {
    std::string invalid_utf8 =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"name":" )";
    invalid_utf8.push_back(static_cast<char>(0xff));
    invalid_utf8 += R"("}})";
    expect_error(tabletfx::nam::InspectionErrorCode::MalformedJson,
        [&] { (void)tabletfx::nam::inspect_nam_document(invalid_utf8); },
        "invalid UTF-8 in a metadata string was accepted");

    expect_error(tabletfx::nam::InspectionErrorCode::MalformedJson,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"name":"\ud800"}})"); },
        "unpaired JSON Unicode surrogate was accepted");
}

void test_rejects_unsafe_weight_and_rate_values() {
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidWeight,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"WaveNet","config":{},"weights":[1e9999]})"); },
        "non-finite or out-of-float-range model weight was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidWeight,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"WaveNet","config":{},"weights":["1.0"]})"); },
        "string-valued NAM weight was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidSampleRate,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":0})"); },
        "zero sample rate was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidSampleRate,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":1e9999})"); },
        "out-of-range sample rate was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidNumber,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"input_level_dbu":1e999}})"); },
        "non-finite embedded calibration metadata was accepted");
    expect_error(tabletfx::nam::InspectionErrorCode::InvalidMetadata,
        [] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"metadata":{"gain":2.0}})"); },
        "out-of-range NAM gain metadata was accepted");
}

void test_hash_flag_reports_only_documented_encoding() {
    const auto info = tabletfx::nam::inspect_nam_document(
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1],"weights_hash":"nam-content-v1:0000000000000000000000000000000000000000000000000000000000000000"})");
    require(info.claimed_weights_hash_well_formed,
            "well-formed claimed hash encoding was not reported");
    require(info.claimed_weights_hash ==
                "nam-content-v1:0000000000000000000000000000000000000000000000000000000000000000",
            "claimed hash text was not retained verbatim");
    // The metadata inspector intentionally does not claim this digest matches
    // the model weights; only the exact file SHA-256 is calculated here.

    const auto no_claim = tabletfx::nam::inspect_nam_document(
        R"({"version":"0.7.0","architecture":"WaveNet","config":{},"weights":[1],"weights_hash":null})");
    require(!no_claim.claimed_weights_hash &&
                !no_claim.claimed_weights_hash_well_formed,
            "NAM's explicit null weights_hash was not treated as no claim");
}

void test_enforces_resource_limits() {
    tabletfx::nam::InspectionLimits limits;
    limits.max_file_bytes = 32U;
    expect_error(tabletfx::nam::InspectionErrorCode::FileTooLarge,
        [&] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[]})", limits); },
        "oversized in-memory model document was accepted");

    limits = {};
    limits.max_weight_count = 1U;
    expect_error(tabletfx::nam::InspectionErrorCode::WeightLimitExceeded,
        [&] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2]})", limits); },
        "weight-count budget was not enforced");

    limits = {};
    limits.max_depth = 3U;
    expect_error(tabletfx::nam::InspectionErrorCode::DepthLimitExceeded,
        [&] { (void)tabletfx::nam::inspect_nam_document(
            R"({"version":"0.7.0","architecture":"Linear","config":{"a":{"b":{"c":1}}},"weights":[]})", limits); },
        "JSON nesting budget was not enforced");

    limits = {};
    limits.max_depth = 1024U;
    std::string deeply_nested =
        R"({"version":"0.7.0","architecture":"Linear","config":)";
    for (std::size_t depth = 0U; depth < 65U; ++depth) {
        deeply_nested += R"({"nested":)";
    }
    deeply_nested += '0';
    for (std::size_t depth = 0U; depth < 65U; ++depth) {
        deeply_nested += '}';
    }
    deeply_nested += R"(,"weights":[]})";
    expect_error(tabletfx::nam::InspectionErrorCode::DepthLimitExceeded,
        [&] { (void)tabletfx::nam::inspect_nam_document(deeply_nested, limits); },
        "caller could relax the hard JSON depth ceiling");
}

void test_file_inspection_enforces_size_and_tracks_provenance() {
    const auto suffix = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto path = std::filesystem::temp_directory_path() /
        ("tabletfx-nam-inspector-" + std::to_string(suffix) + ".nam");
    const std::string document =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[0]})";
    {
        std::ofstream output(path, std::ios::binary);
        require(static_cast<bool>(output), "temporary NAM fixture could not be created");
        output.write(document.data(), static_cast<std::streamsize>(document.size()));
    }

    try {
        const auto info = tabletfx::nam::inspect_nam_file(path);
        require(info.file_sha256 == tabletfx::nam::sha256_hex(document),
                "file import hash did not identify exact source bytes");
        tabletfx::nam::InspectionLimits limits;
        limits.max_file_bytes = document.size() - 1U;
        expect_error(tabletfx::nam::InspectionErrorCode::FileTooLarge,
            [&] { (void)tabletfx::nam::inspect_nam_file(path, limits); },
            "file-size limit was not checked before parsing");
    } catch (...) {
        std::error_code ignored;
        std::filesystem::remove(path, ignored);
        throw;
    }
    std::error_code ignored;
    std::filesystem::remove(path, ignored);
}

} // namespace

int main() {
    try {
        test_sha256_vectors();
        test_inspects_bounded_metadata_without_loading_weights();
        test_calibration_metadata_status_is_bounded_and_non_mutating();
        test_tonegrid_normalization_trim_metadata_is_optional_and_bounded();
        test_invalid_tonegrid_normalization_metadata_is_ignored_not_applied();
        test_unknown_architecture_is_inspectable_but_not_guessed();
        test_missing_sample_rate_is_explicitly_assumed();
        test_nested_model_weights_are_counted();
        test_rejects_missing_duplicate_and_malformed_fields();
        test_rejects_invalid_utf8_and_unpaired_surrogates();
        test_rejects_unsafe_weight_and_rate_values();
        test_hash_flag_reports_only_documented_encoding();
        test_enforces_resource_limits();
        test_file_inspection_enforces_size_and_tracks_provenance();
    } catch (const std::exception& error) {
        std::cerr << "NAM model inspector test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "NAM model inspector tests passed\n";
    return 0;
}
