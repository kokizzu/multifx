#include "tabletfx/effects/grunt_boost.hpp"
#include "grunt_boost_goose.h"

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
#include <stdexcept>
#include <string_view>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 512U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr std::size_t kAlternatingRuns = 5U;
constexpr double kCallbackBudgetNs =
    static_cast<double>(kFrames) / static_cast<double>(kSampleRate) * 1.0e9;
constexpr float kPi = 3.14159265358979323846F;
constexpr float kMaximumCutoffHz = 120.0F;
constexpr float kControlSmoothingMs = 10.0F;
constexpr std::size_t kGooseRuntimePayloadEstimate =
    (64U * 1024U) + 128U + 40U;

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> count_allocations{false};

float sanitize_gain_db(float gain_db) noexcept {
    if (!std::isfinite(gain_db)) return 0.0F;
    return std::clamp(gain_db, 0.0F, 20.0F);
}

class GooseReference final {
public:
    explicit GooseReference(float sample_rate, float gain_db) noexcept
        : sample_rate_(sample_rate) {
        configure(gain_db);
    }

    void configure(float gain_db) noexcept {
        set_target(gain_db);
        controls_[0U] = target_gain_;
        controls_[1U] = target_alpha_;
        controls_[2U] = 0.0F;
        gain_step_ = 0.0F;
        alpha_step_ = 0.0F;
        previous_input_.fill(0.0F);
        previous_output_.fill(0.0F);
        error_ = 0;
    }

    void set_parameters(float gain_db) noexcept {
        set_target(gain_db);
        if (controls_[2U] == 0.0F && controls_[0U] == target_gain_ &&
            controls_[1U] == target_alpha_) {
            controls_[0U] = target_gain_;
            controls_[1U] = target_alpha_;
            gain_step_ = 0.0F;
            alpha_step_ = 0.0F;
            return;
        }
        const float ramp_frames = std::ceil(
            sample_rate_ * kControlSmoothingMs / 1000.0F);
        if (!(ramp_frames > 0.0F)) {
            configure(gain_db);
            return;
        }
        gain_step_ = (target_gain_ - controls_[0U]) / ramp_frames;
        alpha_step_ = (target_alpha_ - controls_[1U]) / ramp_frames;
        controls_[2U] = ramp_frames;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept {
        const sl_f32 samples{
            interleaved.data(), static_cast<std::int64_t>(interleaved.size())};
        const sl_f32 controls{controls_.data(),
                              static_cast<std::int64_t>(controls_.size())};
        const sl_f32 previous_input{
            previous_input_.data(),
            static_cast<std::int64_t>(previous_input_.size())};
        const sl_f32 previous_output{
            previous_output_.data(),
            static_cast<std::int64_t>(previous_output_.size())};
        error_ = tfx_grunt_boost_process(
            samples, static_cast<std::int32_t>(channels), target_gain_,
            gain_step_, target_alpha_, alpha_step_, controls, previous_input,
            previous_output);
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(*this);
    }

    [[nodiscard]] std::int32_t error() const noexcept { return error_; }

private:
    void set_target(float gain_db) noexcept {
        const float bounded = sanitize_gain_db(gain_db);
        target_gain_ = std::pow(10.0F, bounded / 20.0F);
        if (bounded == 0.0F) {
            target_alpha_ = 1.0F;
        } else {
            const float cutoff_hz = kMaximumCutoffHz * (bounded / 20.0F);
            target_alpha_ = std::exp(-2.0F * kPi * cutoff_hz / sample_rate_);
        }
    }

    float sample_rate_;
    float target_gain_ = 1.0F;
    float gain_step_ = 0.0F;
    float target_alpha_ = 1.0F;
    float alpha_step_ = 0.0F;
    std::array<float, 3> controls_{};
    std::array<float, 2> previous_input_{};
    std::array<float, 2> previous_output_{};
    std::int32_t error_ = 0;
};

bool processor_failed(const tabletfx::GruntBoost&) noexcept { return false; }
bool processor_failed(const GooseReference& processor) noexcept {
    return processor.error() != 0;
}

template <typename Samples>
void fill_input(Samples& input) noexcept {
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        for (std::size_t channel = 0U; channel < kChannels; ++channel) {
            const float phase = channel == 0U ? 0.0F : 0.37F;
            const float low = std::sin(2.0F * kPi * 82.41F * time + phase);
            const float high = std::sin(2.0F * kPi * 997.0F * time + phase);
            input[frame * kChannels + channel] = 0.08F * low + 0.035F * high;
        }
    }
}

void require_parity() {
    tabletfx::GruntBoost cpp(kSampleRate);
    GooseReference goose(kSampleRate, 0.0F);
    std::array<float, 2048U> cpp_audio{};
    std::array<float, 2048U> goose_audio{};
    for (std::size_t i = 0U; i < cpp_audio.size(); ++i) {
        const float time = static_cast<float>(i) / kSampleRate;
        const float phase = (i % 2U) == 0U ? 0.0F : 0.19F;
        cpp_audio[i] = 0.12F * std::sin(2.0F * kPi * 101.0F * time + phase) +
                       0.04F * std::sin(2.0F * kPi * 1400.0F * time + phase);
    }
    goose_audio = cpp_audio;

    constexpr std::array<std::size_t, 4U> block_samples{256U, 384U, 128U, 256U};
    constexpr std::array<float, 4U> gains{20.0F, 11.0F, 0.0F, 7.0F};
    std::size_t offset = 0U;
    for (std::size_t block = 0U; block < gains.size(); ++block) {
        cpp.set_parameters({gains[block]});
        goose.set_parameters(gains[block]);
        const std::size_t count = block_samples[block];
        cpp.process(std::span<float>(cpp_audio).subspan(offset, count), 2U);
        goose.process(std::span<float>(goose_audio).subspan(offset, count), 2U);
        if (goose.error() != 0) {
            throw std::runtime_error("Goose parity kernel returned an error");
        }
        for (std::size_t i = offset; i < offset + count; ++i) {
            if (std::abs(cpp_audio[i] - goose_audio[i]) > 2.0e-6F) {
                throw std::runtime_error("Goose and C++ outputs diverged");
            }
        }
        offset += count;
    }
}

struct Measurement {
    std::array<std::int64_t, kMeasuredCallbacks> elapsed_ns{};
    std::size_t allocations = 0U;
    double checksum = 0.0;
};

template <typename Processor>
Measurement measure(Processor& processor,
                    const std::array<float, kSamples>& input) {
    Measurement result;
    std::array<float, kSamples> samples{};
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        samples = input;
        processor.process(samples, kChannels);
        result.checksum += samples[callback % kSamples];
    }
    if (processor_failed(processor)) {
        throw std::runtime_error("Goose kernel failed during warm-up");
    }

    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        samples = input;
        count_allocations.store(true, std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        processor.process(samples, kChannels);
        const auto stop = std::chrono::steady_clock::now();
        count_allocations.store(false, std::memory_order_relaxed);
        result.elapsed_ns[callback] =
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start).count();
        result.checksum += samples[callback % kSamples];
        if (processor_failed(processor)) {
            throw std::runtime_error("Goose kernel failed during measurement");
        }
    }
    result.allocations = allocation_count.load(std::memory_order_relaxed);
    std::sort(result.elapsed_ns.begin(), result.elapsed_ns.end());
    return result;
}

std::int64_t percentile(const Measurement& measurement,
                        std::size_t per_mille) noexcept {
    const std::size_t rank =
        (kMeasuredCallbacks * per_mille + 999U) / 1000U;
    return measurement.elapsed_ns[std::max<std::size_t>(rank, 1U) - 1U];
}

struct RunSummary {
    std::int64_t p50_ns = 0;
    std::int64_t p95_ns = 0;
    std::int64_t p99_ns = 0;
    std::int64_t p999_ns = 0;
    std::int64_t max_ns = 0;
    std::size_t deadline_misses = 0U;
    std::size_t allocations = 0U;
    double checksum = 0.0;
};

template <typename Processor>
RunSummary summarize(Processor& processor,
                     const std::array<float, kSamples>& input) {
    const Measurement measured = measure(processor, input);
    std::size_t deadline_misses = 0U;
    for (const std::int64_t elapsed_ns : measured.elapsed_ns) {
        if (static_cast<double>(elapsed_ns) > kCallbackBudgetNs) {
            ++deadline_misses;
        }
    }
    return {percentile(measured, 500U), percentile(measured, 950U),
            percentile(measured, 990U), percentile(measured, 999U),
            measured.elapsed_ns.back(), deadline_misses,
            measured.allocations, measured.checksum};
}

std::int64_t median(std::array<std::int64_t, kAlternatingRuns> values) {
    std::sort(values.begin(), values.end());
    return values[values.size() / 2U];
}

double budget_percent(std::int64_t elapsed_ns) noexcept {
    return 100.0 * static_cast<double>(elapsed_ns) / kCallbackBudgetNs;
}

template <typename Processor>
void report(std::string_view backend, float gain_db,
            const std::array<RunSummary, kAlternatingRuns>& runs,
            Processor& processor) {
    std::array<std::int64_t, kAlternatingRuns> p50{};
    std::array<std::int64_t, kAlternatingRuns> p95{};
    std::array<std::int64_t, kAlternatingRuns> p99{};
    std::array<std::int64_t, kAlternatingRuns> p999{};
    std::array<std::int64_t, kAlternatingRuns> misses{};
    std::int64_t maximum = 0;
    std::size_t allocations = 0U;
    double checksum = 0.0;
    for (std::size_t i = 0U; i < kAlternatingRuns; ++i) {
        p50[i] = runs[i].p50_ns;
        p95[i] = runs[i].p95_ns;
        p99[i] = runs[i].p99_ns;
        p999[i] = runs[i].p999_ns;
        misses[i] = static_cast<std::int64_t>(runs[i].deadline_misses);
        maximum = std::max(maximum, runs[i].max_ns);
        allocations += runs[i].allocations;
        checksum += runs[i].checksum;
    }
    const std::int64_t p50_median = median(p50);
    const std::int64_t p95_median = median(p95);
    const std::int64_t p99_median = median(p99);
    const std::int64_t p999_median = median(p999);
    const std::int64_t median_misses = median(misses);
    std::cout << "RESULT backend=" << backend
              << " gain_db=" << std::fixed << std::setprecision(1) << gain_db
              << " runs=" << kAlternatingRuns
              << " callbacks_per_run=" << kMeasuredCallbacks
              << " median_p50_ns=" << p50_median
              << " median_p95_ns=" << p95_median
              << " median_p99_ns=" << p99_median
              << " median_p999_ns=" << p999_median
              << " max_ns=" << maximum
              << " p50_budget_pct=" << std::setprecision(6)
              << budget_percent(p50_median)
              << " p95_budget_pct=" << budget_percent(p95_median)
              << " p99_budget_pct=" << budget_percent(p99_median)
              << " p999_budget_pct=" << budget_percent(p999_median)
              << " max_budget_pct=" << budget_percent(maximum)
              << " median_deadline_misses_per_run=" << median_misses
              << " deadline_misses_by_run=";
    for (std::size_t i = 0U; i < kAlternatingRuns; ++i) {
        if (i != 0U) std::cout << ',';
        std::cout << runs[i].deadline_misses;
    }
    std::cout << " allocation_probe=global_new_calls_only"
              << " goose_process_kernel_source_has_allocator_calls=no"
              << " state_bytes=" << processor.memory_bytes()
              << " process_allocations=" << allocations
              << " checksum=" << std::setprecision(10) << checksum << '\n';
}

template <typename CppProcessor, typename GooseProcessor>
void compare_gain(float gain_db, const std::array<float, kSamples>& input) {
    CppProcessor cpp(kSampleRate, {gain_db});
    GooseProcessor goose(kSampleRate, gain_db);
    std::array<RunSummary, kAlternatingRuns> cpp_runs{};
    std::array<RunSummary, kAlternatingRuns> goose_runs{};
    for (std::size_t run = 0U; run < kAlternatingRuns; ++run) {
        if ((run % 2U) == 0U) {
            cpp_runs[run] = summarize(cpp, input);
            goose_runs[run] = summarize(goose, input);
        } else {
            goose_runs[run] = summarize(goose, input);
            cpp_runs[run] = summarize(cpp, input);
        }
    }
    report("cpp-production", gain_db, cpp_runs, cpp);
    report("goose-reference", gain_db, goose_runs, goose);
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        const auto goose_init_start = std::chrono::steady_clock::now();
        tfx_grunt_boost_goose_init(0, nullptr);
        const auto goose_init_stop = std::chrono::steady_clock::now();
        require_parity();
        std::array<float, kSamples> input{};
        fill_input(input);
        std::cout << "CONFIG sample_rate_hz=" << static_cast<int>(kSampleRate)
                  << " frames=" << kFrames << " channels=" << kChannels
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks
                  << " alternating_runs=" << kAlternatingRuns
                  << " callback_budget_ns=" << std::fixed << std::setprecision(1)
                  << kCallbackBudgetNs
                  << " input=82.41Hz+997Hz_stereo_sines parity=pass tolerance=2e-6\n";
        std::cout << "GOOSE_RUNTIME init_us="
                  << std::chrono::duration_cast<std::chrono::microseconds>(
                         goose_init_stop - goose_init_start).count()
                  << " explicit_payload_estimate_bytes="
                  << kGooseRuntimePayloadEstimate
                  << " estimate_scope=Linux_64KiB_alt_signal_stack_128B_stack_block_40B_region_registry_allocator_metadata_excluded"
                  << " process_side_effects=signal_handler_alt_stack_stdout_unbuffered\n";

        compare_gain<tabletfx::GruntBoost, GooseReference>(0.0F, input);
        compare_gain<tabletfx::GruntBoost, GooseReference>(20.0F, input);
        tfx_grunt_boost_goose_exit();
        return 0;
    } catch (const std::exception& exception) {
        count_allocations.store(false, std::memory_order_relaxed);
        tfx_grunt_boost_goose_exit();
        std::cerr << "Grunt Boost benchmark failure: " << exception.what() << '\n';
        return 1;
    }
}
