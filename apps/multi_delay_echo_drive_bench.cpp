#include "tabletfx/effects/multi_delay.hpp"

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
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kDeadlineNs =
    1.0e9 * static_cast<double>(kFrames) / kSampleRate;
constexpr double kTwoPi = 6.28318530717958647692;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double fraction) {
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

void prepare_guitar(std::array<float, kSamples>& block,
                    const std::size_t callback) {
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double time =
            (static_cast<double>(callback) * kFrames + frame) / kSampleRate;
        const float left = static_cast<float>(
            0.20 * std::sin(kTwoPi * 110.0 * time) +
            0.09 * std::sin(kTwoPi * 440.0 * time) +
            0.025 * std::sin(kTwoPi * 1760.0 * time));
        block[frame * 2U] = left;
        block[frame * 2U + 1U] = left * 0.91F;
    }
}

bool run() {
    tabletfx::MultiDelayParameters off_parameters;
    off_parameters.topology = tabletfx::MultiDelayTopology::quad_tap;
    off_parameters.time_ms = {60.0F, 80.0F, 105.0F, 135.0F};
    off_parameters.feedback = {0.35F, 0.30F, 0.25F, 0.20F};
    off_parameters.level = {1.0F, 0.8F, 0.7F, 0.55F};
    off_parameters.mix = 0.4F;
    off_parameters.low_cut_hz = 0.0F;
    off_parameters.high_cut_hz = 20'000.0F;
    off_parameters.echo_drive_db = 6.0F;
    tabletfx::MultiDelayParameters on_parameters = off_parameters;
    on_parameters.echo_drive_enabled = true;
    tabletfx::MultiDelayParameters kill_dry_parameters = off_parameters;
    kill_dry_parameters.kill_dry = true;

    tabletfx::MultiDelay off(kSampleRate, 2'000.0F, off_parameters);
    tabletfx::MultiDelay on(kSampleRate, 2'000.0F, on_parameters);
    tabletfx::MultiDelay kill_dry(kSampleRate, 2'000.0F,
                                 kill_dry_parameters);
    std::array<float, kSamples> block{};
    std::vector<double> off_ns;
    std::vector<double> on_ns;
    std::vector<double> paired_delta_ns;
    std::vector<double> kill_dry_ns;
    std::vector<double> kill_dry_delta_ns;
    off_ns.reserve(kMeasuredCallbacks);
    on_ns.reserve(kMeasuredCallbacks);
    paired_delta_ns.reserve(kMeasuredCallbacks);
    kill_dry_ns.reserve(kMeasuredCallbacks);
    kill_dry_delta_ns.reserve(kMeasuredCallbacks);
    std::size_t allocation_count = 0U;
    std::size_t deadline_misses = 0U;
    std::size_t kill_dry_deadline_misses = 0U;
    std::size_t non_finite_samples = 0U;
    double checksum = 0.0;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        prepare_guitar(block, callback);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto off_start = std::chrono::steady_clock::now();
        off.process(block, kChannels);
        const auto off_end = std::chrono::steady_clock::now();
        const std::size_t off_allocations = process_allocations.exchange(
            0U, std::memory_order_relaxed);

        prepare_guitar(block, callback);
        const auto on_start = std::chrono::steady_clock::now();
        on.process(block, kChannels);
        const auto on_end = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const std::size_t on_allocations = process_allocations.exchange(
            0U, std::memory_order_relaxed);

        prepare_guitar(block, callback);
        const auto kill_dry_start = std::chrono::steady_clock::now();
        kill_dry.process(block, kChannels);
        const auto kill_dry_end = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const std::size_t kill_dry_allocations = process_allocations.exchange(
            0U, std::memory_order_relaxed);
        allocation_count += off_allocations + on_allocations +
                            kill_dry_allocations;

        for (const float sample : block) {
            non_finite_samples += std::isfinite(sample) ? 0U : 1U;
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double off_elapsed = std::chrono::duration<double, std::nano>(
                off_end - off_start).count();
            const double on_elapsed = std::chrono::duration<double, std::nano>(
                on_end - on_start).count();
            const double kill_dry_elapsed =
                std::chrono::duration<double, std::nano>(
                    kill_dry_end - kill_dry_start).count();
            off_ns.push_back(off_elapsed);
            on_ns.push_back(on_elapsed);
            paired_delta_ns.push_back(on_elapsed - off_elapsed);
            kill_dry_ns.push_back(kill_dry_elapsed);
            kill_dry_delta_ns.push_back(kill_dry_elapsed - off_elapsed);
            deadline_misses += on_elapsed > kDeadlineNs ? 1U : 0U;
            kill_dry_deadline_misses +=
                kill_dry_elapsed > kDeadlineNs ? 1U : 0U;
        }
    }

    std::sort(off_ns.begin(), off_ns.end());
    std::sort(on_ns.begin(), on_ns.end());
    std::sort(paired_delta_ns.begin(), paired_delta_ns.end());
    std::sort(kill_dry_ns.begin(), kill_dry_ns.end());
    std::sort(kill_dry_delta_ns.begin(), kill_dry_delta_ns.end());
    const auto budget_percent = [](const double elapsed_ns) {
        return 100.0 * elapsed_ns / kDeadlineNs;
    };
    const bool valid = allocation_count == 0U && non_finite_samples == 0U &&
                       off.memory_bytes() == on.memory_bytes() &&
                       off.memory_bytes() == kill_dry.memory_bytes();
    std::cout << "MULTI_DELAY_ECHO_DRIVE_BENCH"
              << " sample_rate_hz=" << static_cast<std::size_t>(kSampleRate)
              << " channels=" << kChannels
              << " callback_frames=" << kFrames
              << " callback_deadline_ms=" << std::fixed << std::setprecision(4)
              << kDeadlineNs / 1.0e6
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " drive_db=6"
              << " off_p50_p95_p99_p99_9_max_percent="
              << budget_percent(percentile(off_ns, 0.50)) << '/'
              << budget_percent(percentile(off_ns, 0.95)) << '/'
              << budget_percent(percentile(off_ns, 0.99)) << '/'
              << budget_percent(percentile(off_ns, 0.999)) << '/'
              << budget_percent(off_ns.back())
              << " on_p50_p95_p99_p99_9_max_percent="
              << budget_percent(percentile(on_ns, 0.50)) << '/'
              << budget_percent(percentile(on_ns, 0.95)) << '/'
              << budget_percent(percentile(on_ns, 0.99)) << '/'
              << budget_percent(percentile(on_ns, 0.999)) << '/'
              << budget_percent(on_ns.back())
              << " paired_increment_p50_p95_p99_percent="
              << budget_percent(percentile(paired_delta_ns, 0.50)) << '/'
              << budget_percent(percentile(paired_delta_ns, 0.95)) << '/'
              << budget_percent(percentile(paired_delta_ns, 0.99))
              << " kill_dry_p50_p95_p99_p99_9_max_percent="
              << budget_percent(percentile(kill_dry_ns, 0.50)) << '/'
              << budget_percent(percentile(kill_dry_ns, 0.95)) << '/'
              << budget_percent(percentile(kill_dry_ns, 0.99)) << '/'
              << budget_percent(percentile(kill_dry_ns, 0.999)) << '/'
              << budget_percent(kill_dry_ns.back())
              << " kill_dry_increment_p50_p95_p99_percent="
              << budget_percent(percentile(kill_dry_delta_ns, 0.50)) << '/'
              << budget_percent(percentile(kill_dry_delta_ns, 0.95)) << '/'
              << budget_percent(percentile(kill_dry_delta_ns, 0.99))
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " kill_dry_deadline_misses=" << kill_dry_deadline_misses
              << '/' << kMeasuredCallbacks
              << " effect_storage_bytes=" << off.memory_bytes()
              << " enabled_storage_delta_bytes="
              << (on.memory_bytes() - off.memory_bytes())
              << " kill_dry_storage_delta_bytes="
              << (kill_dry.memory_bytes() - off.memory_bytes())
              << " object_bytes=" << sizeof(tabletfx::MultiDelay)
              << " fixed_added_latency_frames=0"
              << " callback_allocations=" << allocation_count
              << " non_finite_samples=" << non_finite_samples
              << " checksum=" << checksum
              << " valid=" << (valid ? "true" : "false") << '\n';
    return valid;
}

} // namespace

void* operator new(const std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        process_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) return allocation;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        process_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) return allocation;
    throw std::bad_alloc();
}

void operator delete(void* const allocation) noexcept { std::free(allocation); }
void operator delete[](void* const allocation) noexcept { std::free(allocation); }
void operator delete(void* const allocation, std::size_t) noexcept {
    std::free(allocation);
}
void operator delete[](void* const allocation, std::size_t) noexcept {
    std::free(allocation);
}

int main() { return run() ? 0 : 1; }
