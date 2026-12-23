#include "tabletfx/effects/brit_viceroy.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <exception>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>

namespace {

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> count_allocations{false};

void expect(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void test_defaults_and_descriptor() {
    using namespace tabletfx;
    const BritViceroy effect;
    const auto parameters = effect.parameters();
    expect(parameters.gain == 0.45F &&
               parameters.diodes == BritViceroyDiodeMode::symmetric &&
               parameters.bass_db == 0.0F && parameters.mid_db == 0.0F &&
               parameters.treble_db == 0.0F && parameters.volume == 0.75F &&
               parameters.level_db == 0.0F,
           "project defaults should be moderate and documented");
    expect(effect.id() == BritViceroy::kStableId &&
               kBritViceroyParameterDescriptors.size() == 7U &&
               kBritViceroyParameterDescriptors[1U].kind ==
                   EffectParameterKind::choice &&
               kBritViceroyDescriptor.fixed_latency_frames == 0U &&
               !kBritViceroyDescriptor.process_allocates &&
               !kBritViceroyDescriptor.process_uses_locks &&
               effect.memory_bytes() == sizeof(BritViceroy),
           "descriptor should declare fixed-state zero-latency drive coverage");
}

void test_neutral_identity_and_diode_modes() {
    using namespace tabletfx;
    BritViceroyParameters neutral{};
    neutral.gain = 0.0F;
    neutral.volume = 1.0F;
    std::array<float, 8U> signal{-0.8F, -0.4F, -0.1F, -0.001F,
                                 0.001F, 0.1F, 0.4F, 0.8F};
    const auto dry = signal;
    BritViceroy bypass(48000.0F, neutral);
    bypass.process(signal, 1U);
    for (std::size_t index = 0U; index < signal.size(); ++index) {
        expect(std::abs(signal[index] - dry[index]) <= 1.0e-7F,
               "zero Gain and unity Volume should be neutral");
    }

    BritViceroyParameters symmetric_parameters{};
    symmetric_parameters.gain = 0.85F;
    symmetric_parameters.volume = 1.0F;
    symmetric_parameters.diodes = BritViceroyDiodeMode::symmetric;
    BritViceroyParameters asymmetric_parameters = symmetric_parameters;
    asymmetric_parameters.diodes = BritViceroyDiodeMode::asymmetric;
    std::array<float, 2U> symmetric_input{0.5F, -0.5F};
    auto asymmetric_input = symmetric_input;
    BritViceroy symmetric(48000.0F, symmetric_parameters);
    BritViceroy asymmetric(48000.0F, asymmetric_parameters);
    symmetric.process(symmetric_input, 2U);
    asymmetric.process(asymmetric_input, 2U);
    expect(std::abs(std::abs(symmetric_input[0U]) -
                    std::abs(symmetric_input[1U])) < 1.0e-6F &&
               std::abs(std::abs(asymmetric_input[0U]) -
                        std::abs(asymmetric_input[1U])) > 1.0e-3F,
           "project diode choice should distinguish symmetric and asymmetric clipping");
}

void test_filter_state_is_primed_without_startup_step() {
    using namespace tabletfx;
    BritViceroy effect;
    const auto verify_constant = [&effect] {
        std::array<float, 32U> samples{};
        for (std::size_t frame = 0U; frame < samples.size() / 2U; ++frame) {
            samples[frame * 2U] = 0.2F;
            samples[frame * 2U + 1U] = -0.2F;
        }
        effect.process(samples, 2U);
        for (std::size_t frame = 1U; frame < samples.size() / 2U; ++frame) {
            expect(std::abs(samples[frame * 2U] - samples[0U]) < 1.0e-6F &&
                       std::abs(samples[frame * 2U + 1U] - samples[1U]) <
                           1.0e-6F,
                   "constant input should not produce filter warm-up steps");
        }
    };
    verify_constant();
    effect.reset();
    verify_constant();
}

void test_volume_filter_and_level() {
    using namespace tabletfx;
    constexpr std::size_t kFrames = 8192U;
    std::array<float, kFrames> high_full{};
    std::array<float, kFrames> high_mid{};
    std::array<float, kFrames> low_full{};
    std::array<float, kFrames> low_mid{};
    constexpr float kTwoPi = 6.2831853071795864769F;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float index = static_cast<float>(frame);
        high_full[frame] = 0.4F * std::sin(kTwoPi * 12000.0F * index / 48000.0F);
        high_mid[frame] = high_full[frame];
        low_full[frame] = 0.4F * std::sin(kTwoPi * 300.0F * index / 48000.0F);
        low_mid[frame] = low_full[frame];
    }
    BritViceroyParameters full_volume{};
    full_volume.gain = 0.0F;
    full_volume.volume = 1.0F;
    BritViceroyParameters mid_volume = full_volume;
    mid_volume.volume = 0.5F;
    BritViceroy full_high(48000.0F, full_volume);
    BritViceroy mid_high(48000.0F, mid_volume);
    BritViceroy full_low(48000.0F, full_volume);
    BritViceroy mid_low(48000.0F, mid_volume);
    full_high.process(high_full, 1U);
    mid_high.process(high_mid, 1U);
    full_low.process(low_full, 1U);
    mid_low.process(low_mid, 1U);
    const auto rms = [](const auto& samples) {
        double squares = 0.0;
        for (std::size_t frame = 1024U; frame < samples.size(); ++frame) {
            squares += static_cast<double>(samples[frame]) * samples[frame];
        }
        return std::sqrt(squares / static_cast<double>(samples.size() - 1024U));
    };
    expect(rms(high_mid) < rms(high_full) * 0.6 &&
               rms(low_mid) < rms(low_full) * 0.8,
           "mid-position Volume should add the project low-pass and level change");

    std::array<float, 2U> unity{0.2F, -0.2F};
    auto plus_six = unity;
    BritViceroyParameters level_parameters = full_volume;
    level_parameters.level_db = 0.0F;
    BritViceroy level_unity(48000.0F, level_parameters);
    level_parameters.level_db = 6.0F;
    BritViceroy level_plus_six(48000.0F, level_parameters);
    level_unity.process(unity, 1U);
    level_plus_six.process(plus_six, 1U);
    expect(std::abs(plus_six[0U] / unity[0U] - std::pow(10.0F, 6.0F / 20.0F)) <
               1.0e-5F,
           "Level should be a tone-neutral post-effect gain");
}

void test_sanitization_and_no_callback_allocations() {
    using namespace tabletfx;
    BritViceroyParameters invalid{};
    invalid.gain = 4.0F;
    invalid.diodes = static_cast<BritViceroyDiodeMode>(99U);
    invalid.bass_db = -100.0F;
    invalid.mid_db = std::numeric_limits<float>::quiet_NaN();
    invalid.treble_db = 100.0F;
    invalid.volume = -1.0F;
    invalid.level_db = 100.0F;
    BritViceroy effect(48000.0F, invalid);
    const auto bounded = effect.parameters();
    expect(bounded.gain == 1.0F &&
               bounded.diodes == BritViceroyDiodeMode::symmetric &&
               bounded.bass_db == -12.0F && bounded.mid_db == 0.0F &&
               bounded.treble_db == 12.0F && bounded.volume == 0.0F &&
               bounded.level_db == 12.0F,
           "non-finite and out-of-range project parameters should be bounded");

    std::array<float, 256U> block{};
    for (std::size_t index = 0U; index < block.size(); ++index) {
        block[index] = 0.2F * std::sin(static_cast<float>(index) * 0.03F);
    }
    const auto memory = effect.memory_bytes();
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t iteration = 0U; iteration < 100U; ++iteration) {
        effect.process(block, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    expect(before == after && effect.memory_bytes() == memory,
           "callback processing should allocate nothing and keep fixed state");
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
    return ::operator new(size);
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_and_descriptor();
        test_neutral_identity_and_diode_modes();
        test_filter_state_is_primed_without_startup_step();
        test_volume_filter_and_level();
        test_sanitization_and_no_callback_allocations();
        std::cout << "Brit Viceroy tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Brit Viceroy test failed: " << error.what() << '\n';
        return 1;
    }
}
