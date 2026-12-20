#include "tabletfx/nam/model_library.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <optional>
#include <stdexcept>
#include <string>
#include <system_error>
#include <thread>
#include <utility>
#include <vector>

#if defined(_WIN32)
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

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto base = fs::temp_directory_path();
        for (std::uint32_t attempt = 0U; attempt < 64U; ++attempt) {
            const auto stamp = Clock::now().time_since_epoch().count();
            const auto candidate = base /
                ("multifx-nam-pack-bench-" + std::to_string(stamp) + "-" +
                 std::to_string(attempt));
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
    const int status_fd = ::open("/proc/self/statm", O_RDONLY | O_CLOEXEC);
    if (status_fd < 0) return std::nullopt;
    char status[128]{};
    const auto length = ::read(status_fd, status, sizeof(status) - 1U);
    (void)::close(status_fd);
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

struct RssObservation final {
    std::optional<std::uint64_t> baseline_bytes;
    std::optional<std::uint64_t> peak_bytes;
    std::optional<std::uint64_t> growth_bytes;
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
        if (stopped_) return growth_;
        stopped_ = true;
        if (!baseline_) return {};
        sample();
        stopping_.store(true, std::memory_order_relaxed);
        if (worker_.joinable()) worker_.join();
        const auto maximum = peak_.load(std::memory_order_relaxed);
        growth_ = RssObservation{
            baseline_, maximum,
            maximum > *baseline_ ? maximum - *baseline_ : 0U};
        return growth_;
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
    RssObservation growth_;
};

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
    const auto value = std::clock();
    if (value == static_cast<std::clock_t>(-1)) return std::nullopt;
    return 1000.0 * static_cast<double>(value) / CLOCKS_PER_SEC;
#endif
}

struct Sample final {
    double wall_ms = 0.0;
    double operation_thread_cpu_ms = 0.0;
    double operation_thread_cpu_pct_of_wall = 0.0;
    RssObservation rss;
};

template <typename Operation>
[[nodiscard]] Sample measure(Operation&& operation) {
    PeakRssSampler memory;
    const auto wall_start = Clock::now();
    const auto cpu_start = current_thread_cpu_ms();
    operation();
    const auto cpu_end = current_thread_cpu_ms();
    const auto wall_end = Clock::now();
    Sample sample;
    sample.wall_ms = std::chrono::duration<double, std::milli>(
        wall_end - wall_start).count();
    if (cpu_start && cpu_end && *cpu_end >= *cpu_start) {
        sample.operation_thread_cpu_ms = *cpu_end - *cpu_start;
        sample.operation_thread_cpu_pct_of_wall = sample.wall_ms > 0.0
            ? 100.0 * sample.operation_thread_cpu_ms / sample.wall_ms
            : 0.0;
    }
    sample.rss = memory.stop();
    return sample;
}

[[nodiscard]] std::string read_fixture(const fs::path& fixture) {
    std::ifstream input(fixture, std::ios::binary);
    if (!input) throw std::runtime_error("local A2 fixture could not be opened");
    return std::string(std::istreambuf_iterator<char>(input),
                       std::istreambuf_iterator<char>());
}

[[nodiscard]] std::vector<tabletfx::nam::UserNamModelPackSource> make_sources(
    const fs::path& root, const fs::path& fixture, const std::size_t count) {
    const auto text = read_fixture(fixture);
    const std::string marker = "\"year\": 2026";
    const auto marker_at = text.find(marker);
    if (marker_at == std::string::npos) {
        throw std::runtime_error("local A2 fixture metadata marker changed");
    }
    const auto source_root = root / "sources";
    fs::create_directories(source_root);
    std::vector<tabletfx::nam::UserNamModelPackSource> sources;
    sources.reserve(count);
    for (std::size_t index = 0U; index < count; ++index) {
        const auto year = 2026U - static_cast<unsigned int>(index);
        auto model_text = text;
        model_text.replace(marker_at, marker.size(),
                           "\"year\": " + std::to_string(year));
        const auto source = source_root /
            ("local-a2-" + std::to_string(index) + ".nam");
        std::ofstream output(source, std::ios::binary);
        output.write(model_text.data(),
                     static_cast<std::streamsize>(model_text.size()));
        output.close();
        if (!output) throw std::runtime_error("local benchmark fixture could not be written");
        sources.push_back({source, "Local A2 benchmark " + std::to_string(index), {}});
    }
    return sources;
}

[[nodiscard]] double median(std::vector<double> values) {
    if (values.empty()) return 0.0;
    std::sort(values.begin(), values.end());
    const auto middle = values.size() / 2U;
    if (values.size() % 2U != 0U) return values[middle];
    return 0.5 * (values[middle - 1U] + values[middle]);
}

[[nodiscard]] std::uint64_t median(std::vector<std::uint64_t> values) {
    if (values.empty()) return 0U;
    std::sort(values.begin(), values.end());
    return values[values.size() / 2U];
}

void print_summary(const std::size_t model_count,
                   const std::vector<Sample>& import_samples,
                   const std::vector<Sample>& scan_samples) {
    const auto print_operation = [model_count](const char* name,
                                                const std::vector<Sample>& samples) {
        std::vector<double> wall;
        std::vector<double> cpu;
        std::vector<double> cpu_pct;
        std::vector<std::uint64_t> rss_peak;
        std::vector<std::uint64_t> rss_growth;
        for (const auto& sample : samples) {
            wall.push_back(sample.wall_ms);
            cpu.push_back(sample.operation_thread_cpu_ms);
            cpu_pct.push_back(sample.operation_thread_cpu_pct_of_wall);
            if (sample.rss.peak_bytes) rss_peak.push_back(*sample.rss.peak_bytes);
            if (sample.rss.growth_bytes) rss_growth.push_back(*sample.rss.growth_bytes);
        }
        std::cout << std::fixed << std::setprecision(3)
                  << "operation=" << name
                  << " model_count=" << model_count
                  << " repetitions=" << samples.size()
                  << " median_wall_ms=" << median(std::move(wall))
                  << " median_operation_thread_cpu_ms=" << median(std::move(cpu))
                  << " median_operation_thread_cpu_pct_of_wall="
                  << median(std::move(cpu_pct))
                  << " median_sampled_process_rss_peak_bytes=";
        if (rss_peak.empty()) std::cout << "unavailable";
        else std::cout << median(std::move(rss_peak));
        std::cout << " max_sampled_rss_growth_bytes=";
        if (rss_growth.empty()) std::cout << "unavailable";
        else std::cout << *std::max_element(rss_growth.begin(), rss_growth.end());
        std::cout << '\n';
    };
    print_operation("import", import_samples);
    print_operation("complete_scan", scan_samples);
}

void run_scenario(const fs::path& root, const fs::path& fixture,
                  const std::size_t model_count, const std::size_t repetitions) {
    const auto sources = make_sources(root, fixture, model_count);
    std::vector<Sample> import_samples;
    std::vector<Sample> scan_samples;
    import_samples.reserve(repetitions);
    scan_samples.reserve(repetitions);
    for (std::size_t repetition = 0U; repetition < repetitions; ++repetition) {
        const auto library = root /
            ("library-" + std::to_string(model_count) + "-" +
             std::to_string(repetition));
        tabletfx::nam::UserNamModelPackImportResult imported;
        import_samples.push_back(measure([&] {
            imported = tabletfx::nam::import_user_nam_model_pack(library, sources);
        }));
        if (!imported.committed || imported.pack.entries.size() != model_count) {
            throw std::runtime_error("benchmark pack import failed: " + imported.error);
        }
        tabletfx::nam::UserNamModelPackRefreshResult scanned;
        scan_samples.push_back(measure([&] {
            scanned = tabletfx::nam::scan_user_nam_model_packs(library);
        }));
        if (!scanned.committed || !scanned.snapshot.complete ||
            scanned.snapshot.packs.size() != 1U ||
            scanned.snapshot.packs.front().entries.size() != model_count) {
            throw std::runtime_error("benchmark complete pack scan failed: " +
                                     scanned.error);
        }
    }
    print_summary(model_count, import_samples, scan_samples);
}

} // namespace

int main(int argc, char** argv) {
    try {
        bool smoke = false;
        std::size_t selected_count = 0U;
        fs::path fixture = fs::path(TABLETFX_SOURCE_DIR) /
            "third_party/NeuralAmpModelerCore/example_models/A2.nam";
        for (int index = 1; index < argc; ++index) {
            const std::string option(argv[index]);
            if (option == "--smoke") {
                smoke = true;
            } else if (option == "--models" && index + 1 < argc) {
                selected_count = static_cast<std::size_t>(
                    std::stoul(argv[++index]));
                if (selected_count == 0U || selected_count > 8U) {
                    std::cerr << "model count must be in the range 1..8\n";
                    return 2;
                }
            } else if (option == "--fixture" && index + 1 < argc) {
                fixture = argv[++index];
            } else {
                std::cerr << "usage: nam_model_library_pack_bench "
                             "[--smoke | --models COUNT] [--fixture FILE]\n";
                return 2;
            }
        }
        if (smoke && selected_count != 0U) {
            std::cerr << "--smoke and --models cannot be combined\n";
            return 2;
        }
        TemporaryDirectory temporary;
        if (!fs::is_regular_file(fixture)) {
            throw std::runtime_error("repository-local NAM Core A2 fixture is missing");
        }
        const auto fixture_bytes = fs::file_size(fixture);
        std::cout << "benchmark=nam_pack_control_path"
                  << " host="
#if defined(_WIN32)
                  << "windows";
#elif defined(__linux__)
                  << "linux";
#else
                  << "other";
#endif
        std::cout << " fixture_bytes=" << fixture_bytes
                  << " audio_callback_dsp_pct=0"
                  << " rss_sampling_interval_ms=1\n";
        if (smoke) {
            run_scenario(temporary.path(), fixture, 1U, 1U);
            std::cout << "smoke=passed\n";
            return 0;
        }
        if (selected_count != 0U) {
            run_scenario(temporary.path(), fixture, selected_count, 3U);
        } else {
            for (const auto model_count : {1U, 2U, 8U}) {
                run_scenario(temporary.path(), fixture, model_count, 3U);
            }
        }
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << "NAM pack resource benchmark failed: " << exception.what()
                  << '\n';
        return 1;
    }
}
