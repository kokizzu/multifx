#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {

constexpr std::int64_t kFrames = 128;
constexpr std::int64_t kChannels = 2;
constexpr std::int64_t kSamples = kFrames * kChannels;
constexpr std::int64_t kWarmup = 512;
constexpr std::int64_t kIterations = 20000;
constexpr std::int64_t kBinWidthNs = 10;
constexpr std::int64_t kBinCount = 32768;
constexpr std::int64_t kCallbackBudgetNs = 2666667;

std::array<float, kSamples> g_input{};
std::array<float, kSamples> g_samples{};

struct FilterState {
    float left{};
    float right{};
};

struct DelayState {
    std::array<float, 128> line{};
    std::int64_t cursor{};
};

struct ChainState {
    FilterState filter{};
    DelayState delay{};
};

inline void restore_input() noexcept {
    std::copy(g_input.begin(), g_input.end(), g_samples.begin());
}

inline void process_drive(float* data) noexcept {
    for (std::int64_t i = 0; i < kSamples; ++i) {
        const float x = data[i] * 0.72F;
        const float magnitude = std::fabs(x);
        data[i] = x / (1.0F + magnitude);
    }
}

inline void process_noop(float*) noexcept {}

inline void process_filter(float* data, FilterState& state) noexcept {
    for (std::int64_t frame = 0; frame < kFrames; ++frame) {
        const float left = data[frame * 2];
        const float right = data[frame * 2 + 1];
        state.left = left * 0.25F + state.left * 0.75F;
        state.right = right * 0.25F + state.right * 0.75F;
        data[frame * 2] = state.left;
        data[frame * 2 + 1] = state.right;
    }
}

inline void process_delay(float* data, DelayState& state) noexcept {
    for (std::int64_t frame = 0; frame < kFrames; ++frame) {
        const std::int64_t left = state.cursor * 2;
        const std::int64_t right = left + 1;
        const float dry_left = data[frame * 2];
        const float dry_right = data[frame * 2 + 1];
        const float echo_left = state.line[left];
        const float echo_right = state.line[right];
        data[frame * 2] = dry_left + echo_left * 0.35F;
        data[frame * 2 + 1] = dry_right + echo_right * 0.35F;
        state.line[left] = dry_left + echo_left * 0.25F;
        state.line[right] = dry_right + echo_right * 0.25F;
        state.cursor = (state.cursor + 1) % 64;
    }
}

inline void process_chain(float* data, ChainState& state) noexcept {
    process_drive(data);
    process_filter(data, state.filter);
    process_delay(data, state.delay);
}

std::int64_t percentile(
    const std::array<std::uint64_t, kBinCount>& bins,
    std::int64_t per_mille
) {
    const std::uint64_t target =
        static_cast<std::uint64_t>((kIterations * per_mille + 999) / 1000);
    std::uint64_t seen = 0;
    for (std::int64_t i = 0; i < kBinCount; ++i) {
        seen += bins[static_cast<std::size_t>(i)];
        if (seen >= target) return i * kBinWidthNs;
    }
    return (kBinCount - 1) * kBinWidthNs;
}

template <class Process>
void measure(std::string_view name, std::int64_t state_bytes, Process process) {
    std::array<std::uint64_t, kBinCount> bins{};
    std::uint64_t sum_ns = 0;
    std::int64_t max_ns = 0;
    std::int64_t deadline_misses = 0;
    double checksum = 0.0;

    for (std::int64_t i = 0; i < kWarmup; ++i) {
        restore_input();
        process(g_samples.data());
        for (const float sample : g_samples) checksum += sample;
    }

    for (std::int64_t i = 0; i < kIterations; ++i) {
        restore_input();
        const auto start = std::chrono::steady_clock::now();
        process(g_samples.data());
        const auto finish = std::chrono::steady_clock::now();
        const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(finish - start).count();
        const std::int64_t bucket = std::min(elapsed / kBinWidthNs, kBinCount - 1);
        ++bins[static_cast<std::size_t>(bucket)];
        sum_ns += static_cast<std::uint64_t>(elapsed);
        max_ns = std::max(max_ns, elapsed);
        deadline_misses += elapsed > kCallbackBudgetNs;
        for (const float sample : g_samples) checksum += sample;
    }

    const auto avg_ns = static_cast<std::int64_t>(sum_ns / kIterations);
    std::cout << "RESULT " << name << ' '
              << percentile(bins, 500) << ' '
              << percentile(bins, 950) << ' '
              << percentile(bins, 990) << ' '
              << percentile(bins, 999) << ' '
              << max_ns << ' ' << avg_ns << ' ' << deadline_misses << ' '
              << state_bytes << ' ' << std::setprecision(12) << checksum << '\n';
}

}  // namespace

int main() {
    for (std::int64_t i = 0; i < kSamples; ++i) {
        const std::int64_t value = ((i * 7919 + 104729) % 65536) - 32768;
        g_input[static_cast<std::size_t>(i)] = static_cast<float>(value) / 32768.0F;
    }
    measure("noop", 0, [](float* data) { process_noop(data); });
    measure("drive", 0, [](float* data) { process_drive(data); });

    FilterState filter{};
    measure("filter", 8, [&filter](float* data) { process_filter(data, filter); });

    DelayState delay{};
    measure("delay", 520, [&delay](float* data) { process_delay(data, delay); });

    ChainState chain{};
    measure("chain", 528, [&chain](float* data) { process_chain(data, chain); });
    return 0;
}
