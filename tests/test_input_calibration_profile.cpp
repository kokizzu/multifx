#include "tabletfx/audio/input_calibration_profile.hpp"

#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <optional>
#include <string>
#include <string_view>
#include <utility>

namespace {

using namespace tabletfx::audio::input_calibration;

int failures = 0;

void expect(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

Profile make_profile(
    std::string endpoint = "wasapi:{interface-guid}",
    std::string input = "capture/input-1",
    double reference_dbu = -12.0,
    double measured_dbfs = -18.0,
    ReferenceSource source = ReferenceSource::manufacturer) {
    return Profile{std::move(endpoint), std::move(input), reference_dbu,
                   measured_dbfs, source};
}

std::filesystem::path unique_temp_directory() {
    const auto tick = std::chrono::steady_clock::now().time_since_epoch().count();
    return std::filesystem::temp_directory_path() /
        ("tabletfx-input-calibration-" + std::to_string(tick));
}

void test_empty_store_is_neutral_and_exact_keyed() {
    ProfileStore store;
    expect(store.size() == 0U, "new store has no calibration profiles");
    expect(store.find("endpoint", "input") == nullptr,
           "no profile means the host keeps its neutral input path");

    std::string error;
    const auto profile = make_profile();
    expect(store.upsert(profile, error), "valid profile can be inserted");
    expect(store.find(profile.endpoint_key, profile.input_key) != nullptr,
           "profile is found by exact opaque endpoint and input keys");
    expect(store.find(profile.endpoint_key, "another-input") == nullptr,
           "a different input on the same interface has no inherited profile");
    expect(store.find("another-interface", profile.input_key) == nullptr,
           "a different interface has no inherited profile");
}

void test_default_file_path_is_beneath_an_absolute_user_config_root() {
    const auto root = std::filesystem::temp_directory_path() / "user-config";
    const auto resolved = default_profile_file_path(root);
    expect(resolved.has_value() &&
               *resolved == root / "multifx" / "input-calibration.json",
           "default calibration file is beneath the selected user config root");
    expect(!default_profile_file_path(std::filesystem::path{}).has_value(),
           "missing user config root does not invent a machine-wide profile path");
    expect(!default_profile_file_path("relative-config").has_value(),
           "relative user config roots are rejected");
    const auto linux_xdg = linux_default_profile_file_path(
        root / "xdg", root / "home");
    expect(linux_xdg.has_value() &&
               *linux_xdg == root / "xdg" / "multifx" / "input-calibration.json",
           "Linux prefers an absolute XDG_CONFIG_HOME");
    const auto linux_fallback = linux_default_profile_file_path(
        "relative-config", root / "home");
    expect(linux_fallback.has_value() &&
               *linux_fallback == root / "home" / ".config" / "multifx" /
                   "input-calibration.json",
           "Linux falls back to HOME/.config when XDG_CONFIG_HOME is relative");
    expect(!linux_default_profile_file_path({}, {}).has_value(),
           "Linux without absolute per-user roots has no default profile path");
    const auto windows_path = windows_default_profile_file_path(root / "local-app-data");
    expect(windows_path.has_value() &&
               *windows_path == root / "local-app-data" / "multifx" /
                   "input-calibration.json",
           "Windows uses its per-user LocalAppData root");
    const auto override_path = root / "custom" / "calibration.json";
    expect(select_profile_file_path(override_path, resolved) == override_path,
           "an explicit profile file overrides the platform default");
    expect(select_profile_file_path({}, resolved) == resolved,
           "the platform default is selected when no explicit override is set");
    expect(!select_profile_file_path({}, std::nullopt).has_value(),
           "no root and no explicit override means neutral calibration");
}

void test_profile_parent_directory_is_created_on_demand() {
    const auto directory = unique_temp_directory();
    const auto path = directory / "nested" / "input-calibration.json";
    std::string error;
    expect(ensure_parent_directory(path, error),
           "profile parent directory can be created for first calibration save");
    expect(std::filesystem::is_directory(path.parent_path()) &&
               !std::filesystem::exists(path),
           "creating a profile directory does not create or replace the profile file");
    std::error_code filesystem_error;
    std::filesystem::remove_all(directory, filesystem_error);
    expect(!filesystem_error, "only the task-owned temporary directory is removed");
}

void test_profile_derives_full_scale_reference_only_when_exact_and_in_range() {
    const auto profile = make_profile("wasapi:{interface-guid}", "capture/input-1",
                                      -12.0, -18.0,
                                      ReferenceSource::manufacturer);
    const auto reference = full_scale_reference_db_u(profile);
    expect(reference.has_value() && std::abs(*reference - 6.0) < 1.0e-12,
           "known analog reference minus measured dBFS derives ADC full-scale dBu");

    ProfileStore store;
    std::string error;
    expect(store.upsert(profile, error), "valid reference profile inserts");
    const auto exact = full_scale_reference_db_u(
        store, "wasapi:{interface-guid}", "capture/input-1");
    expect(exact.has_value() && *exact == 6.0,
           "profile calibration resolves by exact endpoint and input keys");
    expect(!full_scale_reference_db_u(
               store, "wasapi:{other-interface}", "capture/input-1").has_value() &&
               !full_scale_reference_db_u(
                   store, "wasapi:{interface-guid}", "capture/other-input").has_value(),
           "a different endpoint or input keeps calibration neutral");

    auto invalid = profile;
    invalid.endpoint_key.clear();
    expect(!full_scale_reference_db_u(invalid).has_value(),
           "invalid profile identifiers cannot activate calibration");
    invalid = profile;
    invalid.reference_level_dbu = 20.0;
    invalid.measured_reference_dbfs = -30.0;
    expect(!full_scale_reference_db_u(invalid).has_value(),
           "derived full-scale reference outside the source-supported range is inactive");
}

void test_profile_validation_is_bounded_and_finite() {
    std::string error;
    expect(validate_profile(make_profile(), error), "manufacturer reference validates");
    expect(validate_profile(
               make_profile("android:opaque:1", "usb:input:2", -120.0, -160.0,
                            ReferenceSource::manual),
               error),
           "inclusive conservative lower reference bounds validate");
    expect(validate_profile(
               make_profile("windows:opaque:2", "input:3", 40.0, 0.0,
                            ReferenceSource::manufacturer),
               error),
           "inclusive upper reference bounds validate");

    auto invalid = make_profile();
    invalid.endpoint_key.clear();
    expect(!validate_profile(invalid, error), "empty endpoint key is rejected");
    invalid = make_profile(std::string(kMaxOpaqueKeyBytes + 1U, 'e'));
    expect(!validate_profile(invalid, error), "over-limit opaque key is rejected");
    invalid = make_profile(std::string("bad\0key", 7U));
    expect(!validate_profile(invalid, error), "control bytes in opaque keys are rejected");
    invalid = make_profile();
    invalid.reference_level_dbu = std::numeric_limits<double>::infinity();
    expect(!validate_profile(invalid, error), "infinite dBu reference is rejected");
    invalid = make_profile();
    invalid.measured_reference_dbfs = std::numeric_limits<double>::quiet_NaN();
    expect(!validate_profile(invalid, error), "NaN measured reference is rejected");
    invalid = make_profile();
    invalid.reference_level_dbu = 40.01;
    expect(!validate_profile(invalid, error), "out-of-range dBu reference is rejected");
    invalid = make_profile();
    invalid.measured_reference_dbfs = 0.01;
    expect(!validate_profile(invalid, error), "above-full-scale measured level is rejected");
    invalid = make_profile();
    invalid.reference_source = static_cast<ReferenceSource>(255);
    expect(!validate_profile(invalid, error), "unknown reference source is rejected");
}

void test_store_upserts_per_input_and_obeys_profile_limit() {
    ProfileStore store;
    std::string error;
    expect(store.upsert(make_profile(), error), "first input profile inserts");
    expect(store.upsert(make_profile("wasapi:{interface-guid}", "input-2",
                                    -18.0, -24.0, ReferenceSource::manual), error),
           "second input profile on the same interface inserts independently");
    expect(store.size() == 2U, "distinct input keys retain separate profiles");

    const auto replacement = make_profile("wasapi:{interface-guid}", "capture/input-1",
                                          -10.0, -16.0, ReferenceSource::manual);
    expect(store.upsert(replacement, error), "same key pair updates its profile");
    expect(store.size() == 2U, "upsert does not duplicate a key pair");
    const auto* replaced = store.find(replacement.endpoint_key, replacement.input_key);
    expect(replaced != nullptr && *replaced == replacement,
           "upsert replaces the matching interface/input record");

    for (std::size_t i = store.size(); i < kMaxProfiles; ++i) {
        expect(store.upsert(make_profile("endpoint-" + std::to_string(i), "input"), error),
               "profile store accepts records up to its fixed count limit");
    }
    const auto before = store.size();
    expect(!store.upsert(make_profile("one-too-many", "input"), error),
           "profile count limit is enforced");
    expect(store.size() == before, "rejected insertion leaves store unchanged");
    expect(store.erase("wasapi:{interface-guid}", "capture/input-1"),
           "exact interface/input profile can be erased");
    expect(!store.erase("wasapi:{interface-guid}", "missing"),
           "erasing a missing profile reports no change");
}

void test_json_round_trip_is_deterministic_and_transactional() {
    ProfileStore store;
    std::string error;
    const auto manual = make_profile("alsa:hw:2,0", "input/left", -9.0, -20.5,
                                     ReferenceSource::manual);
    const auto manufacturer = make_profile("windows:{opaque-guid}", "capture\\main",
                                           -12.0, -18.0,
                                           ReferenceSource::manufacturer);
    expect(store.upsert(manual, error) && store.upsert(manufacturer, error),
           "valid profiles insert before serialization");

    std::string first;
    std::string second;
    expect(serialize(store, first, error), "store serializes to bounded JSON");
    expect(serialize(store, second, error), "store can serialize repeatedly");
    expect(first == second, "serialization is deterministic");

    ProfileStore loaded;
    expect(parse(first, loaded, error), "serialized profile store parses");
    expect(loaded.profiles() == store.profiles(), "profile values round-trip exactly");

    const auto previous = loaded.profiles();
    expect(!parse(R"json({"format":"multifx.input-calibration","schema_version":1,"profiles":[{})json",
                  loaded, error),
           "truncated JSON is rejected");
    expect(loaded.profiles() == previous, "failed parse leaves the prior store unchanged");
}

void test_json_rejects_duplicate_keys_unknown_fields_and_invalid_profiles() {
    ProfileStore loaded;
    std::string error;
    constexpr std::string_view duplicate_root_key =
        R"json({"format":"multifx.input-calibration","format":"multifx.input-calibration","schema_version":1,"profiles":[]})json";
    expect(!parse(duplicate_root_key, loaded, error), "duplicate JSON keys are rejected");
    constexpr std::string_view unknown_root_field =
        R"json({"format":"multifx.input-calibration","schema_version":1,"profiles":[],"other":true})json";
    expect(!parse(unknown_root_field, loaded, error), "unknown top-level fields are rejected");
    constexpr std::string_view duplicate_pair = R"json({
      "format":"multifx.input-calibration","schema_version":1,"profiles":[
        {"endpoint_key":"e","input_key":"i","reference_level_dbu":-12,
         "measured_reference_dbfs":-18,"reference_source":"manual"},
        {"endpoint_key":"e","input_key":"i","reference_level_dbu":-10,
         "measured_reference_dbfs":-16,"reference_source":"manufacturer"}
      ]})json";
    expect(!parse(duplicate_pair, loaded, error),
           "duplicate endpoint/input records are rejected during reload");
    constexpr std::string_view non_finite = R"json({
      "format":"multifx.input-calibration","schema_version":1,"profiles":[
        {"endpoint_key":"e","input_key":"i","reference_level_dbu":1e999,
         "measured_reference_dbfs":-16,"reference_source":"manufacturer"}
      ]})json";
    expect(!parse(non_finite, loaded, error), "non-finite numeric input is rejected");
    expect(!parse(std::string(kMaxDocumentBytes + 1U, ' '), loaded, error),
           "oversized serialized input is rejected before parsing");
}

void test_local_file_save_reload_and_failed_load_preserve_store() {
    const auto directory = unique_temp_directory();
    std::error_code filesystem_error;
    std::filesystem::create_directories(directory, filesystem_error);
    expect(!filesystem_error, "temporary calibration test directory is created");
    if (filesystem_error) return;

    const auto path = directory / "input-calibration.json";
    ProfileStore store;
    std::string error;
    store.upsert(make_profile(), error);
    expect(load_file_if_present(directory / "missing.json", store, error) ==
               ProfileFileLoadStatus::missing && store.size() == 0U,
           "missing optional profile file resets to a neutral store");
    const auto original = make_profile();
    expect(store.upsert(original, error), "initial file profile inserts");
    expect(save_file(path, store, error), "profile file saves atomically");

    ProfileStore loaded;
    expect(load_file(path, loaded, error), "profile file reloads");
    expect(loaded.profiles() == store.profiles(), "reloaded local file matches saved store");
    ProfileStore optional_loaded;
    expect(load_file_if_present(path, optional_loaded, error) ==
               ProfileFileLoadStatus::loaded &&
               optional_loaded.profiles() == store.profiles(),
           "optional profile loader returns valid saved profiles");

    const auto changed = make_profile("wasapi:{interface-guid}", "capture/input-1",
                                      -8.0, -14.0, ReferenceSource::manual);
    expect(store.upsert(changed, error), "profile changes before replacement save");
    expect(save_file(path, store, error), "existing profile file is atomically replaced");
    expect(load_file(path, loaded, error), "replacement profile file reloads");
    expect(loaded.profiles() == store.profiles(), "replacement save is visible after reload");

    const auto saved = loaded.profiles();
    {
        std::ofstream corrupt(path, std::ios::binary | std::ios::trunc);
        corrupt << "not json";
    }
    expect(!load_file(path, loaded, error), "corrupt local profile file is rejected");
    expect(loaded.profiles() == saved, "failed reload leaves the existing store unchanged");
    ProfileStore neutral;
    expect(load_file_if_present(path, neutral, error) ==
               ProfileFileLoadStatus::invalid && neutral.size() == 0U,
           "corrupt optional profile data returns an empty neutral store");

    std::filesystem::remove_all(directory, filesystem_error);
    expect(!filesystem_error, "only the task-owned temporary directory is removed");
}

} // namespace

int main() {
    test_empty_store_is_neutral_and_exact_keyed();
    test_default_file_path_is_beneath_an_absolute_user_config_root();
    test_profile_parent_directory_is_created_on_demand();
    test_profile_derives_full_scale_reference_only_when_exact_and_in_range();
    test_profile_validation_is_bounded_and_finite();
    test_store_upserts_per_input_and_obeys_profile_limit();
    test_json_round_trip_is_deterministic_and_transactional();
    test_json_rejects_duplicate_keys_unknown_fields_and_invalid_profiles();
    test_local_file_save_reload_and_failed_load_preserve_store();

    if (failures == 0) {
        std::cout << "All input calibration profile tests passed.\n";
        return 0;
    }
    std::cerr << failures << " input calibration profile test(s) failed.\n";
    return 1;
}
