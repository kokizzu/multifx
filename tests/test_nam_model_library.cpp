#include "tabletfx/nam/model_library.hpp"

#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <utility>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#elif defined(__linux__) || defined(__ANDROID__)
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
#endif

namespace {

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto suffix = std::chrono::steady_clock::now()
                                .time_since_epoch().count();
        path_ = std::filesystem::temp_directory_path() /
            ("tabletfx-user-nam-library-" + std::to_string(suffix));
        std::filesystem::create_directories(path_);
    }
    ~TemporaryDirectory() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }
    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }

private:
    std::filesystem::path path_;
};

std::filesystem::path source_fixture() {
    return std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
}

std::filesystem::path second_source_fixture(
    const std::filesystem::path& directory) {
    std::ifstream input(source_fixture(), std::ios::binary);
    require(static_cast<bool>(input), "second NAM fixture source could not be opened");
    std::string text((std::istreambuf_iterator<char>(input)),
                     std::istreambuf_iterator<char>());
    const auto year = text.find("\"year\": 2026");
    require(year != std::string::npos,
            "NAM fixture no longer contains its expected metadata marker");
    text.replace(year, std::string("\"year\": 2026").size(),
                 "\"year\": 2025");
    const auto path = directory / "second-a2.nam";
    std::ofstream output(path, std::ios::binary);
    output.write(text.data(), static_cast<std::streamsize>(text.size()));
    output.close();
    require(static_cast<bool>(output), "second NAM fixture could not be written");
    return path;
}

std::string read_file(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    require(static_cast<bool>(input), "test file could not be opened");
    return std::string((std::istreambuf_iterator<char>(input)),
                       std::istreambuf_iterator<char>());
}

void test_import_and_resolve_exact_hash_model() {
    TemporaryDirectory temporary;
    const auto imported = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 2U, source_fixture(), "Local A2 fixture",
        {"local test fixture", "NAM Core test data", "NeuralAmpModelerCore"});
    require(imported.committed,
            "a supported explicit-48-kHz mono NAM Core model was not imported");
    require(!imported.reused_existing && imported.entry.slot_index == 2U,
            "new import identity or per-slot assignment is incorrect");
    require(imported.entry.relative_path.parent_path().filename() ==
                imported.entry.sha256 &&
                imported.entry.relative_path.filename() == "model.nam",
            "atomic library bundle is not bound to the exact model hash");
    require(imported.entry.inspection.sample_rate_hz == 48000.0 &&
                !imported.entry.inspection.sample_rate_assumed,
            "library accepted an assumed or non-48-kHz model rate");
    require(tabletfx::nam::calibration_metadata_status(
                imported.entry.inspection.metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Partial,
            "library entry did not expose the fixture's partial calibration metadata");
    require(imported.entry.provenance.origin == "local test fixture",
            "existing provenance fields were not retained");
    std::ifstream sidecar_input(imported.entry.absolute_path.parent_path() /
                                "metadata.json", std::ios::binary);
    require(static_cast<bool>(sidecar_input),
            "user NAM metadata sidecar could not be opened for privacy verification");
    const std::string sidecar_text((std::istreambuf_iterator<char>(sidecar_input)),
                                   std::istreambuf_iterator<char>());
    require(sidecar_text.find("input_level_dbu") == std::string::npos &&
                sidecar_text.find("output_level_dbu") == std::string::npos &&
                sidecar_text.find("device_id") == std::string::npos,
            "model-level or machine-local calibration leaked into the library sidecar");

    std::string error;
    const auto resolved = tabletfx::nam::resolve_user_nam_model(
        temporary.path() / "library", 2U, imported.entry.sha256, {}, error);
    require(resolved.has_value() && resolved->sha256 == imported.entry.sha256,
            "exact slot/hash model did not resolve");

    const auto refreshed = tabletfx::nam::scan_user_nam_model_library(
        temporary.path() / "library");
    require(refreshed.committed && refreshed.snapshot.complete &&
                refreshed.snapshot.entries.size() == 1U,
            "fresh complete library index omitted its imported model");
    require(refreshed.snapshot.entries.front().slot_index == 2U,
            "library index moved a model to another NAM slot");

    const auto duplicate = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 2U, source_fixture(), "Another label",
        {"different origin", "different license", "different attribution"});
    require(duplicate.committed && duplicate.reused_existing &&
                duplicate.entry.sha256 == imported.entry.sha256 &&
                refreshed.snapshot.entries.size() == 1U,
            "same-byte import was duplicated or replaced existing provenance");

    const auto second_slot = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 3U, source_fixture(), "Second slot");
    require(second_slot.committed && second_slot.entry.slot_index == 3U &&
                second_slot.entry.sha256 == imported.entry.sha256 &&
                second_slot.entry.relative_path != imported.entry.relative_path,
            "per-slot libraries did not retain independent model assignments");
}

void test_duplicate_import_backfills_only_missing_provenance() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto initial = tabletfx::nam::import_user_nam_model(
        library, 4U, source_fixture(), "Original label",
        {"existing origin", "", "existing attribution"});
    require(initial.committed && initial.entry.provenance.origin == "existing origin" &&
                initial.entry.provenance.license.empty() &&
                initial.entry.provenance.attribution == "existing attribution",
            "fixture begins with a partially empty provenance sidecar");

    const auto backfilled = tabletfx::nam::import_user_nam_model(
        library, 4U, source_fixture(), "Replacement label",
        {"replacement origin", "user-declared license", "replacement attribution"});
    require(backfilled.committed && backfilled.reused_existing &&
                backfilled.entry.label == "Original label" &&
                backfilled.entry.provenance.origin == "existing origin" &&
                backfilled.entry.provenance.license == "user-declared license" &&
                backfilled.entry.provenance.attribution == "existing attribution",
            "same-hash reimport fills only empty provenance and preserves the label");

    const auto later = tabletfx::nam::import_user_nam_model(
        library, 4U, source_fixture(), "Ignored later label",
        {"later origin", "later license", "later attribution"});
    require(later.committed && later.reused_existing &&
                later.entry.label == "Original label" &&
                later.entry.provenance.origin == "existing origin" &&
                later.entry.provenance.license == "user-declared license" &&
                later.entry.provenance.attribution == "existing attribution",
            "later same-hash imports cannot replace any stored provenance");

    const auto refreshed = tabletfx::nam::scan_user_nam_model_library(library);
    require(refreshed.committed && refreshed.snapshot.complete &&
                refreshed.snapshot.entries.size() == 1U &&
                refreshed.snapshot.entries.front().provenance.origin == "existing origin" &&
                refreshed.snapshot.entries.front().provenance.license == "user-declared license" &&
                refreshed.snapshot.entries.front().provenance.attribution ==
                    "existing attribution",
            "backfilled provenance is durable in the refreshed library index");
}

void test_rejects_implicit_or_non_48khz_nam_models() {
    TemporaryDirectory temporary;
    const auto missing_rate = temporary.path() / "missing-rate.nam";
    {
        std::ofstream output(missing_rate, std::ios::binary);
        output << R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[]})";
    }
    const auto implicit = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 0U, missing_rate, "Implicit rate");
    require(!implicit.committed && implicit.error.find("explicit") != std::string::npos,
            "NAM model with an assumed sample rate was accepted");
    require(!std::filesystem::exists(temporary.path() / "library"),
            "invalid NAM import created personal library data");

    const auto wrong_rate = temporary.path() / "wrong-rate.nam";
    {
        std::ofstream output(wrong_rate, std::ios::binary);
        output << R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":44100})";
    }
    const auto wrong = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 0U, wrong_rate, "Wrong rate");
    require(!wrong.committed && wrong.error.find("48000") != std::string::npos,
            "non-48-kHz NAM model was accepted");

    const auto unsupported_model = temporary.path() / "unsupported-model.nam";
    {
        std::ofstream output(unsupported_model, std::ios::binary);
        output << R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":48000})";
    }
    const auto unsupported = tabletfx::nam::import_user_nam_model(
        temporary.path() / "library", 0U, unsupported_model,
        "Unsupported runtime shape");
    require(!unsupported.committed &&
                unsupported.error.find("mono A2 runtime") != std::string::npos,
            "unsupported non-NAM-Core model shape was accepted into a pedal slot");
}

void test_changed_and_missing_files_fail_closed() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 1U, source_fixture(), "Local A2 fixture");
    require(imported.committed, "fixture setup import failed");

    {
        std::ofstream output(imported.entry.absolute_path,
                             std::ios::binary | std::ios::trunc);
        output << R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":48000})";
    }
    std::string error;
    require(!tabletfx::nam::resolve_user_nam_model(
                library, 1U, imported.entry.sha256, {}, error).has_value(),
            "changed model bytes resolved under the original hash");
    const auto retry = tabletfx::nam::import_user_nam_model(
        library, 1U, source_fixture(), "Replacement must be explicit");
    require(!retry.committed,
            "changed library bytes were silently overwritten by a same-label import");
    const tabletfx::nam::UserNamModelLibraryScan last_good{
        true, library, {imported.entry}, {}};
    const auto changed_scan = tabletfx::nam::scan_user_nam_model_library(
        library, last_good);
    require(changed_scan.committed && changed_scan.snapshot.entries.empty() &&
                !changed_scan.snapshot.issues.empty() &&
                changed_scan.snapshot.issues.front().message.find("changed") !=
                    std::string::npos,
            "changed model was kept in the refreshed library index");

    std::filesystem::remove(imported.entry.absolute_path);
    const auto missing_scan = tabletfx::nam::scan_user_nam_model_library(
        library, last_good);
    require(missing_scan.committed && missing_scan.snapshot.entries.empty() &&
                !missing_scan.snapshot.issues.empty() &&
                missing_scan.snapshot.issues.back().message.find("missing") !=
                    std::string::npos,
            "deleted model returned in the active library index or lacked a warning");
}

void test_async_index_and_incomplete_scan_preserve_last_good() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    auto import_future = tabletfx::nam::import_user_nam_model_async(
        library, 0U, source_fixture(), "Local A2 fixture");
    const auto imported = import_future.get();
    require(imported.committed, "fixture setup import failed");

    auto future = tabletfx::nam::scan_user_nam_model_library_async(library);
    const auto refreshed = future.get();
    require(refreshed.committed && refreshed.snapshot.entries.size() == 1U,
            "asynchronous NAM library refresh failed");

    const auto invalid_root = temporary.path() / "not-a-directory";
    {
        std::ofstream output(invalid_root, std::ios::binary);
        output << "regular file";
    }
    const auto failed = tabletfx::nam::scan_user_nam_model_library(
        invalid_root, refreshed.snapshot);
    require(!failed.committed && failed.snapshot.entries.size() == 1U,
            "incomplete scan discarded the last known-good snapshot");

    const auto missing_root = temporary.path() / "missing-library";
    const auto missing = tabletfx::nam::scan_user_nam_model_library(
        missing_root, refreshed.snapshot);
    require(!missing.committed && missing.snapshot.entries.size() == 1U &&
                !missing.error.empty(),
            "missing library root did not return an error with the last-good snapshot");
}

void test_empty_hash_bundle_collision_is_never_replaced() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto fixture = source_fixture();
    const auto inspection = tabletfx::nam::inspect_nam_file(fixture);
    const auto collided_bundle = library / "slot-4" / inspection.file_sha256;
    std::filesystem::create_directories(collided_bundle);

    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 4U, fixture, "Must not replace empty destination");
    require(!imported.committed,
            "an empty pre-existing hash directory was replaced by an import");
    require(std::filesystem::is_directory(collided_bundle) &&
                std::filesystem::is_empty(collided_bundle),
            "a no-replace collision changed the pre-existing directory");

    const auto symlink_target = temporary.path() / "symlink-target";
    std::filesystem::create_directory(symlink_target);
    const auto symlink_bundle = library / "slot-6" / inspection.file_sha256;
    std::filesystem::create_directories(symlink_bundle.parent_path());
    std::error_code symlink_error;
    std::filesystem::create_directory_symlink(
        symlink_target, symlink_bundle, symlink_error);
    if (!symlink_error) {
        const auto symlink_import = tabletfx::nam::import_user_nam_model(
            library, 6U, fixture, "Must not follow bundle symlink");
        require(!symlink_import.committed &&
                    std::filesystem::is_empty(symlink_target) &&
                    std::filesystem::is_symlink(symlink_bundle),
                "hash bundle symlink was followed or replaced");
    }
}

void test_crash_left_staging_is_ignored_and_does_not_block_import() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto interrupted = library / ".staging" / "import-interrupted";
    std::filesystem::create_directories(interrupted);
    {
        std::ofstream partial(interrupted / "model.nam", std::ios::binary);
        partial << "partial import before metadata publication";
    }

    const auto before = tabletfx::nam::scan_user_nam_model_library(library);
    require(before.committed && before.snapshot.complete &&
                before.snapshot.entries.empty() && before.snapshot.issues.empty(),
            "a crash-left staging directory leaked into the active library index");

    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 5U, source_fixture(), "Local A2 fixture");
    require(imported.committed,
            "an ignored crash-left staging directory blocked a valid import");
    const auto after = tabletfx::nam::scan_user_nam_model_library(library);
    require(after.committed && after.snapshot.complete &&
                after.snapshot.entries.size() == 1U &&
                after.snapshot.entries.front().sha256 == imported.entry.sha256,
            "atomic library scan did not expose exactly the completed bundle");
    require(std::filesystem::exists(interrupted / "model.nam"),
            "test fixture's simulated crash state unexpectedly changed");
}

void test_crash_left_staging_counts_against_library_limits() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto interrupted = library / ".staging" / "import-interrupted";
    std::filesystem::create_directories(interrupted);
    {
        std::ofstream partial(interrupted / "model.nam", std::ios::binary);
        partial << std::string(64U * 1024U, 'x');
    }
    const auto fixture_bytes = std::filesystem::file_size(source_fixture());

    tabletfx::nam::UserNamModelLibraryLimits byte_limits;
    byte_limits.maximum_total_bytes = fixture_bytes + 16U * 1024U + 1U;
    const auto byte_limited = tabletfx::nam::import_user_nam_model(
        library, 0U, source_fixture(), "Blocked by staged bytes", {},
        byte_limits);
    require(!byte_limited.committed &&
                byte_limited.error.find("storage limit") != std::string::npos,
            "crash-left stage bytes did not consume the configured byte budget");

    tabletfx::nam::UserNamModelLibraryLimits entry_limits;
    entry_limits.maximum_entries = 1U;
    const auto entry_limited = tabletfx::nam::import_user_nam_model(
        library, 1U, source_fixture(), "Blocked by staged entries", {},
        entry_limits);
    require(!entry_limited.committed &&
                entry_limited.error.find("storage limit") != std::string::npos,
            "crash-left stage entry did not consume the configured entry budget");
}

void test_independent_library_lock_prevents_import() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    std::filesystem::create_directories(library);
    const auto lock_path = library / ".library.lock";

#ifdef _WIN32
    const auto external_handle = CreateFileW(
        lock_path.c_str(), GENERIC_READ | GENERIC_WRITE,
        FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_ALWAYS,
        FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    require(external_handle != INVALID_HANDLE_VALUE,
            "test could not open the independent Windows library lock handle");
    OVERLAPPED external_overlapped{};
    const bool external_locked = LockFileEx(
        external_handle, LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY,
        0U, MAXDWORD, MAXDWORD, &external_overlapped) != 0;
    if (!external_locked) {
        (void)CloseHandle(external_handle);
        throw std::runtime_error(
            "test could not acquire the independent Windows library lock");
    }
#elif defined(__linux__) || defined(__ANDROID__)
    int external_flags = O_CREAT | O_RDWR;
#ifdef O_CLOEXEC
    external_flags |= O_CLOEXEC;
#endif
#ifdef O_NOFOLLOW
    external_flags |= O_NOFOLLOW;
#endif
    const int external_descriptor = ::open(
        lock_path.c_str(), external_flags, S_IRUSR | S_IWUSR);
    require(external_descriptor >= 0,
            "test could not open the independent POSIX library lock handle");
    if (::flock(external_descriptor, LOCK_EX | LOCK_NB) != 0) {
        (void)::close(external_descriptor);
        throw std::runtime_error(
            "test could not acquire the independent POSIX library lock");
    }
#else
    return;
#endif

    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 0U, source_fixture(), "Must wait for independent lock");
    require(!imported.committed && !imported.error.empty(),
            "import proceeded while another lock holder owned the library");
    require(imported.error.find("already locked") != std::string::npos,
            "import failed for a reason other than the held library lock");
    require(!std::filesystem::exists(library / "slot-0") &&
                !std::filesystem::exists(library / ".staging"),
            "blocked import changed the library before acquiring its lock");
    const std::vector<tabletfx::nam::UserNamModelPackSource> pack_sources{
        {source_fixture(), "Must wait for independent lock", {}}};
    const auto pack_import = tabletfx::nam::import_user_nam_model_pack(
        library, pack_sources);
    require(!pack_import.committed &&
                pack_import.error.find("already locked") != std::string::npos &&
                !std::filesystem::exists(library / ".packs"),
            "pack import proceeded or staged data before acquiring the shared lock");

#ifdef _WIN32
    (void)UnlockFileEx(external_handle, 0U, MAXDWORD, MAXDWORD,
                       &external_overlapped);
    (void)CloseHandle(external_handle);
#elif defined(__linux__) || defined(__ANDROID__)
    (void)::flock(external_descriptor, LOCK_UN);
    (void)::close(external_descriptor);
#endif
}

void test_unsafe_library_lock_symlink_prevents_import() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    std::filesystem::create_directories(library);
    const auto lock_target = temporary.path() / "outside-lock-target";
    {
        std::ofstream target(lock_target, std::ios::binary);
        target << "must not be treated as the library lock";
    }
    const auto lock_path = library / ".library.lock";
    std::error_code symlink_error;
    std::filesystem::create_symlink(lock_target, lock_path, symlink_error);
    if (symlink_error) {
#if defined(_WIN32)
        return;
#else
        throw std::runtime_error(
            "test could not create a library lock symlink on this platform");
#endif
    }

    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 0U, source_fixture(), "Must reject lock symlink");
    require(!imported.committed && !imported.error.empty(),
            "unsafe lock symlink did not block NAM import");
    require(std::filesystem::is_symlink(lock_path) &&
                !std::filesystem::exists(library / "slot-0"),
            "rejecting a lock symlink changed library content");
}

void test_unrecognized_slot_entry_blocks_import() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto slot = library / "slot-0";
    std::filesystem::create_directories(slot);
    const auto extra = slot / "extra.bin";
    {
        std::ofstream output(extra, std::ios::binary);
        output << "unaccounted library data";
    }

    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 0U, source_fixture(), "Must reject unrecognized slot data");
    require(!imported.committed &&
                imported.error.find("unrecognized entry") != std::string::npos,
            "unrecognized slot data was omitted from capacity checks");
    require(std::filesystem::is_regular_file(extra) &&
                !std::filesystem::exists(library / ".staging"),
            "rejected import changed existing slot data or created staging");
}

void test_multi_model_pack_import_scan_resolve_and_reuse() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto second = second_source_fixture(temporary.path());
    const std::vector<tabletfx::nam::UserNamModelPackSource> sources{
        {source_fixture(), "First A2", {"local fixture one", "test data", "NAM Core"}},
        {second, "Second A2", {"local fixture two", "test data", "NAM Core"}}};
    const auto imported = tabletfx::nam::import_user_nam_model_pack(
        library, sources);
    require(imported.committed && !imported.reused_existing &&
                imported.pack.entries.size() == 2U,
            "two valid NAM models were not published as one pack");
    require(imported.pack.id.size() == 64U &&
                imported.pack.absolute_path.filename() == imported.pack.id,
            "NAM pack id is not a SHA-256 directory identity");
    require(imported.pack.entries[0].sha256 != imported.pack.entries[1].sha256 &&
                imported.pack.entries[0].inspection.sample_rate_hz == 48000.0 &&
                imported.pack.entries[1].inspection.sample_rate_hz == 48000.0 &&
                !imported.pack.entries[0].inspection.sample_rate_assumed &&
                !imported.pack.entries[1].inspection.sample_rate_assumed,
            "pack entries do not retain distinct exact-hash 48 kHz models");
    require(imported.pack.entries[0].provenance.origin == "local fixture one" &&
                imported.pack.entries[1].provenance.origin == "local fixture two",
            "per-entry provenance was not retained");

    const auto library_scan = tabletfx::nam::scan_user_nam_model_library(library);
    require(library_scan.committed && library_scan.snapshot.complete &&
                library_scan.snapshot.entries.empty(),
            "pack-backed models leaked into the independent slot library");
    const auto pack_scan = tabletfx::nam::scan_user_nam_model_packs(library);
    require(pack_scan.committed && pack_scan.snapshot.complete &&
                pack_scan.snapshot.packs.size() == 1U &&
                pack_scan.snapshot.packs.front().entries.size() == 2U,
            "complete pack scan did not reload the two published entries");
    for (const auto& entry : imported.pack.entries) {
        std::string error;
        const auto resolved = tabletfx::nam::resolve_user_nam_model_pack_entry(
            library, imported.pack.id, entry.sha256, {}, error);
        require(resolved.has_value() && resolved->sha256 == entry.sha256 &&
                    resolved->label == entry.label,
                "pack entry did not resolve by exact pack/model hashes");
    }

    const auto duplicate = tabletfx::nam::import_user_nam_model_pack(
        library, sources);
    require(duplicate.committed && duplicate.reused_existing &&
                duplicate.pack.id == imported.pack.id,
            "same content-addressed pack was not safely reused");
}

void test_pack_rejects_bad_later_entry_and_duplicate_hashes_atomically() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto unsupported = temporary.path() / "unsupported.nam";
    {
        std::ofstream output(unsupported, std::ios::binary);
        output << R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"sample_rate":48000})";
    }
    const std::vector<tabletfx::nam::UserNamModelPackSource> malformed{
        {source_fixture(), "Valid first entry", {}},
        {unsupported, "Invalid later entry", {}}};
    const auto rejected = tabletfx::nam::import_user_nam_model_pack(
        library, malformed);
    require(!rejected.committed && !rejected.error.empty() &&
                !std::filesystem::exists(library),
            "invalid later pack entry left a partially published pack or library");

    const std::vector<tabletfx::nam::UserNamModelPackSource> duplicated{
        {source_fixture(), "First label", {}},
        {source_fixture(), "Different label", {}}};
    const auto duplicate = tabletfx::nam::import_user_nam_model_pack(
        library, duplicated);
    require(!duplicate.committed &&
                duplicate.error.find("duplicate") != std::string::npos &&
                !std::filesystem::exists(library),
            "duplicate content hashes were silently merged or published");

    const std::vector<tabletfx::nam::UserNamModelPackSource> oversized_provenance{
        {source_fixture(), "Bounded metadata", {std::string(513U, 'x'), "", ""}}};
    const auto invalid_metadata = tabletfx::nam::import_user_nam_model_pack(
        library, oversized_provenance);
    require(!invalid_metadata.committed &&
                invalid_metadata.error.find("provenance") != std::string::npos &&
                !std::filesystem::exists(library),
            "oversized per-entry provenance was accepted or wrote library data");
}

void test_pack_storage_limit_and_interrupted_stage_visibility() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto second = second_source_fixture(temporary.path());
    const auto fixture_bytes = std::filesystem::file_size(source_fixture());
    tabletfx::nam::UserNamModelLibraryLimits full_pack_limit;
    full_pack_limit.maximum_total_bytes = fixture_bytes * 2U;
    const std::vector<tabletfx::nam::UserNamModelPackSource> sources{
        {source_fixture(), "First", {}}, {second, "Second", {}}};
    const auto over_limit = tabletfx::nam::import_user_nam_model_pack(
        library, sources, full_pack_limit);
    require(!over_limit.committed &&
                over_limit.error.find("storage limit") != std::string::npos &&
                !std::filesystem::exists(library / ".packs"),
            "pack manifest overhead escaped the exact configured storage limit");

    const auto stage_model = library / ".packs" / ".staging" /
        "import-interrupted" / "models" /
        (tabletfx::nam::inspect_nam_file(source_fixture()).file_sha256 + ".nam");
    std::filesystem::create_directories(stage_model.parent_path());
    {
        std::ofstream partial(stage_model, std::ios::binary);
        partial << std::string(64U * 1024U, 'x');
    }
    const auto before = tabletfx::nam::scan_user_nam_model_packs(library);
    require(before.committed && before.snapshot.complete &&
                before.snapshot.packs.empty() && before.snapshot.issues.empty(),
            "interrupted staging became visible as a published pack");
    std::string resolve_error;
    require(!tabletfx::nam::resolve_user_nam_model_pack_entry(
                library, std::string(64U, '0'),
                tabletfx::nam::inspect_nam_file(source_fixture()).file_sha256,
                {}, resolve_error).has_value(),
            "resolver exposed an interrupted pack stage");

    tabletfx::nam::UserNamModelLibraryLimits limited;
    limited.maximum_total_bytes = fixture_bytes + 2048U;
    const std::vector<tabletfx::nam::UserNamModelPackSource> one{
        {source_fixture(), "Single", {}}};
    const auto blocked = tabletfx::nam::import_user_nam_model_pack(
        library, one, limited);
    require(!blocked.committed &&
                blocked.error.find("storage limit") != std::string::npos &&
                std::filesystem::exists(stage_model),
            "interrupted stage bytes were ignored or the existing stage was changed");
}

void test_pack_scan_and_resolve_fail_closed_when_any_member_changes() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto second = second_source_fixture(temporary.path());
    const std::vector<tabletfx::nam::UserNamModelPackSource> sources{
        {source_fixture(), "First", {}}, {second, "Second", {}}};
    const auto imported = tabletfx::nam::import_user_nam_model_pack(
        library, sources);
    require(imported.committed, "fixture pack setup failed");
    {
        std::ofstream changed(imported.pack.entries.back().absolute_path,
                              std::ios::binary | std::ios::trunc);
        changed << "changed bytes";
    }
    const auto scan = tabletfx::nam::scan_user_nam_model_packs(library);
    require(scan.committed && scan.snapshot.complete &&
                scan.snapshot.packs.empty() && scan.snapshot.issues.size() == 1U,
            "changed member left a partially visible pack snapshot");
    std::string error;
    require(!tabletfx::nam::resolve_user_nam_model_pack_entry(
                library, imported.pack.id,
                imported.pack.entries.front().sha256, {}, error).has_value(),
            "resolver returned another valid member of a corrupted pack");
}

void test_exact_hash_metadata_edit_is_atomic_and_preserves_model_bytes() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto imported = tabletfx::nam::import_user_nam_model(
        library, 5U, source_fixture(), "Imported label",
        {"user supplied source", "user supplied license", "user attribution"});
    require(imported.committed, "fixture setup import failed");

    const auto model_before = read_file(imported.entry.absolute_path);
    const auto sidecar_path = imported.entry.absolute_path.parent_path() /
        "metadata.json";
    const auto sidecar_before = read_file(sidecar_path);
    const auto edited_label = "Edited local capture";
    auto missing_hash = imported.entry.sha256;
    missing_hash.front() = missing_hash.front() == '0' ? '1' : '0';
    const tabletfx::audio::preset::AssetProvenance edited_provenance{
        "user declared origin", "user declared license", "user declared attribution"};
    const auto reject_without_sidecar_change = [&](
        const std::size_t slot, const std::string_view hash,
        std::string label,
        tabletfx::audio::preset::AssetProvenance provenance,
        const char* failure_message) {
        const auto result = tabletfx::nam::update_user_nam_model_metadata(
            library, slot, hash, std::move(label), std::move(provenance));
        require(!result.committed && !result.error.empty(), failure_message);
        require(read_file(sidecar_path) == sidecar_before,
                "rejected NAM metadata edit changed the existing sidecar");
    };

    reject_without_sidecar_change(
        4U, imported.entry.sha256, "Wrong slot", {},
        "metadata edit accepted a different slot");
    reject_without_sidecar_change(
        5U, missing_hash, "Stale hash", {},
        "metadata edit accepted a hash that is not installed in the slot");
    reject_without_sidecar_change(
        5U, "not-a-sha256", "Invalid hash", {},
        "metadata edit accepted a malformed SHA-256");
    reject_without_sidecar_change(
        5U, imported.entry.sha256, "Invalid\nlabel", {},
        "metadata edit accepted control characters in the label");
    reject_without_sidecar_change(
        5U, imported.entry.sha256, "Invalid provenance",
        {"origin", std::string(513U, 'x'), "attribution"},
        "metadata edit accepted oversized provenance text");

    auto update = tabletfx::nam::update_user_nam_model_metadata_async(
        library, 5U, imported.entry.sha256, edited_label, edited_provenance).get();
    require(update.committed && update.entry.slot_index == 5U &&
                update.entry.sha256 == imported.entry.sha256 &&
                update.entry.label == edited_label &&
                update.entry.provenance.origin == edited_provenance.origin &&
                update.entry.provenance.license == edited_provenance.license &&
                update.entry.provenance.attribution ==
                    edited_provenance.attribution,
            "exact-hash metadata update did not return its edited user fields");
    const auto sidecar_after_update = read_file(sidecar_path);
    require(sidecar_after_update != sidecar_before,
            "successful metadata edit did not replace the user sidecar");
    require(read_file(imported.entry.absolute_path) == model_before,
            "metadata edit changed the stored NAM model bytes");

    const auto refreshed = tabletfx::nam::scan_user_nam_model_library(library);
    require(refreshed.committed && refreshed.snapshot.complete &&
                refreshed.snapshot.entries.size() == 1U,
            "fresh scan omitted the edited NAM library entry");
    const auto& rescanned = refreshed.snapshot.entries.front();
    require(rescanned.slot_index == 5U &&
                rescanned.sha256 == imported.entry.sha256 &&
                rescanned.label == edited_label &&
                rescanned.provenance.origin == edited_provenance.origin &&
                rescanned.provenance.license == edited_provenance.license &&
                rescanned.provenance.attribution ==
                    edited_provenance.attribution,
            "fresh scan did not retain the edited user label and provenance");
    require(read_file(rescanned.absolute_path) == model_before,
            "fresh scan observed changed NAM model bytes after metadata edit");

    auto mismatched_sidecar = sidecar_after_update;
    const auto hash_position = mismatched_sidecar.find(imported.entry.sha256);
    require(hash_position != std::string::npos,
            "test sidecar did not contain its model hash");
    mismatched_sidecar.replace(hash_position, imported.entry.sha256.size(),
                               missing_hash);
    {
        std::ofstream output(sidecar_path, std::ios::binary | std::ios::trunc);
        output.write(mismatched_sidecar.data(),
                     static_cast<std::streamsize>(mismatched_sidecar.size()));
        output.close();
        require(static_cast<bool>(output),
                "test could not create a mismatched metadata sidecar");
    }
    const auto mismatch = tabletfx::nam::update_user_nam_model_metadata(
        library, 5U, imported.entry.sha256, "Must not replace mismatched metadata",
        {"changed", "changed", "changed"});
    require(!mismatch.committed && !mismatch.error.empty() &&
                read_file(sidecar_path) == mismatched_sidecar,
            "mismatched sidecar was accepted or overwritten by metadata edit");
    {
        std::ofstream output(sidecar_path, std::ios::binary | std::ios::trunc);
        output.write(sidecar_after_update.data(),
                     static_cast<std::streamsize>(sidecar_after_update.size()));
        output.close();
        require(static_cast<bool>(output),
                "test could not restore the valid metadata sidecar");
    }

    {
        std::ofstream changed(rescanned.absolute_path,
                              std::ios::binary | std::ios::app);
        changed << "stale model mutation";
        require(static_cast<bool>(changed),
                "test could not mutate the model to create a stale hash");
    }
    const auto stale = tabletfx::nam::update_user_nam_model_metadata(
        library, 5U, imported.entry.sha256, "Must not replace stale model metadata",
        {"changed", "changed", "changed"});
    require(!stale.committed && !stale.error.empty() &&
                read_file(sidecar_path) == sidecar_after_update,
            "stale model hash was accepted or its previous sidecar changed");

    std::filesystem::remove(rescanned.absolute_path);
    const auto missing = tabletfx::nam::update_user_nam_model_metadata(
        library, 5U, imported.entry.sha256, "Must not replace missing model metadata",
        {"changed", "changed", "changed"});
    require(!missing.committed && !missing.error.empty() &&
                read_file(sidecar_path) == sidecar_after_update,
            "missing model was accepted or its previous sidecar changed");
}

void test_invalid_slot_does_not_create_library_data() {
    TemporaryDirectory temporary;
    const auto library = temporary.path() / "library";
    const auto result = tabletfx::nam::import_user_nam_model(
        library, tabletfx::nam::kUserNamModelLibrarySlotCount,
        source_fixture(), "Out of range");
    require(!result.committed && !std::filesystem::exists(library),
            "out-of-range slot wrote library data");
}

} // namespace

int main() {
    try {
        test_import_and_resolve_exact_hash_model();
        test_duplicate_import_backfills_only_missing_provenance();
        test_rejects_implicit_or_non_48khz_nam_models();
        test_changed_and_missing_files_fail_closed();
        test_async_index_and_incomplete_scan_preserve_last_good();
        test_empty_hash_bundle_collision_is_never_replaced();
        test_crash_left_staging_is_ignored_and_does_not_block_import();
        test_crash_left_staging_counts_against_library_limits();
        test_independent_library_lock_prevents_import();
        test_unsafe_library_lock_symlink_prevents_import();
        test_unrecognized_slot_entry_blocks_import();
        test_multi_model_pack_import_scan_resolve_and_reuse();
        test_pack_rejects_bad_later_entry_and_duplicate_hashes_atomically();
        test_pack_storage_limit_and_interrupted_stage_visibility();
        test_pack_scan_and_resolve_fail_closed_when_any_member_changes();
        test_exact_hash_metadata_edit_is_atomic_and_preserves_model_bytes();
        test_invalid_slot_does_not_create_library_data();
        std::cout << "NAM model library tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "NAM model library test failure: " << error.what() << '\n';
        return 1;
    }
}
