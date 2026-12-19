#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <initializer_list>
#include <new>
#include <string>
#include <string_view>

#ifndef TABLETFX_SOURCE_DIR
#define TABLETFX_SOURCE_DIR "."
#endif

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(const bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_THREE_BAND_DRIVE_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_host_options() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("three-band-drive", effect) &&
                    effect == WasapiLiveEffectId::three_band_drive &&
                    wasapi_live_effect_id(effect) == "three-band-drive",
                "recognize and round-trip the stable Windows effect ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "three-band-drive"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == effect &&
                    options.three_band_drive.low_mid_crossover_hz == 180.0F &&
                    options.three_band_drive.mid_high_crossover_hz == 2500.0F &&
                    options.three_band_drive.mid_drive == 0.0F &&
                    options.three_band_drive.high_drive == 0.0F &&
                    options.three_band_drive.low_level_db == 0.0F &&
                    options.three_band_drive.mid_level_db == 0.0F &&
                    options.three_band_drive.high_level_db == 0.0F &&
                    options.three_band_drive.mid_character ==
                        tabletfx::ThreeBandDriveCharacter::Soft &&
                    options.three_band_drive.high_character ==
                        tabletfx::ThreeBandDriveCharacter::Soft &&
                    !options.three_band_drive.low_mute &&
                    !options.three_band_drive.mid_mute &&
                    !options.three_band_drive.high_mute &&
                    !options.three_band_drive.low_solo &&
                    !options.three_band_drive.mid_solo &&
                    !options.three_band_drive.high_solo &&
                    !options.three_band_drive.oversampling_4x,
                "default crossovers with neutral gain, drive, mute and solo")) {
        return false;
    }

    constexpr std::array<std::string_view, 28U> configured{
        "--effect", "three-band-drive",
        "--three-band-drive-low-mid-crossover-hz", "220",
        "--three-band-drive-mid-high-crossover-hz", "2800",
        "--three-band-drive-mid-drive", "2.25",
        "--three-band-drive-high-drive", "3.5",
        "--three-band-drive-mid-level-db", "-3",
        "--three-band-drive-mid-character", "grind",
        "--three-band-drive-high-character", "fizz",
        "--three-band-drive-high-solo", "on",
        "--three-band-drive-oversampling", "4x",
        "--three-band-drive-post-eq-db", "-12", "-8", "-4", "0",
        "4", "8", "12"};
    if (!expect(parse_wasapi_live_host_options(configured, options, error) &&
                    options.three_band_drive.low_mid_crossover_hz == 220.0F &&
                    options.three_band_drive.mid_high_crossover_hz == 2800.0F &&
                    options.three_band_drive.mid_drive == 2.25F &&
                    options.three_band_drive.high_drive == 3.5F &&
                    options.three_band_drive.mid_level_db == -3.0F &&
                    options.three_band_drive.mid_character ==
                        tabletfx::ThreeBandDriveCharacter::Grind &&
                    options.three_band_drive.high_character ==
                        tabletfx::ThreeBandDriveCharacter::Fizz &&
                    options.three_band_drive.high_solo &&
                    options.three_band_drive.oversampling_4x &&
                    options.three_band_drive.post_eq_gain_db ==
                        std::array<float, 7U>{{-12.0F, -8.0F, -4.0F, 0.0F,
                                               4.0F, 8.0F, 12.0F}},
                "parse crossover, drive, voice, level, solo, 4x and seven-band EQ controls")) {
        return false;
    }

    const auto rejects = [&](const std::initializer_list<std::string_view> args) {
        WasapiLiveHostOptions rejected;
        return !parse_wasapi_live_host_options(
            std::span<const std::string_view>(args.begin(), args.size()),
            rejected, error);
    };
    return expect(
        rejects({"--effect", "peak-limiter", "--three-band-drive-mid-drive", "1"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-mid-character", "fizz"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-high-character", "grind"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-high-drive", "4.1"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-high-level-db", "12.1"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-oversampling", "2x"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-post-eq-db",
                     "0", "0", "0", "0", "0", "0", "12.1"}) &&
            rejects({"--effect", "three-band-drive", "--three-band-drive-mid-high-crossover-hz", "250"}),
        "reject controls on another effect and invalid values or crossover separation");
}

bool test_live_callback_and_switching() {
    using tabletfx::ThreeBandDrive;
    using tabletfx::ThreeBandDriveParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto fixture_path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar;
    try {
        guitar = tabletfx::read_wav(fixture_path);
    } catch (const std::exception&) {
        return expect(false, "load the local Guitar-TECHS direct-input WAV");
    }
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    guitar.frames() >= 128U,
                "use 48 kHz stereo prerecorded guitar audio")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::three_band_drive);
    ThreeBandDriveParameters parameters;
    parameters.mid_drive = 2.0F;
    parameters.high_drive = 1.5F;
    parameters.mid_level_db = -1.0F;
    parameters.oversampling_4x = true;
    if (!expect(processor.supported() &&
                    !wrong_effect.configure_three_band_drive(parameters) &&
                    processor.configure_three_band_drive(parameters) &&
                    !processor.set_three_band_drive_enabled(false),
                "configure only the selected route before runtime")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready() &&
                    processor.three_band_drive_memory_bytes() == sizeof(ThreeBandDrive) &&
                    processor.three_band_drive_fixed_latency_frames() ==
                        ThreeBandDrive::kOversamplingLatencyFrames &&
                    !processor.configure_three_band_drive(parameters),
                "prepare fixed DSP state off-callback and report its exact memory")) {
        return false;
    }

    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    constexpr std::size_t kContinuityCallbacks = 48U;
    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::array<float, kSamples> benchmark_input{};
    std::array<float, kSamples> benchmark_output{};
    const auto copy_frame = [&](const std::size_t start_frame,
                                std::array<float, kSamples>& destination) {
        const std::size_t safe_start = start_frame %
            (guitar.frames() - kFrames + 1U);
        std::copy_n(guitar.interleaved.data() + safe_start * 2U,
                    kSamples, destination.data());
    };

    double difference_energy = 0.0;
    double maximum_boundary_step = 0.0;
    bool finite_output = true;
    bool non_silent_input_blocks = true;
    std::array<float, 2U> previous_output{};
    bool previous_output_valid = false;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U;
         callback < kContinuityCallbacks; ++callback) {
        if (callback == 16U &&
            !processor.set_three_band_drive_enabled(false)) {
            return expect(false, "queue a live bypass without blocking");
        }
        if (callback == 32U &&
            !processor.set_three_band_drive_enabled(true)) {
            return expect(false, "queue a live re-enable without blocking");
        }
        copy_frame(callback * kFrames, input);
        const double block_input_energy = [&] {
            double energy = 0.0;
            for (const float sample : input) {
                energy += static_cast<double>(sample) * sample;
            }
            return energy;
        }();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        double block_output_energy = 0.0;
        for (std::size_t frame = 0U; frame < kFrames; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const std::size_t sample = frame * 2U + channel;
                finite_output = finite_output && std::isfinite(output[sample]);
                const double difference = output[sample] - input[sample];
                difference_energy += difference * difference;
                block_output_energy +=
                    static_cast<double>(output[sample]) * output[sample];
                if (previous_output_valid && frame == 0U) {
                    maximum_boundary_step = std::max(
                        maximum_boundary_step,
                        std::abs(static_cast<double>(output[sample]) -
                                 previous_output[channel]));
                }
            }
        }
        non_silent_input_blocks = non_silent_input_blocks &&
            (block_input_energy <= 1.0e-10 || block_output_energy > 1.0e-12);
        previous_output[0U] = output[kSamples - 2U];
        previous_output[1U] = output[kSamples - 1U];
        previous_output_valid = true;
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    if (!expect(finite_output && non_silent_input_blocks &&
                    difference_energy > 1.0e-7 &&
                    maximum_boundary_step < 1.0 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "prerecorded audio remains audible, finite, continuous and allocation-free across bypass changes")) {
        return false;
    }

    copy_frame(1024U, benchmark_input);
    constexpr std::size_t kMeasuredCallbacks = 4096U;
    std::array<double, kMeasuredCallbacks> callback_microseconds{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U;
         callback < kMeasuredCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, benchmark_input.data(), 2U, benchmark_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        callback_microseconds[callback] =
            std::chrono::duration<double, std::micro>(
                std::chrono::steady_clock::now() - start).count();
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_microseconds.begin(), callback_microseconds.end());
    double total_microseconds = 0.0;
    for (const double duration : callback_microseconds) {
        total_microseconds += duration;
    }
    const double average_microseconds = total_microseconds /
        static_cast<double>(kMeasuredCallbacks);
    const auto percentile = [&](const double fraction) {
        const std::size_t rank = static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(kMeasuredCallbacks)));
        return callback_microseconds[
            std::min(rank == 0U ? 0U : rank - 1U,
                     kMeasuredCallbacks - 1U)];
    };
    constexpr double kCallbackDeadlineMicroseconds =
        static_cast<double>(kFrames) * 1000000.0 / 48000.0;
    const std::size_t missed_deadlines = static_cast<std::size_t>(
        std::count_if(callback_microseconds.begin(), callback_microseconds.end(),
                      [](const double duration) {
                          return duration > kCallbackDeadlineMicroseconds;
                      }));
    const double average_dsp_percent =
        average_microseconds * 100.0 / kCallbackDeadlineMicroseconds;
    const double p50 = percentile(0.50);
    const double p95 = percentile(0.95);
    const double p99 = percentile(0.99);
    const double p99_9 = percentile(0.999);
    const double maximum = callback_microseconds.back();
    const auto budget_percent = [&](const double duration) {
        return duration * 100.0 / kCallbackDeadlineMicroseconds;
    };
    constexpr double kSampleRateHz = 48000.0;
    const double audio_window_seconds =
        static_cast<double>(kMeasuredCallbacks * kFrames) / kSampleRateHz;
    std::printf("WASAPI_THREE_BAND_DRIVE_METRICS sample_rate_hz=48000 "
                "block_frames=%zu audio_window_seconds=%.3f "
                "memory_bytes=%zu fixed_latency_frames=%zu "
                "callback_mean_us=%.3f p50_us=%.3f p95_us=%.3f "
                "p99_us=%.3f p99_9_us=%.3f max_us=%.3f "
                "callback_deadline_us=%.3f mean_percent=%.3f "
                "p50_percent=%.3f p95_percent=%.3f p99_percent=%.3f "
                "p99_9_percent=%.3f max_percent=%.3f "
                "callbacks=%zu missed_deadlines=%zu allocations=%zu\n",
                kFrames, audio_window_seconds,
                processor.three_band_drive_memory_bytes(),
                processor.three_band_drive_fixed_latency_frames(),
                average_microseconds, p50, p95, p99, p99_9, maximum,
                kCallbackDeadlineMicroseconds, average_dsp_percent,
                budget_percent(p50), budget_percent(p95), budget_percent(p99),
                budget_percent(p99_9), budget_percent(maximum),
                kMeasuredCallbacks, missed_deadlines,
                benchmark_allocations_after - benchmark_allocations_before);
    return expect(!processor.callback_failed() &&
                      benchmark_allocations_before ==
                          benchmark_allocations_after &&
                      missed_deadlines == 0U,
                  "measured callbacks complete without failure, allocation or deadline miss");
}

} // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_host_options()) return 1;
    if (!test_live_callback_and_switching()) return 1;
    std::puts("WASAPI_THREE_BAND_DRIVE_TEST_PASS");
    return 0;
}
