#include "tabletfx/audio/wasapi_backend.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

bool expect(std::uint32_t actual, std::uint32_t expected,
            const char* description) {
    if (actual == expected) return true;
    std::fprintf(stderr, "WASAPI_PERIOD_TEST_FAIL %s: expected %u, got %u\n",
                 description, expected, actual);
    return false;
}

bool expect_size(std::size_t actual, std::size_t expected,
                 const char* description) {
    if (actual == expected) return true;
    std::fprintf(stderr, "WASAPI_PERIOD_TEST_FAIL %s: expected %zu, got %zu\n",
                 description, expected, actual);
    return false;
}

bool expect_true(bool actual, const char* description) {
    if (actual) return true;
    std::fprintf(stderr, "WASAPI_PERIOD_TEST_FAIL %s\n", description);
    return false;
}

bool test_device_rate_adapter() {
    using tabletfx::audio::detail::FloatRateBoundaryAdapter;
    constexpr double kPi = 3.14159265358979323846;

    FloatRateBoundaryAdapter bypass;
    if (!expect_true(bypass.configure(48000U, 48000U, 2U, 64U),
                     "configure equal-rate bypass")) return false;
    const std::array<float, 6> passthrough{0.125F, -0.25F, 0.5F,
                                            -0.75F, 0.875F, -1.0F};
    std::array<float, 6> bypass_output{};
    if (!expect_size(bypass.push(passthrough.data(), 3U), 0U,
                     "equal-rate input queue drop count")) return false;
    if (!expect_size(bypass.pull(bypass_output.data(), 3U), 3U,
                     "equal-rate output frame count")) return false;
    if (!std::equal(passthrough.begin(), passthrough.end(),
                    bypass_output.begin())) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL equal-rate path must be bit-exact\n");
        return false;
    }
    if (!expect_size(bypass.latency_output_frames(), 0U,
                     "equal-rate path has no resampler lookahead")) return false;

    FloatRateBoundaryAdapter invalid;
    if (!expect_true(!invalid.configure(7999U, 48000U, 1U, 64U),
                     "reject input below supported endpoint rate")) return false;
    if (!expect_true(!invalid.configure(48000U, 48000U, 9U, 64U),
                     "reject unsupported channel count")) return false;

    // An 8 kHz endpoint chunk expands sixfold into the 48 kHz engine. The
    // production drain helper must append all output, not just one callback's
    // worth, and remain allocation-free while processing packets larger than
    // that engine block.
    constexpr std::size_t kCaptureInputFrames = 128U;
    constexpr std::size_t kCaptureEngineBlockFrames = 128U;
    constexpr std::size_t kMinimumRateExpansion = 6U;
    FloatRateBoundaryAdapter minimum_rate_capture;
    if (!expect_true(minimum_rate_capture.configure(
                         8000U, 48000U, 2U, 512U),
                     "configure 8-to-48 kHz capture converter")) return false;
    const std::size_t capture_scratch_frames =
        tabletfx::audio::detail::rate_boundary_output_capacity(
            kCaptureInputFrames, 8000U, 48000U,
            minimum_rate_capture.latency_output_frames());
    if (!expect_true(capture_scratch_frames >
                         kCaptureInputFrames * kMinimumRateExpansion &&
                         capture_scratch_frames <=
                             kCaptureInputFrames * kMinimumRateExpansion + 64U,
                     "capture scratch covers sixfold expansion and lookahead")) {
        return false;
    }
    std::array<float, kCaptureInputFrames * 2U> capture_input{};
    std::array<float,
               (kCaptureInputFrames * kMinimumRateExpansion + 64U) * 2U>
        capture_output{};
    constexpr std::size_t kCapturePackets = 64U;
    std::size_t captured_engine_frames = 0U;
    std::size_t maximum_packet_engine_frames = 0U;
    std::size_t engine_ring_frames =
        minimum_rate_capture.latency_output_frames();
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool capture_stream_ok = true;
    for (std::size_t packet = 0U; packet < kCapturePackets; ++packet) {
        if (minimum_rate_capture.push(capture_input.data(),
                                      kCaptureInputFrames) != 0U) {
            capture_stream_ok = false;
            break;
        }
        const std::size_t packet_frames =
            tabletfx::audio::detail::drain_rate_boundary(
                minimum_rate_capture, capture_output.data(),
                capture_scratch_frames,
                [&captured_engine_frames](const float*, std::size_t frames) {
                    captured_engine_frames += frames;
                });
        maximum_packet_engine_frames =
            std::max(maximum_packet_engine_frames, packet_frames);
        engine_ring_frames += packet_frames;
        const std::size_t engine_frames_due =
            kCaptureInputFrames * kMinimumRateExpansion;
        if (engine_ring_frames < engine_frames_due) {
            capture_stream_ok = false;
            break;
        }
        engine_ring_frames -= engine_frames_due;
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t capture_allocations =
        allocation_count.load(std::memory_order_relaxed);
    const std::size_t expected_capture_frames =
        kCapturePackets * kCaptureInputFrames * kMinimumRateExpansion;
    if (!expect_true(capture_stream_ok &&
                         maximum_packet_engine_frames >
                             kCaptureEngineBlockFrames &&
                         captured_engine_frames +
                                 minimum_rate_capture.latency_output_frames() + 2U >=
                             expected_capture_frames &&
                         captured_engine_frames <= expected_capture_frames &&
                         engine_ring_frames <=
                             minimum_rate_capture.latency_output_frames() + 2U,
                     "8-to-48 kHz capture drains each chunk and keeps engine ring fed")) {
        return false;
    }
    if (!expect_size(capture_allocations, 0U,
                     "8-to-48 kHz capture conversion allocates nothing")) return false;

    FloatRateBoundaryAdapter upsampler;
    if (!expect_true(upsampler.configure(44100U, 48000U, 1U, 2048U),
                     "configure 44.1-to-48 kHz converter")) return false;
    std::vector<float> upsampled;
    upsampled.reserve(48064U);
    std::array<float, 256> source_chunk{};
    std::array<float, 256> converted_chunk{};
    constexpr std::size_t kInputFrames = 44100U;
    constexpr std::size_t kInputBlock = 128U;
    for (std::size_t offset = 0U; offset < kInputFrames; offset += kInputBlock) {
        const std::size_t count = std::min(kInputBlock, kInputFrames - offset);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const double time = static_cast<double>(offset + frame) / 44100.0;
            source_chunk[frame] = static_cast<float>(
                std::sin(2.0 * kPi * 440.0 * time));
        }
        if (!expect_size(upsampler.push(source_chunk.data(), count), 0U,
                         "bounded 44.1 kHz input queue")) return false;
        while (true) {
            const std::size_t produced = upsampler.pull(
                converted_chunk.data(), kInputBlock);
            if (produced == 0U) break;
            upsampled.insert(upsampled.end(), converted_chunk.begin(),
                             converted_chunk.begin() +
                                 static_cast<std::ptrdiff_t>(produced));
        }
    }
    if (!expect_true(upsampled.size() >= 47980U && upsampled.size() <= 48000U,
                     "44.1-to-48 kHz frame count stays within filter lookahead")) {
        return false;
    }
    double tone_error_squared = 0.0;
    std::size_t tone_samples = 0U;
    for (std::size_t frame = 128U; frame + 128U < upsampled.size(); ++frame) {
        const double expected = std::sin(2.0 * kPi * 440.0 * frame / 48000.0);
        const double error = static_cast<double>(upsampled[frame]) - expected;
        tone_error_squared += error * error;
        ++tone_samples;
    }
    const double tone_rmse = std::sqrt(tone_error_squared / tone_samples);
    if (tone_rmse > 0.015) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL 440 Hz resampling RMSE %.8f > 0.015\n",
                     tone_rmse);
        return false;
    }

    FloatRateBoundaryAdapter render_rate_converter;
    if (!expect_true(render_rate_converter.configure(48000U, 44100U, 1U, 2048U),
                     "configure 48-to-44.1 kHz render converter")) return false;
    std::vector<float> render_rate_output;
    render_rate_output.reserve(44164U);
    constexpr std::size_t kEngineFrames = 48000U;
    for (std::size_t offset = 0U; offset < kEngineFrames; offset += kInputBlock) {
        const std::size_t count = std::min(kInputBlock, kEngineFrames - offset);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const double time = static_cast<double>(offset + frame) / 48000.0;
            source_chunk[frame] = static_cast<float>(
                std::sin(2.0 * kPi * 440.0 * time));
        }
        if (!expect_size(render_rate_converter.push(source_chunk.data(), count), 0U,
                         "bounded 48 kHz render input queue")) return false;
        while (true) {
            const std::size_t produced = render_rate_converter.pull(
                converted_chunk.data(), kInputBlock);
            if (produced == 0U) break;
            render_rate_output.insert(
                render_rate_output.end(), converted_chunk.begin(),
                converted_chunk.begin() + static_cast<std::ptrdiff_t>(produced));
        }
    }
    if (!expect_true(render_rate_output.size() >= 44080U &&
                         render_rate_output.size() <= 44100U,
                     "48-to-44.1 kHz frame count stays within filter lookahead")) {
        return false;
    }
    double render_tone_error_squared = 0.0;
    std::size_t render_tone_samples = 0U;
    for (std::size_t frame = 128U;
         frame + 128U < render_rate_output.size(); ++frame) {
        const double expected =
            std::sin(2.0 * kPi * 440.0 * frame / 44100.0);
        const double error = static_cast<double>(render_rate_output[frame]) - expected;
        render_tone_error_squared += error * error;
        ++render_tone_samples;
    }
    const double render_tone_rmse = std::sqrt(
        render_tone_error_squared / render_tone_samples);
    if (render_tone_rmse > 0.015) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL render 440 Hz RMSE %.8f > 0.015\n",
                     render_tone_rmse);
        return false;
    }

    FloatRateBoundaryAdapter downsampler;
    if (!expect_true(downsampler.configure(96000U, 48000U, 1U, 2048U),
                     "configure 96-to-48 kHz converter")) return false;
    std::vector<float> downsampled;
    downsampled.reserve(48064U);
    constexpr std::size_t kHighRateFrames = 96000U;
    for (std::size_t offset = 0U; offset < kHighRateFrames; offset += kInputBlock) {
        const std::size_t count = std::min(kInputBlock, kHighRateFrames - offset);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const double time = static_cast<double>(offset + frame) / 96000.0;
            source_chunk[frame] = static_cast<float>(
                std::sin(2.0 * kPi * 30000.0 * time));
        }
        if (!expect_size(downsampler.push(source_chunk.data(), count), 0U,
                         "bounded 96 kHz input queue")) return false;
        while (true) {
            const std::size_t produced = downsampler.pull(
                converted_chunk.data(), kInputBlock);
            if (produced == 0U) break;
            downsampled.insert(downsampled.end(), converted_chunk.begin(),
                               converted_chunk.begin() +
                                   static_cast<std::ptrdiff_t>(produced));
        }
    }
    double alias_power = 0.0;
    std::size_t alias_samples = 0U;
    for (std::size_t frame = 128U; frame + 128U < downsampled.size(); ++frame) {
        alias_power += static_cast<double>(downsampled[frame]) * downsampled[frame];
        ++alias_samples;
    }
    const double alias_rms = std::sqrt(alias_power / alias_samples);
    if (alias_rms > 0.08) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL 30 kHz alias RMS %.8f > 0.08\n",
                     alias_rms);
        return false;
    }

    // Benchmark the actual streaming push/pull path at 128 stereo frames.
    // Configure and allocate everything before measuring callback operations.
    FloatRateBoundaryAdapter benchmark;
    if (!expect_true(benchmark.configure(44100U, 48000U, 2U, 512U),
                     "configure stereo converter benchmark")) return false;
    std::array<float, 512> benchmark_input{};
    std::array<float, 256> benchmark_output{};
    constexpr std::size_t kWarmupBlocks = 512U;
    constexpr std::size_t kMeasuredBlocks = 20000U;
    std::vector<double> callback_nanoseconds(kMeasuredBlocks, 0.0);
    auto stream_block = [&benchmark, &benchmark_input, &benchmark_output]() noexcept {
        std::size_t written = 0U;
        while (written < 128U) {
            const std::size_t pulled = benchmark.pull(
                benchmark_output.data() + written * 2U, 128U - written);
            written += pulled;
            if (written == 128U) break;
            const std::size_t needed = benchmark.input_frames_needed(
                128U - written);
            if (needed == 0U || needed > 256U) return false;
            if (benchmark.push(benchmark_input.data(), needed) != 0U) return false;
        }
        return true;
    };
    for (std::size_t block = 0U; block < kWarmupBlocks; ++block) {
        if (!expect_true(stream_block(), "converter benchmark warmup progress")) {
            return false;
        }
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const auto start = std::chrono::steady_clock::now();
    bool benchmark_ok = true;
    for (std::size_t block = 0U; block < kMeasuredBlocks; ++block) {
        const auto block_start = std::chrono::steady_clock::now();
        if (!stream_block()) {
            benchmark_ok = false;
            break;
        }
        const auto block_finish = std::chrono::steady_clock::now();
        callback_nanoseconds[block] =
            std::chrono::duration<double, std::nano>(block_finish - block_start).count();
    }
    const auto finish = std::chrono::steady_clock::now();
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect_true(benchmark_ok, "converter benchmark makes progress")) return false;
    if (!expect_size(allocations, 0U,
                     "converter callback allocation count")) return false;
    const double elapsed_seconds = std::chrono::duration<double>(finish - start).count();
    const double audio_seconds =
        static_cast<double>(kMeasuredBlocks) * 128.0 / 48000.0;
    const double realtime_percent = elapsed_seconds / audio_seconds * 100.0;
    std::sort(callback_nanoseconds.begin(), callback_nanoseconds.end());
    const auto percentile_ns = [&callback_nanoseconds](double percentile) {
        const std::size_t index = static_cast<std::size_t>(
            std::ceil(percentile * callback_nanoseconds.size())) - 1U;
        return callback_nanoseconds[index];
    };
    constexpr double kCallbackDeadlineNs = 128.0 * 1.0e9 / 48000.0;
    const auto deadline_percent = [=](double nanoseconds) {
        return nanoseconds / kCallbackDeadlineNs * 100.0;
    };
    std::printf("WASAPI_RATE_BENCH 44100->48000 stereo blocks=%zu elapsed_ms=%.3f "
                "mean_realtime_cpu_percent=%.5f "
                "callback_budget_pct_p50/p95/p99/p99.9/max=%.5f/%.5f/%.5f/%.5f/%.5f "
                "adapter_memory_bytes=%zu adapter_object_bytes=%zu "
                "lookahead_output_frames=%zu allocations=%zu\n",
                kMeasuredBlocks, elapsed_seconds * 1000.0, realtime_percent,
                deadline_percent(percentile_ns(0.50)),
                deadline_percent(percentile_ns(0.95)),
                deadline_percent(percentile_ns(0.99)),
                deadline_percent(percentile_ns(0.999)),
                deadline_percent(callback_nanoseconds.back()),
                benchmark.memory_bytes(), sizeof(benchmark),
                benchmark.latency_output_frames(), allocations);
    return true;
}

} // namespace

int main() {
    using tabletfx::audio::detail::choose_shared_mode_period_frames;
    using tabletfx::audio::detail::legacy_fallback_requires_new_audio_client;
    using tabletfx::audio::detail::SharedModePeriodInitStatus;

    if (!test_device_rate_adapter()) return 1;

    if (!expect(choose_shared_mode_period_frames(128, 4, 48, 448), 128,
                "exact preferred period")) return 1;
    if (!expect(choose_shared_mode_period_frames(129, 100, 100, 400), 100,
                "nearest lower multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(199, 100, 100, 400), 200,
                "nearest upper multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(150, 100, 100, 400), 100,
                "tie prefers lower latency")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 64, 130, 300), 192,
                "minimum rounds to first valid multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(1000, 64, 64, 256), 256,
                "maximum rounds to last valid multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 8, 50, 54), 0,
                "no multiple in the range")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 0, 48, 448), 0,
                "zero fundamental period")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 4, 448, 48), 0,
                "invalid min and max")) return 1;

    if (legacy_fallback_requires_new_audio_client(
            SharedModePeriodInitStatus::not_attempted)) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL query/period fallback should reuse client\n");
        return 1;
    }
    if (!legacy_fallback_requires_new_audio_client(
            SharedModePeriodInitStatus::attempted_but_failed)) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL failed period init must reactivate client\n");
        return 1;
    }

    std::puts("WASAPI period selection and fallback tests passed");
    return 0;
}
