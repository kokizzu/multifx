#include "tabletfx/effects/crystal_echoes.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <vector>

namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kBlockFrames = 128U;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kWarmupBlocks = 1000U;
constexpr std::size_t kMeasuredBlocks = 10000U;

struct Result {
    double p50_percent = 0.0;
    double p95_percent = 0.0;
    double p99_percent = 0.0;
    double p99_9_percent = 0.0;
    double maximum_percent = 0.0;
};

void fill_block(std::vector<float>& block, std::size_t& frame_index) {
    for (std::size_t frame = 0; frame < kBlockFrames; ++frame) {
        const float time = static_cast<float>(frame_index) / kSampleRate;
        const float sample = 0.25F * std::sin(2.0F * kPi * 110.0F * time) +
                             0.08F * std::sin(2.0F * kPi * 659.0F * time);
        block[frame * 2U] = sample;
        block[frame * 2U + 1U] = sample;
        ++frame_index;
    }
}

[[nodiscard]] Result benchmark(tabletfx::CrystalEchoesParameters parameters) {
    tabletfx::CrystalEchoes effect(kSampleRate, parameters);
    std::vector<float> block(kBlockFrames * kChannels);
    std::size_t frame_index = 0U;
    for (std::size_t iteration = 0; iteration < kWarmupBlocks; ++iteration) {
        fill_block(block, frame_index);
        effect.process(block, kChannels);
    }

    std::vector<double> percentages;
    percentages.reserve(kMeasuredBlocks);
    constexpr double deadline_us =
        static_cast<double>(kBlockFrames) / static_cast<double>(kSampleRate) *
        1000000.0;
    for (std::size_t iteration = 0; iteration < kMeasuredBlocks; ++iteration) {
        fill_block(block, frame_index);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto stop = std::chrono::steady_clock::now();
        const double elapsed_us =
            std::chrono::duration<double, std::micro>(stop - start).count();
        percentages.push_back(elapsed_us / deadline_us * 100.0);
    }

    std::sort(percentages.begin(), percentages.end());
    const auto percentile = [&percentages](double point) {
        const auto index = static_cast<std::size_t>(
            point * static_cast<double>(percentages.size() - 1U));
        return percentages[index];
    };
    return {percentile(0.50), percentile(0.95), percentile(0.99),
            percentile(0.999), percentages.back()};
}

void print_result(const char* label,
                  tabletfx::CrystalEchoesParameters parameters) {
    tabletfx::CrystalEchoes effect(kSampleRate, parameters);
    const Result result = benchmark(parameters);
    std::cout << label << " sample_rate_hz=" << kSampleRate
              << " block_frames=" << kBlockFrames
              << " callback_budget_us="
              << (static_cast<double>(kBlockFrames) / kSampleRate * 1.0e6)
              << " memory_bytes=" << effect.memory_bytes()
              << " dry_fixed_latency_frames=0"
              << " cpu_budget_percent_p50=" << result.p50_percent
              << " cpu_budget_percent_p95=" << result.p95_percent
              << " cpu_budget_percent_p99=" << result.p99_percent
              << " cpu_budget_percent_p99_9=" << result.p99_9_percent
              << " cpu_budget_percent_max=" << result.maximum_percent << '\n';
}

} // namespace

int main() {
    std::cout << std::fixed << std::setprecision(4)
              << "Crystal Echoes project-authored benchmark; CPU percentages are "
                 "host callback-budget shares, not device predictions.\n";
    tabletfx::CrystalEchoesParameters defaults;
    print_result("default", defaults);

    auto maximum = defaults;
    maximum.shift_semitones = {24.0F, -24.0F};
    maximum.delay_ms = {2000.0F, 2000.0F};
    maximum.splice_time_ms = {120.0F, 120.0F};
    maximum.crossfade_time_ms = 60.0F;
    maximum.feedback = {0.90F, 0.90F};
    maximum.diffusion = 1.0F;
    maximum.diffusion_time_ms = 20.0F;
    maximum.direction = tabletfx::CrystalDirection::Reverse;
    maximum.feedback_mode = tabletfx::CrystalFeedbackMode::Both;
    print_result("maximum", maximum);
    return 0;
}
