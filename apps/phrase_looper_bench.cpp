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

} // namespace

int main() {
    try {
        Looper looper(kChannels);
        record_maximum_double_source(looper);
        const std::size_t memory_before = looper.memory_bytes();
        std::vector<double> durations_ms;
        durations_ms.reserve(kMeasuredOperations);

        for (std::size_t operation = 0U;
             operation < kWarmupOperations + kMeasuredOperations;
             ++operation) {
            const auto begin = std::chrono::steady_clock::now();
            const bool doubled = looper.double_loop();
            const auto end = std::chrono::steady_clock::now();
            if (!doubled || looper.loop_frames() != Looper::maximum_frames()) {
                throw std::runtime_error("maximum-size Double failed");
            }
            if (operation >= kWarmupOperations) {
                durations_ms.push_back(
                    std::chrono::duration<double, std::milli>(end - begin)
                        .count());
            }
            if (!looper.undo() || looper.loop_frames() != kSourceFrames) {
                throw std::runtime_error("maximum-size Double undo failed");
            }
            if (looper.memory_bytes() != memory_before) {
                throw std::runtime_error("Double changed fixed looper memory");
            }
        }

        std::sort(durations_ms.begin(), durations_ms.end());
        const double p50 = percentile(durations_ms, 0.50);
        const double p95 = percentile(durations_ms, 0.95);
        const double p99 = percentile(durations_ms, 0.99);
        const double maximum = durations_ms.back();
        const std::size_t deadline_misses = static_cast<std::size_t>(
            std::count_if(durations_ms.begin(), durations_ms.end(),
                          [](const double duration) {
                              return duration > kCallbackDeadlineMs;
                          }));
        const std::size_t sample_storage_bytes =
            2U * Looper::maximum_frames() * kChannels * sizeof(float);

        std::cout << "Phrase Looper one-time Double benchmark; desktop command "
                     "timing only, separate from steady-state process() cost\n"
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
                  << " double_ms_p50=" << p50
                  << " double_ms_p95=" << p95
                  << " double_ms_p99=" << p99
                  << " double_ms_max=" << maximum
                  << " max_deadline_percent="
                  << (100.0 * maximum / kCallbackDeadlineMs)
                  << " deadline_misses=" << deadline_misses << '/'
                  << kMeasuredOperations << '\n';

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
        process_looper.set_playback_level_db(-50.0F);
        print_process_profile("playback_max_loop_minus50db", process_looper);
        process_looper.set_playback_level_db(0.0F);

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
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Phrase Looper benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
