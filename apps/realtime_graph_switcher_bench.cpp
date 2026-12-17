#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>

namespace {

using tabletfx::Effect;
using tabletfx::audio::GraphTailPolicy;
using tabletfx::audio::RealtimeEffectChain;
using tabletfx::audio::RealtimeEffectGraphSwitcher;
using tabletfx::audio::RealtimeGraphProcessor;

constexpr float kSampleRateHz = 48000.0F;
constexpr std::size_t kFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kStages = RealtimeEffectChain::kMaxStages;
constexpr std::size_t kWarmupCallbacks = 2'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kCallbackBudgetNs =
    1'000'000'000.0 * static_cast<double>(kFrames) / kSampleRateHz;

class BenchGain final : public Effect {
public:
    explicit BenchGain(float multiplier) noexcept : multiplier_(multiplier) {}

    [[nodiscard]] std::string_view id() const noexcept override {
        return "graph-switch-bench-gain";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    void process(std::span<float> samples, std::uint16_t) noexcept override {
        for (float& sample : samples) sample *= multiplier_;
    }

private:
    float multiplier_;
};

struct Graph final {
    RealtimeEffectChain chain;
    std::array<BenchGain, kStages> effects;

    explicit Graph(float multiplier) noexcept
        : effects{BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier), BenchGain(multiplier),
                  BenchGain(multiplier)} {
        for (BenchGain& effect : effects) {
            if (!chain.add(effect, true)) std::abort();
        }
    }
};

struct Profile final {
    double p50 = 0.0;
    double p95 = 0.0;
    double p99 = 0.0;
    double p99_9 = 0.0;
    double maximum = 0.0;
    std::size_t misses = 0U;
    double checksum = 0.0;
};

double percentile(const std::array<double, kMeasuredCallbacks>& values,
                  double fraction) noexcept {
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size()))) - 1U;
    return values[std::min(index, values.size() - 1U)];
}

Profile run_profile(bool transitions, GraphTailPolicy tail_policy,
                    Graph& first, Graph& second) {
    RealtimeEffectGraphSwitcher switcher;
    if (!switcher.set_initial_graph(first.chain)) std::abort();
    RealtimeGraphProcessor* replacement = &second.chain;
    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    std::array<float, kSamples> active_audio{};
    std::array<float, kSamples> active_dry{};
    std::array<float, kSamples> replacement_dry{};
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float sample = 0.35F * std::sin(
            2.0F * 3.14159265358979323846F * 220.0F *
            static_cast<float>(frame) / kSampleRateHz);
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = -0.83F * sample;
    }

    const auto prepare_request = [&]() {
        if (transitions &&
            switcher.state() == RealtimeEffectGraphSwitcher::State::Idle &&
            !switcher.request_graph(*replacement, tail_policy)) {
            std::abort();
        }
    };
    const auto process_callback = [&]() {
        const bool processed = switcher.process(
            input, output, kChannels, active_audio, active_dry,
            replacement_dry);
        if (!processed) std::abort();
    };
    const auto reclaim_after_callback = [&]() {
        if (switcher.state() == RealtimeEffectGraphSwitcher::State::Retired) {
            replacement = switcher.take_retired_graph();
            if (replacement == nullptr) std::abort();
        }
    };

    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_request();
        process_callback();
        reclaim_after_callback();
    }

    std::array<double, kMeasuredCallbacks> elapsed_ns{};
    Profile profile;
    using Clock = std::chrono::steady_clock;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare_request();
        const auto start = Clock::now();
        process_callback();
        elapsed_ns[callback] = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        reclaim_after_callback();
        if (elapsed_ns[callback] > kCallbackBudgetNs) ++profile.misses;
        profile.checksum += output[0U] + output[kChannels + 1U];
    }
    std::sort(elapsed_ns.begin(), elapsed_ns.end());
    profile.p50 = percentile(elapsed_ns, 0.50) / kCallbackBudgetNs * 100.0;
    profile.p95 = percentile(elapsed_ns, 0.95) / kCallbackBudgetNs * 100.0;
    profile.p99 = percentile(elapsed_ns, 0.99) / kCallbackBudgetNs * 100.0;
    profile.p99_9 = percentile(elapsed_ns, 0.999) / kCallbackBudgetNs * 100.0;
    profile.maximum = elapsed_ns.back() / kCallbackBudgetNs * 100.0;
    return profile;
}

void print_profile(const char* name, const Profile& profile) {
    std::cout << name << " p50/p95/p99/p99.9/max_budget_pct="
              << profile.p50 << '/' << profile.p95 << '/' << profile.p99 << '/'
              << profile.p99_9 << '/' << profile.maximum
              << " deadline_misses=" << profile.misses << '/'
              << kMeasuredCallbacks << " checksum=" << profile.checksum << '\n';
}

} // namespace

int main() {
    Graph first(0.999F);
    Graph second(1.001F);
    const Profile steady = run_profile(
        false, GraphTailPolicy::cut(), first, second);
    const Profile transition = run_profile(
        true, GraphTailPolicy::cut(), first, second);
    const Profile tail_drain = run_profile(
        true, GraphTailPolicy::drain(512U, 512U), first, second);
    std::cout << "workload=48kHz_stereo frames=128 deadline_ms="
              << (1000.0 * static_cast<double>(kFrames) / kSampleRateHz)
              << " stages_per_graph=" << kStages
              << " rounds=1 warmup=" << kWarmupCallbacks
              << " measured=" << kMeasuredCallbacks << '\n';
    std::cout << "graph_switcher_object_bytes="
              << RealtimeEffectGraphSwitcher{}.storage_bytes()
              << " workspace_bytes="
              << RealtimeEffectGraphSwitcher::workspace_bytes(kSamples)
              << " one_chain_object_bytes=" << sizeof(RealtimeEffectChain)
              << " two_graph_processor_bytes="
              << first.chain.processor_bytes() + second.chain.processor_bytes()
              << '\n';
    print_profile("steady_single_graph", steady);
    print_profile("temporary_two_graph_crossfade", transition);
    print_profile("temporary_two_graph_tail_drain", tail_drain);
    std::cout << "note=13 lightweight gain stages per graph; tail profile drains 512 frames and measures wrapper overhead, not production delay/reverb DSP\n";
    return 0;
}
