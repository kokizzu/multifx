#include "tabletfx/effects/acoustic_simulator.hpp"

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
constexpr double kBudgetUs = static_cast<double>(kBlockFrames) * 1.0e6 /
                             static_cast<double>(kSampleRate);
std::atomic<std::size_t> allocations{0U};

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double budget_percent(double microseconds) {
    return microseconds * 100.0 / kBudgetUs;
}

std::string_view character_name(tabletfx::AcousticCharacter character) {
    switch (character) {
        case tabletfx::AcousticCharacter::FullBody: return "full-body";
        case tabletfx::AcousticCharacter::Attack: return "attack";
        case tabletfx::AcousticCharacter::PiezoLike: return "piezo-like";
        case tabletfx::AcousticCharacter::Natural:
        default: return "natural";
    }
}

bool run_profile(std::string_view name,
                 tabletfx::AcousticSimulatorParameters parameters) {
    tabletfx::AcousticSimulator effect(kSampleRate, parameters);
    effect.reset();

    std::array<float, kBlockSamples> source{};
    std::array<float, kBlockSamples> block{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        const float left_phase = static_cast<float>(frame) * 2.0F *
                                 3.14159265358979323846F * 110.0F / kSampleRate;
        const float right_phase = static_cast<float>(frame) * 2.0F *
                                  3.14159265358979323846F * 659.255F / kSampleRate;
        source[frame * kChannels] = 0.25F * std::sin(left_phase);
        source[frame * kChannels + 1U] = 0.2F * std::sin(right_phase);
    }

    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t process_allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;
    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        std::copy(source.begin(), source.end(), block.begin());
        const auto before = allocations.load(std::memory_order_relaxed);
        const auto start = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto finish = std::chrono::steady_clock::now();
        process_allocations += allocations.load(std::memory_order_relaxed) - before;
        for (float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed = std::chrono::duration<double, std::micro>(
                finish - start).count();
            durations.push_back(elapsed);
            deadline_misses += elapsed > kBudgetUs ? 1U : 0U;
        }
    }

    std::sort(durations.begin(), durations.end());
    std::cout << name
              << " callbacks=" << kMeasuredCallbacks
              << " block_frames=" << kBlockFrames
              << " channels=" << kChannels
              << " sample_rate_hz=" << static_cast<int>(kSampleRate)
              << " callback_budget_us=" << std::fixed << std::setprecision(3)
              << kBudgetUs
              << " character=" << character_name(effect.parameters().character)
              << " body_db=" << effect.parameters().body_db
              << " hollow_db=" << effect.parameters().hollow_db
              << " attack_db=" << effect.parameters().attack_db
              << " mix=" << effect.parameters().mix
              << " level_db=" << effect.parameters().level_db
              << " smoothing_ms=" << effect.parameters().smoothing_ms
              << " memory_bytes=" << effect.memory_bytes()
              << " fixed_added_latency_frames=0"
              << " process_allocations=" << process_allocations
              << " deadline_misses=" << deadline_misses
              << " p50_percent=" << budget_percent(percentile(durations, 0.50))
              << " p95_percent=" << budget_percent(percentile(durations, 0.95))
              << " p99_percent=" << budget_percent(percentile(durations, 0.99))
              << " p99_9_percent=" << budget_percent(percentile(durations, 0.999))
              << " max_percent=" << budget_percent(durations.back())
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && process_allocations == 0U;
}

} // namespace

void* operator new(std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::AcousticSimulatorParameters neutral;
    neutral.body_db = 0.0F;
    neutral.hollow_db = 0.0F;
    neutral.attack_db = 0.0F;
    neutral.mix = 1.0F;
    const bool neutral_ok = run_profile("acoustic_sim_neutral", neutral);

    const bool default_ok = run_profile("acoustic_sim_default", {});

    auto full_body = tabletfx::AcousticSimulatorParameters{};
    full_body.character = tabletfx::AcousticCharacter::FullBody;
    const bool full_body_ok = run_profile("acoustic_sim_full_body", full_body);

    auto attack = tabletfx::AcousticSimulatorParameters{};
    attack.character = tabletfx::AcousticCharacter::Attack;
    const bool attack_ok = run_profile("acoustic_sim_attack", attack);

    auto piezo_like = tabletfx::AcousticSimulatorParameters{};
    piezo_like.character = tabletfx::AcousticCharacter::PiezoLike;
    const bool piezo_like_ok = run_profile("acoustic_sim_piezo_like", piezo_like);

    auto maximum = tabletfx::AcousticSimulatorParameters{};
    maximum.body_db = 12.0F;
    maximum.hollow_db = -12.0F;
    maximum.attack_db = 12.0F;
    maximum.mix = 1.0F;
    const bool maximum_ok = run_profile("acoustic_sim_maximum_profile", maximum);
    return neutral_ok && default_ok && full_body_ok && attack_ok &&
                   piezo_like_ok && maximum_ok
               ? 0
               : 1;
}
