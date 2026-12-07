#include "tabletfx/effects/prime_bbd_delay.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;
constexpr std::size_t frames_per_callback = 128U;
constexpr std::size_t channels = 2U;
constexpr std::size_t warmup_callbacks = 2048U;
constexpr std::size_t measured_callbacks = 30000U;
constexpr double sample_rate = 48000.0;
constexpr double callback_deadline_us =
    static_cast<double>(frames_per_callback) * 1000000.0 / sample_rate;

struct CallbackStats {
    double mean_us = 0.0;
    double p50_us = 0.0;
    double p95_us = 0.0;
    double p99_us = 0.0;
    double p99_9_us = 0.0;
    double max_us = 0.0;
    std::size_t deadline_misses = 0U;
};

double percentile(const std::vector<double>& sorted, double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size() - 1U)));
    return sorted[std::min(index, sorted.size() - 1U)];
}

double callback_percent(double microseconds) {
    return 100.0 * microseconds / callback_deadline_us;
}

class ProfileRunner {
public:
    explicit ProfileRunner(tabletfx::PrimeBbdDelayMode mode)
        : effect_(static_cast<float>(sample_rate), parameters(mode)) {
        for (std::size_t index = 0; index < input_.size(); ++index) {
            const double phase = 6.2831853071795864769 *
                                 static_cast<double>(index / channels) / 97.0;
            input_[index] = static_cast<float>(0.2 * std::sin(phase));
        }
        durations_us_.reserve(measured_callbacks);
    }

    void warmup() {
        for (std::size_t callback = 0; callback < warmup_callbacks; ++callback) {
            process_unmeasured();
        }
    }

    void process_measured() {
        audio_ = input_;
        const auto begin = Clock::now();
        effect_.process(audio_, static_cast<std::uint16_t>(channels));
        const auto end = Clock::now();
        durations_us_.push_back(
            std::chrono::duration<double, std::micro>(end - begin).count());
    }

    void process_transition_measured(std::size_t callback) {
        if ((callback & 1U) == 0U) {
            tabletfx::PrimeBbdDelayParameters target;
            if (((callback / 2U) & 1U) == 0U) {
                target.mode = tabletfx::PrimeBbdDelayMode::classic;
                target.feedback = 0.35F;
                target.mix = 0.25F;
            } else {
                target.mode = tabletfx::PrimeBbdDelayMode::mod;
                target.feedback = 1.0F;
                target.mix = 0.0F;
            }
            effect_.configure(target);
        }
        process_measured();
    }

    void summarize() {
        std::sort(durations_us_.begin(), durations_us_.end());
        stats_.mean_us = std::accumulate(
            durations_us_.begin(), durations_us_.end(), 0.0) /
            static_cast<double>(durations_us_.size());
        stats_.p50_us = percentile(durations_us_, 0.50);
        stats_.p95_us = percentile(durations_us_, 0.95);
        stats_.p99_us = percentile(durations_us_, 0.99);
        stats_.p99_9_us = percentile(durations_us_, 0.999);
        stats_.max_us = durations_us_.back();
        stats_.deadline_misses = static_cast<std::size_t>(std::count_if(
            durations_us_.begin(), durations_us_.end(), [](double us) {
                return us > callback_deadline_us;
            }));
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return effect_.memory_bytes();
    }

    [[nodiscard]] const CallbackStats& stats() const noexcept { return stats_; }

private:
    static tabletfx::PrimeBbdDelayParameters parameters(
        tabletfx::PrimeBbdDelayMode mode) {
        tabletfx::PrimeBbdDelayParameters result;
        result.mode = mode;
        return result;
    }

    void process_unmeasured() {
        audio_ = input_;
        effect_.process(audio_, static_cast<std::uint16_t>(channels));
    }

    tabletfx::PrimeBbdDelay effect_;
    std::array<float, frames_per_callback * channels> input_{};
    std::array<float, frames_per_callback * channels> audio_{};
    std::vector<double> durations_us_;
    CallbackStats stats_{};
};

void print_profile(const char* name, const ProfileRunner& profile) {
    const auto& stats = profile.stats();
    std::cout << "profile=" << name << '\n'
              << "effect_memory_bytes=" << profile.memory_bytes() << '\n'
              << "mean_us=" << stats.mean_us << '\n'
              << "p50_us=" << stats.p50_us << '\n'
              << "p95_us=" << stats.p95_us << '\n'
              << "p99_us=" << stats.p99_us << '\n'
              << "p99_9_us=" << stats.p99_9_us << '\n'
              << "max_us=" << stats.max_us << '\n'
              << "mean_callback_percent=" << callback_percent(stats.mean_us)
              << '\n'
              << "p50_callback_percent=" << callback_percent(stats.p50_us)
              << '\n'
              << "p95_callback_percent=" << callback_percent(stats.p95_us)
              << '\n'
              << "p99_callback_percent=" << callback_percent(stats.p99_us)
              << '\n'
              << "p99_9_callback_percent="
              << callback_percent(stats.p99_9_us) << '\n'
              << "max_callback_percent=" << callback_percent(stats.max_us)
              << '\n'
              << "deadline_misses=" << stats.deadline_misses << '\n';
}

void print_delta(const char* name, double classic, double mod) {
    std::cout << "mod_minus_classic_" << name << '=' << (mod - classic) << '\n';
}

} // namespace

int main() {
    ProfileRunner classic(tabletfx::PrimeBbdDelayMode::classic);
    ProfileRunner mod(tabletfx::PrimeBbdDelayMode::mod);
    ProfileRunner transitions(tabletfx::PrimeBbdDelayMode::mod);
    classic.warmup();
    mod.warmup();
    transitions.warmup();

    // Interleave the matched profiles to reduce clock/temperature drift. Each
    // timed section processes the same prerecorded-in-memory sine block; the
    // buffer copy stays outside the timed effect callback.
    for (std::size_t callback = 0; callback < measured_callbacks; ++callback) {
        if ((callback & 1U) == 0U) {
            classic.process_measured();
            mod.process_measured();
        } else {
            mod.process_measured();
            classic.process_measured();
        }
        transitions.process_transition_measured(callback);
    }
    classic.summarize();
    mod.summarize();
    transitions.summarize();

    const auto& classic_stats = classic.stats();
    const auto& mod_stats = mod.stats();
    std::cout << std::setprecision(9)
              << "Prime BBD Delay matched-mode callback benchmark\n"
              << "sample_rate_hz=" << sample_rate << '\n'
              << "channels=" << channels << '\n'
              << "frames_per_callback=" << frames_per_callback << '\n'
              << "callbacks_measured_per_mode=" << measured_callbacks << '\n'
              << "callback_deadline_us=" << callback_deadline_us << '\n'
              << "measurement_scope=effect.process only; matched repeated input blocks; alternating profile order\n"
              << "transition_profile=control target changes every 256 frames; configure() remains outside timed process; stress profile keeps the 5 ms ramp active\n";
    print_profile("Classic", classic);
    print_profile("Mod", mod);
    print_profile("ModControlTransitions", transitions);
    print_delta("mean_us", classic_stats.mean_us, mod_stats.mean_us);
    print_delta("p50_us", classic_stats.p50_us, mod_stats.p50_us);
    print_delta("p95_us", classic_stats.p95_us, mod_stats.p95_us);
    print_delta("p99_us", classic_stats.p99_us, mod_stats.p99_us);
    print_delta("p99_9_us", classic_stats.p99_9_us, mod_stats.p99_9_us);
    print_delta("max_us", classic_stats.max_us, mod_stats.max_us);
    print_delta("mean_callback_percentage_points",
                 callback_percent(classic_stats.mean_us),
                 callback_percent(mod_stats.mean_us));
    print_delta("p99_callback_percentage_points",
                 callback_percent(classic_stats.p99_us),
                 callback_percent(mod_stats.p99_us));
    std::cout << "mod_minus_classic_effect_memory_bytes="
              << static_cast<long long>(mod.memory_bytes()) -
                     static_cast<long long>(classic.memory_bytes())
              << '\n';
    return 0;
}
