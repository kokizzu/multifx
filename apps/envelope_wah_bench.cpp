#include "tabletfx/effects/envelope_wah.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRateHz = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 2000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kDeadlineNs = 1.0e9 * kFrames / kSampleRateHz;
constexpr const char* kGuitarPath =
    "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
    "directinput/directinput_01.wav";

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

struct Profile {
    std::vector<double> elapsed_ns;
    std::size_t misses = 0U;
    std::size_t allocations = 0U;
    double checksum = 0.0;
};

double percentile(const std::vector<double>& sorted, const double fraction) {
    if (sorted.empty()) return 0.0;
    const auto index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(std::ceil(
            fraction * static_cast<double>(sorted.size() - 1U))));
    return sorted[index];
}

tabletfx::EnvelopeWahParameters parameters_for(
    const tabletfx::EnvelopeWahVoicing voicing) {
    tabletfx::EnvelopeWahParameters parameters;
    parameters.voicing = voicing;
    return parameters;
}

Profile measure(const tabletfx::AudioBuffer& guitar,
                const tabletfx::EnvelopeWahVoicing voicing) {
    tabletfx::EnvelopeWah effect(kSampleRateHz, kChannels,
                                 parameters_for(voicing));
    std::array<float, kSamples> block{};
    std::size_t cursor = 0U;
    const auto prepare_block = [&]() {
        if (cursor + kSamples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, kSamples, block.data());
        cursor += kSamples;
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        prepare_block();
        effect.process(block, kChannels);
    }

    Profile profile;
    profile.elapsed_ns.reserve(kMeasuredCallbacks);
    using Clock = std::chrono::steady_clock;
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        prepare_block();
        const auto start = Clock::now();
        effect.process(block, kChannels);
        const double elapsed = std::chrono::duration<double, std::nano>(
            Clock::now() - start).count();
        profile.elapsed_ns.push_back(elapsed);
        if (elapsed > kDeadlineNs) ++profile.misses;
        profile.checksum += block[0U] + block[1U];
    }
    count_allocations.store(false, std::memory_order_release);
    profile.allocations = allocation_count.load(std::memory_order_relaxed) -
                          allocations_before;
    std::sort(profile.elapsed_ns.begin(), profile.elapsed_ns.end());
    return profile;
}

void print_profile(const std::string_view name, Profile profile,
                   const std::size_t state_bytes) {
    std::cout << name << " callbacks=" << profile.elapsed_ns.size()
              << " state_bytes=" << state_bytes
              << " budget_pct_p50/p95/p99/p99.9/max="
              << percentile(profile.elapsed_ns, 0.50) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.95) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.99) / kDeadlineNs * 100.0
              << '/' << percentile(profile.elapsed_ns, 0.999) / kDeadlineNs * 100.0
              << '/' << profile.elapsed_ns.back() / kDeadlineNs * 100.0
              << " deadline_misses=" << profile.misses
              << " process_allocations=" << profile.allocations
              << " checksum=" << profile.checksum << '\n';
}

} // namespace

void* operator new(const std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* const memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](const std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        const auto guitar = tabletfx::read_wav(kGuitarPath);
        if (guitar.sample_rate != 48000U || guitar.channels != kChannels ||
            guitar.interleaved.size() < kSamples) {
            throw std::runtime_error("expected the local 48 kHz stereo guitar DI fixture");
        }
        std::cout << std::fixed << std::setprecision(5)
                  << "workload=local_prerecorded_guitar_di sample_rate_hz=48000"
                  << " channels=2 block_frames=128 callback_budget_ms="
                  << (kDeadlineNs / 1.0e6)
                  << " warmup_callbacks=" << kWarmupCallbacks
                  << " measured_callbacks=" << kMeasuredCallbacks << '\n';
        const auto custom = measure(guitar, tabletfx::EnvelopeWahVoicing::Custom);
        tabletfx::EnvelopeWah default_effect;
        print_profile("Custom", custom, default_effect.memory_bytes());
        for (const auto& preset : tabletfx::envelope_wah_voicing_presets()) {
            const auto profile = measure(guitar, preset.voicing);
            tabletfx::EnvelopeWah effect(kSampleRateHz, kChannels,
                                         parameters_for(preset.voicing));
            print_profile(preset.name, profile, effect.memory_bytes());
        }
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "Envelope Wah benchmark failed: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
