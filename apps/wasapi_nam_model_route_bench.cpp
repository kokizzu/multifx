#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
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
#include <string>
#include <stdexcept>
#include <string_view>
#include <vector>

#if defined(__linux__)
#include <unistd.h>
#endif

namespace {

constexpr std::uint32_t kSampleRateHz = 48000U;
constexpr std::uint32_t kBlockFrames = 128U;
constexpr std::size_t kWarmupBlocks = 1000U;
constexpr std::size_t kMeasuredBlocks = 5000U;
constexpr double kBlockBudgetMs =
    1000.0 * static_cast<double>(kBlockFrames) / kSampleRateHz;

[[nodiscard]] std::uint64_t resident_bytes() {
#if defined(__linux__)
    std::ifstream status("/proc/self/statm");
    std::uint64_t total_pages = 0U;
    std::uint64_t resident_pages = 0U;
    if (!(status >> total_pages >> resident_pages)) return 0U;
    (void)total_pages;
    const long page_size = sysconf(_SC_PAGESIZE);
    return page_size > 0
        ? resident_pages * static_cast<std::uint64_t>(page_size)
        : 0U;
#else
    return 0U;
#endif
}

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double fraction) {
    const auto rank = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size())));
    const auto index = rank == 0U ? 0U : rank - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

void benchmark_route(const tabletfx::audio::WasapiLiveEffectId effect,
                     const std::string_view name,
                     const std::filesystem::path& model_path,
                     const tabletfx::AudioBuffer& guitar) {
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const std::uint64_t rss_before_prepare = resident_bytes();
    WasapiLiveEffectProcessor processor(effect);
    if (!processor.supported()) {
        throw std::runtime_error("selected WASAPI route is unsupported");
    }
    if (effect == tabletfx::audio::WasapiLiveEffectId::nam_amp &&
        !processor.configure_nam_model_path(model_path.string())) {
        throw std::runtime_error("NAM model path was rejected");
    }
    const auto prepare_start = std::chrono::steady_clock::now();
    if (!processor.configure_runtime(
            WasapiRuntimeInfo{kSampleRateHz, kBlockFrames, 2U, 2U}) ||
        !processor.ready()) {
        throw std::runtime_error("WASAPI processor preparation failed");
    }
    const auto prepare_end = std::chrono::steady_clock::now();
    const std::uint64_t rss_after_prepare = resident_bytes();

    constexpr std::size_t kSamples = kBlockFrames * 2U;
    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::vector<double> durations;
    durations.reserve(kMeasuredBlocks);
    const std::size_t source_frames = guitar.frames() - kBlockFrames;
    const auto process_block = [&](const std::size_t index) {
        const std::size_t frame = (index * kBlockFrames) % source_frames;
        std::copy_n(guitar.interleaved.data() + frame * guitar.channels,
                    kSamples, input.data());
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, kBlockFrames);
        const auto end = std::chrono::steady_clock::now();
        if (processor.callback_failed()) {
            throw std::runtime_error("WASAPI processor callback failed");
        }
        for (const float sample : output) {
            if (!std::isfinite(sample)) {
                throw std::runtime_error("WASAPI callback produced non-finite audio");
            }
        }
        return std::chrono::duration<double, std::milli>(end - start).count();
    };

    for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
        (void)process_block(index);
    }
    for (std::size_t index = 0U; index < kMeasuredBlocks; ++index) {
        durations.push_back(process_block(kWarmupBlocks + index));
    }
    std::sort(durations.begin(), durations.end());
    const std::size_t misses = static_cast<std::size_t>(std::count_if(
        durations.begin(), durations.end(), [](const double milliseconds) {
            return milliseconds >= kBlockBudgetMs;
        }));
    const auto budget_percent = [&](const double fraction) {
        return 100.0 * percentile(durations, fraction) / kBlockBudgetMs;
    };
    const std::size_t object_bytes = sizeof(processor);
    const std::size_t model_bytes = processor.nam_model_memory_bytes();
    const std::size_t pitch_bytes = processor.pre_pedal_pitch_memory_bytes();
    const std::size_t output_eq_bytes =
        processor.global_output_eq_memory_bytes();

    std::cout << "route=" << name << '\n'
              << "sample_rate_hz=" << kSampleRateHz << '\n'
              << "block_frames=" << kBlockFrames << '\n'
              << "callback_budget_ms=" << kBlockBudgetMs << '\n'
              << "runtime_prepare_ms="
              << std::chrono::duration<double, std::milli>(
                     prepare_end - prepare_start).count() << '\n'
              << "processor_object_bytes=" << object_bytes << '\n'
              << "nam_model_memory_lower_bound_bytes=" << model_bytes << '\n'
              << "pre_pedal_pitch_memory_bytes=" << pitch_bytes << '\n'
              << "global_output_eq_memory_bytes=" << output_eq_bytes << '\n'
              << "known_route_memory_lower_bound_bytes="
              << object_bytes + model_bytes + pitch_bytes + output_eq_bytes << '\n'
              << "runtime_prepare_rss_delta_bytes="
              << (rss_after_prepare >= rss_before_prepare
                      ? rss_after_prepare - rss_before_prepare
                      : 0U)
              << '\n'
              << "algorithmic_latency_samples=0\n"
              << "callback_budget_use_percent_p50="
              << budget_percent(0.50) << '\n'
              << "callback_budget_use_percent_p95="
              << budget_percent(0.95) << '\n'
              << "callback_budget_use_percent_p99="
              << budget_percent(0.99) << '\n'
              << "callback_budget_use_percent_p999="
              << budget_percent(0.999) << '\n'
              << "callback_budget_use_percent_max="
              << budget_percent(1.0) << '\n'
              << "deadline_misses=" << misses << '\n'
              << "memory_note=known lower bound; NAM Core activation/history and allocator overhead are excluded; RSS delta is process-wide\n";
}

} // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: tabletfx_wasapi_nam_model_route_bench "
                     "<model.nam> <guitar-di.wav>\n";
        return 2;
    }
    try {
        const auto guitar = tabletfx::read_wav(argv[2]);
        if (guitar.sample_rate != kSampleRateHz || guitar.channels != 2U ||
            guitar.frames() <= kBlockFrames) {
            throw std::runtime_error(
                "benchmark fixture must be 48 kHz stereo prerecorded guitar DI");
        }
        std::cout << std::fixed << std::setprecision(6);
        benchmark_route(tabletfx::audio::WasapiLiveEffectId::peak_limiter,
                        "peak-limiter-baseline", argv[1], guitar);
        benchmark_route(tabletfx::audio::WasapiLiveEffectId::nam_amp,
                        "nam-model-route", argv[1], guitar);
    } catch (const std::exception& error) {
        std::cerr << "WASAPI NAM route benchmark failed: " << error.what()
                  << '\n';
        return 1;
    }
    return 0;
}
