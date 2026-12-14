#include "tabletfx/effects/treble_booster.hpp"
#include "treble_booster_goose.h"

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
constexpr float kTwoPi = 6.2831853071795864769F;
constexpr float kMinimumNormalFloat = 1.17549435e-38F;

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> count_allocations{false};

float db_to_gain(float db) noexcept { return std::pow(10.0F, db / 20.0F); }

class GooseReference final {
public:
    explicit GooseReference(float sample_rate,
                            tabletfx::TrebleBoosterParameters parameters) noexcept
        : sample_rate_(sample_rate) {
        configure(parameters);
        reset();
    }

    void configure(tabletfx::TrebleBoosterParameters parameters) noexcept {
        parameters_ = sanitize(parameters);
        target_[0] = std::exp(-kTwoPi * parameters_.cutoff_hz / sample_rate_);
        target_[1] = db_to_gain(parameters_.boost_db);
        target_[2] = db_to_gain(parameters_.level_db);
        target_[3] = parameters_.mix;
        retarget();
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept {
        const sl_f32 samples{
            interleaved.data(), static_cast<std::int64_t>(interleaved.size())};
        const sl_f32 target{target_.data(),
                            static_cast<std::int64_t>(target_.size())};
        const sl_f32 steps{steps_.data(),
                           static_cast<std::int64_t>(steps_.size())};
        const sl_f32 controls{controls_.data(),
                              static_cast<std::int64_t>(controls_.size())};
        const sl_f32 previous_input{
            previous_input_.data(),
            static_cast<std::int64_t>(previous_input_.size())};
        const sl_f32 previous_output{
            previous_output_.data(),
            static_cast<std::int64_t>(previous_output_.size())};
        error_ = tfx_treble_booster_process(
            samples, static_cast<std::int32_t>(channels), target, steps,
            controls, previous_input, previous_output);
    }

    void reset() noexcept {
        previous_input_.fill(0.0F);
        previous_output_.fill(0.0F);
        snap_to_targets();
        error_ = 0;
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(*this);
    }
    [[nodiscard]] std::int32_t error() const noexcept { return error_; }

private:
    static tabletfx::TrebleBoosterParameters sanitize(
        tabletfx::TrebleBoosterParameters parameters) noexcept {
        const auto bounded = [](float value, float fallback, float minimum,
                                float maximum) {
            return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                        : fallback;
        };
        parameters.cutoff_hz = bounded(parameters.cutoff_hz, 500.0F, 200.0F,
                                        1800.0F);
        parameters.boost_db = bounded(parameters.boost_db, 6.0F, 0.0F, 18.0F);
        parameters.level_db = bounded(parameters.level_db, 0.0F, -24.0F,
                                       12.0F);
        parameters.mix = bounded(parameters.mix, 1.0F, 0.0F, 1.0F);
        parameters.smoothing_ms = bounded(parameters.smoothing_ms, 10.0F,
                                           0.0F, 100.0F);
        return parameters;
    }

    void retarget() noexcept {
        const double requested_frames = std::ceil(
            static_cast<double>(sample_rate_) *
            static_cast<double>(parameters_.smoothing_ms) / 1000.0);
        if (!(requested_frames >= 1.0)) {
            snap_to_targets();
            return;
        }
        const float frames = static_cast<float>(requested_frames);
        for (std::size_t index = 0U; index < steps_.size(); ++index) {
            steps_[index] = (target_[index] - controls_[index]) / frames;
        }
        controls_[4] = frames;
    }

    void snap_to_targets() noexcept {
        std::copy(target_.begin(), target_.end(), controls_.begin());
        std::fill(steps_.begin(), steps_.end(), 0.0F);
        controls_[4] = 0.0F;
    }

    float sample_rate_ = kSampleRate;
    tabletfx::TrebleBoosterParameters parameters_{};
    std::array<float, 4U> target_{};
    std::array<float, 4U> steps_{};
    std::array<float, 5U> controls_{};
    std::array<float, 2U> previous_input_{};
    std::array<float, 2U> previous_output_{};
    std::int32_t error_ = 0;
};

bool processor_failed(const tabletfx::TrebleBooster&) noexcept { return false; }
bool processor_failed(const GooseReference& processor) noexcept {
    return processor.error() != 0;
}

template <typename Samples>
void fill_input(Samples& input) noexcept {
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        for (std::size_t channel = 0U; channel < kChannels; ++channel) {
            const float phase = channel == 0U ? 0.0F : 0.37F;
            const float low = std::sin(2.0F * kTwoPi * 82.41F * time + phase);
            const float high = std::sin(2.0F * kTwoPi * 997.0F * time + phase);
            input[frame * kChannels + channel] = 0.08F * low + 0.035F * high;
        }
    }
}

void require_parity() {
    tabletfx::TrebleBooster cpp(kSampleRate);
    GooseReference goose(kSampleRate, {});
    std::array<float, 4096U> cpp_audio{};
    std::array<float, 4096U> goose_audio{};
    for (std::size_t i = 0U; i < cpp_audio.size(); ++i) {
        const float t = static_cast<float>(i) / kSampleRate;
        cpp_audio[i] = 0.12F * std::sin(2.0F * kTwoPi * 110.0F * t) +
                       0.04F * std::sin(2.0F * kTwoPi * 1400.0F * t);
    }
    goose_audio = cpp_audio;
    constexpr std::array<tabletfx::TrebleBoosterParameters, 4U> changes{{
        {1800.0F, 18.0F, 12.0F, 1.0F, 10.0F},
        {200.0F, 0.0F, -24.0F, 0.35F, 10.0F},
        {900.0F, 11.0F, -3.0F, 0.65F, 1.0F},
        {500.0F, 6.0F, 0.0F, 1.0F, 0.0F},
    }};
    float max_difference = 0.0F;
    std::size_t offset = 0U;
    for (const auto& parameters : changes) {
        cpp.configure(parameters);
        goose.configure(parameters);
        const std::size_t samples = 1024U;
        cpp.process(std::span<float>(cpp_audio).subspan(offset, samples),
                    kChannels);
        goose.process(std::span<float>(goose_audio).subspan(offset, samples),
                      kChannels);
        if (goose.error() != 0) {
            throw std::runtime_error("Goose kernel failed its parity run");
        }
        for (std::size_t i = offset; i < offset + samples; ++i) {
            max_difference = std::max(
                max_difference, std::abs(cpp_audio[i] - goose_audio[i]));
        }
        offset += samples;
    }
    if (max_difference > 2.0e-6F) {
        throw std::runtime_error("Goose and C++ output parity failed");
    }
    std::cout << "parity max_abs_error=" << max_difference << " tolerance=2e-6\n";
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
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                .count();
        result.checksum += samples[callback % kSamples];
        if (processor_failed(processor)) {
            throw std::runtime_error("Goose kernel failed during measurement");
        }
    }
    result.allocations = allocation_count.load(std::memory_order_relaxed);
    std::sort(result.elapsed_ns.begin(), result.elapsed_ns.end());
    return result;
}

std::size_t percentile_index(std::size_t per_mille) noexcept {
    const std::size_t rank = (kMeasuredCallbacks * per_mille + 999U) / 1000U;
    return std::max<std::size_t>(rank, 1U) - 1U;
}

struct RunSummary {
    std::int64_t p50 = 0;
    std::int64_t p95 = 0;
    std::int64_t p99 = 0;
    std::int64_t p999 = 0;
    std::int64_t maximum = 0;
    std::size_t deadline_misses = 0U;
    std::size_t allocations = 0U;
    double checksum = 0.0;
};

RunSummary summarize(const Measurement& m) {
    std::size_t misses = 0U;
    for (const auto elapsed : m.elapsed_ns) {
        if (static_cast<double>(elapsed) > kCallbackBudgetNs) ++misses;
    }
    const auto percentile = [&](std::size_t p) {
        return m.elapsed_ns[percentile_index(p)];
    };
    return {percentile(500U), percentile(950U), percentile(990U),
            percentile(999U), m.elapsed_ns.back(), misses, m.allocations,
            m.checksum};
}

std::int64_t median(std::array<std::int64_t, kAlternatingRuns> values) {
    std::sort(values.begin(), values.end());
    return values[values.size() / 2U];
}

double budget_percent(std::int64_t elapsed_ns) noexcept {
    return 100.0 * static_cast<double>(elapsed_ns) / kCallbackBudgetNs;
}

template <typename Processor>
RunSummary run(Processor& processor,
               const std::array<float, kSamples>& input) {
    return summarize(measure(processor, input));
}

struct Profile {
    std::string_view name;
    tabletfx::TrebleBoosterParameters parameters;
};

void run_profile(const Profile& profile) {
    std::array<float, kSamples> input{};
    fill_input(input);
    std::array<std::array<std::int64_t, kAlternatingRuns>, 5U> cpp_values{};
    std::array<std::array<std::int64_t, kAlternatingRuns>, 5U> goose_values{};
    std::size_t cpp_misses = 0U;
    std::size_t goose_misses = 0U;
    std::size_t cpp_allocations = 0U;
    std::size_t goose_allocations = 0U;
    double cpp_checksum = 0.0;
    double goose_checksum = 0.0;
    std::size_t cpp_bytes = 0U;
    std::size_t goose_bytes = 0U;

    for (std::size_t iteration = 0U; iteration < kAlternatingRuns; ++iteration) {
        const bool cpp_first = (iteration % 2U) == 0U;
        for (std::size_t slot = 0U; slot < 2U; ++slot) {
            const bool use_cpp = slot == 0U ? cpp_first : !cpp_first;
            if (use_cpp) {
                tabletfx::TrebleBooster processor(kSampleRate, profile.parameters);
                cpp_bytes = processor.memory_bytes();
                const RunSummary measured = run(processor, input);
                const std::array values{measured.p50, measured.p95, measured.p99,
                                        measured.p999, measured.maximum};
                for (std::size_t index = 0U; index < values.size(); ++index) {
                    cpp_values[index][iteration] = values[index];
                }
                cpp_misses += measured.deadline_misses;
                cpp_allocations += measured.allocations;
                cpp_checksum += measured.checksum;
            } else {
                GooseReference processor(kSampleRate, profile.parameters);
                goose_bytes = processor.memory_bytes();
                const RunSummary measured = run(processor, input);
                const std::array values{measured.p50, measured.p95, measured.p99,
                                        measured.p999, measured.maximum};
                for (std::size_t index = 0U; index < values.size(); ++index) {
                    goose_values[index][iteration] = values[index];
                }
                goose_misses += measured.deadline_misses;
                goose_allocations += measured.allocations;
                goose_checksum += measured.checksum;
            }
        }
    }

    const auto emit = [&](std::string_view language,
                          const auto& values, std::size_t misses,
                          std::size_t allocations, std::size_t memory,
                          double checksum) {
        std::cout << profile.name << " backend=" << language
                  << " runs=" << kAlternatingRuns
                  << " callbacks_per_run=" << kMeasuredCallbacks
                  << " warmup_per_run=" << kWarmupCallbacks
                  << " state_bytes=" << memory
                  << " allocations=" << allocations
                  << " deadline_misses=" << misses << '/'
                  << (kAlternatingRuns * kMeasuredCallbacks)
                  << " checksum=" << std::setprecision(12) << checksum;
        constexpr std::array<std::string_view, 5U> names{
            "p50", "p95", "p99", "p99_9", "max"};
        for (std::size_t index = 0U; index < names.size(); ++index) {
            const std::int64_t value = median(values[index]);
            std::cout << ' ' << names[index] << "_ns=" << value
                      << ' ' << names[index] << "_budget_pct="
                      << std::fixed << std::setprecision(6)
                      << budget_percent(value);
        }
        std::cout << '\n';
    };
    emit("C++", cpp_values, cpp_misses, cpp_allocations, cpp_bytes, cpp_checksum);
    emit("Goose", goose_values, goose_misses, goose_allocations, goose_bytes,
         goose_checksum);
    if (cpp_allocations != 0U || goose_allocations != 0U ||
        cpp_misses != 0U || goose_misses != 0U) {
        throw std::runtime_error(
            "A measured processor allocated or missed a callback deadline");
    }
    if (std::abs(cpp_checksum - goose_checksum) > 1.0e-3) {
        throw std::runtime_error("C++ and Goose benchmark checksums diverged");
    }
}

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

int main(int argc, char** argv) {
    goose_init(argc, argv);
    try {
        require_parity();
        std::cout << "Treble Booster language comparison; C++ production and "
                     "isolated Goose reference; AMD/Linux dependent\n"
                  << "sample_rate_hz=" << kSampleRate
                  << " channels=" << kChannels << " frames=" << kFrames
                  << " callback_budget_ns=" << std::fixed
                  << std::setprecision(3) << kCallbackBudgetNs
                  << " alternating_runs=" << kAlternatingRuns << '\n';
        run_profile({"defaults", {}});
        tabletfx::TrebleBoosterParameters maximum{};
        maximum.cutoff_hz = 1800.0F;
        maximum.boost_db = 18.0F;
        maximum.level_db = 12.0F;
        run_profile({"maximum_project_gain", maximum});
        goose_exit();
        return 0;
    } catch (const std::exception& error) {
        goose_exit();
        std::cerr << "Treble Booster language benchmark failed: "
                  << error.what() << '\n';
        return 1;
    }
}
