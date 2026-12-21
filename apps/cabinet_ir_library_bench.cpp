#include "tabletfx/audio/cabinet_ir_library.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <thread>
#include <vector>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <psapi.h>
#elif defined(__linux__)
#include <fcntl.h>
#include <time.h>
#include <unistd.h>
#endif

namespace {

namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;
using tabletfx::audio::CabinetIrLibraryScan;

constexpr std::uint64_t kKiB = 1024ULL;
constexpr std::uint64_t kMiB = 1024ULL * 1024ULL;
constexpr std::uint64_t kMaximumWavBytes = 16ULL * kMiB;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto base = fs::temp_directory_path();
        for (std::uint32_t attempt = 0U; attempt < 64U; ++attempt) {
            const auto stamp = Clock::now().time_since_epoch().count();
            const auto candidate = base /
                ("multifx-cabinet-library-bench-" + std::to_string(stamp) +
                 "-" + std::to_string(attempt));
            std::error_code error;
            if (fs::create_directory(candidate, error)) {
                path_ = candidate;
                return;
            }
            if (error && error != std::errc::file_exists) {
                throw std::runtime_error("benchmark temporary directory could not be created");
            }
        }
        throw std::runtime_error("benchmark temporary directory name was not unique");
    }

    ~TemporaryDirectory() {
        std::error_code ignored;
        fs::remove_all(path_, ignored);
    }

    TemporaryDirectory(const TemporaryDirectory&) = delete;
    TemporaryDirectory& operator=(const TemporaryDirectory&) = delete;

    [[nodiscard]] const fs::path& path() const noexcept { return path_; }

private:
    fs::path path_;
};

void write_u16(std::ostream& output, std::uint16_t value) {
    const std::array<unsigned char, 2> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU)};
    output.write(reinterpret_cast<const char*>(bytes.data()),
                 static_cast<std::streamsize>(bytes.size()));
}

void write_u32(std::ostream& output, std::uint32_t value) {
    const std::array<unsigned char, 4> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU),
        static_cast<unsigned char>((value >> 16U) & 0xffU),
        static_cast<unsigned char>((value >> 24U) & 0xffU)};
    output.write(reinterpret_cast<const char*>(bytes.data()),
                 static_cast<std::streamsize>(bytes.size()));
}

void write_fixture(const fs::path& path, std::uint64_t target_bytes,
                   std::uint32_t sample_rate, std::uint16_t channels,
                   std::uint32_t frames, std::uint8_t salt) {
    constexpr std::uint16_t bits_per_sample = 32U;
    const std::uint16_t block_align = static_cast<std::uint16_t>(channels * 4U);
    const std::uint64_t data_bytes =
        static_cast<std::uint64_t>(frames) * block_align;
    constexpr std::uint64_t fixed_bytes = 52U;
    require(target_bytes >= fixed_bytes + data_bytes,
            "requested WAV fixture is too small for its audio payload");
    const std::uint64_t junk_bytes = target_bytes - fixed_bytes - data_bytes;
    require((junk_bytes & 1U) == 0U && junk_bytes <= UINT32_MAX &&
                data_bytes <= UINT32_MAX && target_bytes - 8U <= UINT32_MAX,
            "requested WAV fixture exceeds RIFF chunk limits");

    std::ofstream output(path, std::ios::binary | std::ios::trunc);
    if (!output) throw std::runtime_error("could not create generated WAV fixture");
    output.write("RIFF", 4);
    write_u32(output, static_cast<std::uint32_t>(target_bytes - 8U));
    output.write("WAVE", 4);
    output.write("JUNK", 4);
    write_u32(output, static_cast<std::uint32_t>(junk_bytes));

    std::array<char, 64U * 1024U> junk_block{};
    junk_block.fill(static_cast<char>(0x31U + (salt % 79U)));
    for (std::uint64_t left = junk_bytes; left != 0U;) {
        const auto count = static_cast<std::size_t>(
            std::min<std::uint64_t>(left, junk_block.size()));
        output.write(junk_block.data(), static_cast<std::streamsize>(count));
        left -= count;
    }

    output.write("fmt ", 4);
    write_u32(output, 16U);
    write_u16(output, 3U); // IEEE float
    write_u16(output, channels);
    write_u32(output, sample_rate);
    write_u32(output, sample_rate * block_align);
    write_u16(output, block_align);
    write_u16(output, bits_per_sample);

    output.write("data", 4);
    write_u32(output, static_cast<std::uint32_t>(data_bytes));
    constexpr std::uint32_t sample_bits = std::bit_cast<std::uint32_t>(0.125F);
    std::array<unsigned char, 64U * 1024U> audio_block{};
    for (std::size_t offset = 0; offset < audio_block.size(); offset += 4U) {
        audio_block[offset] = static_cast<unsigned char>(sample_bits & 0xffU);
        audio_block[offset + 1U] =
            static_cast<unsigned char>((sample_bits >> 8U) & 0xffU);
        audio_block[offset + 2U] =
            static_cast<unsigned char>((sample_bits >> 16U) & 0xffU);
        audio_block[offset + 3U] =
            static_cast<unsigned char>((sample_bits >> 24U) & 0xffU);
    }
    for (std::uint64_t left = data_bytes; left != 0U;) {
        const auto count = static_cast<std::size_t>(
            std::min<std::uint64_t>(left, audio_block.size()));
        output.write(reinterpret_cast<const char*>(audio_block.data()),
                     static_cast<std::streamsize>(count));
        left -= count;
    }
    output.flush();
    if (!output) throw std::runtime_error("could not finish generated WAV fixture");
}

void write_small_library(const fs::path& root, std::size_t count) {
    const auto user_root = root / "user";
    const auto factory_root = root / "factory";
    fs::create_directories(user_root);
    fs::create_directories(factory_root);
    for (std::size_t index = 0U; index < count; ++index) {
        const auto name = "generated-" + std::to_string(index) + ".wav";
        write_fixture(user_root / name, 256U * kKiB, 48000U, 1U, 256U,
                      static_cast<std::uint8_t>(index));
    }
}

[[nodiscard]] std::optional<std::uint64_t> current_rss_bytes() {
#if defined(_WIN32)
    PROCESS_MEMORY_COUNTERS counters{};
    counters.cb = sizeof(counters);
    if (GetProcessMemoryInfo(GetCurrentProcess(), &counters,
                             sizeof(counters)) != 0) {
        return static_cast<std::uint64_t>(counters.WorkingSetSize);
    }
    return std::nullopt;
#elif defined(__linux__)
    const int fd = ::open("/proc/self/statm", O_RDONLY | O_CLOEXEC);
    if (fd < 0) return std::nullopt;
    char status[128]{};
    const auto length = ::read(fd, status, sizeof(status) - 1U);
    (void)::close(fd);
    if (length <= 0) return std::nullopt;
    unsigned long long virtual_pages = 0U;
    unsigned long long resident_pages = 0U;
    if (std::sscanf(status, "%llu %llu", &virtual_pages, &resident_pages) != 2) {
        return std::nullopt;
    }
    const auto page_bytes = ::sysconf(_SC_PAGESIZE);
    if (page_bytes <= 0) return std::nullopt;
    return static_cast<std::uint64_t>(resident_pages) *
           static_cast<std::uint64_t>(page_bytes);
#else
    return std::nullopt;
#endif
}

[[nodiscard]] std::optional<double> current_thread_cpu_ms() {
#if defined(_WIN32)
    FILETIME created{};
    FILETIME exited{};
    FILETIME kernel{};
    FILETIME user{};
    if (GetThreadTimes(GetCurrentThread(), &created, &exited, &kernel, &user) == 0) {
        return std::nullopt;
    }
    const auto to_ticks = [](const FILETIME value) {
        ULARGE_INTEGER ticks{};
        ticks.LowPart = value.dwLowDateTime;
        ticks.HighPart = value.dwHighDateTime;
        return ticks.QuadPart;
    };
    return static_cast<double>(to_ticks(kernel) + to_ticks(user)) / 10000.0;
#elif defined(__linux__)
    timespec value{};
    if (::clock_gettime(CLOCK_THREAD_CPUTIME_ID, &value) != 0) {
        return std::nullopt;
    }
    return static_cast<double>(value.tv_sec) * 1000.0 +
           static_cast<double>(value.tv_nsec) / 1000000.0;
#else
    return std::nullopt;
#endif
}

struct RssObservation final {
    std::optional<std::uint64_t> baseline;
    std::optional<std::uint64_t> peak;
    std::optional<std::uint64_t> growth;
};

class PeakRssSampler final {
public:
    PeakRssSampler() : baseline_(current_rss_bytes()) {
        if (!baseline_) return;
        peak_.store(*baseline_, std::memory_order_relaxed);
        worker_ = std::thread([this] {
            while (!stopping_.load(std::memory_order_relaxed)) {
                sample();
                std::this_thread::sleep_for(std::chrono::milliseconds(1));
            }
            sample();
        });
    }

    ~PeakRssSampler() { (void)stop(); }
    PeakRssSampler(const PeakRssSampler&) = delete;
    PeakRssSampler& operator=(const PeakRssSampler&) = delete;

    [[nodiscard]] RssObservation stop() {
        if (stopped_) return result_;
        stopped_ = true;
        if (!baseline_) return {};
        sample();
        stopping_.store(true, std::memory_order_relaxed);
        if (worker_.joinable()) worker_.join();
        const auto peak = peak_.load(std::memory_order_relaxed);
        result_ = {*baseline_, peak,
                   peak > *baseline_ ? peak - *baseline_ : 0U};
        return result_;
    }

private:
    void sample() noexcept {
        const auto current = current_rss_bytes();
        if (!current) return;
        auto seen = peak_.load(std::memory_order_relaxed);
        while (seen < *current &&
               !peak_.compare_exchange_weak(seen, *current,
                   std::memory_order_relaxed, std::memory_order_relaxed)) {}
    }

    std::optional<std::uint64_t> baseline_;
    std::atomic<std::uint64_t> peak_{0U};
    std::atomic<bool> stopping_{false};
    std::thread worker_;
    bool stopped_ = false;
    RssObservation result_;
};

struct Measurement final {
    std::size_t iterations = 0U;
    double wall_total_ms = 0.0;
    std::optional<double> cpu_total_ms;
    RssObservation rss;
};

template <class Operation>
[[nodiscard]] Measurement measure(std::size_t iterations, Operation&& operation) {
    PeakRssSampler sampler;
    const auto cpu_start = current_thread_cpu_ms();
    const auto wall_start = Clock::now();
    for (std::size_t index = 0U; index < iterations; ++index) operation(index);
    const auto wall_end = Clock::now();
    const auto cpu_end = current_thread_cpu_ms();
    const auto rss = sampler.stop();
    Measurement result;
    result.iterations = iterations;
    result.wall_total_ms = std::chrono::duration<double, std::milli>(
        wall_end - wall_start).count();
    if (cpu_start && cpu_end) result.cpu_total_ms = *cpu_end - *cpu_start;
    result.rss = rss;
    return result;
}

void print_metric(const std::string& label, const Measurement& result) {
    std::cout << "METRIC " << label << " iterations=" << result.iterations
              << " wall_ms_total=" << std::fixed << std::setprecision(3)
              << result.wall_total_ms << " wall_ms_per_op="
              << result.wall_total_ms / static_cast<double>(result.iterations);
    if (result.cpu_total_ms) {
        std::cout << " thread_cpu_ms_total=" << *result.cpu_total_ms
                  << " thread_cpu_ms_per_op="
                  << *result.cpu_total_ms / static_cast<double>(result.iterations);
    } else {
        std::cout << " thread_cpu_ms=unavailable";
    }
    if (result.rss.baseline && result.rss.peak && result.rss.growth) {
        std::cout << " rss_baseline_bytes=" << *result.rss.baseline
                  << " rss_peak_bytes=" << *result.rss.peak
                  << " rss_growth_bytes=" << *result.rss.growth;
    } else {
        std::cout << " sampled_rss=unavailable";
    }
    std::cout << '\n';
}

[[nodiscard]] CabinetIrLibraryScan scan(const fs::path& root,
                                        std::size_t expected_count) {
    const auto result = tabletfx::audio::scan_cabinet_ir_library(
        root / "user", root / "factory");
    require(result.complete, "generated Cabinet IR library scan was incomplete");
    require(result.entries.size() == expected_count,
            "generated Cabinet IR library scan returned the wrong entry count");
    return result;
}

void verify_persistent_index(const fs::path& root, std::size_t expected_count,
                             const fs::path& index_path) {
    CabinetIrLibraryScan loaded;
    std::string error;
    require(tabletfx::audio::load_cabinet_ir_library_index(
                index_path, loaded, error),
            "Cabinet IR persistent index could not be loaded");
    require(loaded.complete && loaded.from_persistent_cache &&
                loaded.entries.size() == expected_count &&
                loaded.user_collection_root == root / "user",
            "Cabinet IR persistent index did not preserve its metadata");
}

void verify_packaged_asset(const CabinetIrLibraryScan& snapshot,
                           const fs::path& asset_root,
                           bool expected_reuse) {
    require(!snapshot.entries.empty(), "Cabinet IR package needs an entry");
    const auto result = tabletfx::audio::package_cabinet_ir_library_asset(
        snapshot, snapshot.entries.front(), asset_root);
    require(result.committed && result.reused_existing == expected_reuse &&
                result.asset.kind ==
                    tabletfx::audio::preset::AssetKind::impulse_response &&
                result.asset.sha256 == snapshot.entries.front().sha256 &&
                result.asset.relative_path ==
                    "cabinet-ir/" + result.asset.sha256 + ".wav",
            "Cabinet IR content-addressed package result was invalid");
}

void benchmark_library(const fs::path& root, std::size_t count,
                       const std::string& label) {
    const std::size_t iterations = count <= 1U ? 20U :
                                   count <= 8U ? 8U :
                                   count <= 32U ? 4U : 3U;
    const auto scan_measurement = measure(iterations, [&](std::size_t) {
        (void)scan(root, count);
    });
    print_metric(label + ".scan_hash_decode", scan_measurement);

    const auto index_path = root / "cabinet-index.json";
    CabinetIrLibraryScan last_good;
    const auto refresh_measurement = measure(iterations, [&](std::size_t) {
        const auto refreshed =
            tabletfx::audio::refresh_cabinet_ir_library_index(
                index_path, root / "user", root / "factory", last_good);
        require(refreshed.committed && refreshed.snapshot.entries.size() == count,
                "Cabinet IR persistent index refresh failed");
    });
    print_metric(label + ".index_refresh", refresh_measurement);
    verify_persistent_index(root, count, index_path);

    const auto load_iterations = count >= 128U ? 50U : 100U;
    const auto load_measurement = measure(load_iterations, [&](std::size_t) {
        verify_persistent_index(root, count, index_path);
    });
    print_metric(label + ".index_load", load_measurement);
}

void run_smoke(const fs::path& root) {
    const auto user_root = root / "user";
    const auto factory_root = root / "factory";
    fs::create_directories(user_root);
    fs::create_directories(factory_root);
    const auto maximum_path = user_root / "generated-maximum.wav";
    write_fixture(maximum_path, kMaximumWavBytes, 192000U, 2U,
                  384000U, 193U);
    const auto snapshot = scan(root, 1U);
    require(snapshot.entries.front().byte_length == kMaximumWavBytes &&
                snapshot.entries.front().sample_rate == 192000U &&
                snapshot.entries.front().channels == 2U &&
                snapshot.entries.front().frames == 384000U,
            "maximum-size Cabinet IR fixture did not decode as expected");

    const auto index_path = root / "smoke-index.json";
    const auto refreshed = tabletfx::audio::refresh_cabinet_ir_library_index(
        index_path, user_root, factory_root, CabinetIrLibraryScan{});
    require(refreshed.committed && refreshed.snapshot.entries.size() == 1U,
            "Cabinet IR smoke index refresh failed");
    verify_persistent_index(root, 1U, index_path);

    const auto asset_root = root / "smoke-assets";
    verify_packaged_asset(snapshot, asset_root, false);
    verify_packaged_asset(snapshot, asset_root, true);
}

void run_benchmark(const fs::path& root) {
    for (const auto count : {1U, 8U, 32U, 128U}) {
        const auto scenario = root / ("library-" + std::to_string(count));
        write_small_library(scenario, count);
        benchmark_library(scenario, count,
                          "library_" + std::to_string(count) +
                              "_entries_" + std::to_string(count * 256U) + "KiB");
    }

    const auto maximum_root = root / "maximum-file";
    fs::create_directories(maximum_root / "user");
    fs::create_directories(maximum_root / "factory");
    write_fixture(maximum_root / "user" / "generated-maximum.wav",
                  kMaximumWavBytes, 192000U, 2U, 384000U, 193U);
    benchmark_library(maximum_root, 1U, "maximum_file_16MiB_2s_192k_stereo");

    const auto full_audio = scan(maximum_root, 1U);
    const auto new_package_measurement = measure(3U, [&](std::size_t index) {
        verify_packaged_asset(full_audio,
            root / ("package-create-" + std::to_string(index)), false);
    });
    print_metric("maximum_file.package_create", new_package_measurement);

    const auto reuse_root = root / "package-reuse";
    verify_packaged_asset(full_audio, reuse_root, false);
    const auto reuse_measurement = measure(3U, [&](std::size_t) {
        verify_packaged_asset(full_audio, reuse_root, true);
    });
    print_metric("maximum_file.package_reuse", reuse_measurement);
}

} // namespace

int main(int argc, char** argv) {
    try {
        const bool smoke = argc == 2 && std::string_view(argv[1]) == "--smoke";
        const bool run = argc == 2 && std::string_view(argv[1]) == "--run";
        if (!smoke && !run) {
            std::cerr << "usage: tabletfx_cabinet_ir_library_bench --smoke|--run\n";
            return 2;
        }
        TemporaryDirectory temporary;
        if (smoke) {
            run_smoke(temporary.path());
            std::cout << "CABINET_IR_LIBRARY_BENCH_SMOKE_OK\n";
        } else {
            std::cout << "Cabinet IR library benchmark: generated local WAV fixtures;"
                         " page-cache-warm repeated control-path operations\n";
            std::cout << "limits: 16 MiB/file, 128 entries, 512 MiB scanned bytes;"
                         " aggregate 32 MiB stress case\n";
            run_benchmark(temporary.path());
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Cabinet IR library benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
