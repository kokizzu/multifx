#include "dattorro_reverb_goose.h"
#include "tabletfx/effects/dattorro_reverb.hpp"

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
#include <span>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kBlockSamples = kBlockFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr std::size_t kStateFloats = 108U;
constexpr double kDeadlineUs =
    static_cast<double>(kBlockFrames) * 1'000'000.0 / kSampleRate;
constexpr double kTwoPi = 6.28318530717958647692;
constexpr double kReferenceRate = 29761.0;

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

struct ErrorStats {
    double max_absolute = 0.0;
    double square_sum = 0.0;
    std::size_t samples = 0U;

    void add(float left, float right) noexcept {
        const double error = std::abs(static_cast<double>(left) - right);
        max_absolute = std::max(max_absolute, error);
        square_sum += error * error;
        ++samples;
    }

    [[nodiscard]] double rms() const noexcept {
        return samples == 0U ? 0.0 :
            std::sqrt(square_sum / static_cast<double>(samples));
    }
};

struct Profile {
    std::string_view name;
    tabletfx::DattorroReverbParameters parameters;
    std::int32_t goose_mode;
};

struct GooseProcessor {
    std::vector<float> ring;
    std::array<float, kStateFloats> state{};
};

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

std::size_t scaled_capacity(float sample_rate, float reference_samples,
                            float extra_reference_samples = 0.0F) {
    const float scale = sample_rate / static_cast<float>(kReferenceRate);
    const float extent = std::max(1.0F,
        (reference_samples + extra_reference_samples) * scale);
    return static_cast<std::size_t>(std::ceil(extent)) + 2U;
}

std::size_t ring_size(float sample_rate) {
    constexpr std::array<float, 13U> references{
        2976.1F, 142.0F, 107.0F, 379.0F, 277.0F, 672.0F, 4453.0F,
        1800.0F, 3720.0F, 908.0F, 4217.0F, 2656.0F, 3163.0F};
    constexpr std::array<float, 13U> modulation{
        0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 8.0F, 0.0F,
        0.0F, 0.0F, 8.0F, 0.0F, 0.0F, 0.0F};
    std::size_t total = 0U;
    for (std::size_t index = 0U; index < references.size(); ++index) {
        total += scaled_capacity(sample_rate, references[index], modulation[index]);
    }
    return total;
}

GooseProcessor make_goose(const Profile& profile) {
    GooseProcessor goose;
    goose.ring.assign(ring_size(kSampleRate), 0.0F);
    const int status = tfx_dattorro_reverb_init(
        {goose.ring.data(), static_cast<std::int64_t>(goose.ring.size())},
        {goose.state.data(), static_cast<std::int64_t>(goose.state.size())},
        kSampleRate, static_cast<std::int32_t>(kChannels), profile.goose_mode,
        profile.parameters.time_seconds, profile.parameters.predelay_ms,
        profile.parameters.color_percent, profile.parameters.mix_percent);
    if (status != 0) {
        std::cerr << "Goose initialization failed with code " << status << '\n';
        std::exit(EXIT_FAILURE);
    }
    return goose;
}

void prepare_guitar(std::array<float, kBlockSamples>& block,
                    std::size_t callback) {
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const double absolute_frame =
            static_cast<double>(callback) * kBlockFrames + frame;
        const double time = absolute_frame / kSampleRate;
        const float left = static_cast<float>(
            0.18 * std::sin(kTwoPi * 110.0 * time) +
            0.06 * std::sin(kTwoPi * 329.63 * time) +
            0.025 * std::sin(kTwoPi * 659.25 * time));
        block[frame * 2U] = left;
        block[frame * 2U + 1U] = left * 0.87F;
    }
}

bool run_profile(const Profile& profile) {
    tabletfx::DattorroReverb cpp(kSampleRate, kChannels, profile.parameters);
    GooseProcessor goose = make_goose(profile);
    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> cpp_block{};
    std::array<float, kBlockSamples> goose_block{};
    std::vector<double> cpp_durations;
    std::vector<double> goose_durations;
    cpp_durations.reserve(kMeasuredCallbacks);
    goose_durations.reserve(kMeasuredCallbacks);
    std::size_t cpp_allocations = 0U;
    std::size_t goose_allocations = 0U;
    std::size_t cpp_deadline_misses = 0U;
    std::size_t goose_deadline_misses = 0U;
    bool finite_output = true;
    double cpp_checksum = 0.0;
    double goose_checksum = 0.0;
    ErrorStats parity{};

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        prepare_guitar(source, callback);
        cpp_block = source;
        goose_block = source;

        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto cpp_start = std::chrono::steady_clock::now();
        cpp.process(cpp_block, kChannels);
        const auto cpp_finish = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const auto cpp_callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);

        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        const auto goose_start = std::chrono::steady_clock::now();
        const int goose_status = tfx_dattorro_reverb_process(
            {goose_block.data(), static_cast<std::int64_t>(goose_block.size())},
            {goose.ring.data(), static_cast<std::int64_t>(goose.ring.size())},
            {goose.state.data(), static_cast<std::int64_t>(goose.state.size())});
        const auto goose_finish = std::chrono::steady_clock::now();
        watch_allocations.store(false, std::memory_order_relaxed);
        const auto goose_callback_allocations =
            process_allocations.exchange(0U, std::memory_order_relaxed);
        if (goose_status != 0) {
            std::cerr << "Goose process failed with code " << goose_status << '\n';
            return false;
        }

        for (std::size_t index = 0U; index < cpp_block.size(); ++index) {
            finite_output = finite_output && std::isfinite(cpp_block[index]) &&
                            std::isfinite(goose_block[index]);
            parity.add(cpp_block[index], goose_block[index]);
            cpp_checksum += cpp_block[index];
            goose_checksum += goose_block[index];
        }
        if (callback >= kWarmupCallbacks) {
            const double cpp_elapsed =
                std::chrono::duration<double, std::micro>(cpp_finish - cpp_start).count();
            const double goose_elapsed =
                std::chrono::duration<double, std::micro>(goose_finish - goose_start).count();
            cpp_durations.push_back(cpp_elapsed);
            goose_durations.push_back(goose_elapsed);
            cpp_allocations += cpp_callback_allocations;
            goose_allocations += goose_callback_allocations;
            if (cpp_elapsed > kDeadlineUs) ++cpp_deadline_misses;
            if (goose_elapsed > kDeadlineUs) ++goose_deadline_misses;
        }
    }

    std::sort(cpp_durations.begin(), cpp_durations.end());
    std::sort(goose_durations.begin(), goose_durations.end());
    const auto budget_percent = [](double time_us) {
        return 100.0 * time_us / kDeadlineUs;
    };
    const double cpp_p50 = percentile(cpp_durations, 0.50);
    const double cpp_p95 = percentile(cpp_durations, 0.95);
    const double cpp_max = cpp_durations.back();
    const double goose_p50 = percentile(goose_durations, 0.50);
    const double goose_p95 = percentile(goose_durations, 0.95);
    const double goose_max = goose_durations.back();
    const std::size_t cpp_memory = cpp.memory_bytes();
    const std::size_t goose_memory =
        goose.ring.capacity() * sizeof(float) + goose.state.size() * sizeof(float);

    std::cout << "profile=" << profile.name
              << " sample_rate_hz=48000 block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " deadline_us=" << std::fixed << std::setprecision(3)
              << kDeadlineUs
              << " cpp_memory_bytes=" << cpp_memory
              << " goose_memory_bytes=" << goose_memory
              << " cpp_allocations=" << cpp_allocations
              << " goose_allocations=" << goose_allocations
              << " cpp_p50_us=" << cpp_p50
              << " cpp_p50_deadline_percent=" << budget_percent(cpp_p50)
              << " cpp_p95_us=" << cpp_p95
              << " cpp_p95_deadline_percent=" << budget_percent(cpp_p95)
              << " cpp_max_us=" << cpp_max
              << " cpp_max_deadline_percent=" << budget_percent(cpp_max)
              << " cpp_deadline_misses=" << cpp_deadline_misses << '/'
              << kMeasuredCallbacks
              << " goose_p50_us=" << goose_p50
              << " goose_p50_deadline_percent=" << budget_percent(goose_p50)
              << " goose_p95_us=" << goose_p95
              << " goose_p95_deadline_percent=" << budget_percent(goose_p95)
              << " goose_max_us=" << goose_max
              << " goose_max_deadline_percent=" << budget_percent(goose_max)
              << " goose_deadline_misses=" << goose_deadline_misses << '/'
              << kMeasuredCallbacks
              << " parity_max_abs=" << parity.max_absolute
              << " parity_rms=" << parity.rms()
              << " finite_output=" << (finite_output ? "true" : "false")
              << " cpp_checksum=" << cpp_checksum
              << " goose_checksum=" << goose_checksum << '\n';
    return finite_output && cpp_allocations == 0U && goose_allocations == 0U &&
           cpp_deadline_misses < kMeasuredCallbacks &&
           goose_deadline_misses < kMeasuredCallbacks &&
           parity.max_absolute < 1.0e-4;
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
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    goose_init(0, nullptr);
    tabletfx::DattorroReverbParameters room;
    auto plate = room;
    plate.mode = tabletfx::DattorroReverbMode::Plate;
    auto large = room;
    large.mode = tabletfx::DattorroReverbMode::Large;
    const bool room_ok = run_profile({"room", room, 0});
    const bool plate_ok = run_profile({"plate", plate, 1});
    const bool large_ok = run_profile({"large", large, 2});
    goose_exit();
    return room_ok && plate_ok && large_ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
