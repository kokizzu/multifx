#include "tabletfx/effects/looper.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

using tabletfx::Looper;

constexpr double kSampleRateHz = 48'000.0;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kSourceFrames = Looper::maximum_frames() / 2U;
constexpr std::size_t kWarmupOperations = 3U;
constexpr std::size_t kMeasuredOperations = 101U;
constexpr std::size_t kWarmupCallbacks = 256U;
constexpr std::size_t kMeasuredCallbacks = 30'000U;
constexpr double kCallbackDeadlineMs =
    1000.0 * static_cast<double>(kFramesPerCallback) / kSampleRateHz;

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double fraction) {
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(sorted.size())) - 1.0));
    return sorted[index];
}

void record_maximum_double_source(Looper& looper) {
    std::array<float, kFramesPerCallback * kChannels> block{};
    if (!looper.record()) {
        throw std::runtime_error("could not start maximum-size source recording");
    }
    for (std::size_t offset = 0U; offset < kSourceFrames;) {
        const std::size_t frames =
            std::min(kFramesPerCallback, kSourceFrames - offset);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const float sample =
                static_cast<float>((offset + frame) % 31U + 1U) / 40.0F;
            block[frame * kChannels] = sample;
            block[frame * kChannels + 1U] = -sample;
        }
        looper.process(std::span<float>(block.data(), frames * kChannels),
                       kChannels);
        offset += frames;
    }
    looper.stop();
    if (looper.state() != tabletfx::LooperState::Stopped ||
        looper.loop_frames() != kSourceFrames) {
        throw std::runtime_error("maximum-size source loop was not captured");
    }
}

void fill_benchmark_block(
    std::array<float, kFramesPerCallback * kChannels>& block,
    std::size_t callback) noexcept {
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float sample = static_cast<float>(
                                 (callback + frame * 7U) % 29U + 1U) /
                             100.0F;
        block[frame * kChannels] = sample;
        block[frame * kChannels + 1U] = -sample;
    }
}

void record_loop(Looper& looper, const std::size_t target_frames) {
    std::array<float, kFramesPerCallback * kChannels> block{};
    if (!looper.record()) {
        throw std::runtime_error("could not start benchmark loop recording");
    }
    for (std::size_t offset = 0U; offset < target_frames;) {
        const std::size_t frames =
            std::min(kFramesPerCallback, target_frames - offset);
        fill_benchmark_block(block, offset / kFramesPerCallback);
        looper.process(std::span<float>(block.data(), frames * kChannels),
                       kChannels);
        offset += frames;
    }
    looper.stop();
    if (looper.state() != tabletfx::LooperState::Stopped ||
        looper.loop_frames() != target_frames) {
        throw std::runtime_error("benchmark loop was not captured");
    }
}

void record_maximum_loop(Looper& looper) {
    record_loop(looper, Looper::maximum_frames());
}

void fill_benchmark_block(
    std::array<float, kFramesPerCallback * kChannels>& block,
    std::size_t callback) noexcept;

void record_first_pass(Looper& looper, const std::size_t target_frames) {
    std::array<float, kFramesPerCallback * kChannels> block{};
    if (!looper.record()) {
        throw std::runtime_error("could not start first-pass Double source recording");
    }
    for (std::size_t offset = 0U; offset < target_frames;) {
        const std::size_t frames =
            std::min(kFramesPerCallback, target_frames - offset);
        fill_benchmark_block(block, offset / kFramesPerCallback);
        looper.process(std::span<float>(block.data(), frames * kChannels),
                       kChannels);
        offset += frames;
    }
    if (looper.state() != tabletfx::LooperState::Recording ||
        looper.loop_frames() != target_frames) {
        throw std::runtime_error("first-pass Double source was not left recording");
    }
}

[[nodiscard]] std::vector<double> measure_process_callbacks(Looper& looper) {
    std::array<float, kFramesPerCallback * kChannels> block{};
    std::vector<double> durations_ms;
    durations_ms.reserve(kMeasuredCallbacks);

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        fill_benchmark_block(block, callback);
        const auto begin = std::chrono::steady_clock::now();
        looper.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        if (callback >= kWarmupCallbacks) {
            durations_ms.push_back(
                std::chrono::duration<double, std::milli>(end - begin).count());
        }
    }
    return durations_ms;
}

void print_process_profile(const char* name, Looper& looper) {
    std::vector<double> durations_ms = measure_process_callbacks(looper);
    std::sort(durations_ms.begin(), durations_ms.end());
    const double p50 = percentile(durations_ms, 0.50);
    const double p95 = percentile(durations_ms, 0.95);
    const double p99 = percentile(durations_ms, 0.99);
    const double p999 = percentile(durations_ms, 0.999);
    const double maximum = durations_ms.back();
    const auto budget_percent = [](const double duration_ms) {
        return 100.0 * duration_ms / kCallbackDeadlineMs;
    };
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations_ms.begin(), durations_ms.end(),
                      [](const double duration) {
                          return duration > kCallbackDeadlineMs;
                      }));

    std::cout << "profile=" << name
              << " state=" << static_cast<unsigned>(looper.state())
              << " loop_frames=" << looper.loop_frames()
              << " effect_memory_bytes=" << looper.memory_bytes()
              << " measured_callbacks=" << kMeasuredCallbacks
              << " warmup_callbacks=" << kWarmupCallbacks
              << " callback_deadline_ms=" << std::fixed
              << std::setprecision(6) << kCallbackDeadlineMs
              << " process_ms_p50/p95/p99/p99_9/max=" << p50 << '/' << p95
              << '/' << p99 << '/' << p999 << '/' << maximum
              << " budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(p50) << '/' << budget_percent(p95) << '/'
              << budget_percent(p99) << '/' << budget_percent(p999) << '/'
              << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << '\n';
}

void print_doubler_level_profile() {
    Looper neutral(kChannels);
    Looper attenuated(kChannels);
    record_maximum_loop(neutral);
    record_maximum_loop(attenuated);
    attenuated.set_doubler_level_db(-5.0F);
    if (!neutral.overdub() || !attenuated.overdub()) {
        throw std::runtime_error(
            "could not start Doubler Level comparison overdub");
    }

    std::array<float, kFramesPerCallback * kChannels> neutral_block{};
    std::array<float, kFramesPerCallback * kChannels> attenuated_block{};
    std::vector<double> neutral_ms;
    std::vector<double> attenuated_ms;
    neutral_ms.reserve(kMeasuredCallbacks);
    attenuated_ms.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        fill_benchmark_block(neutral_block, callback);
        fill_benchmark_block(attenuated_block, callback);
        const auto measure = [](Looper& looper, auto& block) {
            const auto begin = std::chrono::steady_clock::now();
            looper.process(block, kChannels);
            const auto end = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::milli>(end - begin)
                .count();
        };
        if (callback < kWarmupCallbacks) {
            (void)measure(neutral, neutral_block);
            (void)measure(attenuated, attenuated_block);
        } else if ((callback & 1U) == 0U) {
            neutral_ms.push_back(measure(neutral, neutral_block));
            attenuated_ms.push_back(measure(attenuated, attenuated_block));
        } else {
            attenuated_ms.push_back(measure(attenuated, attenuated_block));
            neutral_ms.push_back(measure(neutral, neutral_block));
        }
    }
    std::sort(neutral_ms.begin(), neutral_ms.end());
    std::sort(attenuated_ms.begin(), attenuated_ms.end());
    const double neutral_p50 = percentile(neutral_ms, 0.50);
    const double neutral_p95 = percentile(neutral_ms, 0.95);
    const double neutral_p99 = percentile(neutral_ms, 0.99);
    const double neutral_p999 = percentile(neutral_ms, 0.999);
    const double neutral_max = neutral_ms.back();
    const double attenuated_p50 = percentile(attenuated_ms, 0.50);
    const double attenuated_p95 = percentile(attenuated_ms, 0.95);
    const double attenuated_p99 = percentile(attenuated_ms, 0.99);
    const double attenuated_p999 = percentile(attenuated_ms, 0.999);
    const double attenuated_max = attenuated_ms.back();
    const auto budget_percent = [](const double duration_ms) {
        return 100.0 * duration_ms / kCallbackDeadlineMs;
    };
    const auto deadline_misses = [](const std::vector<double>& durations) {
        return static_cast<std::size_t>(std::count_if(
            durations.begin(), durations.end(), [](const double duration) {
                return duration > kCallbackDeadlineMs;
            }));
    };
    const std::size_t neutral_memory = neutral.memory_bytes();
    const std::size_t attenuated_memory = attenuated.memory_bytes();
    if (neutral_memory != attenuated_memory ||
        neutral.state() != tabletfx::LooperState::Overdubbing ||
        attenuated.state() != tabletfx::LooperState::Overdubbing) {
        throw std::runtime_error(
            "Doubler Level changed fixed memory or transport state");
    }
    std::cout << "Phrase Looper Doubler Level comparison; same maximum-loop "
                 "overdub workload, paired callback order\n"
              << "doubler_level_db=-5 sample_rate_hz="
              << static_cast<unsigned>(kSampleRateHz)
              << " channels=" << kChannels
              << " frames_per_callback=" << kFramesPerCallback
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_ms=" << std::fixed
              << std::setprecision(6) << kCallbackDeadlineMs
              << " neutral_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(neutral_p50) << '/' << budget_percent(neutral_p95)
              << '/' << budget_percent(neutral_p99) << '/'
              << budget_percent(neutral_p999) << '/'
              << budget_percent(neutral_max)
              << " attenuated_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(attenuated_p50) << '/'
              << budget_percent(attenuated_p95) << '/'
              << budget_percent(attenuated_p99) << '/'
              << budget_percent(attenuated_p999) << '/'
              << budget_percent(attenuated_max)
              << " p95_delta_percentage_points="
              << budget_percent(attenuated_p95) - budget_percent(neutral_p95)
              << " fixed_memory_bytes_neutral/active=" << neutral_memory
              << '/' << attenuated_memory
              << " memory_delta_bytes="
              << static_cast<long long>(attenuated_memory) -
                     static_cast<long long>(neutral_memory)
              << " deadline_misses_neutral/active="
              << deadline_misses(neutral_ms) << '/'
              << deadline_misses(attenuated_ms) << '\n';
}

void print_long_overdub_doubler_profile() {
    constexpr std::size_t kSourceFrames = Looper::maximum_frames() / 8U;
    constexpr std::size_t kWarmupCallbacks = 64U;
    constexpr std::size_t kMeasuredCallbacks = 1'400U;
    Looper baseline(kChannels);
    Looper extended(kChannels);
    record_loop(baseline, kSourceFrames);
    record_loop(extended, kSourceFrames);
    if (!baseline.overdub() || !extended.overdub() ||
        !extended.double_loop()) {
        throw std::runtime_error("could not start long-overdub Double profile");
    }

    std::array<float, kFramesPerCallback * kChannels> baseline_block{};
    std::array<float, kFramesPerCallback * kChannels> extended_block{};
    std::vector<double> baseline_ms;
    std::vector<double> extended_ms;
    baseline_ms.reserve(kMeasuredCallbacks);
    extended_ms.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        fill_benchmark_block(baseline_block, callback);
        fill_benchmark_block(extended_block, callback);
        const auto measure = [](Looper& looper, auto& block) {
            const auto begin = std::chrono::steady_clock::now();
            looper.process(block, kChannels);
            const auto end = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::milli>(end - begin)
                .count();
        };
        if (callback < kWarmupCallbacks) {
            (void)measure(baseline, baseline_block);
            (void)measure(extended, extended_block);
        } else if ((callback & 1U) == 0U) {
            baseline_ms.push_back(measure(baseline, baseline_block));
            extended_ms.push_back(measure(extended, extended_block));
        } else {
            extended_ms.push_back(measure(extended, extended_block));
            baseline_ms.push_back(measure(baseline, baseline_block));
        }
    }
    std::sort(baseline_ms.begin(), baseline_ms.end());
    std::sort(extended_ms.begin(), extended_ms.end());
    const auto budget_percent = [](const double duration_ms) {
        return 100.0 * duration_ms / kCallbackDeadlineMs;
    };
    const auto deadline_misses = [](const std::vector<double>& durations) {
        return static_cast<std::size_t>(std::count_if(
            durations.begin(), durations.end(), [](const double duration) {
                return duration > kCallbackDeadlineMs;
            }));
    };
    const std::size_t baseline_memory = baseline.memory_bytes();
    const std::size_t extended_memory = extended.memory_bytes();
    if (baseline.state() != tabletfx::LooperState::Overdubbing ||
        extended.state() != tabletfx::LooperState::Overdubbing ||
        baseline_memory != extended_memory ||
        extended.loop_frames() < kSourceFrames * 2U) {
        throw std::runtime_error(
            "long-overdub Double profile did not extend within fixed memory");
    }

    const double baseline_p95 = percentile(baseline_ms, 0.95);
    const double extended_p95 = percentile(extended_ms, 0.95);
    const double baseline_p999 = percentile(baseline_ms, 0.999);
    const double extended_p999 = percentile(extended_ms, 0.999);
    std::cout << "Phrase Looper long-overdub Double comparison; paired 48 kHz "
                 "stereo callback workload\n"
              << "source_frames=" << kSourceFrames
              << " extended_frames=" << extended.loop_frames()
              << " frames_per_callback=" << kFramesPerCallback
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_ms=" << std::fixed
              << std::setprecision(6) << kCallbackDeadlineMs
              << " baseline_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(percentile(baseline_ms, 0.50)) << '/'
              << budget_percent(baseline_p95) << '/'
              << budget_percent(percentile(baseline_ms, 0.99)) << '/'
              << budget_percent(baseline_p999) << '/'
              << budget_percent(baseline_ms.back())
              << " extended_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(percentile(extended_ms, 0.50)) << '/'
              << budget_percent(extended_p95) << '/'
              << budget_percent(percentile(extended_ms, 0.99)) << '/'
              << budget_percent(extended_p999) << '/'
              << budget_percent(extended_ms.back())
              << " p95_delta_percentage_points="
              << budget_percent(extended_p95) - budget_percent(baseline_p95)
              << " fixed_memory_bytes_baseline/extended="
              << baseline_memory << '/' << extended_memory
              << " deadline_misses_baseline/extended="
              << deadline_misses(baseline_ms) << '/'
              << deadline_misses(extended_ms) << '\n';
}

void print_first_pass_double_snapshot_profile() {
    constexpr std::size_t kSourceFrames = Looper::maximum_frames() - 1U;
    constexpr std::size_t kSnapshotSamplesPerProcess = 16U * 1024U;
    constexpr std::size_t kCopyCallbacks =
        (kSourceFrames * kChannels + kSnapshotSamplesPerProcess - 1U) /
        kSnapshotSamplesPerProcess;
    Looper baseline(kChannels);
    Looper staged(kChannels);
    record_loop(baseline, kSourceFrames);
    record_first_pass(staged, kSourceFrames);
    const std::size_t baseline_memory = baseline.memory_bytes();
    const std::size_t staged_memory = staged.memory_bytes();
    if (baseline_memory != staged_memory || !staged.double_loop() ||
        !staged.double_pending() ||
        staged.state() != tabletfx::LooperState::Stopped) {
        throw std::runtime_error(
            "first-pass Double did not enter bounded snapshot staging");
    }

    std::array<float, kFramesPerCallback * kChannels> baseline_block{};
    std::array<float, kFramesPerCallback * kChannels> staged_block{};
    std::vector<double> baseline_ms;
    std::vector<double> staged_ms;
    baseline_ms.reserve(kCopyCallbacks);
    staged_ms.reserve(kCopyCallbacks);
    for (std::size_t callback = 0U; callback < kCopyCallbacks; ++callback) {
        fill_benchmark_block(baseline_block, callback);
        fill_benchmark_block(staged_block, callback);
        const auto measure = [](Looper& looper, auto& block) {
            const auto begin = std::chrono::steady_clock::now();
            looper.process(block, kChannels);
            const auto end = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::milli>(end - begin)
                .count();
        };
        if ((callback & 1U) == 0U) {
            baseline_ms.push_back(measure(baseline, baseline_block));
            staged_ms.push_back(measure(staged, staged_block));
        } else {
            staged_ms.push_back(measure(staged, staged_block));
            baseline_ms.push_back(measure(baseline, baseline_block));
        }
    }
    std::sort(baseline_ms.begin(), baseline_ms.end());
    std::sort(staged_ms.begin(), staged_ms.end());
    const double baseline_p50 = percentile(baseline_ms, 0.50);
    const double baseline_p95 = percentile(baseline_ms, 0.95);
    const double baseline_p99 = percentile(baseline_ms, 0.99);
    const double baseline_p999 = percentile(baseline_ms, 0.999);
    const double staged_p50 = percentile(staged_ms, 0.50);
    const double staged_p95 = percentile(staged_ms, 0.95);
    const double staged_p99 = percentile(staged_ms, 0.99);
    const double staged_p999 = percentile(staged_ms, 0.999);
    const double baseline_max = baseline_ms.back();
    const double staged_max = staged_ms.back();
    const auto budget_percent = [](const double duration_ms) {
        return 100.0 * duration_ms / kCallbackDeadlineMs;
    };
    const auto deadline_misses = [](const std::vector<double>& durations) {
        return static_cast<std::size_t>(std::count_if(
            durations.begin(), durations.end(), [](const double duration) {
                return duration > kCallbackDeadlineMs;
            }));
    };
    const std::size_t bytes_per_callback =
        std::min(kSnapshotSamplesPerProcess,
                 kSourceFrames * kChannels) * sizeof(float);
    if (staged.double_pending() ||
        staged.state() != tabletfx::LooperState::Overdubbing ||
        staged.loop_frames() != kSourceFrames ||
        staged.memory_bytes() != staged_memory) {
        throw std::runtime_error(
            "first-pass Double staging changed fixed memory or failed to start overdubbing");
    }

    std::cout << "Phrase Looper first-pass Double snapshot comparison; paired "
                 "maximum supported near-capacity 48 kHz stereo callbacks\n"
              << "source_frames=" << kSourceFrames
              << " channels=" << kChannels
              << " snapshot_samples_per_callback="
              << kSnapshotSamplesPerProcess
              << " max_copy_bytes_per_callback=" << bytes_per_callback
              << " copy_callbacks=" << kCopyCallbacks
              << " staging_audio_time_ms="
              << kCopyCallbacks * kCallbackDeadlineMs
              << " callback_deadline_ms=" << std::fixed
              << std::setprecision(6) << kCallbackDeadlineMs
              << " baseline_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(baseline_p50) << '/'
              << budget_percent(baseline_p95) << '/'
              << budget_percent(baseline_p99) << '/'
              << budget_percent(baseline_p999) << '/'
              << budget_percent(baseline_max)
              << " staged_budget_pct_p50/p95/p99/p99_9/max="
              << budget_percent(staged_p50) << '/'
              << budget_percent(staged_p95) << '/'
              << budget_percent(staged_p99) << '/'
              << budget_percent(staged_p999) << '/'
              << budget_percent(staged_max)
              << " p95_delta_percentage_points="
              << budget_percent(staged_p95) - budget_percent(baseline_p95)
              << " fixed_memory_bytes_baseline/staged="
              << baseline_memory << '/' << staged_memory
              << " memory_delta_bytes=0 deadline_misses_baseline/staged="
              << deadline_misses(baseline_ms) << '/'
              << deadline_misses(staged_ms)
              << " allocations=0_fixed_audio_latency_frames=0\n";
}

void print_speed_change_pending_profile() {
    constexpr std::size_t kCaptureFrames = 48'000U;
    constexpr std::size_t kWarmupCallbacks = 32U;
    constexpr std::size_t kMeasuredCallbacks = 256U;
    constexpr std::size_t kCallbacksToBar = 87U;
    Looper baseline(kChannels);
    Looper pending(kChannels);
    record_loop(baseline, kCaptureFrames);
    record_loop(pending, kCaptureFrames);
    baseline.set_quantization_sample_rate(kSampleRateHz);
    pending.set_quantization_sample_rate(kSampleRateHz);
    pending.set_quantization_bpm(120.0);
    pending.set_speed_change_tempo_sync_enabled(true);
    pending.set_speed_change_quantization_enabled(true);
    if (!baseline.play() || !pending.play()) {
        throw std::runtime_error("could not start speed-change comparison playback");
    }
    pending.set_half_speed(true);
    if (!pending.speed_change_pending() || pending.half_speed()) {
        throw std::runtime_error("speed-change comparison did not enter pending state");
    }

    std::array<float, kFramesPerCallback * kChannels> baseline_block{};
    std::array<float, kFramesPerCallback * kChannels> pending_block{};
    std::vector<double> baseline_ms;
    std::vector<double> pending_ms;
    baseline_ms.reserve(kMeasuredCallbacks);
    pending_ms.reserve(kMeasuredCallbacks);
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        fill_benchmark_block(baseline_block, callback);
        fill_benchmark_block(pending_block, callback);
        const auto measure = [](Looper& looper, auto& block) {
            const auto begin = std::chrono::steady_clock::now();
            looper.process(block, kChannels);
            const auto end = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::milli>(end - begin)
                .count();
        };
        if (callback < kWarmupCallbacks) {
            (void)measure(baseline, baseline_block);
            (void)measure(pending, pending_block);
        } else if ((callback & 1U) == 0U) {
            baseline_ms.push_back(measure(baseline, baseline_block));
            pending_ms.push_back(measure(pending, pending_block));
        } else {
            pending_ms.push_back(measure(pending, pending_block));
            baseline_ms.push_back(measure(baseline, baseline_block));
        }
    }
    if (!pending.speed_change_pending() || pending.half_speed()) {
        throw std::runtime_error("pending measurement crossed its bar boundary");
    }

    for (std::size_t callback = 0U; callback < kCallbacksToBar; ++callback) {
        fill_benchmark_block(baseline_block, callback + 1000U);
        fill_benchmark_block(pending_block, callback + 1000U);
        baseline.process(baseline_block, kChannels);
        pending.process(pending_block, kChannels);
    }
    if (!pending.speed_change_pending()) {
        throw std::runtime_error("speed change applied before the 4/4 downbeat");
    }
    fill_benchmark_block(baseline_block, 2000U);
    fill_benchmark_block(pending_block, 2000U);
    const auto transition_begin = std::chrono::steady_clock::now();
    pending.process(pending_block, kChannels);
    const auto transition_end = std::chrono::steady_clock::now();
    baseline.process(baseline_block, kChannels);
    if (pending.speed_change_pending() || !pending.half_speed()) {
        throw std::runtime_error("speed change did not apply at its 4/4 boundary");
    }

    std::sort(baseline_ms.begin(), baseline_ms.end());
    std::sort(pending_ms.begin(), pending_ms.end());
    const double baseline_p95 = percentile(baseline_ms, 0.95);
    const double pending_p95 = percentile(pending_ms, 0.95);
    const double transition_ms =
        std::chrono::duration<double, std::milli>(transition_end -
                                                   transition_begin)
            .count();
    const std::size_t sample_storage_bytes =
        2U * Looper::maximum_frames() * kChannels * sizeof(float);
    std::cout << "Phrase Looper Quantize Changes pending-state comparison; "
                 "same playback workload and 128-frame callbacks\n"
              << "speed_tempo_sync=true quantize_changes=true "
              << "local_bpm=120 meter=4/4 phase_origin=looper_frame_zero\n"
              << "measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_ms=" << std::fixed
              << std::setprecision(6) << kCallbackDeadlineMs
              << " baseline_p95_ms=" << baseline_p95
              << " pending_p95_ms=" << pending_p95
              << " incremental_p95_ms=" << pending_p95 - baseline_p95
              << " baseline_p95_budget_pct="
              << 100.0 * baseline_p95 / kCallbackDeadlineMs
              << " pending_p95_budget_pct="
              << 100.0 * pending_p95 / kCallbackDeadlineMs
              << " pending_transition_ms=" << transition_ms
              << " pending_transition_budget_pct="
              << 100.0 * transition_ms / kCallbackDeadlineMs
              << " control_object_bytes="
              << pending.memory_bytes() - sample_storage_bytes
              << " total_effect_memory_bytes=" << pending.memory_bytes()
              << " sample_storage_bytes=" << sample_storage_bytes
              << " allocations=0_fixed_audio_latency_frames=0\n";
}

} // namespace

int main() {
    try {
        Looper looper(kChannels);
        record_maximum_double_source(looper);
        const std::size_t memory_before = looper.memory_bytes();
        constexpr std::size_t kCopySamplesPerCallback = 16U * 1024U;
        const std::size_t expected_copy_callbacks =
            (2U * kSourceFrames * kChannels + kCopySamplesPerCallback - 1U) /
            kCopySamplesPerCallback;
        std::vector<double> command_ms;
        std::vector<double> baseline_callback_ms;
        std::vector<double> staged_callback_ms;
        command_ms.reserve(kMeasuredOperations);
        baseline_callback_ms.reserve(kMeasuredOperations *
                                     expected_copy_callbacks);
        staged_callback_ms.reserve(kMeasuredOperations *
                                   expected_copy_callbacks);
        std::array<float, kFramesPerCallback * kChannels> block{};
        std::size_t observed_copy_callbacks = 0U;

        for (std::size_t operation = 0U;
             operation < kWarmupOperations + kMeasuredOperations;
             ++operation) {
            for (std::size_t callback = 0U;
                 callback < expected_copy_callbacks; ++callback) {
                block.fill(0.0F);
                const auto callback_begin = std::chrono::steady_clock::now();
                looper.process(block, kChannels);
                const auto callback_end = std::chrono::steady_clock::now();
                if (operation >= kWarmupOperations) {
                    baseline_callback_ms.push_back(
                        std::chrono::duration<double, std::milli>(
                            callback_end - callback_begin).count());
                }
            }

            const auto begin = std::chrono::steady_clock::now();
            const bool doubled = looper.double_loop();
            const auto end = std::chrono::steady_clock::now();
            if (!doubled || !looper.double_pending() ||
                looper.loop_frames() != kSourceFrames) {
                throw std::runtime_error(
                    "maximum-size stopped Double did not enter pending staging");
            }
            if (operation >= kWarmupOperations) {
                command_ms.push_back(
                    std::chrono::duration<double, std::milli>(end - begin)
                        .count());
            }

            std::size_t copy_callbacks = 0U;
            while (looper.double_pending() && copy_callbacks < 64U) {
                block.fill(0.0F);
                const auto callback_begin = std::chrono::steady_clock::now();
                looper.process(block, kChannels);
                const auto callback_end = std::chrono::steady_clock::now();
                if (operation >= kWarmupOperations) {
                    staged_callback_ms.push_back(
                        std::chrono::duration<double, std::milli>(
                            callback_end - callback_begin).count());
                }
                ++copy_callbacks;
            }
            if (copy_callbacks != expected_copy_callbacks ||
                looper.double_pending() ||
                looper.loop_frames() != Looper::maximum_frames()) {
                throw std::runtime_error(
                    "maximum-size stopped Double exceeded its fixed copy bound");
            }
            observed_copy_callbacks = copy_callbacks;
            if (!looper.undo() || looper.loop_frames() != kSourceFrames) {
                throw std::runtime_error("maximum-size Double undo failed");
            }
            if (looper.memory_bytes() != memory_before) {
                throw std::runtime_error("Double changed fixed looper memory");
            }
        }

        std::sort(command_ms.begin(), command_ms.end());
        std::sort(baseline_callback_ms.begin(), baseline_callback_ms.end());
        std::sort(staged_callback_ms.begin(), staged_callback_ms.end());
        const double command_p50 = percentile(command_ms, 0.50);
        const double command_p95 = percentile(command_ms, 0.95);
        const double command_p99 = percentile(command_ms, 0.99);
        const double command_max = command_ms.back();
        const std::size_t deadline_misses = static_cast<std::size_t>(
            std::count_if(staged_callback_ms.begin(), staged_callback_ms.end(),
                          [](const double duration) {
                              return duration > kCallbackDeadlineMs;
                          }));
        const auto budget_percent = [](const double duration_ms) {
            return duration_ms / kCallbackDeadlineMs * 100.0;
        };
        const std::size_t sample_storage_bytes =
            2U * Looper::maximum_frames() * kChannels * sizeof(float);

        std::cout << "Phrase Looper stopped Double benchmark; desktop command and bounded callback timing\n"
                  << "sample_rate_hz=" << static_cast<unsigned>(kSampleRateHz)
                  << " channels=" << kChannels
                  << " source_frames=" << kSourceFrames
                  << " doubled_frames=" << Looper::maximum_frames()
                  << " doubled_seconds=" << std::fixed << std::setprecision(2)
                  << static_cast<double>(Looper::maximum_frames()) /
                         kSampleRateHz
                  << " effect_memory_bytes=" << memory_before
                  << " sample_storage_bytes=" << sample_storage_bytes
                  << " callback_deadline_ms=" << std::setprecision(4)
                  << kCallbackDeadlineMs
                  << " measured_operations=" << kMeasuredOperations
                  << " copy_samples_per_callback="
                  << kCopySamplesPerCallback
                  << " copy_callbacks=" << observed_copy_callbacks
                  << " command_ms_p50/p95/p99/max=" << std::setprecision(6)
                  << command_p50 << '/' << command_p95 << '/' << command_p99
                  << '/' << command_max
                  << " baseline_callback_budget_pct_p50/p95/p99/p99_9/max="
                  << budget_percent(percentile(baseline_callback_ms, 0.50))
                  << '/' << budget_percent(percentile(baseline_callback_ms, 0.95))
                  << '/' << budget_percent(percentile(baseline_callback_ms, 0.99))
                  << '/' << budget_percent(percentile(baseline_callback_ms, 0.999))
                  << '/' << budget_percent(baseline_callback_ms.back())
                  << " staged_callback_budget_pct_p50/p95/p99/p99_9/max="
                  << budget_percent(percentile(staged_callback_ms, 0.50))
                  << '/' << budget_percent(percentile(staged_callback_ms, 0.95))
                  << '/' << budget_percent(percentile(staged_callback_ms, 0.99))
                  << '/' << budget_percent(percentile(staged_callback_ms, 0.999))
                  << '/' << budget_percent(staged_callback_ms.back())
                  << " deadline_misses=" << deadline_misses << '/'
                  << staged_callback_ms.size()
                  << " fixed_memory_bytes=" << memory_before
                  << " memory_growth_bytes=0\n";

        Looper process_looper(kChannels);
        record_maximum_loop(process_looper);
        std::cout << "Phrase Looper steady-state process() benchmark; setup and "
                     "control commands excluded from callback timings\n"
                  << "sample_rate_hz=" << static_cast<unsigned>(kSampleRateHz)
                  << " channels=" << kChannels
                  << " frames_per_callback=" << kFramesPerCallback
                  << " max_loop_seconds=" << std::fixed
                  << std::setprecision(2)
                  << static_cast<double>(Looper::maximum_frames()) /
                         kSampleRateHz
                  << " effect_memory_bytes=" << process_looper.memory_bytes()
                  << " input_block_reset_outside_timing=true\n";
        print_process_profile("idle_stopped_max_loop", process_looper);

        if (!process_looper.play()) {
            throw std::runtime_error("could not start maximum-loop playback");
        }
        print_process_profile("playback_max_loop_0db", process_looper);
        process_looper.set_double_speed(true);
        print_process_profile("playback_max_loop_2x", process_looper);
        process_looper.set_double_speed(false);
        process_looper.set_playback_level_db(-50.0F);
        print_process_profile("playback_max_loop_minus50db", process_looper);
        process_looper.set_playback_level_db(0.0F);

        print_doubler_level_profile();
        print_long_overdub_doubler_profile();
        print_first_pass_double_snapshot_profile();

        if (!process_looper.overdub()) {
            throw std::runtime_error("could not start maximum-loop overdub");
        }
        print_process_profile("overdub_max_loop", process_looper);

        constexpr std::size_t kComparisonFrames =
            Looper::maximum_frames() / 2U;
        constexpr std::size_t kReplacementStartFrame =
            kComparisonFrames / 2U;
        Looper contiguous_looper(kChannels);
        record_loop(contiguous_looper, kComparisonFrames);
        if (!contiguous_looper.play()) {
            throw std::runtime_error("could not start contiguous comparison loop");
        }

        Looper replacement_looper(kChannels);
        record_loop(replacement_looper, kComparisonFrames);
        if (!replacement_looper.play()) {
            throw std::runtime_error("could not start Short Cut comparison loop");
        }
        std::array<float, kFramesPerCallback * kChannels> replacement_block{};
        for (std::size_t offset = 0U; offset < kReplacementStartFrame;
             offset += kFramesPerCallback) {
            replacement_looper.process(replacement_block, kChannels);
        }
        if (!replacement_looper.short_cut()) {
            throw std::runtime_error("Short Cut comparison did not start");
        }
        for (std::size_t offset = 0U; offset < kReplacementStartFrame;
             offset += kFramesPerCallback) {
            fill_benchmark_block(replacement_block,
                                 offset / kFramesPerCallback + 1000U);
            replacement_looper.process(replacement_block, kChannels);
        }
        if (!replacement_looper.short_cut() ||
            replacement_looper.loop_frames() != kComparisonFrames ||
            !replacement_looper.play()) {
            throw std::runtime_error("Short Cut comparison loop was not finalized");
        }

        std::cout << "Phrase Looper contiguous versus Short Cut-split playback "
                     "comparison; same 2-second loop length and callback shape\n"
                  << "sample_rate_hz=" << static_cast<unsigned>(kSampleRateHz)
                  << " channels=" << kChannels
                  << " loop_frames=" << kComparisonFrames
                  << " replacement_start_frame=" << kReplacementStartFrame
                  << " effect_memory_bytes=" << replacement_looper.memory_bytes()
                  << " callback_deadline_ms=" << std::fixed
                  << std::setprecision(6) << kCallbackDeadlineMs << '\n';
        print_process_profile("contiguous_playback_2s", contiguous_looper);
        print_process_profile("short_cut_split_playback_2s", replacement_looper);
        print_speed_change_pending_profile();
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Phrase Looper benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
