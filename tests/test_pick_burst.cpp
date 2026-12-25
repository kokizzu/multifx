#include "tabletfx/effects/pick_burst.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>

namespace {

using tabletfx::PickBurst;
using tabletfx::PickBurstParameters;

std::atomic<std::size_t> allocations{0U};

void test_descriptor_and_defaults() {
    PickBurst effect;
    const auto parameters = effect.parameters();
    assert(effect.id() == "pick-burst");
    assert(parameters.threshold_db == -24.0F);
    assert(parameters.decay_ms == 260.0F);
    assert(parameters.power == 0.35F);
    assert(parameters.tone_hz == 3000.0F);
    assert(parameters.mix == 0.2F);
    assert(parameters.level_db == -6.0F);
    assert(effect.fixed_latency_ms() == 0.0F);
    assert(effect.memory_bytes() == sizeof(effect));
    assert(tabletfx::pick_burst_descriptor().category_key == "special");
}

void test_single_pick_emits_burst_and_requires_quiet_rearm() {
    constexpr float kSampleRate = 48000.0F;
    PickBurstParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.decay_ms = 180.0F;
    parameters.power = 0.9F;
    parameters.tone_hz = 6000.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    PickBurst effect(kSampleRate, parameters);

    std::array<float, 256U> sustained{};
    std::fill(sustained.begin(), sustained.end(), 0.25F);
    effect.process(sustained, 1U);
    const double first_energy = [&] {
        double sum = 0.0;
        for (float sample : sustained) sum += static_cast<double>(sample) * sample;
        return sum;
    }();
    assert(first_energy > static_cast<double>(sustained.size()) * 0.25 * 0.25);

    std::array<float, 48000U> still_high{};
    std::fill(still_high.begin(), still_high.end(), 0.25F);
    const auto dry = still_high;
    effect.process(still_high, 1U);
    assert(still_high == dry); // no retrigger while the input remains above reset

    std::array<float, 1024U> quiet{};
    effect.process(quiet, 1U);
    std::array<float, 256U> second_pick{};
    std::fill(second_pick.begin(), second_pick.end(), 0.25F);
    effect.process(second_pick, 1U);
    assert(std::any_of(second_pick.begin(), second_pick.end(),
                       [](float sample) { return sample > 0.251F || sample < 0.249F; }));
}

void test_stereo_linked_trigger_deterministic_reset_and_no_allocation() {
    PickBurstParameters parameters;
    parameters.threshold_db = -36.0F;
    parameters.power = 0.8F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    PickBurst left_only(48000.0F, parameters);
    PickBurst right_only(48000.0F, parameters);
    std::array<float, 512U> left{};
    std::array<float, 512U> repeated{};
    left[0] = 0.5F;
    repeated = left;
    allocations.store(0U, std::memory_order_relaxed);
    left_only.process(left, 2U);
    right_only.process(repeated, 2U);
    assert(allocations.load(std::memory_order_relaxed) == 0U);
    assert(left_only.memory_bytes() == sizeof(left_only));
    left_only.reset();
    right_only.reset();
    repeated.fill(0.0F);
    repeated[0] = 0.5F;
    left_only.process(repeated, 2U);
    assert(repeated == left);
}

void test_zero_mix_is_exact_dry_and_invalid_samples_are_finite() {
    PickBurstParameters parameters;
    parameters.mix = 0.0F;
    PickBurst dry(48000.0F, parameters);
    std::array<float, 32U> samples{};
    samples[0] = 0.75F;
    samples[1] = -0.5F;
    const auto input = samples;
    dry.process(samples, 2U);
    assert(samples == input);

    samples[4] = std::numeric_limits<float>::quiet_NaN();
    parameters.mix = 1.0F;
    PickBurst bounded(48000.0F, parameters);
    bounded.process(samples, 2U);
    assert(std::all_of(samples.begin(), samples.end(),
                       [](float value) { return std::isfinite(value); }));
}

void test_parameter_bounds_fallbacks_and_sample_rate_ceiling() {
    PickBurstParameters bounded;
    bounded.threshold_db = -100.0F;
    bounded.decay_ms = 5000.0F;
    bounded.power = -0.5F;
    bounded.tone_hz = 12000.0F;
    bounded.mix = 2.0F;
    bounded.level_db = 42.0F;
    PickBurst low_rate(8000.0F, bounded);
    auto parameters = low_rate.parameters();
    assert(parameters.threshold_db == -48.0F);
    assert(parameters.decay_ms == 1200.0F);
    assert(parameters.power == 0.0F);
    assert(parameters.tone_hz == 3600.0F);
    assert(parameters.mix == 1.0F);
    assert(parameters.level_db == 12.0F);

    bounded.threshold_db = std::numeric_limits<float>::quiet_NaN();
    bounded.decay_ms = std::numeric_limits<float>::infinity();
    bounded.power = std::numeric_limits<float>::quiet_NaN();
    bounded.tone_hz = std::numeric_limits<float>::infinity();
    bounded.mix = std::numeric_limits<float>::quiet_NaN();
    bounded.level_db = std::numeric_limits<float>::quiet_NaN();
    low_rate.set_parameters(bounded);
    parameters = low_rate.parameters();
    assert(parameters.threshold_db == -24.0F);
    assert(parameters.decay_ms == 260.0F);
    assert(parameters.power == 0.35F);
    assert(parameters.tone_hz == 3000.0F);
    assert(parameters.mix == 0.2F);
    assert(parameters.level_db == -6.0F);
}

} // namespace

void* operator new(std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_descriptor_and_defaults();
    test_single_pick_emits_burst_and_requires_quiet_rearm();
    test_stereo_linked_trigger_deterministic_reset_and_no_allocation();
    test_zero_mix_is_exact_dry_and_invalid_samples_are_finite();
    test_parameter_bounds_fallbacks_and_sample_rate_ceiling();
    return 0;
}
