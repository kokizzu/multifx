#include "tabletfx/nam/model_runtime.hpp"

#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(__linux__)
#include <unistd.h>
#endif

namespace {

constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kWarmupBlocks = 1000U;
constexpr std::size_t kMeasuredBlocks = 5000U;
constexpr double kSampleRate = 48000.0;
constexpr double kBlockDeadlineMs =
    1000.0 * static_cast<double>(kBlockFrames) / kSampleRate;

[[nodiscard]] std::uint64_t resident_bytes() {
#if defined(__linux__)
    std::ifstream status("/proc/self/statm");
    std::uint64_t total_pages = 0U;
    std::uint64_t resident_pages = 0U;
    if (!(status >> total_pages >> resident_pages)) {
        return 0U;
    }
    (void)total_pages;
    const long page_size = sysconf(_SC_PAGESIZE);
    return page_size > 0
        ? resident_pages * static_cast<std::uint64_t>(page_size)
        : 0U;
#else
    return 0U;
#endif
}

[[nodiscard]] double percentile(std::vector<double>& sorted,
                                double fraction) {
    const std::size_t index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

} // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: tabletfx_nam_model_runtime_bench <model.nam> <guitar-di.wav>\n";
        return 2;
    }

    try {
        const auto rss_before = resident_bytes();
        const auto load_start = std::chrono::steady_clock::now();
        tabletfx::nam::ModelRuntimeOptions options;
        options.sample_rate_hz = kSampleRate;
        options.max_block_frames = kBlockFrames;
        auto amp = tabletfx::nam::NamAmpModel::load_file(argv[1], options);
        const auto load_end = std::chrono::steady_clock::now();
        const auto rss_after_model = resident_bytes();
        const auto model_load_ms = std::chrono::duration<double, std::milli>(
            load_end - load_start).count();

        const auto guitar = tabletfx::read_wav(argv[2]);
        if (guitar.sample_rate != static_cast<std::uint32_t>(kSampleRate) ||
            guitar.channels != 2U || guitar.frames() <= kBlockFrames) {
            throw std::runtime_error(
                "benchmark fixture must be 48 kHz stereo prerecorded guitar DI");
        }
        const auto rss_after_audio = resident_bytes();

        std::array<float, kBlockFrames * 2U> block{};
        const std::size_t source_frames = guitar.frames() - kBlockFrames;
        const auto process_block = [&](std::size_t block_index) {
            const std::size_t frame = (block_index * kBlockFrames) % source_frames;
            const std::size_t offset = frame * guitar.channels;
            std::copy_n(guitar.interleaved.data() + offset,
                        block.size(), block.data());
            const auto start = std::chrono::steady_clock::now();
            amp.process(block, 2U);
            const auto end = std::chrono::steady_clock::now();
            if (amp.processing_failed()) {
                throw std::runtime_error("NAM model reported a processing failure");
            }
            return std::chrono::duration<double, std::milli>(end - start).count();
        };

        for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
            (void)process_block(index);
        }
        std::vector<double> durations;
        durations.reserve(kMeasuredBlocks);
        for (std::size_t index = 0U; index < kMeasuredBlocks; ++index) {
            durations.push_back(process_block(kWarmupBlocks + index));
        }
        std::sort(durations.begin(), durations.end());
        const std::size_t deadline_misses = static_cast<std::size_t>(
            std::count_if(durations.begin(), durations.end(),
                          [](double milliseconds) {
                              return milliseconds >= kBlockDeadlineMs;
                          }));
        const double mean_ms = std::accumulate(
            durations.begin(), durations.end(), 0.0) /
            static_cast<double>(durations.size());

        std::cout << std::fixed << std::setprecision(4)
                  << "model=" << argv[1] << '\n'
                  << "model_architecture=" << amp.inspection().architecture_name << '\n'
                  << "sample_rate_hz=" << kSampleRate << '\n'
                  << "block_frames=" << kBlockFrames << '\n'
                  << "deadline_ms=" << kBlockDeadlineMs << '\n'
                  << "warmup_blocks=" << kWarmupBlocks << '\n'
                  << "measured_blocks=" << kMeasuredBlocks << '\n'
                  << "model_load_and_prewarm_ms=" << model_load_ms << '\n'
                  << "weight_count=" << amp.inspection().weight_count << '\n'
                  << "weight_payload_lower_bound_bytes="
                  << amp.model_weight_payload_bytes() << '\n'
                  << "wrapper_scratch_bytes=" << amp.scratch_bytes() << '\n'
                  << "reported_memory_lower_bound_bytes=" << amp.memory_bytes() << '\n'
                  << "process_rss_before_bytes=" << rss_before << '\n'
                  << "process_rss_after_model_load_bytes=" << rss_after_model << '\n'
                  << "process_rss_after_audio_load_bytes=" << rss_after_audio << '\n'
                  << "input_fixture=" << argv[2] << '\n'
                  << "weights_hash_verified="
                  << (amp.weights_hash_verified() ? "true" : "false") << '\n'
                  << "processing_use_percent_p50="
                  << 100.0 * percentile(durations, 0.50) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p95="
                  << 100.0 * percentile(durations, 0.95) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p99="
                  << 100.0 * percentile(durations, 0.99) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p999="
                  << 100.0 * percentile(durations, 0.999) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_max="
                  << 100.0 * durations.back() / kBlockDeadlineMs << '\n'
                  << "mean_callback_ms=" << mean_ms << '\n'
                  << "deadline_misses=" << deadline_misses << '\n';
        if (rss_before == 0U || rss_after_model == 0U || rss_after_audio == 0U) {
            std::cout << "process_rss_note=unavailable on this platform\n";
        } else {
            std::cout << "process_rss_model_delta_bytes="
                      << (rss_after_model > rss_before
                              ? rss_after_model - rss_before : 0U) << '\n';
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "NAM runtime benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
