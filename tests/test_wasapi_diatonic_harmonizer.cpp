#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <new>
#include <string>
#include <string_view>
#include <vector>

#ifndef TABLETFX_SOURCE_DIR
#define TABLETFX_SOURCE_DIR "."
#endif

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_DIATONIC_HARMONIZER_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_route_and_interval_options() {
    using namespace tabletfx::audio;
    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("diatonic-harmonizer", effect) &&
                    effect == WasapiLiveEffectId::diatonic_harmonizer &&
                    wasapi_live_effect_id(effect) == "diatonic-harmonizer",
                "the Windows host recognizes the project Diatonic Harmonizer")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> high_args{
        "--effect", "diatonic-harmonizer",
        "--diatonic-harmonizer-interval", "14"};
    constexpr std::array<std::string_view, 4U> low_args{
        "--effect", "diatonic-harmonizer",
        "--diatonic-harmonizer-interval", "-7"};
    WasapiLiveHostOptions high;
    WasapiLiveHostOptions low;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(high_args, high, error) &&
                    parse_wasapi_live_host_options(low_args, low, error) &&
                    high.diatonic_harmonizer.pitch_interval == 14 &&
                    low.diatonic_harmonizer.pitch_interval == -7,
                "the host parser accepts the documented project interval endpoints")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 4U> invalid_args{{
        {"--effect", "diatonic-harmonizer", "--diatonic-harmonizer-interval", "-8"},
        {"--effect", "diatonic-harmonizer", "--diatonic-harmonizer-interval", "15"},
        {"--effect", "diatonic-harmonizer", "--diatonic-harmonizer-interval", "2.5"},
        {"--effect", "peak-limiter", "--diatonic-harmonizer-interval", "2"},
    }};
    for (const auto& arguments : invalid_args) {
        WasapiLiveHostOptions rejected;
        if (parse_wasapi_live_host_options(arguments, rejected, error)) {
            return expect(false,
                          "the host parser rejects invalid or mismatched interval options");
        }
    }
    return true;
}

double tone_amplitude(const std::vector<float>& interleaved,
                      std::size_t first_frame,
                      std::size_t end_frame,
                      double frequency_hz,
                      double sample_rate_hz) {
    double real = 0.0;
    double imaginary = 0.0;
    const double phase_step = 2.0 * 3.14159265358979323846 * frequency_hz /
                              sample_rate_hz;
    for (std::size_t frame = first_frame; frame < end_frame; ++frame) {
        const double sample = 0.5 * (
            interleaved[frame * 2U] + interleaved[frame * 2U + 1U]);
        const double phase = phase_step * static_cast<double>(frame);
        real += sample * std::cos(phase);
        imaginary -= sample * std::sin(phase);
    }
    return 2.0 * std::hypot(real, imaginary) /
           static_cast<double>(end_frame - first_frame);
}

double percentile(std::vector<double>& values, double percent) {
    std::sort(values.begin(), values.end());
    const std::size_t index = std::min(
        values.size() - 1U,
        static_cast<std::size_t>(std::ceil(percent * values.size()) - 1.0));
    return values[index];
}

bool test_prepared_live_route_with_synth_and_guitar() {
    using namespace tabletfx::audio;
    using tabletfx::effects::DiatonicHarmonizer;
    using tabletfx::effects::DiatonicHarmonizerConfig;
    using tabletfx::effects::DiatonicScale;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::diatonic_harmonizer);
    DiatonicHarmonizerConfig config;
    config.mix = 1.0F;
    config.pitch_interval = 14;
    config.key = 0;
    config.scale = DiatonicScale::Major;
    if (!expect(processor.supported() &&
                    processor.configure_diatonic_harmonizer(config) &&
                    processor.configure_runtime(runtime) && processor.ready(),
                "prepare the extended-range live DSP route before callbacks start")) {
        return false;
    }

    const std::size_t memory_before = processor.diatonic_harmonizer_memory_bytes();
    if (!expect(memory_before > 0U,
                "the prepared Windows effect reports its preallocated memory")) {
        return false;
    }

    constexpr std::size_t kFrames = 48000U;
    constexpr std::size_t kFramesPerCallback = 128U;
    constexpr std::size_t kCallbacks = kFrames / kFramesPerCallback;
    constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * 2U;
    constexpr double kInputHz = 261.6255653005986;
    constexpr double kExpectedOutputHz = 1046.5022612023945;
    std::array<float, kSamplesPerCallback> input{};
    std::array<float, kSamplesPerCallback> output{};
    std::vector<float> rendered;
    rendered.reserve(kFrames * 2U);

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
            const std::size_t absolute_frame =
                callback * kFramesPerCallback + frame;
            const float sample = static_cast<float>(0.25 * std::sin(
                2.0 * 3.14159265358979323846 * kInputHz * absolute_frame /
                runtime.sample_rate_hz));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        rendered.insert(rendered.end(), output.begin(), output.end());
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const std::size_t memory_after = processor.diatonic_harmonizer_memory_bytes();
    const double target_amplitude = tone_amplitude(
        rendered, 16000U, 44000U, kExpectedOutputHz, runtime.sample_rate_hz);
    if (!expect(std::isfinite(target_amplitude) && target_amplitude > 0.03 &&
                    allocations_before == allocations_after &&
                    memory_before == memory_after && !processor.callback_failed(),
                "live callbacks produce the +14 scale-degree tone without allocation or memory growth")) {
        return false;
    }
    const int target_note = DiatonicHarmonizer::harmony_midi_note(
        60, 0, DiatonicScale::Major, 14);
    if (!expect(target_note == 84,
                "the +14 major-scale interval maps C4 to C6")) {
        return false;
    }

    const auto fixture_path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar_di;
    try {
        guitar_di = tabletfx::read_wav(fixture_path);
    } catch (const std::exception&) {
        return expect(false, "load the local prerecorded Guitar-TECHS DI fixture");
    }
    if (!expect(guitar_di.sample_rate == runtime.sample_rate_hz &&
                    guitar_di.channels == 2U && guitar_di.frames() >= 8192U,
                "the local Guitar-TECHS fixture is 48 kHz stereo DI audio")) {
        return false;
    }

    constexpr std::size_t kFixtureBlocks = 64U;
    double difference_energy = 0.0;
    bool finite_output = true;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kFixtureBlocks; ++callback) {
        const std::size_t offset = callback * kSamplesPerCallback;
        std::copy_n(guitar_di.interleaved.data() + offset,
                    kSamplesPerCallback, input.data());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        for (std::size_t sample = 0U; sample < kSamplesPerCallback; ++sample) {
            finite_output = finite_output && std::isfinite(output[sample]);
            const double difference =
                static_cast<double>(output[sample]) - input[sample];
            difference_energy += difference * difference;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(finite_output && difference_energy > 1.0e-7 &&
                    fixture_allocations_before == fixture_allocations_after &&
                    processor.diatonic_harmonizer_memory_bytes() == memory_before &&
                    !processor.callback_failed(),
                "the Windows route processes local prerecorded guitar with fixed memory and no callback allocation")) {
        return false;
    }

    constexpr std::size_t kBenchmarkCallbacks = 10000U;
    std::vector<double> callback_nanoseconds;
    callback_nanoseconds.reserve(kBenchmarkCallbacks);
    const double budget_ns =
        1.0e9 * kFramesPerCallback / runtime.sample_rate_hz;
    std::size_t deadline_misses = 0U;
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kBenchmarkCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        const auto end = std::chrono::steady_clock::now();
        const double elapsed_ns =
            std::chrono::duration<double, std::nano>(end - start).count();
        callback_nanoseconds.push_back(elapsed_ns);
        if (elapsed_ns > budget_ns) ++deadline_misses;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "the callback timing run also remains allocation-free")) {
        return false;
    }

    const double p50_percent = percentile(callback_nanoseconds, 0.50) /
                               budget_ns * 100.0;
    const double p95_percent = percentile(callback_nanoseconds, 0.95) /
                               budget_ns * 100.0;
    const double p99_percent = percentile(callback_nanoseconds, 0.99) /
                               budget_ns * 100.0;
    const double p999_percent = percentile(callback_nanoseconds, 0.999) /
                                budget_ns * 100.0;
    const double maximum_percent =
        *std::max_element(callback_nanoseconds.begin(),
                          callback_nanoseconds.end()) / budget_ns * 100.0;
    std::printf("WASAPI_DIATONIC_HARMONIZER_DSP budget_ms=%.4f p50=%.4f%% p95=%.4f%% p99=%.4f%% p99.9=%.4f%% max=%.4f%% misses=%zu/%zu state_bytes=%zu callbacks=%zu allocations=0\n",
                budget_ns / 1.0e6, p50_percent, p95_percent, p99_percent,
                p999_percent, maximum_percent, deadline_misses,
                kBenchmarkCallbacks, memory_before, kBenchmarkCallbacks);
    return true;
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_route_and_interval_options()) return 1;
    if (!test_prepared_live_route_with_synth_and_guitar()) return 1;
    std::puts("WASAPI_DIATONIC_HARMONIZER_TEST_PASS");
    return 0;
}
