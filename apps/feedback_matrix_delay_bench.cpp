#include "tabletfx/effects/feedback_matrix_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackBudgetUs =
    static_cast<double>(kBlockFrames) * 1000000.0 / kSampleRate;
constexpr double kPi = 3.14159265358979323846;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const auto index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

std::array<float, kBlockSamples> source_audio() {
    std::array<float, kBlockSamples> audio{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double phase =
            2.0 * kPi * 110.0 * static_cast<double>(frame) / kSampleRate;
        const float left = static_cast<float>(
            0.18 * std::sin(phase) + 0.035 * std::sin(2.0 * phase));
        const float right = static_cast<float>(
            0.16 * std::sin(phase * 1.013) + 0.025 * std::sin(2.0 * phase));
        audio[frame * 2U] = left;
        audio[frame * 2U + 1U] = right;
    }
    return audio;
}

bool run_profile(std::string_view name, std::uint8_t line_count,
                 float diffusion_percent,
                 const std::array<float, kBlockSamples>& source) {
    tabletfx::FeedbackMatrixDelayParameters parameters;
    parameters.line_count = line_count;
    parameters.matrix_diffusion_percent = diffusion_percent;
    // Exercise the one-second default allocation rather than reserving the
    // full three-MiB cap for every benchmark profile.
    tabletfx::FeedbackMatrixDelay effect(kSampleRate, 1000.0F, parameters);
    auto block = source;
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    double checksum = 0.0;
    bool finite = true;
    std::size_t allocations = 0U;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = source;
        const auto start = std::chrono::steady_clock::now();
        watch_allocations.store(true, std::memory_order_relaxed);
        effect.process(block, kChannels);
        watch_allocations.store(false, std::memory_order_relaxed);
        const auto finish = std::chrono::steady_clock::now();
        for (const float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            durations.push_back(
                std::chrono::duration<double, std::micro>(finish - start).count());
            allocations +=
                process_allocations.exchange(0U, std::memory_order_relaxed);
        } else {
            process_allocations.store(0U, std::memory_order_relaxed);
        }
    }
    std::sort(durations.begin(), durations.end());
    const auto percentage = [](double duration_us) {
        return 100.0 * duration_us / kCallbackBudgetUs;
    };
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations.begin(), durations.end(),
                      [](double duration_us) {
                          return duration_us > kCallbackBudgetUs;
                      }));

    std::cout << "profile=" << name
              << " active_lines=" << static_cast<unsigned>(line_count)
              << " diffusion_percent=" << diffusion_percent
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " channels=" << kChannels
              << " callback_frames=" << kBlockFrames
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kCallbackBudgetUs
              << " memory_bytes=" << effect.memory_bytes()
              << " maximum_delay_ms=" << effect.maximum_delay_ms()
              << " algorithmic_latency_samples=0"
              << " process_allocations=" << allocations
              << " p50_us=" << percentile(durations, 0.50)
              << " p50_percent=" << percentage(percentile(durations, 0.50))
              << " p95_us=" << percentile(durations, 0.95)
              << " p95_percent=" << percentage(percentile(durations, 0.95))
              << " p99_us=" << percentile(durations, 0.99)
              << " p99_percent=" << percentage(percentile(durations, 0.99))
              << " p99_9_us=" << percentile(durations, 0.999)
              << " p99_9_percent=" << percentage(percentile(durations, 0.999))
              << " max_us=" << durations.back()
              << " max_percent=" << percentage(durations.back())
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept {
    std::free(memory);
}

int main() {
    std::cout << "Project-authored Feedback Matrix Delay benchmark; Ryzen/desktop "
                 "result only; warmup="
              << kWarmupCallbacks << " callbacks; measured="
              << kMeasuredCallbacks << " callbacks\n";
    const auto source = source_audio();
    bool okay = true;
    okay = run_profile("single_line", 1U, 0.0F, source) && okay;
    okay = run_profile("four_line_default", 4U, 0.0F, source) && okay;
    okay = run_profile("four_line_diffused", 4U, 75.0F, source) && okay;
    okay = run_profile("eight_line_matrix", 8U, 0.0F, source) && okay;
    okay = run_profile("eight_line_diffused", 8U, 75.0F, source) && okay;
    return okay ? EXIT_SUCCESS : EXIT_FAILURE;
}
