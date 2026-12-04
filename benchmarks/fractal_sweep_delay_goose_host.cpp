#include "fractal_sweep_delay_goose.h"
#include "sweep_delay_cpp_reference.hpp"

#include "tabletfx/effects.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {

constexpr std::int64_t kGooseStateFloats = 51;
constexpr std::size_t kBlockFrames = 128;
constexpr double kPi = 3.14159265358979323846;
constexpr double kTolerance = 0.0001;

std::atomic<bool> g_track_allocations{false};
std::atomic<std::uint64_t> g_allocations{0};

struct Parameters {
    float max_delay_ms = 2000.0F;
    tabletfx::SweepDelayParameters effect{};
};

std::int64_t goose_slice_len(std::size_t size) {
    return static_cast<std::int64_t>(size);
}

std::size_t capacity_frames(float sample_rate, float max_delay_ms) {
    return static_cast<std::size_t>(std::ceil(
               static_cast<double>(sample_rate) * max_delay_ms / 1000.0)) + 1;
}

int goose_init(std::vector<float>& ring,
               std::array<float, static_cast<std::size_t>(kGooseStateFloats)>& state,
               float sample_rate, std::uint16_t channels,
               const Parameters& params) {
    const auto& p = params.effect;
    return tfx_sweep_delay_init(
        {ring.data(), goose_slice_len(ring.size())},
        {state.data(), goose_slice_len(state.size())},
        sample_rate, static_cast<std::int32_t>(channels), params.max_delay_ms,
        p.time_ms, p.feedback, p.mix, p.start_hz, p.stop_hz,
        p.resonance_q, p.rate_hz, static_cast<std::int32_t>(p.waveform),
        p.phase_degrees, static_cast<std::int32_t>(p.filter_type),
        static_cast<std::int32_t>(p.sweep_rate_mode), p.sweep_tempo_bpm,
        static_cast<std::int32_t>(p.sweep_tempo_division));
}

int goose_configure(
    std::array<float, static_cast<std::size_t>(kGooseStateFloats)>& state,
    const tabletfx::SweepDelayParameters& p) {
    return tfx_sweep_delay_configure(
        {state.data(), goose_slice_len(state.size())},
        p.time_ms, p.feedback, p.mix, p.start_hz, p.stop_hz,
        p.resonance_q, p.rate_hz, static_cast<std::int32_t>(p.waveform),
        p.phase_degrees, static_cast<std::int32_t>(p.filter_type),
        static_cast<std::int32_t>(p.sweep_rate_mode), p.sweep_tempo_bpm,
        static_cast<std::int32_t>(p.sweep_tempo_division));
}

void fill_input(std::span<float> output, std::uint16_t channels,
                float sample_rate, std::size_t first_frame) {
    const std::size_t frames = output.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const double t = static_cast<double>(first_frame + frame) / sample_rate;
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const double phase = channel == 0 ? 0.0 : 0.37;
            double value = 0.24 * std::sin(2.0 * kPi * 330.0 * t + phase) +
                           0.11 * std::sin(2.0 * kPi * 997.0 * t + 0.2 + phase) +
                           0.04 * std::cos(2.0 * kPi * 53.0 * t - phase);
            if ((first_frame + frame) % 4093 == 0) value += 0.7;
            output[frame * channels + channel] = static_cast<float>(value);
        }
    }
}

struct ErrorStats {
    double max_abs = 0.0;
    double squared_sum = 0.0;
    std::uint64_t samples = 0;

    void add(float a, float b) {
        const double error = std::abs(static_cast<double>(a) - b);
        max_abs = std::max(max_abs, error);
        squared_sum += error * error;
        ++samples;
    }

    [[nodiscard]] double rms() const {
        return samples == 0 ? 0.0 : std::sqrt(squared_sum / samples);
    }
};

void process_compare_block(tabletfx::SweepDelayCppReference& cpp,
                           tabletfx::SweepDelay& production,
                           std::vector<float>& ring,
                           std::array<float, static_cast<std::size_t>(kGooseStateFloats)>& state,
                           std::span<const float> source,
                           std::uint16_t channels,
                           std::span<float> cpp_block,
                           std::span<float> goose_block,
                           std::span<float> production_block,
                           ErrorStats& stats,
                           ErrorStats& production_stats) {
    std::copy(source.begin(), source.end(), cpp_block.begin());
    std::copy(source.begin(), source.end(), goose_block.begin());
    std::copy(source.begin(), source.end(), production_block.begin());
    cpp.process(cpp_block, channels);
    production.process(production_block, channels);
    const int status = tfx_sweep_delay_process(
        {goose_block.data(), goose_slice_len(goose_block.size())},
        {ring.data(), goose_slice_len(ring.size())},
        {state.data(), goose_slice_len(state.size())});
    if (status != 0) throw std::runtime_error("Goose process returned status " + std::to_string(status));
    for (std::size_t i = 0; i < cpp_block.size(); ++i) {
        stats.add(cpp_block[i], goose_block[i]);
        production_stats.add(cpp_block[i], production_block[i]);
    }
}

ErrorStats compare_frames(std::string_view label, float sample_rate,
                          std::uint16_t channels, const Parameters& params,
                          std::size_t frames, bool change_controls) {
    tabletfx::SweepDelayCppReference cpp(sample_rate, channels,
                                        params.max_delay_ms, params.effect);
    tabletfx::SweepDelay production(sample_rate, channels,
                                    params.max_delay_ms, params.effect);
    const std::size_t capacity = capacity_frames(sample_rate, params.max_delay_ms);
    std::vector<float> ring(capacity * channels, 0.0F);
    std::array<float, static_cast<std::size_t>(kGooseStateFloats)> state{};
    const int init_status = goose_init(ring, state, sample_rate, channels, params);
    if (init_status != 0) throw std::runtime_error("Goose init returned status " + std::to_string(init_status));

    std::vector<float> source(kBlockFrames * channels);
    std::vector<float> cpp_block(kBlockFrames * channels);
    std::vector<float> goose_block(kBlockFrames * channels);
    std::vector<float> production_block(kBlockFrames * channels);
    ErrorStats stats;
    ErrorStats production_stats;
    std::size_t frame = 0;
    while (frame < frames) {
        const std::size_t count = std::min(kBlockFrames, frames - frame);
        auto src = std::span<float>(source.data(), count * channels);
        fill_input(src, channels, sample_rate, frame);
        auto cpp_view = std::span<float>(cpp_block.data(), count * channels);
        auto goose_view = std::span<float>(goose_block.data(), count * channels);
        auto production_view = std::span<float>(production_block.data(), count * channels);
        process_compare_block(cpp, production, ring, state, src, channels,
                              cpp_view, goose_view, production_view,
                              stats, production_stats);
        frame += count;
        if (change_controls && frame == 512) {
            auto changed = params.effect;
            changed.time_ms = 3.0F;
            changed.feedback = 0.82F;
            changed.mix = 0.71F;
            changed.start_hz = 90.0F;
            changed.stop_hz = 10400.0F;
            changed.resonance_q = 4.7F;
            changed.rate_hz = 2.3F;
            changed.waveform = tabletfx::SweepDelayWaveform::triangle;
            changed.phase_degrees = 275.0F;
            changed.filter_type = tabletfx::SweepDelayFilterType::lowpass;
            changed.sweep_rate_mode = tabletfx::DelayTimeMode::tempo_sync;
            changed.sweep_tempo_bpm = 137.0F;
            changed.sweep_tempo_division = tabletfx::DelayDivision::dotted_eighth;
            cpp.configure(changed);
            production.configure(changed);
            const int status = goose_configure(state, changed);
            if (status != 0) throw std::runtime_error("Goose configure returned status " + std::to_string(status));
        }
    }
    std::cout << "TEST " << label << " sr=" << sample_rate
              << " channels=" << channels << " frames=" << frames
              << " max_abs=" << stats.max_abs << " rms=" << stats.rms()
              << "\n";
    if (stats.max_abs > kTolerance) {
        throw std::runtime_error("output mismatch in " + std::string(label));
    }
    std::cout << "PRODUCTION_EQUIV " << label << " sr=" << sample_rate
              << " channels=" << channels << " frames=" << frames
              << " max_abs=" << production_stats.max_abs
              << " rms=" << production_stats.rms() << "\n";
    if (production_stats.max_abs > kTolerance) {
        throw std::runtime_error("production wrapper output mismatch in " + std::string(label));
    }
    return stats;
}

struct BenchmarkStats {
    double mean_us = 0.0;
    double p50_us = 0.0;
    double p95_us = 0.0;
    double p99_us = 0.0;
    double p999_us = 0.0;
    double max_us = 0.0;
    std::uint64_t allocations = 0;
};

double percentile(const std::vector<double>& sorted, double p) {
    if (sorted.empty()) return 0.0;
    const auto index = static_cast<std::size_t>(
        std::ceil(p * static_cast<double>(sorted.size())) - 1.0);
    return sorted[std::min(index, sorted.size() - 1)];
}

BenchmarkStats summarize(std::vector<double>& microseconds, std::uint64_t allocations) {
    std::sort(microseconds.begin(), microseconds.end());
    double total = 0.0;
    for (double value : microseconds) total += value;
    return BenchmarkStats{
        total / static_cast<double>(microseconds.size()),
        percentile(microseconds, 0.50), percentile(microseconds, 0.95),
        percentile(microseconds, 0.99), percentile(microseconds, 0.999),
        microseconds.back(), allocations};
}

template <typename Process>
BenchmarkStats time_callbacks(Process process, std::span<const float> input,
                              std::size_t iterations) {
    std::vector<double> microseconds(iterations, 0.0);
    std::vector<float> block(input.size());
    for (std::size_t i = 0; i < 64; ++i) {
        std::copy(input.begin(), input.end(), block.begin());
        process(std::span<float>(block));
    }
    g_allocations.store(0, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t i = 0; i < iterations; ++i) {
        std::copy(input.begin(), input.end(), block.begin());
        const auto begin = std::chrono::steady_clock::now();
        process(std::span<float>(block));
        const auto end = std::chrono::steady_clock::now();
        microseconds[i] = std::chrono::duration<double, std::micro>(end - begin).count();
    }
    g_track_allocations.store(false, std::memory_order_relaxed);
    return summarize(microseconds, g_allocations.load(std::memory_order_relaxed));
}

void print_bench(std::string_view profile, std::string_view implementation,
                 const BenchmarkStats& stats, double budget_ms) {
    const auto pct = [budget_ms](double us) { return us / (budget_ms * 1000.0) * 100.0; };
    std::cout << "BENCH " << profile << " impl=" << implementation
              << " mean_us=" << stats.mean_us
              << " p50_us=" << stats.p50_us
              << " p95_us=" << stats.p95_us
              << " p99_us=" << stats.p99_us
              << " p999_us=" << stats.p999_us
              << " max_us=" << stats.max_us
              << " budget_ms=" << budget_ms
              << " mean_pct=" << pct(stats.mean_us)
              << " p95_pct=" << pct(stats.p95_us)
              << " p99_pct=" << pct(stats.p99_us)
              << " p999_pct=" << pct(stats.p999_us)
              << " max_pct=" << pct(stats.max_us)
              << " allocations=" << stats.allocations << "\n";
    if (stats.allocations != 0) throw std::runtime_error("allocation observed in callback");
    if (pct(stats.p999_us) > 100.0) {
        throw std::runtime_error("p99.9 callback time exceeded audio budget");
    }
}

void benchmark_profile(std::string_view name, float sample_rate,
                       std::uint16_t channels, const Parameters& params,
                       std::size_t iterations) {
    tabletfx::SweepDelayCppReference cpp(sample_rate, channels,
                                        params.max_delay_ms, params.effect);
    tabletfx::SweepDelay production(sample_rate, channels,
                                    params.max_delay_ms, params.effect);
    std::vector<float> block(kBlockFrames * channels);
    fill_input(block, channels, sample_rate, 0);
    const double budget_ms = 1000.0 * kBlockFrames / sample_rate;
    std::cout << "MEMORY " << name
              << " cpp_object_bytes=" << sizeof(cpp)
              << " cpp_ring_bytes=" << cpp.memory_bytes() - sizeof(cpp)
              << " cpp_total_bytes=" << cpp.memory_bytes()
              << " production_object_bytes=" << sizeof(production)
              << " production_ring_bytes=" << production.memory_bytes() - sizeof(production)
              << " production_total_bytes=" << production.memory_bytes() << "\n";

    auto cpp_stats = time_callbacks(
        [&cpp, channels](std::span<float> audio) { cpp.process(audio, channels); },
        block, iterations);
    print_bench(name, "cpp-id42", cpp_stats, budget_ms);

    production.reset();
    auto production_stats = time_callbacks(
        [&production, channels](std::span<float> audio) {
            production.process(audio, channels);
        }, block, iterations);
    print_bench(name, "goose-production-wrapper", production_stats, budget_ms);
}

Parameters default_profile() {
    return Parameters{};
}

Parameters maximum_profile() {
    Parameters result;
    result.max_delay_ms = 6000.0F;
    result.effect.time_ms = 2000.0F;
    result.effect.feedback = 0.95F;
    result.effect.mix = 1.0F;
    result.effect.start_hz = 20.0F;
    result.effect.stop_hz = 18000.0F;
    result.effect.resonance_q = 12.0F;
    result.effect.rate_hz = 10.0F;
    result.effect.waveform = tabletfx::SweepDelayWaveform::square;
    result.effect.phase_degrees = 360.0F;
    result.effect.filter_type = tabletfx::SweepDelayFilterType::highpass;
    return result;
}

void test_no_allocations(std::string_view label, float sample_rate,
                         std::uint16_t channels, const Parameters& params) {
    tabletfx::SweepDelayCppReference cpp(sample_rate, channels,
                                        params.max_delay_ms, params.effect);
    tabletfx::SweepDelay production(sample_rate, channels,
                                    params.max_delay_ms, params.effect);
    const std::size_t capacity = capacity_frames(sample_rate, params.max_delay_ms);
    std::vector<float> ring(capacity * channels, 0.0F);
    std::array<float, static_cast<std::size_t>(kGooseStateFloats)> state{};
    if (goose_init(ring, state, sample_rate, channels, params) != 0) {
        throw std::runtime_error("Goose no-allocation init failed");
    }
    std::vector<float> input(kBlockFrames * channels);
    std::vector<float> scratch(kBlockFrames * channels);
    fill_input(input, channels, sample_rate, 0);
    for (std::size_t i = 0; i < 32; ++i) {
        std::copy(input.begin(), input.end(), scratch.begin());
        cpp.process(scratch, channels);
        std::copy(input.begin(), input.end(), scratch.begin());
        production.process(scratch, channels);
        std::copy(input.begin(), input.end(), scratch.begin());
        if (tfx_sweep_delay_process(
                {scratch.data(), goose_slice_len(scratch.size())},
                {ring.data(), goose_slice_len(ring.size())},
                {state.data(), goose_slice_len(state.size())}) != 0) {
            throw std::runtime_error("Goose no-allocation warmup failed");
        }
    }
    cpp.reset();
    production.reset();
    if (tfx_sweep_delay_reset({ring.data(), goose_slice_len(ring.size())},
                              {state.data(), goose_slice_len(state.size())}) != 0) {
        throw std::runtime_error("Goose no-allocation reset failed");
    }
    g_allocations.store(0, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t i = 0; i < 128; ++i) {
        std::copy(input.begin(), input.end(), scratch.begin());
        cpp.process(scratch, channels);
        std::copy(input.begin(), input.end(), scratch.begin());
        production.process(scratch, channels);
        std::copy(input.begin(), input.end(), scratch.begin());
        const int status = tfx_sweep_delay_process(
            {scratch.data(), goose_slice_len(scratch.size())},
            {ring.data(), goose_slice_len(ring.size())},
            {state.data(), goose_slice_len(state.size())});
        if (status != 0) {
            g_track_allocations.store(false, std::memory_order_relaxed);
            throw std::runtime_error("Goose no-allocation process failed");
        }
    }
    g_track_allocations.store(false, std::memory_order_relaxed);
    const std::uint64_t allocations = g_allocations.load(std::memory_order_relaxed);
    std::cout << "NOALLOC " << label << " callbacks=128 allocations="
              << allocations << "\n";
    if (allocations != 0) throw std::runtime_error("allocation found in process callback");
}

void run_correctness_suite() {
    auto defaults = default_profile();
    compare_frames("default-48k-stereo", 48000.0F, 2, defaults, 60000, false);

    auto ramped = defaults;
    ramped.effect.time_ms = 120.0F;
    ramped.effect.waveform = tabletfx::SweepDelayWaveform::sine;
    ramped.effect.filter_type = tabletfx::SweepDelayFilterType::bandpass;
    compare_frames("configure-ramp-tempo-sync", 48000.0F, 2, ramped, 4096, true);

    for (int filter = 0; filter < 3; ++filter) {
        for (int waveform = 0; waveform < 3; ++waveform) {
            for (int rate_mode = 0; rate_mode < 2; ++rate_mode) {
                Parameters p;
                p.max_delay_ms = 20.0F;
                p.effect.time_ms = 1.0F;
                p.effect.feedback = 0.7F;
                p.effect.mix = 0.6F;
                p.effect.start_hz = 80.0F;
                p.effect.stop_hz = 9000.0F;
                p.effect.resonance_q = 2.1F;
                p.effect.rate_hz = 1.7F;
                p.effect.waveform = static_cast<tabletfx::SweepDelayWaveform>(waveform);
                p.effect.phase_degrees = 123.0F;
                p.effect.filter_type = static_cast<tabletfx::SweepDelayFilterType>(filter);
                p.effect.sweep_rate_mode = static_cast<tabletfx::DelayTimeMode>(rate_mode);
                p.effect.sweep_tempo_bpm = 173.0F;
                p.effect.sweep_tempo_division = tabletfx::DelayDivision::eighth_triplet;
                compare_frames("matrix-f" + std::to_string(filter) + "-w" +
                    std::to_string(waveform) + "-r" + std::to_string(rate_mode),
                    48000.0F, 2, p, 4096, false);
            }
        }
    }

    Parameters mono;
    mono.max_delay_ms = 30.0F;
    mono.effect.time_ms = 2.0F;
    mono.effect.feedback = 0.5F;
    mono.effect.mix = 0.45F;
    mono.effect.start_hz = 20.0F;
    mono.effect.stop_hz = 12000.0F;
    mono.effect.resonance_q = 8.0F;
    mono.effect.rate_hz = 3.5F;
    mono.effect.waveform = tabletfx::SweepDelayWaveform::triangle;
    mono.effect.phase_degrees = 320.0F;
    mono.effect.filter_type = tabletfx::SweepDelayFilterType::lowpass;
    compare_frames("mono-bounds", 44100.0F, 1, mono, 8192, false);

    Parameters invalid;
    invalid.max_delay_ms = 2000.0F;
    invalid.effect.time_ms = std::numeric_limits<float>::quiet_NaN();
    invalid.effect.feedback = std::numeric_limits<float>::infinity();
    invalid.effect.mix = 3.0F;
    invalid.effect.start_hz = -20.0F;
    invalid.effect.stop_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.effect.resonance_q = 0.0F;
    invalid.effect.rate_hz = 100.0F;
    invalid.effect.waveform = static_cast<tabletfx::SweepDelayWaveform>(99);
    invalid.effect.phase_degrees = 900.0F;
    invalid.effect.filter_type = static_cast<tabletfx::SweepDelayFilterType>(99);
    invalid.effect.sweep_rate_mode = static_cast<tabletfx::DelayTimeMode>(99);
    invalid.effect.sweep_tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    invalid.effect.sweep_tempo_division = static_cast<tabletfx::DelayDivision>(99);
    compare_frames("invalid-controls-clamped", 48000.0F, 2, invalid, 4096, false);

    auto maximum = maximum_profile();
    // This crosses the 2-second delay tap with a six-second ring allocation.
    compare_frames("max-bound-48k-stereo", 48000.0F, 2, maximum,
                   static_cast<std::size_t>(48000.0F * 2.05F), false);
    test_no_allocations("default-48k-stereo", 48000.0F, 2, defaults);
    test_no_allocations("max-bound-48k-stereo", 48000.0F, 2, maximum);
}

} // namespace

extern "C" void* __real_malloc(std::size_t);
extern "C" void* __real_calloc(std::size_t, std::size_t);
extern "C" void* __real_realloc(void*, std::size_t);

extern "C" void* __wrap_malloc(std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_malloc(size);
}

extern "C" void* __wrap_calloc(std::size_t count, std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_calloc(count, size);
}

extern "C" void* __wrap_realloc(void* pointer, std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_realloc(pointer, size);
}

void* operator new(std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* result = __real_malloc(size == 0 ? 1 : size)) return result;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* result = __real_malloc(size == 0 ? 1 : size)) return result;
    throw std::bad_alloc();
}

void operator delete(void* pointer) noexcept { std::free(pointer); }
void operator delete[](void* pointer) noexcept { std::free(pointer); }
void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }
void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

int main(int argc, char** argv) {
    goose_init(argc, argv);
    try {
        const std::string_view mode = argc > 1 ? argv[1] : "all";
        if (mode == "test" || mode == "all") run_correctness_suite();
        if (mode == "bench" || mode == "all") {
            const std::size_t iterations = argc > 2
                ? static_cast<std::size_t>(std::stoull(argv[2])) : 2500;
            const auto defaults = default_profile();
            benchmark_profile("default-48k-stereo", 48000.0F, 2, defaults, iterations);
            const auto maximum = maximum_profile();
            benchmark_profile("max-bound-48k-stereo", 48000.0F, 2, maximum,
                              std::max<std::size_t>(iterations / 2, 1000));
        }
        if (mode != "test" && mode != "bench" && mode != "all") {
            throw std::runtime_error("mode must be test, bench, or all");
        }
    } catch (const std::exception& error) {
        std::cerr << "FAIL " << error.what() << "\n";
        goose_exit();
        return 1;
    }
    goose_exit();
    return 0;
}
